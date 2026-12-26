"""Testes do limite de tempo da Gemini API sem chave ou chamada de rede."""
from __future__ import annotations

import base64
import os
import unittest
import wave
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from gerar_audio_gemini import (
    API_TIMEOUT_SECONDS,
    FREE_TIER_CONFIRMATION_ENV,
    generate_audio,
    validate_api_timeout,
)
from voz_algenib import synthesize_radio_voice


def sample_wav() -> bytes:
    buffer = BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(24000)
        wav.writeframes(b"\x00\x00" * 240)
    return buffer.getvalue()


class ValidateApiTimeoutTests(unittest.TestCase):
    def test_default_timeout_is_positive_and_finite(self):
        self.assertEqual(validate_api_timeout(), API_TIMEOUT_SECONDS)
        self.assertEqual(API_TIMEOUT_SECONDS, 120.0)

    def test_accepts_positive_integer_and_float(self):
        self.assertEqual(validate_api_timeout(30), 30.0)
        self.assertEqual(validate_api_timeout(45.5), 45.5)

    def test_rejects_zero_negative_non_finite_and_wrong_types(self):
        invalid_values = (0, -1, 0.0, float("nan"), float("inf"), True, "120", None)
        for value in invalid_values:
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "finito positivo"):
                    validate_api_timeout(value)

    def test_rejects_integer_too_large_for_finite_float(self):
        with self.assertRaisesRegex(ValueError, "finito positivo"):
            validate_api_timeout(10 ** 1000)


class GenerateAudioTimeoutTests(unittest.TestCase):
    def setUp(self):
        self.free_tier_patch = patch.dict(os.environ, {FREE_TIER_CONFIRMATION_ENV: "1"})
        self.free_tier_patch.start()
        self.addCleanup(self.free_tier_patch.stop)

    def test_passes_wall_clock_timeout_to_interactions_create(self):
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

        interactions = FakeInteractions()
        client = SimpleNamespace(interactions=interactions)
        self.assertEqual(
            generate_audio(client, "Boletim público", timeout_seconds=37.5),
            expected,
        )
        self.assertEqual(interactions.request["timeout"], 37.5)
        self.assertIs(interactions.request["store"], False)

    def test_invalid_timeout_is_rejected_before_api_call(self):
        class FakeInteractions:
            calls = 0

            def create(self, **kwargs):
                self.calls += 1
                raise AssertionError("A API não deveria ser chamada.")

        interactions = FakeInteractions()
        client = SimpleNamespace(interactions=interactions)
        with self.assertRaisesRegex(ValueError, "finito positivo"):
            generate_audio(client, "Boletim público", timeout_seconds=0)
        self.assertEqual(interactions.calls, 0)


class RadioBridgeTimeoutTests(unittest.TestCase):
    def test_passes_api_timeout_separately_from_ffmpeg_timeout(self):
        expected_audio = np.zeros((240, 2), dtype=np.float32)
        with patch("voz_algenib.generate_audio", return_value=b"wav") as generate:
            with patch("voz_algenib.wav_to_radio_audio", return_value=expected_audio) as convert:
                result = synthesize_radio_voice(
                    object(),
                    "Boletim público",
                    ffmpeg_path="/usr/bin/ffmpeg",
                    timeout_seconds=15,
                    api_timeout_seconds=42,
                )

        self.assertIs(result, expected_audio)
        generate.assert_called_once_with(
            generate.call_args.args[0],
            "Boletim público",
            "Algenib",
            timeout_seconds=42.0,
        )
        self.assertEqual(convert.call_args.kwargs["timeout_seconds"], 15)

    def test_invalid_api_timeout_stops_before_gemini_or_ffmpeg(self):
        with patch("voz_algenib.generate_audio") as generate:
            with patch("voz_algenib.shutil.which", return_value="/usr/bin/ffmpeg"):
                with self.assertRaisesRegex(ValueError, "finito positivo"):
                    synthesize_radio_voice(
                        object(),
                        "Boletim público",
                        api_timeout_seconds=float("nan"),
                    )
        generate.assert_not_called()


if __name__ == "__main__":
    unittest.main()
