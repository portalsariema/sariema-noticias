"""Compara o roteiro aprovado com uma transcrição fornecida pelo operador.

Não executa ASR, não lê áudio e não acessa serviços externos. A transcrição pode
ser digitada manualmente ou produzida por uma ferramenta local de reconhecimento.
"""
from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path
from typing import Literal, Sequence

_TOKEN_PATTERN = re.compile(r"[^\W_]+", re.UNICODE)

# Alias fonético controlado usado pelo adaptador Gemini para a pronúncia local.
_TOKEN_ALIASES = {"coromandéu": "coromandel"}


@dataclass(frozen=True)
class TokenDifference:
    kind: Literal["missing", "extra", "different"]
    expected: tuple[str, ...]
    recognized: tuple[str, ...]
    expected_position: int
    recognized_position: int


@dataclass(frozen=True)
class TranscriptComparison:
    matches: bool
    expected_token_count: int
    recognized_token_count: int
    differences: tuple[TokenDifference, ...]


def tokenize(text: str) -> tuple[str, ...]:
    """Normaliza Unicode e um alias fonético específico, preservando os demais acentos."""
    if not isinstance(text, str):
        raise ValueError("O conteúdo precisa ser texto.")
    normalized = unicodedata.normalize("NFKC", text).casefold()
    tokens = tuple(_TOKEN_PATTERN.findall(normalized))
    if not tokens:
        raise ValueError("O conteúdo não contém palavras ou números para comparar.")
    return tuple(_TOKEN_ALIASES.get(token, token) for token in tokens)


def compare_transcripts(expected: str, recognized: str) -> TranscriptComparison:
    """Compara a sequência de palavras, sem considerar caixa, espaços ou pontuação."""
    expected_tokens = tokenize(expected)
    recognized_tokens = tokenize(recognized)
    matcher = SequenceMatcher(
        a=expected_tokens,
        b=recognized_tokens,
        autojunk=False,
    )
    differences: list[TokenDifference] = []

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        expected_part = expected_tokens[i1:i2]
        recognized_part = recognized_tokens[j1:j2]
        if tag == "delete":
            kind: Literal["missing", "extra", "different"] = "missing"
        elif tag == "insert":
            kind = "extra"
        else:
            kind = "different"
        differences.append(
            TokenDifference(
                kind=kind,
                expected=expected_part,
                recognized=recognized_part,
                expected_position=i1 + 1,
                recognized_position=j1 + 1,
            )
        )

    return TranscriptComparison(
        matches=not differences,
        expected_token_count=len(expected_tokens),
        recognized_token_count=len(recognized_tokens),
        differences=tuple(differences),
    )


def format_comparison(result: TranscriptComparison) -> str:
    if result.matches:
        return (
            "OK: a sequência de palavras coincide "
            f"({result.expected_token_count} palavras; caixa, espaços e pontuação ignorados)."
        )

    lines = [
        "DIVERGÊNCIA: a transcrição não coincide com o roteiro.",
        f"Roteiro: {result.expected_token_count} palavras; transcrição: {result.recognized_token_count} palavras.",
    ]
    for item in result.differences:
        expected = " ".join(item.expected) or "(nenhuma)"
        recognized = " ".join(item.recognized) or "(nenhuma)"
        if item.kind == "missing":
            lines.append(f"- Ausente na transcrição (posição {item.expected_position}): {expected}")
        elif item.kind == "extra":
            lines.append(f"- Extra na transcrição (posição {item.recognized_position}): {recognized}")
        else:
            lines.append(
                f"- Divergência (posição {item.expected_position}): esperado [{expected}], "
                f"transcrição [{recognized}]"
            )
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Compara um roteiro aprovado com uma transcrição manual ou local."
    )
    parser.add_argument("--roteiro", required=True, type=Path, help="Arquivo UTF-8 do roteiro aprovado.")
    parser.add_argument("--transcricao", required=True, type=Path, help="Arquivo UTF-8 da transcrição.")
    args = parser.parse_args(argv)

    try:
        expected = args.roteiro.read_text(encoding="utf-8")
        recognized = args.transcricao.read_text(encoding="utf-8")
        result = compare_transcripts(expected, recognized)
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 2

    print(format_comparison(result))
    return 0 if result.matches else 1


if __name__ == "__main__":
    raise SystemExit(main())
