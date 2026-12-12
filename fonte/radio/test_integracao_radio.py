"""Testes do adaptador entre o jornal atual e a locução Algenib."""
from __future__ import annotations

import os
import unittest
from unittest.mock import Mock, patch

import numpy as np

import integracao_radio as I


class RadioFake:
    VOZ = "pt-BR-AntonioNeural"

    def __init__(self):
        self.voz = Mock(name="voz_original")
        self.chamadas_jornal = []
        self.resultado_edge = [("voz", "edge-audio")]
        self.falhar_captura = False
        self.roteiro_vazio = False

    def falar_texto(self, texto):
        return texto.replace("Coromandel", "Koromandéu")

    def silencio(self, _seg):
        return np.zeros((1, 2), dtype=np.float32)

    def jornal(self, noticias, tmp, completo=True, troca=False, clima=""):
        self.chamadas_jornal.append((noticias, tmp, completo, troca, clima))
        if self.falhar_captura:
            raise RuntimeError("erro simulado na montagem")
        if not self.roteiro_vazio:
            self.voz("Abertura de Coromandel.", tmp, self.VOZ, None)
            if clima:
                self.voz(clima, tmp, self.VOZ, None)
            for noticia in noticias:
                self.voz(noticia, tmp, self.VOZ, None)
        return self.resultado_edge

    def aparar(self, audio):
        return audio

    def nivel(self, audio, _nivel):
        return audio * 0.5


class IntegracaoRadioTests(unittest.TestCase):
    def setUp(self):
        self.radio = RadioFake()
        self.noticias = ["Notícia de Coromandel.", "Notícia regional."]
        self.client = object()

    def test_monta_roteiro_com_normalizacao_de_coromandel_e_restaura_voz(self):
        original = self.radio.voz
        roteiro = I.montar_roteiro(self.radio, self.noticias, clima="Tempo em Coromandel.")
        self.assertIn("Coromandéu", roteiro)
        self.assertNotIn("Koromandéu", roteiro)
        self.assertIn("Notícia regional.", roteiro)
        self.assertIs(self.radio.voz, original)

    def test_restaura_voz_mesmo_se_jornal_falhar(self):
        original = self.radio.voz
        self.radio.falhar_captura = True
        with self.assertRaisesRegex(RuntimeError, "montagem"):
            I.montar_roteiro(self.radio, self.noticias)
        self.assertIs(self.radio.voz, original)

    def test_usa_algenib_uma_vez_e_devolve_partes_compativeis_com_mixar(self):
        audio = np.ones((12, 2), dtype=np.float32)
        sintetizar = Mock(return_value=audio)
        registrar = Mock()
        original = self.radio.voz
        resultado = I.jornal_algenib_ou_edge(
            self.radio, self.noticias, "/tmp", client=self.client,
            sintetizar=sintetizar, registrar=registrar,
        )
        sintetizar.assert_called_once()
        args, kwargs = sintetizar.call_args
        self.assertIs(args[0], self.client)
        self.assertIn("Coromandéu", args[1])
        self.assertEqual(kwargs["voice"], "Algenib")
        self.assertEqual(resultado[0][0], "voz")
        np.testing.assert_allclose(resultado[0][1], np.full((12, 2), 0.5, dtype=np.float32))
        self.assertIs(self.radio.voz, original)
        self.assertEqual(len(self.radio.chamadas_jornal), 1)
        registrar.assert_not_called()

    def test_falha_algenib_usa_jornal_edge_original(self):
        sintetizar = Mock(side_effect=RuntimeError("segredo-nao-deve-ir-ao-log"))
        registrar = Mock()
        resultado = I.jornal_algenib_ou_edge(
            self.radio, self.noticias, "/tmp", client=self.client,
            sintetizar=sintetizar, registrar=registrar,
        )
        self.assertEqual(resultado, self.radio.resultado_edge)
        self.assertEqual(len(self.radio.chamadas_jornal), 2)
        self.assertEqual(registrar.call_args.args[0], "Algenib indisponível (RuntimeError); usando Edge TTS.")
        self.assertNotIn("segredo", registrar.call_args.args[0])

    def test_chave_ausente_nao_importa_sdk_e_aciona_edge(self):
        with patch.dict(os.environ, {}, clear=True):
            with patch.object(I, "synthesize_radio_voice") as synth:
                resultado = I.jornal_algenib_ou_edge(self.radio, self.noticias, "/tmp")
        self.assertEqual(resultado, self.radio.resultado_edge)
        synth.assert_not_called()
        self.assertEqual(len(self.radio.chamadas_jornal), 2)

    def test_sem_fallback_propaga_erro_sem_chamar_edge(self):
        sintetizar = Mock(side_effect=RuntimeError("falha TTS"))
        with self.assertRaisesRegex(RuntimeError, "falha TTS"):
            I.jornal_algenib_ou_edge(
                self.radio, self.noticias, "/tmp", client=self.client,
                fallback_edge=False, sintetizar=sintetizar,
            )
        self.assertEqual(len(self.radio.chamadas_jornal), 1)

    def test_roteiro_vazio_cai_no_fallback(self):
        self.radio.roteiro_vazio = True
        resultado = I.jornal_algenib_ou_edge(self.radio, self.noticias, "/tmp", client=self.client)
        self.assertEqual(resultado, self.radio.resultado_edge)

    def test_texto_muito_longo_cai_no_fallback_antes_de_sintetizar(self):
        sintetizar = Mock()
        resultado = I.jornal_algenib_ou_edge(
            self.radio, ["x" * 8100], "/tmp", client=self.client, sintetizar=sintetizar
        )
        self.assertEqual(resultado, self.radio.resultado_edge)
        sintetizar.assert_not_called()


if __name__ == "__main__":
    unittest.main()
