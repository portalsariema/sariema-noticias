"""Testes do adaptador WAV -> float32 estéreo, sem rede e sem chave Gemini."""
from __future__ import annotations

import shutil
import subprocess
import unittest
import wave
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from adaptador_audio import SAMPLE_RATE, wav_to_radio_audio


def sample_wav() -> bytes:
    buffer = BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(24_000)
        wav.writeframes(b"\x00\x00" * 240)
    return buffer.getvalue()


class WavToRadioAudioTests(unittest.TestCase):
    def test_returns_float32_stereo_at_pipeline_sample_rate(self):
        expected = np.array([0.1, -0.1, 0.2, -0.2], dtype="<f4")
        with patch(
            "adaptador_audio.subprocess.run",
            return_value=SimpleNamespace(stdout=expected.tobytes()),
        ) as run:
            result = wav_to_radio_audio(sample_wav(), ffmpeg_path="/usr/bin/ffmpeg")

        self.assertEqual(result.dtype, np.float32)
        self.assertEqual(result.shape, (2, 2))
        np.testing.assert_allclose(result.reshape(-1), expected)
        command = run.call_args.args[0]
        self.assertIn("44100", command)
        self.assertIn("f32le", command)
        self.assertIn("2", command)
        self.assertEqual(run.call_args.kwargs["input"], sample_wav())
        self.assertTrue(run.call_args.kwargs["check"])
        self.assertEqual(run.call_args.kwargs["timeout"], 120)

    def test_rejects_invalid_wav_before_running_ffmpeg(self):
        with patch("adaptador_audio.subprocess.run") as run:
            with self.assertRaisesRegex(ValueError, "WAV PCM válido"):
                wav_to_radio_audio(b"nao e wav", ffmpeg_path="/usr/bin/ffmpeg")
        run.assert_not_called()

    def test_requires_ffmpeg(self):
        with patch("adaptador_audio.shutil.which", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "ffmpeg não encontrado"):
                wav_to_radio_audio(sample_wav())

    def test_rejects_empty_ffmpeg_output(self):
        with patch(
            "adaptador_audio.subprocess.run",
            return_value=SimpleNamespace(stdout=b""),
        ):
            with self.assertRaisesRegex(RuntimeError, "não retornou amostras"):
                wav_to_radio_audio(sample_wav(), ffmpeg_path="/usr/bin/ffmpeg")

    def test_rejects_incomplete_stereo_frame(self):
        partial = np.array([0.1, 0.2, 0.3], dtype="<f4").tobytes()
        with patch(
            "adaptador_audio.subprocess.run",
            return_value=SimpleNamespace(stdout=partial),
        ):
            with self.assertRaisesRegex(RuntimeError, "bloco incompleto"):
                wav_to_radio_audio(sample_wav(), ffmpeg_path="/usr/bin/ffmpeg")

    def test_rejects_non_finite_samples(self):
        invalid = np.array([0.1, np.nan], dtype="<f4").tobytes()
        with patch(
            "adaptador_audio.subprocess.run",
            return_value=SimpleNamespace(stdout=invalid),
        ):
            with self.assertRaisesRegex(RuntimeError, "não finitas"):
                wav_to_radio_audio(sample_wav(), ffmpeg_path="/usr/bin/ffmpeg")

    def test_reports_ffmpeg_timeout(self):
        with patch(
            "adaptador_audio.subprocess.run",
            side_effect=subprocess.TimeoutExpired("ffmpeg", 120),
        ):
            with self.assertRaisesRegex(RuntimeError, "tempo limite"):
                wav_to_radio_audio(sample_wav(), ffmpeg_path="/usr/bin/ffmpeg")

    def test_reports_ffmpeg_failure(self):
        error = subprocess.CalledProcessError(1, ["ffmpeg"], stderr=b"wav ruim")
        with patch("adaptador_audio.subprocess.run", side_effect=error):
            with self.assertRaisesRegex(RuntimeError, "wav ruim"):
                wav_to_radio_audio(sample_wav(), ffmpeg_path="/usr/bin/ffmpeg")

    def test_rejects_invalid_sample_rate_before_ffmpeg(self):
        with patch("adaptador_audio.subprocess.run") as run:
            with self.assertRaisesRegex(ValueError, "inteiro positivo"):
                wav_to_radio_audio(
                    sample_wav(),
                    ffmpeg_path="/usr/bin/ffmpeg",
                    sample_rate=0,
                )
        run.assert_not_called()

    def test_rejects_non_finite_or_invalid_timeout_before_ffmpeg(self):
        invalid_timeouts = (0, -1, float("nan"), float("inf"), float("-inf"), True, "120")
        with patch("adaptador_audio.subprocess.run") as run:
            for timeout in invalid_timeouts:
                with self.subTest(timeout=timeout):
                    with self.assertRaisesRegex(ValueError, "número finito positivo"):
                        wav_to_radio_audio(
                            sample_wav(),
                            ffmpeg_path="/usr/bin/ffmpeg",
                            timeout_seconds=timeout,
                        )
        run.assert_not_called()

    def test_default_sample_rate_matches_radio_pipeline(self):
        self.assertEqual(SAMPLE_RATE, 44_100)

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg não está disponível neste ambiente")
    def test_real_ffmpeg_conversion_when_available(self):
        result = wav_to_radio_audio(sample_wav())
        self.assertEqual(result.dtype, np.float32)
        self.assertEqual(result.shape[1], 2)
        self.assertGreater(result.shape[0], 0)
        self.assertTrue(np.isfinite(result).all())


if __name__ == "__main__":
    unittest.main()
