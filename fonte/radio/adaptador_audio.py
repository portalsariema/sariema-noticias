"""Converte o WAV TTS para o contrato de áudio usado por radio.py.

O pipeline atual consome uma matriz NumPy float32, estéreo, a 44,1 kHz.
Este módulo prepara essa conversão sem importar radio.py, permitindo testar
o adaptador isoladamente antes da reconciliação das branches.
"""
from __future__ import annotations

import math
import shutil
import subprocess
import wave
from io import BytesIO

import numpy as np

SAMPLE_RATE = 44_100
CHANNELS = 2
BYTES_PER_STEREO_FRAME = CHANNELS * 4  # dois canais float32


def _validate_wav_source(audio: bytes) -> None:
    """Confere se a entrada é WAV PCM completo antes de chamar o FFmpeg."""
    if not isinstance(audio, (bytes, bytearray, memoryview)) or not audio:
        raise ValueError("O áudio de entrada precisa conter bytes WAV.")

    try:
        with wave.open(BytesIO(bytes(audio)), "rb") as wav:
            channels = wav.getnchannels()
            sample_width = wav.getsampwidth()
            sample_rate = wav.getframerate()
            frame_count = wav.getnframes()

            if wav.getcomptype() != "NONE":
                raise ValueError("O WAV de entrada precisa usar PCM sem compressão.")
            if min(channels, sample_width, sample_rate, frame_count) <= 0:
                raise ValueError("O WAV de entrada não contém quadros PCM válidos.")

            expected_bytes = frame_count * channels * sample_width
            actual = wav.readframes(frame_count)
            if len(actual) != expected_bytes:
                raise ValueError("O WAV de entrada está incompleto ou truncado.")
    except (wave.Error, EOFError, OSError) as exc:
        raise ValueError("O áudio de entrada não é um WAV PCM válido.") from exc


def wav_to_radio_audio(
    audio: bytes,
    *,
    ffmpeg_path: str | None = None,
    sample_rate: int = SAMPLE_RATE,
    timeout_seconds: float = 120,
) -> np.ndarray:
    """Retorna áudio float32 estéreo no formato esperado pelo pipeline da rádio.

    O resultado tem shape (quadros, 2), taxa padrão de 44.100 Hz e não é
    normalizado. `timeout_seconds` limita somente o processo FFmpeg.
    A integração com radio.py deve aplicar R.aparar e R.nivel como já faz
    a função voz() existente.
    """
    _validate_wav_source(audio)

    if isinstance(sample_rate, bool) or not isinstance(sample_rate, int) or sample_rate <= 0:
        raise ValueError("A taxa de amostragem precisa ser um inteiro positivo.")
    if (
        isinstance(timeout_seconds, bool)
        or not isinstance(timeout_seconds, (int, float))
        or not math.isfinite(timeout_seconds)
        or timeout_seconds <= 0
    ):
        raise ValueError("O tempo limite precisa ser um número finito positivo.")

    executable = ffmpeg_path or shutil.which("ffmpeg")
    if not executable:
        raise RuntimeError("ffmpeg não encontrado; não é possível adaptar o WAV para a rádio.")

    command = [
        executable,
        "-v", "error",
        "-f", "wav", "-i", "pipe:0",
        "-f", "f32le",
        "-acodec", "pcm_f32le",
        "-ac", str(CHANNELS),
        "-ar", str(sample_rate),
        "pipe:1",
    ]

    try:
        result = subprocess.run(
            command,
            input=bytes(audio),
            capture_output=True,
            check=True,
            timeout=timeout_seconds,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("ffmpeg excedeu o tempo limite ao converter o WAV.") from exc
    except subprocess.CalledProcessError as exc:
        detail = exc.stderr.decode("utf-8", errors="replace").strip() if exc.stderr else ""
        suffix = f": {detail[:300]}" if detail else ""
        raise RuntimeError(f"ffmpeg não conseguiu converter o WAV{suffix}") from exc
    except OSError as exc:
        raise RuntimeError(f"Não foi possível executar ffmpeg: {exc}") from exc

    raw = result.stdout
    if not raw:
        raise RuntimeError("ffmpeg não retornou amostras de áudio.")
    if len(raw) % BYTES_PER_STEREO_FRAME:
        raise RuntimeError("ffmpeg retornou um bloco incompleto de áudio estéreo float32.")

    samples = np.frombuffer(raw, dtype="<f4")
    if samples.size == 0 or samples.size % CHANNELS:
        raise RuntimeError("A conversão não produziu quadros estéreo completos.")
    if not np.isfinite(samples).all():
        raise RuntimeError("A conversão produziu amostras não finitas.")

    return samples.reshape(-1, CHANNELS).astype(np.float32, copy=True)
