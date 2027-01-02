"""Contrato documental para os riscos e as travas de locução da Rádio Sariema.

Estes testes verificam somente a documentação operacional; não analisam áudio,
não chamam TTS e não substituem a audição editorial de uma amostra real.
"""
from pathlib import Path
import re
import unittest


BASE = Path(__file__).resolve().parent


class TTSRiskDocumentationTests(unittest.TestCase):
    def test_risk_document_distinguishes_flash_and_flash_lite_reports(self):
        text = (BASE / "RISCO_TTS.md").read_text(encoding="utf-8")
        self.assertRegex(text, r"Atualizado em \d{2}/\d{2}/\d{4}")
        self.assertIn("Gemini 3.8 Flash TTS", text)
        self.assertIn("Gemini 3.8 Flash-Lite TTS", text)
        self.assertIn("generateContent", text)
        self.assertIn("Interactions", text)
        self.assertIn("não prova", text)
        self.assertIn("três solicitações idênticas (3/3)", text)
        self.assertIn("API Interactions `v1beta`", text)
        self.assertIn("voz predefinida Algenib", text)
        self.assertIn("21/12/2026", text)

    def test_operational_manual_keeps_secondary_voice_unapproved_and_requires_listening(self):
        text = (BASE / "OPERACAO.md").read_text(encoding="utf-8").lower()
        self.assertIn("não há segunda voz padrão", text)
        self.assertIn("kore é apenas candidata não aprovada", text)
        self.assertIn("ouvir a amostra completa", text)
        self.assertIn("não executa asr automaticamente", text)
        self.assertIn("faster-whisper", text)
        self.assertIn("asr_local.md", text)

    def test_pricing_docs_distinguish_developer_api_from_cloud_tts(self):
        manual = (BASE / "OPERACAO.md").read_text(encoding="utf-8")
        privacy = (BASE / "PRIVACIDADE_API.md").read_text(encoding="utf-8")
        self.assertIn("Gemini Developer API", manual)
        self.assertIn("Free Tier", manual)
        self.assertIn("Google Cloud Text-to-Speech", manual)
        self.assertIn("não tem franquia gratuita", manual)
        self.assertIn("faturamento ativo", manual)
        self.assertIn("RADIO_GEMINI_FREE_TIER_CONFIRMED=1", privacy)
        self.assertIn("conteúdo do Free Tier pode ser usado", privacy)
        self.assertIn("01/01/2027", privacy)
