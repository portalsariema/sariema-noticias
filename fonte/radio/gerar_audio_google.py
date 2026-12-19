#!/usr/bin/env python3
"""Gera um boletim MP3 com a voz aprovada da Rádio Sariema.

Requer autenticação Google Cloud ADC e a API Cloud Text-to-Speech habilitada.
Nunca coloque credenciais no repositório.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

VOICE = "pt-BR-Chirp3-HD-Algenib"
LANGUAGE = "pt-BR"
MAX_CHARS = 4500  # margem conservadora para a síntese síncrona


def main() -> int:
    parser = argparse.ArgumentParser(description="Gera áudio MP3 com a voz Algenib.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--text", help="Texto curto do boletim.")
    source.add_argument("--input", type=Path, help="Arquivo UTF-8 com o texto do boletim.")
    parser.add_argument("--output", type=Path, default=Path("boletim-sariema.mp3"))
    parser.add_argument("--max-chars", type=int, default=MAX_CHARS)
    args = parser.parse_args()

    text = args.text if args.text is not None else args.input.read_text(encoding="utf-8")
    text = text.strip()
    if not text:
        parser.error("O texto está vazio.")
    if args.max_chars < 1 or len(text) > min(args.max_chars, MAX_CHARS):
        print(
            f"Texto com {len(text)} caracteres. O limite deste gerador é "
            f"{min(args.max_chars, MAX_CHARS)}. Divida o boletim em partes editoriais.",
            file=sys.stderr,
        )
        return 2

    try:
        from google.cloud import texttospeech
    except ImportError:
        print(
            "Dependência ausente. Instale com: "
            "python -m pip install -r fonte/radio/requirements.txt",
            file=sys.stderr,
        )
        return 2

    try:
        client = texttospeech.TextToSpeechClient()
        response = client.synthesize_speech(
            input=texttospeech.SynthesisInput(text=text),
            voice=texttospeech.VoiceSelectionParams(
                language_code=LANGUAGE,
                name=VOICE,
            ),
            audio_config=texttospeech.AudioConfig(
                audio_encoding=texttospeech.AudioEncoding.MP3,
            ),
        )
    except Exception as exc:
        print(f"Falha na síntese Google Cloud: {exc}", file=sys.stderr)
        return 1

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(response.audio_content)
    print(f"Áudio gerado: {args.output} ({len(response.audio_content)} bytes)")
    print(f"Voz: {VOICE} | caracteres enviados: {len(text)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
