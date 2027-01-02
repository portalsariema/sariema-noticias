"""Testes offline do adaptador Faster-Whisper; nenhum modelo real é carregado."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from transcrever_local import (
    MODEL_FILES,
    transcribe_audio,
    validate_inputs,
    validate_output_not_audio,
    write_text_atomically,
)


def make_model_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    for name in MODEL_FILES:
        (path / name).write_bytes(b"fixture")
    return path


class FakeModel:
    def __init__(self, *args, **kwargs):
        self.model_args = args
        self.model_kwargs = kwargs
        self.transcribe_args = None
        self.transcribe_kwargs = None

    def transcribe(self, *args, **kwargs):
        self.transcribe_args = args
        self.transcribe_kwargs = kwargs
        return iter([
            SimpleNamespace(text=" O Jornal"),
            SimpleNamespace(text=" da Sariema está no ar."),
        ]), SimpleNamespace(language="pt", language_probability=0.99)


class LocalWhisperTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.audio = self.root / "amostra.wav"
        self.audio.write_bytes(b"audio fixture")
        self.model_dir = make_model_dir(self.root / "modelo")

    def tearDown(self):
        self.temp.cleanup()

    def test_model_directory_must_contain_all_offline_assets(self):
        incomplete = self.root / "incompleto"
        incomplete.mkdir()
        (incomplete / "config.json").write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "model.bin"):
            validate_inputs(self.audio, incomplete)

    def test_empty_audio_is_rejected_before_model_load(self):
        empty = self.root / "vazio.wav"
        empty.touch()
        calls = []

        def factory(*args, **kwargs):
            calls.append((args, kwargs))
            return FakeModel()

        with self.assertRaisesRegex(ValueError, "áudio está vazio"):
            transcribe_audio(empty, self.model_dir, model_factory=factory)
        self.assertEqual(calls, [])

    def test_uses_cpu_int8_and_disables_model_download(self):
        captured = {}
        fake = FakeModel()

        def factory(*args, **kwargs):
            captured["args"] = args
            captured["kwargs"] = kwargs
            return fake

        transcript = transcribe_audio(
            self.audio,
            self.model_dir,
            cpu_threads=3,
            beam_size=7,
            model_factory=factory,
        )

        self.assertEqual(transcript, "O Jornal da Sariema está no ar.")
        self.assertEqual(captured["args"], (str(self.model_dir.resolve()),))
        self.assertEqual(captured["kwargs"]["device"], "cpu")
        self.assertEqual(captured["kwargs"]["compute_type"], "int8")
        self.assertEqual(captured["kwargs"]["cpu_threads"], 3)
        self.assertIs(captured["kwargs"]["local_files_only"], True)
        self.assertEqual(fake.transcribe_args, (str(self.audio.resolve()),))
        self.assertEqual(fake.transcribe_kwargs["language"], "pt")
        self.assertEqual(fake.transcribe_kwargs["beam_size"], 7)
        self.assertIs(fake.transcribe_kwargs["vad_filter"], False)

    def test_invalid_thread_count_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "cpu_threads"):
            transcribe_audio(self.audio, self.model_dir, cpu_threads=0, model_factory=FakeModel)

    def test_invalid_beam_size_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "beam_size"):
            transcribe_audio(self.audio, self.model_dir, beam_size=-1, model_factory=FakeModel)

    def test_empty_asr_result_is_rejected(self):
        class EmptyModel:
            def transcribe(self, *args, **kwargs):
                return iter([SimpleNamespace(text="  ")]), SimpleNamespace(language="pt")

        with self.assertRaisesRegex(RuntimeError, "não reconheceu fala"):
            transcribe_audio(
                self.audio,
                self.model_dir,
                model_factory=lambda *args, **kwargs: EmptyModel(),
            )

    def test_invalid_segment_is_rejected(self):
        class InvalidModel:
            def transcribe(self, *args, **kwargs):
                return iter([SimpleNamespace(text=None)]), SimpleNamespace(language="pt")

        with self.assertRaisesRegex(RuntimeError, "sem texto válido"):
            transcribe_audio(
                self.audio,
                self.model_dir,
                model_factory=lambda *args, **kwargs: InvalidModel(),
            )

    def test_transcript_is_written_as_utf8(self):
        output = self.root / "saida" / "transcricao.txt"
        write_text_atomically(output, "Coromandel está no ar.")
        self.assertEqual(output.read_text(encoding="utf-8"), "Coromandel está no ar.\n")

    def test_empty_transcript_is_not_written(self):
        output = self.root / "transcricao.txt"
        with self.assertRaisesRegex(ValueError, "conter texto"):
            write_text_atomically(output, "   ")
        self.assertFalse(output.exists())

    def test_output_cannot_overwrite_input_audio(self):
        with self.assertRaisesRegex(ValueError, "não pode ser o mesmo arquivo"):
            validate_output_not_audio(self.audio, self.audio)

    def test_output_path_may_be_different_from_input_audio(self):
        output = validate_output_not_audio(self.audio, self.root / "transcricao.txt")
        self.assertEqual(output, (self.root / "transcricao.txt").resolve())


if __name__ == "__main__":
    unittest.main()
