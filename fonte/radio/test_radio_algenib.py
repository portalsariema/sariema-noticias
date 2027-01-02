"""Testes do ponto de entrada opt-in da locução Algenib."""
import unittest
from unittest.mock import Mock, patch

import radio_algenib as R


class RadioAlgenibEntryTests(unittest.TestCase):
    def test_padrao_mantem_edge(self):
        self.assertFalse(R.habilitado({}))
        self.assertFalse(R.habilitado({"RADIO_TTS_PROVIDER": "edge"}))

    def test_habilita_somente_com_valor_explicito(self):
        self.assertTrue(R.habilitado({"RADIO_TTS_PROVIDER": "gemini-algenib"}))
        self.assertTrue(R.habilitado({"RADIO_TTS_PROVIDER": " GEMINI-ALGENIB "}))
        self.assertFalse(R.habilitado({"RADIO_TTS_PROVIDER": "gemini"}))

    @patch("radio_algenib.jornal_algenib_ou_edge")
    def test_jornal_sem_configuracao_delega_diretamente_ao_edge(self, gerar):
        fake_radio = Mock()
        noticias = ["Boletim de teste"]
        edge = [("voz", "edge-audio")]
        fake_radio.jornal.return_value = edge

        resultado = R.jornal(fake_radio, noticias, "/tmp")

        self.assertEqual(resultado, edge)
        fake_radio.jornal.assert_called_once_with(noticias, "/tmp", True, False, "")
        gerar.assert_not_called()

    @patch("radio_algenib.jornal_algenib_ou_edge")
    def test_encaminha_modulo_parametros_e_limite_quando_algenib_esta_habilitada(self, gerar):
        fake_radio = object()
        noticias = ["Boletim de teste"]
        gerar.return_value = [("voz", "audio")]

        resultado = R.jornal(
            fake_radio, noticias, "/tmp", completo=False, troca=True,
            clima="Tempo", client="cliente-falso",
            ambiente={"RADIO_TTS_PROVIDER": "gemini-algenib"},
            max_solicitacoes=9,
            voz_secundaria=None,
        )

        self.assertEqual(resultado, [("voz", "audio")])
        gerar.assert_called_once_with(
            fake_radio, noticias, "/tmp", completo=False, troca=True,
            clima="Tempo", client="cliente-falso", fallback_edge=True,
            max_solicitacoes=9,
            voz_secundaria=None,
        )


if __name__ == "__main__":
    unittest.main()
