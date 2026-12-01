#!/usr/bin/env python3
"""Gera boletins WAV da Rádio Sariema com Gemini 3.8 Flash TTS.

Usa a Gemini Developer API (chave do Google AI Studio), sem Vertex AI/
Google Cloud Billing. O uso gratuito depende dos limites e da elegibilidade
da conta; no nível gratuito, o conteúdo pode ser usado para melhoria dos
produtos do Google. Envie apenas textos públicos e aprovados.
"""
from __future__ import annotations

import argparse
import os
import sys
import wave
from pathlib import Path

MODEL = "gemini-3.8-flash-tts"
VOICE = "Algenib"
STYLE = (
    "Fale em português brasileiro, como um locutor profissional de rádio "
    "jornalística. Voz masculina adulta, registro médio-grave, encorpada e "
    "presente. Dicção muito clara, ritmo dinâmico porém controlado, pausas "
    "naturais, tom firme, acolhedor e confiável. Sem sensacionalismo, sem "
    "tom robótico e sem ler as instruções de estilo."
)
MAX_BYTES = 8000


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Gera boletim WAV da Rádio Sariema com Gemini 3.8 Flash TTS."
    )
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--text", help="Texto do boletim.")
    src.add_argument("--input", type=Path, help="Arquivo UTF-8 com o boletim.")
    parser.add_argument(
        "--output", type=Path, default=Path("boletim-sariema-algenib.wav")
    )
    parser.add_argument("--voice", default=VOICE, help="Voz Gemini (padrão: Algenib).")
    args = parser.parse_args()

    transcript = (
        args.text if args.text is not None
        else args.input.read_text(encoding="utf-8")
    ).strip()
    if not transcript:
        parser.error("O texto está vazio.")
    if len(transcript.encode("utf-8")) > MAX_BYTES:
        parser.error(f"Texto acima do limite de {MAX_BYTES} bytes; divida em boletins.")

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print(
            "Falta GEMINI_API_KEY. Crie uma chave no Google AI Studio e "
            "configure-a como variável de ambiente.",
            file=sys.stderr,
        )
        return 2

    try:
        from google import genai
    except ImportError:
        print(
            "Dependência ausente. Instale com: "
            "python -m pip install -r fonte/radio/requirements.txt",
            file=sys.stderr,
        )
        return 2

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=MODEL,
            contents=[{
                "role": "user",
                "parts": [{
                    "text": transcript,
                    "speech_metadata": {"style": STYLE},
                }],
            }],
            config={
                "response_modalities": ["AUDIO"],
                "speech_config": {"voice_config": {"voice": args.voice}},
            },
        )
        parts = response.candidates[0].content.parts
        audio = next(
            (part.inline_data.data for part in parts
             if getattr(part, "inline_data", None)
             and part.inline_data.data),
            None,
        )
        if not audio or not audio.startswith(b"RIFF"):
            raise RuntimeError("A API não retornou um arquivo WAV válido.")
    except Exception as exc:
        print(f"Falha na geração Gemini TTS: {exc}", file=sys.stderr)
        return 1

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(audio)
    with wave.open(str(args.output), "rb") as wav:
        duration = wav.getnframes() / float(wav.getframerate())
    print(f"Áudio gerado: {args.output} ({len(audio)} bytes; {duration:.1f}s)")
    print(f"Modelo: {MODEL} | voz: {args.voice} | caracteres: {len(transcript)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
