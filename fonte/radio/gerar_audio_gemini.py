#!/usr/bin/env python3
"""Gera boletins WAV da Rádio Sariema com Gemini 3.8 Flash TTS.

Usa a Gemini Developer API (chave do Google AI Studio), sem configurar
Google Cloud Text-to-Speech. A disponibilidade gratuita depende da conta,
da região e das quotas vigentes. No nível gratuito, o Google pode usar o
conteúdo enviado para melhorar seus produtos: envie apenas textos públicos,
aprovados e sem dados pessoais ou confidenciais.

As interações são enviadas com store=False para evitar que o objeto da
solicitação fique retido no histórico de Interactions da API. Isso não
altera as regras de uso de dados do nível gratuito.
"""
from __future__ import annotations

import argparse
import base64
import os
import sys
import wave
from io import BytesIO
from pathlib import Path
from typing import Any

MODEL = "gemini-3.8-flash-tts"
VOICE = "Algenib"
STYLE = (
    "Locução jornalística regional em português brasileiro, com tom firme e "
    "confiável, dicção clara, ritmo dinâmico mas controlado e pausas naturais. "
    "Sem sensacionalismo ou teatralidade."
)
MAX_BYTES = 8000


def validate_transcript(transcript: str) -> str:
    """Normaliza e valida o texto antes de enviar à API."""
    transcript = transcript.strip()
    if not transcript:
        raise ValueError("O texto está vazio.")
    if len(transcript.encode("utf-8")) > MAX_BYTES:
        raise ValueError(
            f"Texto acima do limite de {MAX_BYTES} bytes; divida em boletins menores."
        )
    return transcript


def build_interaction_request(transcript: str, voice: str = VOICE) -> dict[str, Any]:
    """Monta um pedido TTS stateless conforme a API Interactions do Google."""
    return {
        "model": MODEL,
        "input": [{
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
        "response_format": {"type": "audio"},
        "generation_config": {
            "speech_config": [{"voice": voice}],
        },
        "store": False,
    }


def decode_wav_response(response: Any) -> bytes:
    """Extrai e valida o WAV retornado pela API antes de gravar em disco."""
    output_audio = getattr(response, "output_audio", None)
    encoded = getattr(output_audio, "data", None)
    if not encoded:
        raise RuntimeError("A API não retornou dados de áudio.")

    try:
        audio = base64.b64decode(encoded, validate=True)
        with wave.open(BytesIO(audio), "rb") as wav:
            if wav.getnchannels() < 1 or wav.getframerate() < 1 or wav.getnframes() < 1:
                raise RuntimeError("O WAV retornado não contém áudio válido.")
    except (ValueError, wave.Error, EOFError) as exc:
        raise RuntimeError("A API não retornou um WAV válido.") from exc
    return audio


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Gera um boletim WAV da Rádio Sariema com Gemini 3.8 Flash TTS."
    )
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--text", help="Texto do boletim.")
    src.add_argument("--input", type=Path, help="Arquivo UTF-8 com o boletim.")
    parser.add_argument(
        "--output", type=Path, default=Path("boletim-sariema-algenib.wav")
    )
    parser.add_argument(
        "--voice", default=VOICE,
        help=f"Voz predefinida ou ID de voz disponível na conta (padrão: {VOICE}).",
    )
    args = parser.parse_args()

    try:
        raw_text = (
            args.text if args.text is not None
            else args.input.read_text(encoding="utf-8")
        )
        transcript = validate_transcript(raw_text)
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"Texto inválido: {exc}", file=sys.stderr)
        return 2

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print(
            "Falta GEMINI_API_KEY. Crie uma chave no Google AI Studio e "
            "configure-a como variável de ambiente; não a grave no repositório.",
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
        client = genai.Client(
            api_key=api_key,
            http_options={"api_version": "v1beta"},
        )
        request = build_interaction_request(transcript, args.voice)
        interaction = client.interactions.create(**request)
        audio = decode_wav_response(interaction)
    except Exception as exc:
        print(f"Falha na geração Gemini TTS: {exc}", file=sys.stderr)
        return 1

    try:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(audio)
        with wave.open(str(args.output), "rb") as wav:
            duration = wav.getnframes() / float(wav.getframerate())
    except (OSError, wave.Error) as exc:
        print(f"Não foi possível salvar o WAV: {exc}", file=sys.stderr)
        return 1

    print(f"Áudio gerado: {args.output} ({len(audio)} bytes; {duration:.1f}s)")
    print(f"Modelo: {MODEL} | voz: {args.voice} | caracteres: {len(transcript)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
