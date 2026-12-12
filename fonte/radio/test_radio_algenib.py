"""Testes do ponto de entrada opt-in da locução Algenib."""
import unittest
from unittest.mock import patch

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
    def test_encaminha_modulo_e_parametros_sem_importar_radio(self, gerar):
        fake_radio = object()
        noticias = ["Boletim de teste"]
        gerar.return_value = [("voz", "audio")]

        resultado = R.jornal(
            fake_radio, noticias, "/tmp", completo=False, troca=True,
            clima="Tempo", client="cliente-falso",
        )

        self.assertEqual(resultado, [("voz", "audio")])
        gerar.assert_called_once_with(
            fake_radio, noticias, "/tmp", completo=False, troca=True,
            clima="Tempo", client="cliente-falso", fallback_edge=True,
        )


if __name__ == "__main__":
    unittest.main()
