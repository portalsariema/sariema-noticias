#!/usr/bin/env python3
"""Gera boletins WAV da Rádio Sariema com Gemini 3.8 Flash TTS.

Usa a Gemini Developer API (chave do Google AI Studio), sem configurar
Google Cloud Text-to-Speech. A disponibilidade gratuita depende da conta,
da região e das quotas vigentes. No nível gratuito, o Google pode usar o
conteúdo enviado para melhorar seus produtos: envie apenas textos públicos,
aprovados e sem dados pessoais ou confidenciais.

As solicitações usam a Gemini Developer API pela API Interactions (`v1beta`).
`store=False` seleciona o modo sem estado: a interação não fica disponível
como histórico de conversa no servidor para continuação posterior. Isso não
altera os termos de uso de dados do nível gratuito.
"""
from __future__ import annotations

import argparse
import base64
import math
import os
import shutil
import subprocess
import sys
import tempfile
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
API_TIMEOUT_SECONDS = 120.0
FFMPEG_TIMEOUT_SECONDS = 120.0
FREE_TIER_CONFIRMATION_ENV = "RADIO_GEMINI_FREE_TIER_CONFIRMED"


def validate_transcript(transcript: str) -> str:
    """Normaliza e valida o texto antes de enviar à API."""
    if not isinstance(transcript, str):
        raise ValueError("O texto precisa ser uma string.")
    transcript = transcript.strip()
    if not transcript:
        raise ValueError("O texto está vazio.")
    if len(transcript.encode("utf-8")) > MAX_BYTES:
        raise ValueError(
            f"Texto acima do limite de {MAX_BYTES} bytes; divida em boletins menores."
        )
    return transcript


def validate_voice(voice: str = VOICE) -> str:
    """Valida e normaliza o identificador da voz antes de consumir a API."""
    if not isinstance(voice, str) or not voice.strip():
        raise ValueError("A voz precisa ser um identificador de texto não vazio.")
    return voice.strip()


def _validate_timeout(timeout_seconds: float, label: str) -> float:
    """Valida um limite de tempo positivo e finito, sempre em segundos."""
    message = f"O tempo limite {label} precisa ser um número finito positivo."
    if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float)):
        raise ValueError(message)
    try:
        timeout = float(timeout_seconds)
    except (OverflowError, TypeError, ValueError) as exc:
        raise ValueError(message) from exc
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError(message)
    return timeout


def validate_api_timeout(timeout_seconds: float = API_TIMEOUT_SECONDS) -> float:
    """Valida o limite total de uma chamada Gemini Interactions, em segundos."""
    return _validate_timeout(timeout_seconds, "da API")


def require_free_tier_confirmation(environment: Any = None) -> None:
    """Bloqueia síntese até a conta da chave ser confirmada como Free Tier.

    A API não expõe aqui um sinal confiável do tier de faturamento. A variável
    é uma confirmação operacional explícita, não uma verificação automática.
    """
    env = os.environ if environment is None else environment
    if str(env.get(FREE_TIER_CONFIRMATION_ENV, "")).strip() != "1":
        raise RuntimeError(
            "Geração Gemini bloqueada por segurança: confirme no Google AI Studio "
            "que o projeto da GEMINI_API_KEY está no Free Tier e sem faturamento "
            f"ativo; só então defina {FREE_TIER_CONFIRMATION_ENV}=1. "
            "Essa confirmação não é verificada automaticamente. Nenhuma chamada foi feita."
        )


def validate_ffmpeg_timeout(timeout_seconds: float = FFMPEG_TIMEOUT_SECONDS) -> float:
    """Valida o limite de execução do FFmpeg, em segundos."""
    return _validate_timeout(timeout_seconds, "do FFmpeg")


def build_interaction_request(transcript: str, voice: str = VOICE) -> dict[str, Any]:
    """Monta um pedido TTS stateless conforme a Gemini Developer API."""
    transcript = validate_transcript(transcript)
    voice = validate_voice(voice)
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


def validate_speaker_name(speaker: str) -> str:
    """Valida o identificador lógico usado para distinguir os locutores."""
    if not isinstance(speaker, str) or not speaker.strip():
        raise ValueError("O locutor precisa ter um identificador de texto não vazio.")
    return speaker.strip()


def validate_speech_style(style: str = STYLE) -> str:
    """Valida a orientação de entrega de cada turno."""
    if style is None:
        return STYLE
    if not isinstance(style, str) or not style.strip():
        raise ValueError("O estilo de fala precisa ser um texto não vazio.")
    return style.strip()


def _normalize_dialogue(
    turns: Any, speaker_voices: Any
) -> tuple[list[dict[str, str]], dict[str, str]]:
    """Valida turnos, mapa de vozes e o limite agregado de texto."""
    if not isinstance(turns, (list, tuple)) or not turns:
        raise ValueError("A conversa precisa conter ao menos um turno.")
    if not isinstance(speaker_voices, dict) or not speaker_voices:
        raise ValueError("O mapa de locutores e vozes precisa ser um dicionário não vazio.")

    voices: dict[str, str] = {}
    for raw_speaker, raw_voice in speaker_voices.items():
        speaker = validate_speaker_name(raw_speaker)
        if speaker in voices:
            raise ValueError("O mapa contém identificadores de locutor duplicados.")
        voices[speaker] = validate_voice(raw_voice)

    normalized: list[dict[str, str]] = []
    used: list[str] = []
    total_bytes = 0
    for turn in turns:
        if not isinstance(turn, dict):
            raise ValueError("Cada turno precisa ser um dicionário.")
        text = validate_transcript(turn.get("text"))
        speaker = validate_speaker_name(turn.get("speaker"))
        if speaker not in voices:
            raise ValueError(f"Locutor sem voz configurada: {speaker}.")
        style = validate_speech_style(turn.get("style", STYLE))
        total_bytes += len(text.encode("utf-8"))
        normalized.append({"text": text, "speaker": speaker, "style": style})
        if speaker not in used:
            used.append(speaker)

    if total_bytes > MAX_BYTES:
        raise ValueError(
            f"Texto combinado acima do limite de {MAX_BYTES} bytes; divida o jornal em blocos menores."
        )

    used_voices = {speaker: voices[speaker] for speaker in used}
    if len(used_voices) > 2:
        raise ValueError("A Gemini TTS aceita no máximo dois locutores por solicitação.")
    if len(used_voices) > 1 and len(set(used_voices.values())) != len(used_voices):
        raise ValueError("Cada locutor usado precisa ter uma voz predefinida distinta.")
    return normalized, used_voices


def build_multi_speaker_interaction_request(
    turns: Any, speaker_voices: Any
) -> dict[str, Any]:
    """Monta uma interação TTS com turnos e vozes distintos por locutor."""
    normalized, voices = _normalize_dialogue(turns, speaker_voices)
    if len(voices) < 2:
        raise ValueError("A conversa multi-locutor precisa usar pelo menos duas vozes.")

    content = []
    for turn in normalized:
        content.append({
            "type": "text",
            "text": turn["text"],
            "annotations": [{
                "type": "speech_metadata",
                "speaker": turn["speaker"],
                "style": turn["style"],
            }],
        })

    return {
        "model": MODEL,
        "input": [{"type": "user_input", "content": content}],
        "response_format": {"type": "audio"},
        "generation_config": {
            "speech_config": {
                "speakers": [
                    {"speaker": speaker, "voice": voice}
                    for speaker, voice in voices.items()
                ],
            },
        },
        "store": False,
    }


def build_dialogue_interaction_request(
    turns: Any, speaker_voices: Any
) -> dict[str, Any]:
    """Monta uma interação com um ou vários locutores, preservando estilos por turno."""
    normalized, voices = _normalize_dialogue(turns, speaker_voices)
    if len(voices) > 1:
        return build_multi_speaker_interaction_request(normalized, voices)

    voice = next(iter(voices.values()))
    content = [{
        "type": "text",
        "text": turn["text"],
        "annotations": [{
            "type": "speech_metadata",
            "style": turn["style"],
        }],
    } for turn in normalized]
    return {
        "model": MODEL,
        "input": [{"type": "user_input", "content": content}],
        "response_format": {"type": "audio"},
        "generation_config": {"speech_config": [{"voice": voice}]},
        "store": False,
    }


def validate_wav_bytes(audio: bytes) -> None:
    """Confere WAV PCM completo e rejeita arquivos que contenham somente silêncio digital."""
    with wave.open(BytesIO(audio), "rb") as wav:
        channels = wav.getnchannels()
        sample_width = wav.getsampwidth()
        sample_rate = wav.getframerate()
        frames_count = wav.getnframes()

        if min(channels, sample_width, sample_rate, frames_count) <= 0:
            raise ValueError("O WAV não contém parâmetros ou quadros válidos.")
        if wav.getcomptype() != "NONE":
            raise ValueError("O WAV retornado usa compressão não suportada.")

        expected_bytes = frames_count * channels * sample_width
        actual_frames = wav.readframes(frames_count)
        if len(actual_frames) != expected_bytes:
            raise ValueError("O conteúdo de áudio WAV está incompleto ou truncado.")

        # PCM de 8 bits é sem sinal (silêncio = 128); larguras maiores usam
        # zero como silêncio digital. A verificação é intencionalmente estrita:
        # não tenta classificar pausas legítimas nem silêncio parcial.
        if sample_width == 1:
            only_digital_silence = all(sample == 128 for sample in actual_frames)
        else:
            only_digital_silence = not any(actual_frames)
        if only_digital_silence:
            raise ValueError("O WAV contém somente silêncio digital.")


def decode_wav_response(response: Any) -> bytes:
    """Decodifica e valida o áudio WAV retornado pela API Interactions."""
    output_audio = getattr(response, "output_audio", None)
    encoded = getattr(output_audio, "data", None)
    if not encoded:
        raise RuntimeError("A API não retornou dados de áudio.")

    try:
        audio = base64.b64decode(encoded, validate=True)
    except (ValueError, TypeError) as exc:
        raise RuntimeError("A API retornou áudio em base64 inválido.") from exc

    try:
        validate_wav_bytes(audio)
    except (ValueError, wave.Error, EOFError, OSError) as exc:
        raise RuntimeError(f"A API não retornou um WAV válido: {exc}") from exc
    return audio


def generate_audio(
    client: Any,
    transcript: str,
    voice: str = VOICE,
    *,
    timeout_seconds: float = API_TIMEOUT_SECONDS,
) -> bytes:
    """Executa TTS pela API Interactions e devolve somente WAV validado.

    O timeout numérico é um orçamento de parede para toda a chamada create(),
    incluindo continuações automáticas do SDK, e é expresso em segundos.
    """
    timeout = validate_api_timeout(timeout_seconds)
    request = build_interaction_request(transcript, voice)
    require_free_tier_confirmation()
    interaction = client.interactions.create(**request, timeout=timeout)
    return decode_wav_response(interaction)


def generate_dialogue_audio(
    client: Any,
    turns: Any,
    speaker_voices: Any,
    *,
    timeout_seconds: float = API_TIMEOUT_SECONDS,
) -> bytes:
    """Gera uma conversa TTS de um ou vários locutores e devolve WAV validado."""
    timeout = validate_api_timeout(timeout_seconds)
    request = build_dialogue_interaction_request(turns, speaker_voices)
    require_free_tier_confirmation()
    interaction = client.interactions.create(**request, timeout=timeout)
    return decode_wav_response(interaction)


def write_wav_atomically(output: Path, audio: bytes) -> float:
    """Valida e grava o WAV por substituição atômica, preservando a saída anterior."""
    validate_wav_bytes(audio)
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
            temporary.write(audio)
            temporary.flush()
            os.fsync(temporary.fileno())

        os.replace(temporary_path, output)
        temporary_path = None
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

    with wave.open(BytesIO(audio), "rb") as wav:
        return wav.getnframes() / float(wav.getframerate())


def validate_output_target(output: Path) -> tuple[str, str | None]:
    """Valida formato, dependências e possibilidade de gravação antes de chamar a API."""
    output = Path(output)
    extension = output.suffix.lower()

    if output.exists() and not output.is_file():
        raise ValueError("O destino de áudio existe e não é um arquivo regular.")

    if extension == ".wav":
        ffmpeg = None
    elif extension == ".mp3":
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            raise RuntimeError("ffmpeg não encontrado; instale-o para gerar MP3.")
    else:
        raise ValueError("Use extensão .wav ou .mp3 para identificar corretamente o áudio.")

    # Testa o diretório pai sem tocar no arquivo de destino. Isso evita consumir
    # uma chamada TTS quando o destino não pode receber o áudio gerado.
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            mode="wb",
            prefix=f".{output.name}.preflight.",
            suffix=".tmp",
            dir=output.parent,
            delete=True,
        ):
            pass
    except OSError as exc:
        raise RuntimeError(
            f"Diretório de saída sem permissão de gravação: {output.parent}"
        ) from exc

    return extension, ffmpeg


def write_mp3_atomically(
    output: Path,
    audio: bytes,
    bitrate: str = "128k",
    *,
    timeout_seconds: float = FFMPEG_TIMEOUT_SECONDS,
) -> float:
    """Converte WAV validado para MP3 com timeout e substituição atômica."""
    timeout = validate_ffmpeg_timeout(timeout_seconds)
    validate_wav_bytes(audio)
    output = Path(output)
    extension, ffmpeg = validate_output_target(output)
    if extension != ".mp3":
        raise ValueError("A saída MP3 precisa ter extensão .mp3.")
    assert ffmpeg is not None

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

        subprocess.run(
            [
                ffmpeg, "-v", "error", "-y",
                "-f", "wav", "-i", "pipe:0",
                "-vn", "-c:a", "libmp3lame", "-b:a", bitrate,
                "-f", "mp3", str(temporary_path),
            ],
            input=audio,
            check=True,
            capture_output=True,
            timeout=timeout,
        )
        if not temporary_path.is_file() or temporary_path.stat().st_size == 0:
            raise RuntimeError("ffmpeg não produziu um arquivo MP3 válido.")

        os.replace(temporary_path, output)
        temporary_path = None
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("ffmpeg excedeu o tempo limite ao gerar o MP3.") from exc
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

    with wave.open(BytesIO(audio), "rb") as wav:
        return wav.getnframes() / float(wav.getframerate())


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Gera um boletim WAV ou MP3 da Rádio Sariema com Gemini 3.8 Flash TTS."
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

    try:
        voice = validate_voice(args.voice)
    except ValueError as exc:
        print(f"Voz inválida: {exc}", file=sys.stderr)
        return 2

    try:
        output_extension, _ = validate_output_target(args.output)
    except (ValueError, RuntimeError) as exc:
        print(f"Destino de áudio inválido: {exc}", file=sys.stderr)
        return 2

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print(
            "Falta GEMINI_API_KEY. Crie uma chave no Google AI Studio e "
            "configure-a como variável de ambiente. Depois de confirmar que o "
            "projeto está no Free Tier, defina RADIO_GEMINI_FREE_TIER_CONFIRMED=1; "
            "não grave a chave no repositório.",
            file=sys.stderr,
        )
        return 2

    try:
        require_free_tier_confirmation()
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 3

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
        audio = generate_audio(client, transcript, voice)
    except Exception as exc:
        # Evita registrar corpo de resposta, texto do boletim ou outros dados
        # potencialmente sensíveis incluídos em mensagens de erro do SDK.
        print(
            f"Falha na geração Gemini TTS ({type(exc).__name__}). "
            "Consulte a configuração sem expor chaves ou o texto enviado.",
            file=sys.stderr,
        )
        return 1

    try:
        extension = output_extension
        if extension == ".wav":
            duration = write_wav_atomically(args.output, audio)
        elif extension == ".mp3":
            duration = write_mp3_atomically(args.output, audio)
        else:
            raise ValueError("Use extensão .wav ou .mp3 para identificar corretamente o áudio.")
    except (OSError, wave.Error, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"Não foi possível salvar o áudio: {exc}", file=sys.stderr)
        return 1

    print(f"Áudio gerado: {args.output} ({len(audio)} bytes de WAV de origem; {duration:.1f}s)")
    print(f"Modelo: {MODEL} | voz: {args.voice} | caracteres: {len(transcript)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
