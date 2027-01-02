#!/usr/bin/env python3
"""Transcreve áudio da Rádio Sariema com Faster-Whisper e modelo já local.

O programa não baixa modelos, não usa API remota e não acessa a rede.
A pasta do modelo precisa conter os arquivos de configuração e tokenizer
necessários para impedir qualquer fallback de download.
"""
from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable

MODEL_FILES = (
    "config.json",
    "model.bin",
    "tokenizer.json",
    "preprocessor_config.json",
)


def validate_inputs(audio_path: Path | str, model_dir: Path | str) -> tuple[Path, Path]:
    """Valida áudio e um diretório CTranslate2 completo, sem baixar arquivos."""
    audio = Path(audio_path).expanduser()
    if not audio.is_file():
        raise ValueError("O arquivo de áudio não existe ou não é um arquivo regular.")
    if audio.stat().st_size <= 0:
        raise ValueError("O arquivo de áudio está vazio.")

    model = Path(model_dir).expanduser()
    if not model.is_dir():
        raise ValueError("Informe a pasta local do modelo Faster-Whisper; nomes de modelos não são aceitos.")

    missing = [
        name for name in MODEL_FILES
        if not (model / name).is_file() or (model / name).stat().st_size <= 0
    ]
    if missing:
        raise ValueError(
            "Modelo local incompleto; arquivos ausentes ou vazios: " + ", ".join(missing)
        )

    return audio.resolve(), model.resolve()



def validate_output_not_audio(audio_path: Path | str, output_path: Path | str) -> Path:
    """Impede que o arquivo de transcrição substitua o próprio áudio de entrada."""
    audio = Path(audio_path).expanduser().resolve()
    output = Path(output_path).expanduser().resolve()
    if audio == output:
        raise ValueError("O arquivo de saída não pode ser o mesmo arquivo do áudio de entrada.")
    return output


def transcribe_audio(
    audio_path: Path | str,
    model_dir: Path | str,
    *,
    cpu_threads: int = 4,
    beam_size: int = 5,
    model_factory: Callable[..., Any] | None = None,
) -> str:
    """Produz uma transcrição preliminar em português usando somente arquivos locais."""
    if isinstance(cpu_threads, bool) or not isinstance(cpu_threads, int) or cpu_threads <= 0:
        raise ValueError("cpu_threads precisa ser um inteiro positivo.")
    if isinstance(beam_size, bool) or not isinstance(beam_size, int) or beam_size <= 0:
        raise ValueError("beam_size precisa ser um inteiro positivo.")

    audio, model_path = validate_inputs(audio_path, model_dir)

    if model_factory is None:
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise RuntimeError(
                "Faster-Whisper não está instalado. Instale-o separadamente; "
                "a dependência não faz parte do ambiente padrão da rádio."
            ) from exc
        model_factory = WhisperModel

    model = model_factory(
        str(model_path),
        device="cpu",
        compute_type="int8",
        cpu_threads=cpu_threads,
        local_files_only=True,
    )
    segments, _info = model.transcribe(
        str(audio),
        language="pt",
        beam_size=beam_size,
        vad_filter=False,
    )

    # Faster-Whisper retorna um gerador: a inferência só termina ao iterá-lo.
    pieces: list[str] = []
    for segment in segments:
        value = getattr(segment, "text", None)
        if not isinstance(value, str):
            raise RuntimeError("O ASR retornou um segmento sem texto válido.")
        pieces.append(value)

    transcript = "".join(pieces).strip()
    if not transcript:
        raise RuntimeError("O ASR local não reconheceu fala no arquivo.")
    return transcript


def write_text_atomically(output_path: Path | str, transcript: str) -> None:
    """Grava a transcrição por substituição atômica, preservando a saída anterior."""
    if not isinstance(transcript, str) or not transcript.strip():
        raise ValueError("A transcrição precisa conter texto.")
    output = Path(output_path).expanduser()
    if output.exists() and not output.is_file():
        raise ValueError("O destino da transcrição não é um arquivo regular.")

    output.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            prefix=f".{output.name}.",
            suffix=".tmp",
            dir=output.parent,
            delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(transcript.strip() + "\n")
            temporary.flush()
            os.fsync(temporary.fileno())

        os.replace(temporary_path, output)
        temporary_path = None
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Transcreve um áudio com Faster-Whisper e um modelo CTranslate2 já local."
    )
    parser.add_argument("--audio", required=True, type=Path, help="Arquivo WAV/MP3 a transcrever.")
    parser.add_argument("--modelo-local", required=True, type=Path, help="Pasta local completa do modelo.")
    parser.add_argument("--saida", type=Path, help="Arquivo UTF-8 de saída; sem esta opção, imprime no terminal.")
    parser.add_argument("--threads", type=int, default=4, help="Threads de CPU (padrão: 4).")
    parser.add_argument("--beam-size", type=int, default=5, help="Busca do Whisper (padrão: 5).")
    args = parser.parse_args(argv)

    try:
        if args.saida is not None:
            validate_output_not_audio(args.audio, args.saida)
        transcript = transcribe_audio(
            args.audio,
            args.modelo_local,
            cpu_threads=args.threads,
            beam_size=args.beam_size,
        )
        if args.saida:
            write_text_atomically(args.saida, transcript)
            print(f"Transcrição preliminar salva em: {args.saida}")
        else:
            print(transcript)
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
