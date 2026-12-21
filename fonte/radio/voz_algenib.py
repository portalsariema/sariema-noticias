"""Ponte reversível entre o TTS Algenib e o formato consumido por radio.py.

Não importa radio.py nem ativa geração automática. O chamador fornece um
cliente Gemini já configurado e decide o fallback. Em caso de erro, esta
função propaga a exceção para que o pipeline mantenha a voz atual.
"""
from __future__ import annotations

import math
import shutil
from typing import Any

import numpy as np

from adaptador_audio import SAMPLE_RATE, wav_to_radio_audio
from gerar_audio_gemini import (
    API_TIMEOUT_SECONDS,
    VOICE,
    generate_audio,
    generate_dialogue_audio,
    validate_api_timeout,
    validate_transcript,
)


def synthesize_radio_voice(
    client: Any,
    transcript: str,
    *,
    voice: str = VOICE,
    ffmpeg_path: str | None = None,
    sample_rate: int = SAMPLE_RATE,
    timeout_seconds: float = 120,
    api_timeout_seconds: float = API_TIMEOUT_SECONDS,
) -> np.ndarray:
    """Gera uma locução e devolve matriz float32 estéreo para o pipeline.

    A saída é bruta, sem aparar nem normalizar. O chamador deve aplicar as
    mesmas etapas do fluxo Edge atual, por exemplo:
    R.nivel(R.aparar(audio), -16).

    `timeout_seconds` limita somente a conversão FFmpeg.
    `api_timeout_seconds` limita a chamada Gemini Interactions completa,
    incluindo as continuações automáticas do SDK; ambos são expressos em
    segundos e validados antes de solicitar a locução.

    A função não captura falhas do Gemini ou do FFmpeg: isso é intencional.
    O chamador pode registrar o erro e executar o fallback Edge TTS existente.
    """
    text = validate_transcript(transcript)
    api_timeout = validate_api_timeout(api_timeout_seconds)

    if not isinstance(voice, str) or not voice.strip():
        raise ValueError("A voz precisa ser identificada por um nome não vazio.")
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
        raise RuntimeError("ffmpeg não encontrado; a locução não foi solicitada ao Gemini.")

    wav_bytes = generate_audio(
        client,
        text,
        voice,
        timeout_seconds=api_timeout,
    )
    audio = wav_to_radio_audio(
        wav_bytes,
        ffmpeg_path=executable,
        sample_rate=sample_rate,
        timeout_seconds=timeout_seconds,
    )

    if not isinstance(audio, np.ndarray):
        raise RuntimeError("O adaptador não retornou uma matriz NumPy.")
    if audio.ndim != 2 or audio.shape[1] != 2 or audio.shape[0] == 0:
        raise RuntimeError("A locução não está no formato de áudio estéreo esperado.")
    if audio.dtype != np.float32:
        raise RuntimeError("A locução precisa estar no formato float32.")
    if not np.isfinite(audio).all():
        raise RuntimeError("A locução contém amostras não finitas.")

    return audio

def synthesize_radio_dialogue(
    client: Any,
    turns: Any,
    speaker_voices: dict[str, str],
    *,
    ffmpeg_path: str | None = None,
    sample_rate: int = SAMPLE_RATE,
    timeout_seconds: float = 120,
    api_timeout_seconds: float = API_TIMEOUT_SECONDS,
) -> np.ndarray:
    """Gera turnos de um ou dois locutores e devolve áudio float32 estéreo da rádio.

    A chamada TTS mantém os turnos e os estilos; o gerador escolhe a configuração
    single-speaker ou multi-speaker conforme os locutores realmente usados.
    """
    api_timeout = validate_api_timeout(api_timeout_seconds)

    if isinstance(sample_rate, bool) or not isinstance(sample_rate, int) or sample_rate <= 0:
        raise ValueError("A taxa de amostragem precisa ser um inteiro positivo.")
    if (
        isinstance(timeout_seconds, bool)
        or not isinstance(timeout_seconds, (int, float))
        or not math.isfinite(timeout_seconds)
        or timeout_seconds <= 0
    ):
        raise ValueError("O tempo limite precisa ser um número finito positivo.")
    if not isinstance(speaker_voices, dict) or not speaker_voices:
        raise ValueError("O mapa de locutores e vozes precisa ser um dicionário não vazio.")

    executable = ffmpeg_path or shutil.which("ffmpeg")
    if not executable:
        raise RuntimeError("ffmpeg não encontrado; a locução não foi solicitada ao Gemini.")

    wav_bytes = generate_dialogue_audio(
        client,
        turns,
        speaker_voices,
        timeout_seconds=api_timeout,
    )
    audio = wav_to_radio_audio(
        wav_bytes,
        ffmpeg_path=executable,
        sample_rate=sample_rate,
        timeout_seconds=timeout_seconds,
    )

    if not isinstance(audio, np.ndarray):
        raise RuntimeError("O adaptador não retornou uma matriz NumPy.")
    if audio.ndim != 2 or audio.shape[1] != 2 or audio.shape[0] == 0:
        raise RuntimeError("A locução não está no formato de áudio estéreo esperado.")
    if audio.dtype != np.float32:
        raise RuntimeError("A locução precisa estar no formato float32.")
    if not np.isfinite(audio).all():
        raise RuntimeError("A locução contém amostras não finitas.")
    return audio

