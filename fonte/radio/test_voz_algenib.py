"""Testes da ponte Gemini Algenib -> matriz de áudio do pipeline da rádio."""
from __future__ import annotations

import shutil
import unittest
import wave
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from gerar_audio_gemini import VOICE
from voz_algenib import synthesize_radio_voice


def sample_wav() -> bytes:
    buffer = BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(24_000)
        wav.writeframes(b"\x00\x00" * 240)
    return buffer.getvalue()


class FakeModels:
    def __init__(self):
        self.calls = []

    def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(candidates=[SimpleNamespace(
            content=SimpleNamespace(parts=[
                SimpleNamespace(inline_data=SimpleNamespace(data=sample_wav()))
            ])
        )])


class FakeClient:
    def __init__(self):
        self.models = FakeModels()


class AlgenibRadioBridgeTests(unittest.TestCase):
    def setUp(self):
        self.client = FakeClient()
        self.audio = np.zeros((240, 2), dtype=np.float32)
        self.ffmpeg_patch = patch("voz_algenib.shutil.which", return_value="/usr/bin/ffmpeg")
        self.ffmpeg_patch.start()
        self.addCleanup(self.ffmpeg_patch.stop)

    @patch("voz_algenib.wav_to_radio_audio")
    def test_default_voice_returns_radio_float32_stereo(self, convert):
        convert.return_value = self.audio

        result = synthesize_radio_voice(self.client, "Boletim de Coromandel.")

        self.assertIs(result, self.audio)
        self.assertEqual(result.dtype, np.float32)
        self.assertEqual(result.shape, (240, 2))
        self.assertEqual(len(self.client.models.calls), 1)
        self.assertEqual(self.client.models.calls[0]["config"]["speech_config"]["voice_config"]["voice"], VOICE)
        self.assertEqual(self.client.models.calls[0]["config"]["response_modalities"], ["AUDIO"])
        convert.assert_called_once()

    @patch("voz_algenib.wav_to_radio_audio")
    def test_custom_voice_is_forwarded(self, convert):
        convert.return_value = self.audio

        synthesize_radio_voice(self.client, "Teste.", voice="Algenib")

        self.assertEqual(
            self.client.models.calls[0]["config"]["speech_config"]["voice_config"]["voice"],
            "Algenib",
        )

    @patch("voz_algenib.wav_to_radio_audio")
    def test_invalid_text_does_not_call_gemini(self, convert):
        with self.assertRaisesRegex(ValueError, "texto está vazio"):
            synthesize_radio_voice(self.client, "   ")

        self.assertEqual(self.client.models.calls, [])
        convert.assert_not_called()

    @patch("voz_algenib.wav_to_radio_audio")
    def test_missing_ffmpeg_does_not_call_gemini(self, convert):
        with patch("voz_algenib.shutil.which", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "ffmpeg não encontrado"):
                synthesize_radio_voice(self.client, "Teste.")

        self.assertEqual(self.client.models.calls, [])
        convert.assert_not_called()

    @patch("voz_algenib.wav_to_radio_audio")
    def test_invalid_sample_rate_does_not_call_gemini(self, convert):
        with self.assertRaisesRegex(ValueError, "inteiro positivo"):
            synthesize_radio_voice(self.client, "Teste.", sample_rate=0)

        self.assertEqual(self.client.models.calls, [])
        convert.assert_not_called()

    def test_rejects_invalid_timeout_before_calling_gemini(self):
        invalid_timeouts = (0, -1, float("nan"), float("inf"), float("-inf"), True, "120")
        for timeout in invalid_timeouts:
            with self.subTest(timeout=timeout):
                with self.assertRaisesRegex(ValueError, "número finito positivo"):
                    synthesize_radio_voice(
                        self.client, "Teste.", timeout_seconds=timeout
                    )

        self.assertEqual(self.client.models.calls, [])

    @patch("voz_algenib.wav_to_radio_audio")
    def test_conversion_error_propagates_for_caller_fallback(self, convert):
        convert.side_effect = RuntimeError("FFmpeg indisponível")

        with self.assertRaisesRegex(RuntimeError, "FFmpeg indisponível"):
            synthesize_radio_voice(self.client, "Teste.")

        self.assertEqual(len(self.client.models.calls), 1)

    @patch("voz_algenib.wav_to_radio_audio")
    def test_rejects_wrong_shape_from_converter(self, convert):
        convert.return_value = np.zeros((100,), dtype=np.float32)

        with self.assertRaisesRegex(RuntimeError, "estéreo esperado"):
            synthesize_radio_voice(self.client, "Teste.")

    @patch("voz_algenib.wav_to_radio_audio")
    def test_rejects_wrong_dtype_from_converter(self, convert):
        convert.return_value = np.zeros((100, 2), dtype=np.float64)

        with self.assertRaisesRegex(RuntimeError, "float32"):
            synthesize_radio_voice(self.client, "Teste.")

    @patch("voz_algenib.wav_to_radio_audio")
    def test_rejects_non_finite_converter_output(self, convert):
        audio = np.zeros((100, 2), dtype=np.float32)
        audio[0, 0] = np.nan
        convert.return_value = audio

        with self.assertRaisesRegex(RuntimeError, "não finitas"):
            synthesize_radio_voice(self.client, "Teste.")


if __name__ == "__main__":
    unittest.main()
