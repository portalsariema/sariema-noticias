#!/usr/bin/env python3
"""Gera boletins WAV da Rádio Sariema pelo Gemini TTS Developer API.

Usa a voz masculina Algenib como referência sonora. Requer GEMINI_API_KEY
obtida no Google AI Studio. Não usa Google Cloud Billing/Vertex AI.
Nunca grave a chave neste arquivo ou no repositório.
"""
from __future__ import annotations

import argparse
import base64
import os
import sys
from pathlib import Path

MODEL = "gemini-3.8-flash-tts"
VOICE = "Algenib"
STYLE = (
    "Brazilian Portuguese male radio news announcer; adult medium-low register, "
    "resonant and confident, natural broadcast diction, clear articulation, "
    "dynamic but measured pace, precise pauses, credible and warm, never sensational."
)
MAX_CHARS = 12000


def main() -> int:
    parser = argparse.ArgumentParser(description="Gera boletim WAV da Rádio Sariema com Gemini TTS.")
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--text", help="Texto do boletim.")
    src.add_argument("--input", type=Path, help="Arquivo UTF-8 com o boletim.")
    parser.add_argument("--output", type=Path, default=Path("boletim-sariema-algenib.wav"))
    parser.add_argument("--voice", default=VOICE, help="Voz Gemini (padrão: Algenib).")
    args = parser.parse_args()

    transcript = args.text if args.text is not None else args.input.read_text(encoding="utf-8")
    transcript = transcript.strip()
    if not transcript:
        parser.error("O texto está vazio.")
    if len(transcript) > MAX_CHARS:
        parser.error(f"Texto acima do limite preventivo de {MAX_CHARS} caracteres; divida em boletins.")

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("Falta GEMINI_API_KEY. Crie uma chave no Google AI Studio e configure-a como variável de ambiente.", file=sys.stderr)
        return 2

    try:
        from google import genai
    except ImportError:
        print("Dependência ausente. Instale com: python -m pip install -r fonte/radio/requirements.txt", file=sys.stderr)
        return 2

    try:
        client = genai.Client(api_key=api_key, http_options={"api_version": "v1beta"})
        interaction = client.interactions.create(
            model=MODEL,
            input=[{
                "type": "user_input",
                "content": [{
                    "type": "text",
                    "text": transcript,
                    "annotations": [{
                        "type": "speech_metadata",
                        "style": STYLE,
                    }],
                }],
            }],
            response_format={"type": "audio"},
            generation_config={"speech_config": [{"voice": args.voice}]},
        )
        audio_b64 = getattr(getattr(interaction, "output_audio", None), "data", None)
        if not audio_b64:
            raise RuntimeError("A API não retornou um bloco de áudio.")
        audio = base64.b64decode(audio_b64)
        if not audio.startswith(b"RIFF"):
            raise RuntimeError("O áudio retornado não parece ser um WAV válido.")
    except Exception as exc:
        print(f"Falha na geração Gemini TTS: {exc}", file=sys.stderr)
        return 1

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(audio)
    print(f"Áudio gerado: {args.output} ({len(audio)} bytes)")
    print(f"Modelo: {MODEL} | voz: {args.voice} | caracteres: {len(transcript)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
