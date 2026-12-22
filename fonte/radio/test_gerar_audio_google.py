"""Testes locais do gerador Cloud TTS protegido contra uso pago acidental."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import gerar_audio_google as G


class GoogleCloudTtsSafetyTests(unittest.TestCase):
    def test_blocks_by_default_before_loading_sdk_or_calling_api(self):
        with patch.object(G, "_load_cloud_tts") as load_sdk:
            with patch.object(sys, "argv", ["gerar_audio_google.py", "--text", "Boletim público"]):
                result = G.main()

        self.assertEqual(result, 3)
        load_sdk.assert_not_called()

    def test_rejects_empty_audio_without_replacing_existing_file(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "boletim.mp3"
            output.write_bytes(b"audio anterior")

            with self.assertRaisesRegex(ValueError, "não contém bytes"):
                G.write_audio_atomically(output, b"")

            self.assertEqual(output.read_bytes(), b"audio anterior")

    def test_atomically_writes_nonempty_audio(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "boletim.mp3"
            G.write_audio_atomically(output, b"ID3-audio-de-teste")

            self.assertEqual(output.read_bytes(), b"ID3-audio-de-teste")
            self.assertEqual(list(Path(directory).glob(".boletim.mp3.*.tmp")), [])

    def test_failed_replace_preserves_previous_file_and_cleans_temporary(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "boletim.mp3"
            output.write_bytes(b"audio anterior")

            with patch("gerar_audio_google.os.replace", side_effect=OSError("falha simulada")):
                with self.assertRaisesRegex(OSError, "falha simulada"):
                    G.write_audio_atomically(output, b"novo-audio")

            self.assertEqual(output.read_bytes(), b"audio anterior")
            self.assertEqual(list(Path(directory).glob(".boletim.mp3.*.tmp")), [])

    def test_explicit_confirmation_uses_mocked_cloud_client(self):
        client = Mock()
        client.synthesize_speech.return_value = SimpleNamespace(audio_content=b"ID3-mock")
        fake_sdk = SimpleNamespace(
            TextToSpeechClient=Mock(return_value=client),
            SynthesisInput=lambda text: {"text": text},
            VoiceSelectionParams=lambda **kwargs: kwargs,
            AudioConfig=lambda **kwargs: kwargs,
            AudioEncoding=SimpleNamespace(MP3="MP3"),
        )

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "teste.mp3"
            args = [
                "gerar_audio_google.py",
                "--text",
                "Boletim público",
                "--output",
                str(output),
                "--confirmar-uso-pago",
            ]
            with patch.object(G, "_load_cloud_tts", return_value=fake_sdk):
                with patch.object(sys, "argv", args):
                    result = G.main()

            self.assertEqual(result, 0)
            self.assertEqual(output.read_bytes(), b"ID3-mock")
            client.synthesize_speech.assert_called_once()
            self.assertEqual(
                client.synthesize_speech.call_args.kwargs["voice"]["name"],
                G.VOICE,
            )


if __name__ == "__main__":
    unittest.main()
