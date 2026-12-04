"""Testes locais sem chave/API: python -m unittest discover -s fonte/radio -p 'test_*.py'."""
from __future__ import annotations

import base64
import unittest
import wave
from io import BytesIO
from types import SimpleNamespace

from gerar_audio_gemini import (
    MODEL,
    VOICE,
    build_interaction_request,
    decode_wav_response,
    generate_audio,
    validate_transcript,
)


def sample_wav() -> bytes:
    buffer = BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(24000)
        wav.writeframes(b"\x00\x00" * 240)
    return buffer.getvalue()


class ValidateTranscriptTests(unittest.TestCase):
    def test_trims_text(self):
        self.assertEqual(validate_transcript("  notícia  "), "notícia")

    def test_rejects_empty_text(self):
        with self.assertRaisesRegex(ValueError, "vazio"):
            validate_transcript("  \n ")

    def test_rejects_text_over_byte_limit(self):
        with self.assertRaisesRegex(ValueError, "8000 bytes"):
            validate_transcript("á" * 4001)


class RequestTests(unittest.TestCase):
    def test_uses_documented_interactions_request_and_algenib(self):
        request = build_interaction_request("Teste de locução")
        self.assertEqual(request["model"], MODEL)
        self.assertEqual(
            request["generation_config"]["speech_config"],
            [{"voice": VOICE}],
        )
        text_part = request["input"][0]["content"][0]
        self.assertEqual(text_part["text"], "Teste de locução")
        self.assertEqual(text_part["annotations"][0]["type"], "speech_metadata")
        self.assertEqual(request["response_format"], {"type": "audio"})

    def test_disables_interaction_storage(self):
        request = build_interaction_request("Boletim público")
        self.assertIs(request["store"], False)

    def test_allows_explicit_voice_override(self):
        request = build_interaction_request("Teste", "Kore")
        self.assertEqual(
            request["generation_config"]["speech_config"],
            [{"voice": "Kore"}],
        )

    def test_generate_audio_calls_interactions_and_validates_wav(self):
        expected = sample_wav()

        class FakeInteractions:
            request = None

            def create(self, **kwargs):
                self.request = kwargs
                return SimpleNamespace(
                    output_audio=SimpleNamespace(
                        data=base64.b64encode(expected).decode("ascii")
                    )
                )

        fake_client = SimpleNamespace(interactions=FakeInteractions())
        self.assertEqual(generate_audio(fake_client, "Teste"), expected)
        self.assertIs(fake_client.interactions.request["store"], False)
        self.assertEqual(fake_client.interactions.request["model"], MODEL)


class DecodeAudioTests(unittest.TestCase):
    def test_decodes_valid_wav(self):
        expected = sample_wav()
        response = SimpleNamespace(
            output_audio=SimpleNamespace(data=base64.b64encode(expected).decode("ascii"))
        )
        self.assertEqual(decode_wav_response(response), expected)

    def test_rejects_missing_audio(self):
        with self.assertRaisesRegex(RuntimeError, "não retornou dados"):
            decode_wav_response(SimpleNamespace(output_audio=None))

    def test_rejects_invalid_audio(self):
        response = SimpleNamespace(
            output_audio=SimpleNamespace(data=base64.b64encode(b"not-a-wav").decode("ascii"))
        )
        with self.assertRaisesRegex(RuntimeError, "WAV válido"):
            decode_wav_response(response)

    def test_rejects_truncated_wav_payload(self):
        truncated = sample_wav()[:-4]
        response = SimpleNamespace(
            output_audio=SimpleNamespace(data=base64.b64encode(truncated).decode("ascii"))
        )
        with self.assertRaisesRegex(RuntimeError, "truncados"):
            decode_wav_response(response)


if __name__ == "__main__":
    unittest.main()
