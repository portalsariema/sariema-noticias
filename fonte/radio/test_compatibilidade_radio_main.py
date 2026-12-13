"""Testa a integração Algenib contra o radio.py atual da branch main.

O workflow faz checkout da main em ./base-main. Assim, a assinatura e a
montagem do jornal são verificadas contra o código real, sem merge de branches,
sem Edge TTS, sem Gemini e sem arquivos de áudio externos.
"""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

import numpy as np

from integracao_radio import jornal_algenib_ou_edge, montar_roteiro


ROOT = Path(__file__).resolve().parents[2]
MAIN_RADIO_PATH = ROOT / "base-main" / "radio.py"


def carregar_radio_main():
    spec = importlib.util.spec_from_file_location("sariema_radio_main", MAIN_RADIO_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Não foi possível carregar {MAIN_RADIO_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@unittest.skipUnless(MAIN_RADIO_PATH.is_file(), "checkout da branch main não disponível")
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

    def test_ponte_devolve_parte_compativel_com_mixar_sem_chamar_edge(self):
        voz_original = self.radio.voz
        audio = np.ones((self.radio.SR // 5, 2), dtype=np.float32)
        sintetizar = Mock(return_value=audio)
        registrar = Mock()

        partes = jornal_algenib_ou_edge(
            self.radio,
            self.noticias,
            tmp=None,
            completo=True,
            troca=False,
            clima="Tempo estável.",
            client=object(),
            sintetizar=sintetizar,
            registrar=registrar,
        )

        sintetizar.assert_called_once()
        self.assertEqual(sintetizar.call_args.kwargs["voice"], "Algenib")
        self.assertEqual(len(partes), 1)
        self.assertEqual(partes[0][0], "voz")
        self.assertEqual(partes[0][1].shape, audio.shape)
        self.assertEqual(partes[0][1].dtype, np.float32)
        self.assertIs(self.radio.voz, voz_original)
        registrar.assert_not_called()


if __name__ == "__main__":
    unittest.main()
