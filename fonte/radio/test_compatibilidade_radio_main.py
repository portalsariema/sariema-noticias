"""Testa a integração Algenib contra o radio.py atual da branch main.

O workflow faz checkout da main em ./base-main. Assim, a assinatura e a
montagem do jornal são verificadas contra o código real, sem merge de branches,
sem Edge TTS, sem Gemini e sem arquivos de áudio externos.
"""
from __future__ import annotations

import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np

from integracao_radio import jornal_algenib_ou_edge, montar_roteiro


ROOT = Path(__file__).resolve().parents[2]
MAIN_RADIO_PATH = ROOT / "base-main" / "radio.py"
MAIN_RADIO_GEMINI_PATH = ROOT / "base-main" / "radio_gemini.py"


def carregar_radio_main():
    spec = importlib.util.spec_from_file_location("sariema_radio_main", MAIN_RADIO_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Não foi possível carregar {MAIN_RADIO_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def carregar_radio_gemini_main(radio_module):
    """Carrega o Gemini TTS já existente na main, sem rede e usando o radio.py carregado."""
    spec = importlib.util.spec_from_file_location(
        "sariema_radio_gemini_main", MAIN_RADIO_GEMINI_PATH
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Não foi possível carregar {MAIN_RADIO_GEMINI_PATH}")
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {"radio": radio_module}):
        spec.loader.exec_module(module)
    return module


@unittest.skipUnless(
    MAIN_RADIO_PATH.is_file() and MAIN_RADIO_GEMINI_PATH.is_file(),
    "checkout da branch main não disponível",
)
class CompatibilidadeRadioMainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.radio = carregar_radio_main()

    def setUp(self):
        self.noticias = [
            {
                "titulo": "Prefeitura anuncia melhoria em Coromandel",
                "linha": "A prefeitura anunciou uma melhoria importante para os moradores do município.",
                "corpo": [
                    ("p", "A administração municipal informou que a intervenção vai beneficiar diretamente os moradores de Coromandel e melhorar o atendimento público na cidade.")
                ],
                "cidades": ["Coromandel"],
                "fonte": "Sariema Notícias",
            },
            {
                "titulo": "Evento regional movimenta Patos de Minas",
                "linha": "A programação regional terá atividades abertas à comunidade neste fim de semana.",
                "corpo": [
                    ("p", "A programação reúne moradores de diferentes municípios e oferece atividades culturais e de integração regional.")
                ],
                "cidades": ["Patos de Minas"],
                "fonte": "Sariema Notícias",
            },
        ]

    def test_gemini_existente_da_main_permanece_separado_da_ponte_algenib(self):
        gemini_main = carregar_radio_gemini_main(self.radio)

        self.assertIs(gemini_main.R, self.radio)
        self.assertEqual(gemini_main.EDICOES, (7, 12, 18))
        self.assertEqual(
            (gemini_main.LOCUTOR, gemini_main.LOCUTORA),
            ("Fenrir", "Fola"),
        )
        self.assertTrue(callable(gemini_main.edicao))
        self.assertTrue(callable(gemini_main.programete))

    def gerar_partes_com_audio_simulado(self):
        audio = np.ones((self.radio.SR // 5, 2), dtype=np.float32)
        sintetizar = Mock(return_value=audio)
        registrar = Mock()
        with patch.dict(os.environ, {"RADIO_GEMINI_FREE_TIER_CONFIRMED": "1"}):
            partes = jornal_algenib_ou_edge(
                self.radio,
                self.noticias,
                tmp=None,
                completo=True,
                troca=False,
                clima="Tempo estável.",
                client=object(),
                sintetizar_dialogo=sintetizar,
                registrar=registrar,
                voz_secundaria="Kore",
            )
        # A estrutura real do jornal tem abertura, duas matérias, transição
        # regional e encerramento. Cada bloco entre stings usa uma chamada,
        # preservando VOZ/VOZ2 como turnos Gemini distintos.
        self.assertEqual(sintetizar.call_count, 5)
        self.assertTrue(all(
            chamada.kwargs["speaker_voices"]["locutor_principal"] == "Algenib"
            for chamada in sintetizar.call_args_list
        ))
        self.assertTrue(all(
            chamada.kwargs["speaker_voices"]["locutor_secundario"] == "Kore"
            for chamada in sintetizar.call_args_list
        ))
        locutores = {
            turno["speaker"]
            for chamada in sintetizar.call_args_list
            for turno in chamada.args[1]
        }
        self.assertEqual(locutores, {"locutor_principal", "locutor_secundario"})
        self.assertEqual(len(partes), 9)
        self.assertEqual(sum(tipo == "voz" for tipo, _ in partes), 5)
        self.assertEqual(sum(tipo == "sting" for tipo, _ in partes), 4)
        self.assertTrue(all(
            valor.shape == audio.shape and valor.dtype == np.float32
            for tipo, valor in partes if tipo == "voz"
        ))
        registrar.assert_not_called()
        return partes

    def test_captura_roteiro_usa_assinatura_real_e_restaura_voz(self):
        voz_original = self.radio.voz

        roteiro = montar_roteiro(
            self.radio,
            self.noticias,
            completo=True,
            troca=False,
            clima="A previsão indica tempo estável na região.",
        )

        self.assertIs(self.radio.voz, voz_original)
        self.assertIn("Coromandéu", roteiro)
        self.assertNotIn("Koromandéu", roteiro)
        self.assertIn("Prefeitura anuncia melhoria", roteiro)
        self.assertIn("Evento regional movimenta Patos de Minas", roteiro)
        self.assertIn("A administração municipal informou", roteiro)
        self.assertIn("Você ouviu o Jornal da Sariêma", roteiro)

    def test_ponte_devolve_partes_compativeis_com_mixar_e_stings_originais(self):
        voz_original = self.radio.voz
        partes = self.gerar_partes_com_audio_simulado()

        self.assertIs(self.radio.voz, voz_original)
        self.assertEqual(sum(tipo == "sting" for tipo, _ in partes), 4)
        self.assertEqual(sum(tipo == "voz" for tipo, _ in partes), 5)

    def test_mixar_real_da_main_aceita_partes_algenib_e_stings(self):
        partes = self.gerar_partes_com_audio_simulado()

        with tempfile.TemporaryDirectory() as temp:
            fonte = Path(temp)
            (fonte / "vinhetas").mkdir(parents=True)
            for relative in (
                "sting.mp3",
                "vinhetas/abertura.mp3",
                "cama.mp3",
                "vinhetas/assinatura.mp3",
            ):
                (fonte / relative).touch()

            def ler_simulado(path, *args, **kwargs):
                nome = Path(path).name
                if nome == "sting.mp3":
                    return np.full((self.radio.SR // 5, 2), 0.02, dtype=np.float32)
                if nome == "abertura.mp3":
                    return np.full((self.radio.SR, 2), 0.05, dtype=np.float32)
                if nome == "cama.mp3":
                    return np.full((self.radio.SR * 4, 2), 0.005, dtype=np.float32)
                if nome == "assinatura.mp3":
                    return np.full((self.radio.SR // 5, 2), 0.03, dtype=np.float32)
                raise AssertionError(f"Arquivo de áudio inesperado: {path}")

            with patch.object(self.radio, "FONTE", fonte), patch.object(
                self.radio, "ler", side_effect=ler_simulado
            ):
                mixado = self.radio.mixar(partes)

        self.assertEqual(mixado.ndim, 2)
        self.assertEqual(mixado.shape[1], 2)
        self.assertGreater(mixado.shape[0], 0)
        self.assertTrue(np.isfinite(mixado).all())


if __name__ == "__main__":
    unittest.main()
