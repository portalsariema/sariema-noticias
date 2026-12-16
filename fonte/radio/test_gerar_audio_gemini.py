"""Testes locais sem chave/API: python -m unittest discover -s fonte/radio -p 'test_*.py'."""
from __future__ import annotations

import builtins
import os
import sys
import unittest
from contextlib import redirect_stderr
import tempfile
import wave
import subprocess
from pathlib import Path
from io import BytesIO, StringIO
from unittest.mock import patch
from types import SimpleNamespace

from gerar_audio_gemini import (
    MODEL,
    VOICE,
    build_generate_content_request,
    decode_wav_response,
    generate_audio,
    validate_transcript,
    validate_voice,
    write_wav_atomically,
    write_mp3_atomically,
    validate_output_target,
    main,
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

    def test_rejects_non_string_text(self):
        for value in (None, 123, b"texto"):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "precisa ser uma string"):
                    validate_transcript(value)


class RequestTests(unittest.TestCase):
    def test_uses_documented_generate_content_request_and_algenib(self):
        request = build_generate_content_request("Teste de locução")
        self.assertEqual(request["model"], MODEL)
        part = request["contents"][0]["parts"][0]
        self.assertEqual(part["text"], "Teste de locução")
        self.assertTrue(part["speech_metadata"]["style"])
        self.assertEqual(request["config"]["response_modalities"], ["AUDIO"])
        self.assertEqual(
            request["config"]["speech_config"]["voice_config"]["voice"],
            VOICE,
        )

    def test_allows_explicit_voice_override(self):
        request = build_generate_content_request("Teste", "Kore")
        self.assertEqual(
            request["config"]["speech_config"]["voice_config"]["voice"],
            "Kore",
        )

    def test_normalizes_voice_identifier(self):
        request = build_generate_content_request("Teste", "  Kore  ")
        self.assertEqual(
            request["config"]["speech_config"]["voice_config"]["voice"],
            "Kore",
        )

    def test_invalid_voice_is_rejected_before_api_call(self):
        class FakeModels:
            def __init__(self):
                self.calls = []

            def generate_content(self, **kwargs):
                self.calls.append(kwargs)
                raise AssertionError("A API não deveria ser chamada.")

        models = FakeModels()
        client = SimpleNamespace(models=models)
        for voice in ("", "   ", None, 123):
            with self.subTest(voice=voice):
                with self.assertRaisesRegex(ValueError, "identificador de texto não vazio"):
                    generate_audio(client, "Boletim público", voice)
        self.assertEqual(models.calls, [])

    def test_generate_audio_calls_generate_content_and_validates_wav(self):
        expected = sample_wav()

        class FakeModels:
            request = None

            def generate_content(self, **kwargs):
                self.request = kwargs
                return SimpleNamespace(
                    candidates=[SimpleNamespace(
                        content=SimpleNamespace(parts=[
                            SimpleNamespace(inline_data=SimpleNamespace(data=expected))
                        ])
                    )]
                )

        models = FakeModels()
        fake_client = SimpleNamespace(models=models)
        self.assertEqual(generate_audio(fake_client, "Teste"), expected)
        self.assertEqual(models.request["model"], MODEL)
        self.assertEqual(models.request["config"]["response_modalities"], ["AUDIO"])
        self.assertEqual(
            models.request["config"]["speech_config"]["voice_config"]["voice"],
            VOICE,
        )



class AtomicSaveTests(unittest.TestCase):
    def test_writes_valid_wav_and_returns_duration(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "subdir" / "boletim.wav"
            duration = write_wav_atomically(output, sample_wav())
            self.assertTrue(output.is_file())
            self.assertAlmostEqual(duration, 0.01, places=3)
            self.assertEqual(output.read_bytes(), sample_wav())

    def test_invalid_wav_does_not_replace_existing_output(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "boletim.wav"
            output.write_bytes(b"audio anterior")
            with self.assertRaises((ValueError, wave.Error)):
                write_wav_atomically(output, b"wav invalido")
            self.assertEqual(output.read_bytes(), b"audio anterior")

    def test_failed_atomic_replace_preserves_output_and_cleans_temp_file(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "boletim.wav"
            output.write_bytes(b"audio anterior")
            with patch("gerar_audio_gemini.os.replace", side_effect=OSError("falha simulada")):
                with self.assertRaisesRegex(OSError, "falha simulada"):
                    write_wav_atomically(output, sample_wav())
            self.assertEqual(output.read_bytes(), b"audio anterior")
            self.assertEqual(list(Path(directory).glob(".boletim.wav.*.tmp")), [])


class Mp3SaveTests(unittest.TestCase):
    def test_converts_wav_to_mp3_atomically(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "boletim.mp3"

            def fake_ffmpeg(command, **kwargs):
                Path(command[-1]).write_bytes(b"fake-mp3-data")
                self.assertEqual(kwargs["input"], sample_wav())
                return SimpleNamespace(returncode=0)

            with patch("gerar_audio_gemini.shutil.which", return_value="/usr/bin/ffmpeg"):
                with patch("gerar_audio_gemini.subprocess.run", side_effect=fake_ffmpeg):
                    duration = write_mp3_atomically(output, sample_wav())

            self.assertTrue(output.is_file())
            self.assertEqual(output.read_bytes(), b"fake-mp3-data")
            self.assertAlmostEqual(duration, 0.01, places=3)
            self.assertEqual(list(Path(directory).glob(".boletim.mp3.*.tmp")), [])

    def test_failed_mp3_conversion_preserves_previous_output(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "boletim.mp3"
            output.write_bytes(b"mp3 anterior")

            with patch("gerar_audio_gemini.shutil.which", return_value="/usr/bin/ffmpeg"):
                with patch(
                    "gerar_audio_gemini.subprocess.run",
                    side_effect=subprocess.CalledProcessError(1, ["ffmpeg"]),
                ):
                    with self.assertRaises(subprocess.CalledProcessError):
                        write_mp3_atomically(output, sample_wav())

            self.assertEqual(output.read_bytes(), b"mp3 anterior")
            self.assertEqual(list(Path(directory).glob(".boletim.mp3.*.tmp")), [])

    def test_mp3_writer_rejects_wrong_extension(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "boletim.wav"
            with patch("gerar_audio_gemini.shutil.which") as which:
                with self.assertRaisesRegex(ValueError, "extensão .mp3"):
                    write_mp3_atomically(output, sample_wav())
                which.assert_not_called()



class OutputPreflightTests(unittest.TestCase):
    def test_rejects_existing_directory_as_audio_target(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "boletim.wav"
            output.mkdir()
            with self.assertRaisesRegex(ValueError, "não é um arquivo regular"):
                validate_output_target(output)

    def test_rejects_unwritable_output_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "boletim.wav"
            with patch(
                "gerar_audio_gemini.tempfile.NamedTemporaryFile",
                side_effect=PermissionError("negado"),
            ):
                with self.assertRaisesRegex(RuntimeError, "sem permissão de gravação"):
                    validate_output_target(output)

    def test_cli_rejects_blank_voice_before_google_import(self):
        stderr = StringIO()
        real_import = builtins.__import__

        def guarded_import(name, *args, **kwargs):
            if name == "google":
                raise AssertionError("O SDK não deveria ser importado para uma voz inválida.")
            return real_import(name, *args, **kwargs)

        with patch.object(
            sys, "argv",
            ["gerar_audio_gemini.py", "--text", "Boletim público", "--voice", "   "],
        ), patch.dict(os.environ, {"GEMINI_API_KEY": "placeholder"}), patch(
            "builtins.__import__", side_effect=guarded_import
        ):
            with redirect_stderr(stderr):
                result = main()

        self.assertEqual(result, 2)
        self.assertIn("Voz inválida", stderr.getvalue())
        self.assertIn("identificador de texto não vazio", stderr.getvalue())

    def test_cli_rejects_unwritable_directory_before_google_import(self):
        stderr = StringIO()
        real_import = builtins.__import__

        def guarded_import(name, *args, **kwargs):
            if name == "google":
                raise AssertionError("O SDK não deveria ser importado no pré-check.")
            return real_import(name, *args, **kwargs)

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "boletim.wav"
            with patch.object(
                sys, "argv",
                ["gerar_audio_gemini.py", "--text", "Boletim público", "--output", str(output)],
            ), patch.dict(os.environ, {"GEMINI_API_KEY": "placeholder"}), patch(
                "gerar_audio_gemini.tempfile.NamedTemporaryFile",
                side_effect=PermissionError("negado"),
            ), patch("builtins.__import__", side_effect=guarded_import):
                with redirect_stderr(stderr):
                    result = main()

        self.assertEqual(result, 2)
        self.assertIn("Diretório de saída sem permissão", stderr.getvalue())

    def test_wav_target_does_not_require_ffmpeg(self):
        with patch("gerar_audio_gemini.shutil.which") as which:
            self.assertEqual(
                validate_output_target(Path("boletim.WAV")),
                (".wav", None),
            )
            which.assert_not_called()

    def test_mp3_target_returns_available_ffmpeg(self):
        with patch("gerar_audio_gemini.shutil.which", return_value="/usr/bin/ffmpeg") as which:
            self.assertEqual(
                validate_output_target(Path("boletim.mp3")),
                (".mp3", "/usr/bin/ffmpeg"),
            )
            which.assert_called_once_with("ffmpeg")

    def test_mp3_target_rejects_missing_ffmpeg(self):
        with patch("gerar_audio_gemini.shutil.which", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "ffmpeg não encontrado"):
                validate_output_target(Path("boletim.mp3"))

    def test_unknown_extension_is_rejected(self):
        with patch("gerar_audio_gemini.shutil.which") as which:
            with self.assertRaisesRegex(ValueError, "extensão .wav ou .mp3"):
                validate_output_target(Path("boletim.ogg"))
            which.assert_not_called()

    def test_cli_rejects_unknown_extension_before_api_import(self):
        stderr = StringIO()
        with patch.object(
            sys, "argv",
            ["gerar_audio_gemini.py", "--text", "Boletim público", "--output", "boletim.ogg"],
        ), patch.dict(os.environ, {"GEMINI_API_KEY": "placeholder"}), patch(
            "gerar_audio_gemini.shutil.which"
        ) as which:
            with redirect_stderr(stderr):
                result = main()

        self.assertEqual(result, 2)
        self.assertIn("Destino de áudio inválido", stderr.getvalue())
        self.assertIn("extensão .wav ou .mp3", stderr.getvalue())
        which.assert_not_called()

    def test_cli_rejects_missing_ffmpeg_before_api_import(self):
        stderr = StringIO()
        with patch.object(
            sys, "argv",
            ["gerar_audio_gemini.py", "--text", "Boletim público", "--output", "boletim.mp3"],
        ), patch.dict(os.environ, {"GEMINI_API_KEY": "placeholder"}), patch(
            "gerar_audio_gemini.shutil.which", return_value=None
        ) as which:
            with redirect_stderr(stderr):
                result = main()

        self.assertEqual(result, 2)
        self.assertIn("ffmpeg não encontrado", stderr.getvalue())
        which.assert_called_once_with("ffmpeg")


class DecodeAudioTests(unittest.TestCase):
    @staticmethod
    def response_with_audio(audio):
        return SimpleNamespace(candidates=[SimpleNamespace(
            content=SimpleNamespace(parts=[
                SimpleNamespace(inline_data=SimpleNamespace(data=audio))
            ])
        )])

    def test_decodes_valid_wav_from_generate_content_candidate(self):
        expected = sample_wav()
        self.assertEqual(decode_wav_response(self.response_with_audio(expected)), expected)

    def test_rejects_missing_audio(self):
        with self.assertRaisesRegex(RuntimeError, "não retornou dados"):
            decode_wav_response(SimpleNamespace(candidates=[]))

    def test_rejects_invalid_audio(self):
        with self.assertRaisesRegex(RuntimeError, "WAV válido"):
            decode_wav_response(self.response_with_audio(b"not-a-wav"))

    def test_rejects_truncated_wav_payload(self):
        truncated = sample_wav()[:-4]
        with self.assertRaisesRegex(RuntimeError, "truncados"):
            decode_wav_response(self.response_with_audio(truncated))

    def test_rejects_non_bytes_audio_payload(self):
        with self.assertRaisesRegex(RuntimeError, "formato de bytes inesperado"):
            decode_wav_response(self.response_with_audio("texto-inesperado"))



if __name__ == "__main__":
    unittest.main()
