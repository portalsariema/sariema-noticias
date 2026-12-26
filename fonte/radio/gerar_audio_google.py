#!/usr/bin/env python3
"""Gera um boletim MP3 com a voz de referência Chirp 3 HD Algenib.

Esta rota usa Google Cloud Text-to-Speech e pode gerar cobranças. Por
segurança, a CLI bloqueia a chamada por padrão e só prossegue com a opção
explícita --confirmar-uso-pago. O script nunca ativa faturamento nem altera
a configuração da conta. Não use esta rota enquanto a orientação do projeto
for manter custos e cobrança desativados.
"""
from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path

VOICE = "pt-BR-Chirp3-HD-Algenib"
LANGUAGE = "pt-BR"
MAX_CHARS = 4500  # margem conservadora para a síntese síncrona


def _load_cloud_tts():
    """Importa a biblioteca opcional somente após a confirmação explícita."""
    try:
        from google.cloud import texttospeech
    except ImportError:
        return None
    return texttospeech


def write_audio_atomically(output: Path, audio: bytes) -> None:
    """Grava o MP3 por substituição atômica e preserva a saída anterior em falhas."""
    if not isinstance(audio, (bytes, bytearray)) or not audio:
        raise ValueError("A resposta Cloud TTS não contém bytes de áudio.")

    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            prefix=f".{output.name}.",
            suffix=".tmp",
            dir=output.parent,
            delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(bytes(audio))
            temporary.flush()
            os.fsync(temporary.fileno())

        os.replace(temporary_path, output)
        temporary_path = None
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Gera áudio MP3 com a voz de referência Chirp 3 HD Algenib.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--text", help="Texto curto do boletim.")
    source.add_argument("--input", type=Path, help="Arquivo UTF-8 com o texto do boletim.")
    parser.add_argument("--output", type=Path, default=Path("boletim-sariema.mp3"))
    parser.add_argument("--max-chars", type=int, default=MAX_CHARS)
    parser.add_argument(
        "--confirmar-uso-pago",
        action="store_true",
        help="Confirma conscientemente o uso da rota Google Cloud, que pode gerar cobranças.",
    )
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
    if args.output.suffix.lower() != ".mp3":
        parser.error("A saída deste gerador precisa usar a extensão .mp3.")

    if not args.confirmar_uso_pago:
        print(
            "Bloqueado por padrão: Google Cloud Text-to-Speech exige faturamento ativo "
            "e pode gerar cobranças. O script não ativa faturamento. Para manter esta "
            "execução sem custos, use Edge TTS ou Gemini Developer API Free Tier, se "
            "disponível na conta. Nenhuma chamada foi feita.",
            file=sys.stderr,
        )
        return 3

    texttospeech = _load_cloud_tts()
    if texttospeech is None:
        print(
            "Dependência opcional ausente. Somente após autorização de uso pago, "
            "instale com: python -m pip install google-cloud-texttospeech",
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
        write_audio_atomically(args.output, response.audio_content)
    except Exception as exc:
        # Evita registrar conteúdo de requisição/resposta ou detalhes de credenciais.
        print(f"Falha na síntese Google Cloud ({type(exc).__name__}).", file=sys.stderr)
        return 1

    size = args.output.stat().st_size
    print(f"Áudio gerado: {args.output} ({size} bytes)")
    print(f"Voz: {VOICE} | caracteres enviados: {len(text)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
