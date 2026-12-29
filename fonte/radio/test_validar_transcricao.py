"""Testes locais da comparação entre roteiro aprovado e transcrição."""
from pathlib import Path
import tempfile
import unittest

from validar_transcricao import compare_transcripts, main, tokenize


class TokenizationTests(unittest.TestCase):
    def test_ignores_case_punctuation_and_whitespace(self):
        self.assertEqual(tokenize("Rádio Sariema, AO VIVO!"), ("rádio", "sariema", "ao", "vivo"))

    def test_preserves_accents_to_flag_possible_pronunciation_or_spelling_difference(self):
        result = compare_transcripts("Coromandel", "Coromandél")
        self.assertFalse(result.matches)

    def test_accepts_the_documented_coromandel_pronunciation_alias(self):
        result = compare_transcripts(
            "A Rádio Sariema chega a Coromandel.",
            "A Rádio Sariema chega a Coromandéu.",
        )
        self.assertTrue(result.matches)

    def test_rejects_empty_or_non_text_content(self):
        for value in ("", " ... ", "\n\t"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    tokenize(value)
        with self.assertRaises(ValueError):
            tokenize(None)  # type: ignore[arg-type]


class TranscriptComparisonTests(unittest.TestCase):
    def test_matching_transcript_ignores_punctuation_only(self):
        result = compare_transcripts(
            "A Rádio Sariema informa: trânsito normal na BR-365.",
            "a rádio sariema informa trânsito normal na BR 365",
        )
        self.assertTrue(result.matches)
        self.assertEqual(result.differences, ())

    def test_detects_extra_phrase_after_script(self):
        result = compare_transcripts("O jornal termina agora.", "O jornal termina agora. Até amanhã!")
        self.assertFalse(result.matches)
        self.assertEqual(result.differences[-1].kind, "extra")
        self.assertEqual(result.differences[-1].recognized, ("até", "amanhã"))

    def test_detects_invented_second_speaker_reply_after_single_speaker_question(self):
        roteiro = (
            "Hoje analisamos os dados disponíveis. " 
            "Comigo está o analista que avaliou a pesquisa. " 
            "O que os números mostram?"
        )
        transcricao = (
            "Hoje analisamos os dados disponíveis. " 
            "Comigo está o analista que avaliou a pesquisa. " 
            "O que os números mostram? Os dados indicam uma tendência diferente."
        )
        result = compare_transcripts(roteiro, transcricao)
        self.assertFalse(result.matches)
        self.assertEqual(result.differences[-1].kind, "extra")
        self.assertEqual(
            result.differences[-1].recognized,
            ("os", "dados", "indicam", "uma", "tendência", "diferente"),
        )

    def test_detects_repeated_final_paragraph(self):
        result = compare_transcripts(
            "A notícia foi confirmada. Este foi o Jornal da Sariema.",
            "A notícia foi confirmada. Este foi o Jornal da Sariema. Este foi o Jornal da Sariema.",
        )
        self.assertFalse(result.matches)
        self.assertTrue(any(item.kind == "extra" for item in result.differences))

    def test_detects_omitted_word_and_replacement(self):
        missing = compare_transcripts("A ponte está liberada hoje.", "A ponte está liberada.")
        changed = compare_transcripts("A ponte está liberada hoje.", "A ponte está interditada hoje.")
        self.assertFalse(missing.matches)
        self.assertTrue(any(item.kind == "missing" for item in missing.differences))
        self.assertFalse(changed.matches)
        self.assertTrue(any(item.kind == "different" for item in changed.differences))

    def test_cli_exit_codes_and_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            script = root / "roteiro.txt"
            transcript = root / "transcricao.txt"
            script.write_text("Jornal da Sariema.", encoding="utf-8")
            transcript.write_text("Jornal da Sariema!", encoding="utf-8")
            self.assertEqual(main(["--roteiro", str(script), "--transcricao", str(transcript)]), 0)
            transcript.write_text("Jornal da Sariema. Até amanhã.", encoding="utf-8")
            self.assertEqual(main(["--roteiro", str(script), "--transcricao", str(transcript)]), 1)

    def test_cli_input_error_returns_two(self):
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "nao-existe.txt"
            self.assertEqual(main(["--roteiro", str(missing), "--transcricao", str(missing)]), 2)


if __name__ == "__main__":
    unittest.main()
