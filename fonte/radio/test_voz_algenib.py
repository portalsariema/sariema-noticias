"""Testes da ponte Gemini Algenib -> matriz de áudio do pipeline da rádio."""
from __future__ import annotations

import base64
import os
import shutil
import unittest
import wave
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from gerar_audio_gemini import FREE_TIER_CONFIRMATION_ENV, VOICE
from voz_algenib import synthesize_radio_dialogue, synthesize_radio_voice


def sample_wav() -> bytes:
    buffer = BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(24_000)
        wav.writeframes(b"\x00\x00" * 240)
    return buffer.getvalue()


class FakeInteractions:
    def __init__(self):
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        encoded = base64.b64encode(sample_wav()).decode("ascii")
        return SimpleNamespace(output_audio=SimpleNamespace(data=encoded))


class FakeClient:
    def __init__(self):
        self.interactions = FakeInteractions()


class AlgenibRadioBridgeTests(unittest.TestCase):
    def setUp(self):
        self.free_tier_patch = patch.dict(os.environ, {FREE_TIER_CONFIRMATION_ENV: "1"})
        self.free_tier_patch.start()
        self.addCleanup(self.free_tier_patch.stop)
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
        self.assertEqual(len(self.client.interactions.calls), 1)
        self.assertEqual(self.client.interactions.calls[0]["generation_config"]["speech_config"][0]["voice"], VOICE)
        self.assertIs(self.client.interactions.calls[0]["store"], False)
        convert.assert_called_once()

    @patch("voz_algenib.wav_to_radio_audio")
    def test_custom_voice_is_forwarded(self, convert):
        convert.return_value = self.audio

        synthesize_radio_voice(self.client, "Teste.", voice="Algenib")

        self.assertEqual(
            self.client.interactions.calls[0]["generation_config"]["speech_config"][0]["voice"],
            "Algenib",
        )

    @patch("voz_algenib.wav_to_radio_audio")
    def test_invalid_text_does_not_call_gemini(self, convert):
        with self.assertRaisesRegex(ValueError, "texto está vazio"):
            synthesize_radio_voice(self.client, "   ")

        self.assertEqual(self.client.interactions.calls, [])
        convert.assert_not_called()

    @patch("voz_algenib.wav_to_radio_audio")
    def test_missing_ffmpeg_does_not_call_gemini(self, convert):
        with patch("voz_algenib.shutil.which", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "ffmpeg não encontrado"):
                synthesize_radio_voice(self.client, "Teste.")

        self.assertEqual(self.client.interactions.calls, [])
        convert.assert_not_called()

    @patch("voz_algenib.wav_to_radio_audio")
    def test_invalid_sample_rate_does_not_call_gemini(self, convert):
        with self.assertRaisesRegex(ValueError, "inteiro positivo"):
            synthesize_radio_voice(self.client, "Teste.", sample_rate=0)

        self.assertEqual(self.client.interactions.calls, [])
        convert.assert_not_called()

    def test_rejects_invalid_timeout_before_calling_gemini(self):
        invalid_timeouts = (0, -1, float("nan"), float("inf"), float("-inf"), True, "120")
        for timeout in invalid_timeouts:
            with self.subTest(timeout=timeout):
                with self.assertRaisesRegex(ValueError, "número finito positivo"):
                    synthesize_radio_voice(
                        self.client, "Teste.", timeout_seconds=timeout
                    )

        self.assertEqual(self.client.interactions.calls, [])

    @patch("voz_algenib.wav_to_radio_audio")
    def test_conversion_error_propagates_for_caller_fallback(self, convert):
        convert.side_effect = RuntimeError("FFmpeg indisponível")

        with self.assertRaisesRegex(RuntimeError, "FFmpeg indisponível"):
            synthesize_radio_voice(self.client, "Teste.")

        self.assertEqual(len(self.client.interactions.calls), 1)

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


class AlgenibMultiSpeakerBridgeTests(unittest.TestCase):
    def setUp(self):
        self.free_tier_patch = patch.dict(os.environ, {FREE_TIER_CONFIRMATION_ENV: "1"})
        self.free_tier_patch.start()
        self.addCleanup(self.free_tier_patch.stop)

    def test_dialogue_preserves_two_voice_configuration_and_radio_audio(self):
        client = FakeClient()
        audio = np.zeros((240, 2), dtype=np.float32)
        turns = [
            {"text": "Abertura.", "speaker": "principal", "style": "manchete"},
            {"text": "Previsão do tempo.", "speaker": "secundario", "style": "calmo"},
        ]
        voices = {"principal": "Algenib", "secundario": "Kore"}

        with patch("voz_algenib.shutil.which", return_value="/usr/bin/ffmpeg"), patch(
            "voz_algenib.wav_to_radio_audio", return_value=audio
        ) as convert:
            result = synthesize_radio_dialogue(
                client, turns, voices, api_timeout_seconds=37.5
            )

        self.assertIs(result, audio)
        self.assertEqual(result.shape, (240, 2))
        self.assertEqual(result.dtype, np.float32)
        request = client.interactions.calls[0]
        self.assertEqual(
            request["generation_config"]["speech_config"]["speakers"],
            [
                {"speaker": "principal", "voice": "Algenib"},
                {"speaker": "secundario", "voice": "Kore"},
            ],
        )
        self.assertEqual(request["timeout"], 37.5)
        convert.assert_called_once()

    def test_dialogue_invalid_voice_map_does_not_call_gemini(self):
        client = FakeClient()
        with patch("voz_algenib.shutil.which", return_value="/usr/bin/ffmpeg"):
            with self.assertRaisesRegex(ValueError, "dicionário não vazio"):
                synthesize_radio_dialogue(client, [], {})
        self.assertEqual(client.interactions.calls, [])



if __name__ == "__main__":
    unittest.main()
