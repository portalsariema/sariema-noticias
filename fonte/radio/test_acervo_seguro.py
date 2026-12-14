"""Verifica que o protótipo de acervo não reproduz faixas sem validação de direitos."""
from pathlib import Path
import unittest

PAGE = Path(__file__).with_name("index.html")


class AcervoSemReproducaoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = PAGE.read_text(encoding="utf-8")

    def test_pagina_nao_carrega_nem_reproduz_arquivos_de_audio(self):
        html = self.html.lower()
        self.assertNotIn("<audio", html)
        self.assertNotIn("archive.org/download/", html)
        self.assertNotRegex(html, r"\\.play\\s*\\(")
        self.assertNotIn("preload=", html)

    def test_pagina_identifica_metadados_como_nao_verificados(self):
        html = self.html.lower()
        self.assertIn("metadado declarado", html)
        self.assertIn("não verificado", html)
        self.assertIn("reprodução desativada", html)
        self.assertIn("não comprova", html)

    def test_resultados_abrem_somente_o_registro_do_item(self):
        self.assertIn("archive.org/details/", self.html)
        self.assertNotIn("archive.org/download/", self.html)


if __name__ == "__main__":
    unittest.main()
