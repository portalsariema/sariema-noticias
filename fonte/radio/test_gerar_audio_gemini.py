"""Testes locais sem chave/API: python -m unittest discover -s fonte/radio -p 'test_*.py'."""
from __future__ import annotations

import base64
import builtins
import os
import sys
import unittest
from contextlib import redirect_stderr
import tempfile
import wave
import subprocess
import shutil
from pathlib import Path
from io import BytesIO, StringIO
from unittest.mock import patch
from types import SimpleNamespace

from gerar_audio_gemini import (
    FREE_TIER_CONFIRMATION_ENV,
    MODEL,
    VOICE,
    require_free_tier_confirmation,
    build_interaction_request,
    build_dialogue_interaction_request,
    build_multi_speaker_interaction_request,
    decode_wav_response,
    generate_audio,
    generate_dialogue_audio,
    validate_transcript,
    validate_voice,
    write_wav_atomically,
    write_mp3_atomically,
    validate_output_target,
    validate_ffmpeg_timeout,
    validate_wav_bytes,
    main,
)


# Fixtures de TTS precisam conter sinal não nulo; silêncio integral é rejeitado.
def sample_wav() -> bytes:
    """Gera PCM 16-bit com sinal não nulo para fixtures de TTS."""
    buffer = BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(24000)
        wav.writeframes(b"\xe8\x03" * 240)
    return buffer.getvalue()


def silent_wav(sample_width: int = 2) -> bytes:
    """Cria WAV PCM de silêncio digital para testar as larguras suportadas."""
    silence_sample = {1: b"\x80", 2: b"\x00\x00", 3: b"\x00\x00\x00", 4: b"\x00\x00\x00\x00"}[sample_width]
    buffer = BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(sample_width)
        wav.setframerate(24000)
        wav.writeframes(silence_sample * 240)
    return buffer.getvalue()


class FreeTierConfirmationTests(unittest.TestCase):
    def test_accepts_only_explicit_one(self):
        require_free_tier_confirmation({FREE_TIER_CONFIRMATION_ENV: "1"})
        for value in (None, "", "0", "true", "yes", "sim"):
            env = {} if value is None else {FREE_TIER_CONFIRMATION_ENV: value}
            with self.subTest(value=value):
                with self.assertRaisesRegex(RuntimeError, "RADIO_GEMINI_FREE_TIER_CONFIRMED=1"):
                    require_free_tier_confirmation(env)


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
    def setUp(self):
        self.free_tier_patch = patch.dict(os.environ, {FREE_TIER_CONFIRMATION_ENV: "1"})
        self.free_tier_patch.start()
        self.addCleanup(self.free_tier_patch.stop)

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

    def test_normalizes_voice_identifier(self):
        request = build_interaction_request("Teste", "  Kore  ")
        self.assertEqual(
            request["generation_config"]["speech_config"],
            [{"voice": "Kore"}],
        )

    def test_invalid_voice_is_rejected_before_api_call(self):
        class FakeInteractions:
            def __init__(self):
                self.calls = []

            def create(self, **kwargs):
                self.calls.append(kwargs)
                raise AssertionError("A API não deveria ser chamada.")

        interactions = FakeInteractions()
        client = SimpleNamespace(interactions=interactions)
        for voice in ("", "   ", None, 123):
            with self.subTest(voice=voice):
                with self.assertRaisesRegex(ValueError, "identificador de texto não vazio"):
                    generate_audio(client, "Boletim público", voice)
        self.assertEqual(interactions.calls, [])

    def test_generate_audio_blocks_without_free_tier_confirmation_before_api_call(self):
        class FakeInteractions:
            def __init__(self):
                self.calls = []

            def create(self, **kwargs):
                self.calls.append(kwargs)
                raise AssertionError("A API não deveria ser chamada.")

        interactions = FakeInteractions()
        client = SimpleNamespace(interactions=interactions)
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "RADIO_GEMINI_FREE_TIER_CONFIRMED=1"):
                generate_audio(client, "Teste público")
        self.assertEqual(interactions.calls, [])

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



class DialogueRequestTests(unittest.TestCase):
    def setUp(self):
        self.free_tier_patch = patch.dict(os.environ, {FREE_TIER_CONFIRMATION_ENV: "1"})
        self.free_tier_patch.start()
        self.addCleanup(self.free_tier_patch.stop)
        self.turns = [
            {"text": "Está no ar o Jornal da Sariema.", "speaker": "principal", "style": "firme"},
            {"text": "Confira as notícias da região.", "speaker": "secundario", "style": "calmo"},
        ]
        self.voices = {"principal": "Algenib", "secundario": "Kore"}

    def test_builds_documented_multi_speaker_request(self):
        request = build_multi_speaker_interaction_request(self.turns, self.voices)
        self.assertEqual(request["model"], MODEL)
        speech = request["generation_config"]["speech_config"]
        self.assertEqual(
            speech["speakers"],
            [
                {"speaker": "principal", "voice": "Algenib"},
                {"speaker": "secundario", "voice": "Kore"},
            ],
        )
        content = request["input"][0]["content"]
        self.assertEqual([part["text"] for part in content], [
            "Está no ar o Jornal da Sariema.",
            "Confira as notícias da região.",
        ])
        self.assertEqual(content[0]["annotations"][0]["speaker"], "principal")
        self.assertEqual(content[1]["annotations"][0]["style"], "calmo")
        self.assertIs(request["store"], False)

    def test_single_speaker_block_uses_single_voice_and_keeps_turn_styles(self):
        request = build_dialogue_interaction_request(
            [
                {"text": "Manchete.", "speaker": "principal", "style": "energia de manchete"},
                {"text": "Resumo.", "speaker": "principal", "style": "ritmo calmo"},
            ],
            self.voices,
        )
        self.assertEqual(
            request["generation_config"]["speech_config"],
            [{"voice": "Algenib"}],
        )
        self.assertNotIn("speaker", request["input"][0]["content"][0]["annotations"][0])
        self.assertEqual(
            [part["annotations"][0]["style"] for part in request["input"][0]["content"]],
            ["energia de manchete", "ritmo calmo"],
        )

    def test_rejects_unknown_speaker_before_api_call(self):
        class FakeInteractions:
            def __init__(self):
                self.calls = []

            def create(self, **kwargs):
                self.calls.append(kwargs)
                raise AssertionError("A API não deveria ser chamada.")

        interactions = FakeInteractions()
        client = SimpleNamespace(interactions=interactions)
        turns = [{"text": "Teste.", "speaker": "desconhecido", "style": "firme"}]
        with self.assertRaisesRegex(ValueError, "sem voz configurada"):
            generate_dialogue_audio(client, turns, self.voices)
        self.assertEqual(interactions.calls, [])

    def test_rejects_repeated_voice_for_two_speakers(self):
        with self.assertRaisesRegex(ValueError, "voz predefinida distinta"):
            build_multi_speaker_interaction_request(
                self.turns, {"principal": "Algenib", "secundario": "Algenib"}
            )

    def test_rejects_more_than_two_speakers_before_api_call(self):
        turns = [
            {"text": "Abertura.", "speaker": "principal", "style": "firme"},
            {"text": "Resumo.", "speaker": "secundario", "style": "calmo"},
            {"text": "Encerramento.", "speaker": "terciario", "style": "neutro"},
        ]
        voices = {
            "principal": "Algenib",
            "secundario": "Kore",
            "terciario": "Puck",
        }

        class FakeInteractions:
            def __init__(self):
                self.calls = []

            def create(self, **kwargs):
                self.calls.append(kwargs)
                raise AssertionError("A API não deveria ser chamada.")

        interactions = FakeInteractions()
        client = SimpleNamespace(interactions=interactions)
        with self.assertRaisesRegex(ValueError, "no máximo dois locutores"):
            generate_dialogue_audio(client, turns, voices)
        self.assertEqual(interactions.calls, [])

    def test_generate_dialogue_blocks_without_free_tier_confirmation_before_api_call(self):
        class FakeInteractions:
            def __init__(self):
                self.calls = []

            def create(self, **kwargs):
                self.calls.append(kwargs)
                raise AssertionError("A API não deveria ser chamada.")

        interactions = FakeInteractions()
        client = SimpleNamespace(interactions=interactions)
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "RADIO_GEMINI_FREE_TIER_CONFIRMED=1"):
                generate_dialogue_audio(client, self.turns, self.voices)
        self.assertEqual(interactions.calls, [])

    def test_generate_dialogue_uses_interactions_timeout_and_validates_wav(self):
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

        client = SimpleNamespace(interactions=FakeInteractions())
        self.assertEqual(
            generate_dialogue_audio(
                client, self.turns, self.voices, timeout_seconds=42.5
            ),
            expected,
        )
        self.assertEqual(client.interactions.request["timeout"], 42.5)
        self.assertEqual(
            client.interactions.request["generation_config"]["speech_config"]["speakers"][0]["voice"],
            "Algenib",
        )


class AtomicSaveTests(unittest.TestCase):
    def test_writes_valid_wav_and_returns_duration(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "subdir" / "boletim.wav"
            duration = write_wav_atomically(output, sample_wav())
            self.assertTrue(output.is_file())
            self.assertAlmostEqual(duration, 0.01, places=3)
            self.assertEqual(output.read_bytes(), sample_wav())

    def test_silent_wav_does_not_replace_existing_output(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "boletim.wav"
            output.write_bytes(b"audio anterior")
            with self.assertRaisesRegex(ValueError, "somente silêncio digital"):
                write_wav_atomically(output, silent_wav())
            self.assertEqual(output.read_bytes(), b"audio anterior")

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


class ValidateFfmpegTimeoutTests(unittest.TestCase):
    def test_accepts_positive_values_and_rejects_invalid_values(self):
        self.assertEqual(validate_ffmpeg_timeout(30), 30.0)
        self.assertEqual(validate_ffmpeg_timeout(45.5), 45.5)
        for value in (0, -1, float("nan"), float("inf"), True, "120", None, 10 ** 1000):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "finito positivo"):
                    validate_ffmpeg_timeout(value)


class Mp3SaveTests(unittest.TestCase):
    def test_converts_wav_to_mp3_atomically(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "boletim.mp3"

            def fake_ffmpeg(command, **kwargs):
                Path(command[-1]).write_bytes(b"fake-mp3-data")
                self.assertEqual(kwargs["input"], sample_wav())
                self.assertEqual(kwargs["timeout"], 37.5)
                return SimpleNamespace(returncode=0)

            with patch("gerar_audio_gemini.shutil.which", return_value="/usr/bin/ffmpeg"):
                with patch("gerar_audio_gemini.subprocess.run", side_effect=fake_ffmpeg):
                    duration = write_mp3_atomically(
                        output, sample_wav(), timeout_seconds=37.5
                    )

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

    def test_mp3_writer_rejects_silent_audio_before_ffmpeg(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "boletim.mp3"
            with patch("gerar_audio_gemini.shutil.which") as which:
                with patch("gerar_audio_gemini.subprocess.run") as run:
                    with self.assertRaisesRegex(ValueError, "somente silêncio digital"):
                        write_mp3_atomically(output, silent_wav())
                which.assert_not_called()
                run.assert_not_called()

    def test_mp3_writer_rejects_wrong_extension(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "boletim.wav"
            with patch("gerar_audio_gemini.shutil.which") as which:
                with self.assertRaisesRegex(ValueError, "extensão .mp3"):
                    write_mp3_atomically(output, sample_wav())
                which.assert_not_called()

    def test_mp3_timeout_preserves_previous_output_and_cleans_temp_file(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "boletim.mp3"
            output.write_bytes(b"mp3 anterior")
            with patch("gerar_audio_gemini.shutil.which", return_value="/usr/bin/ffmpeg"):
                with patch(
                    "gerar_audio_gemini.subprocess.run",
                    side_effect=subprocess.TimeoutExpired(["ffmpeg"], 0.01),
                ) as run:
                    with self.assertRaisesRegex(RuntimeError, "tempo limite"):
                        write_mp3_atomically(
                            output, sample_wav(), timeout_seconds=0.01
                        )
            self.assertEqual(run.call_args.kwargs["timeout"], 0.01)
            self.assertEqual(output.read_bytes(), b"mp3 anterior")
            self.assertEqual(list(Path(directory).glob(".boletim.mp3.*.tmp")), [])

    def test_mp3_writer_rejects_invalid_timeout_before_subprocess(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "boletim.mp3"
            with patch("gerar_audio_gemini.shutil.which", return_value="/usr/bin/ffmpeg"):
                with patch("gerar_audio_gemini.subprocess.run") as run:
                    with self.assertRaisesRegex(ValueError, "finito positivo"):
                        write_mp3_atomically(
                            output, sample_wav(), timeout_seconds=float("nan")
                        )
            run.assert_not_called()



class OutputPreflightTests(unittest.TestCase):
    def test_cli_blocks_without_free_tier_confirmation_before_google_import(self):
        stderr = StringIO()
        real_import = builtins.__import__

        def guarded_import(name, *args, **kwargs):
            if name == "google":
                raise AssertionError("O SDK não deveria ser importado sem confirmação do Free Tier.")
            return real_import(name, *args, **kwargs)

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "boletim.wav"
            with patch.object(
                sys, "argv",
                ["gerar_audio_gemini.py", "--text", "Boletim público", "--output", str(output)],
            ), patch.dict(os.environ, {"GEMINI_API_KEY": "placeholder"}, clear=True), patch(
                "builtins.__import__", side_effect=guarded_import
            ):
                with redirect_stderr(stderr):
                    result = main()

        self.assertEqual(result, 3)
        self.assertIn("RADIO_GEMINI_FREE_TIER_CONFIRMED=1", stderr.getvalue())
        self.assertIn("Nenhuma chamada foi feita", stderr.getvalue())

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
        return SimpleNamespace(
            output_audio=SimpleNamespace(data=base64.b64encode(audio).decode("ascii"))
        )

    def test_decodes_valid_wav(self):
        expected = sample_wav()
        self.assertEqual(decode_wav_response(self.response_with_audio(expected)), expected)

    def test_rejects_missing_audio(self):
        with self.assertRaisesRegex(RuntimeError, "não retornou dados"):
            decode_wav_response(SimpleNamespace(output_audio=None))

    def test_rejects_invalid_audio(self):
        with self.assertRaisesRegex(RuntimeError, "WAV válido"):
            decode_wav_response(self.response_with_audio(b"not-a-wav"))

    def test_rejects_truncated_wav_payload(self):
        truncated = sample_wav()[:-4]
        with self.assertRaisesRegex(RuntimeError, "truncado"):
            decode_wav_response(self.response_with_audio(truncated))

    def test_rejects_fully_silent_pcm_for_all_supported_sample_widths(self):
        for sample_width in (1, 2, 3, 4):
            with self.subTest(sample_width=sample_width):
                with self.assertRaisesRegex(ValueError, "somente silêncio digital"):
                    validate_wav_bytes(silent_wav(sample_width))

    def test_decode_rejects_fully_silent_wav(self):
        with self.assertRaisesRegex(RuntimeError, "somente silêncio digital"):
            decode_wav_response(self.response_with_audio(silent_wav()))



class RealFfmpegIntegrationTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg não está disponível neste ambiente")
    def test_real_ffmpeg_generates_decodable_mp3_atomically(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "boletim.mp3"
            output.write_bytes(b"mp3 anterior")

            duration = write_mp3_atomically(output, sample_wav())

            self.assertTrue(output.is_file())
            self.assertGreater(output.stat().st_size, 0)
            self.assertNotEqual(output.read_bytes(), b"mp3 anterior")
            self.assertAlmostEqual(duration, 0.01, places=3)
            self.assertEqual(list(Path(directory).glob(".boletim.mp3.*.tmp")), [])

            decoded = subprocess.run(
                [shutil.which("ffmpeg"), "-v", "error", "-i", str(output), "-f", "null", "-"],
                check=True,
                capture_output=True,
                timeout=20,
            )
            self.assertEqual(decoded.returncode, 0)


if __name__ == "__main__":
    unittest.main()
