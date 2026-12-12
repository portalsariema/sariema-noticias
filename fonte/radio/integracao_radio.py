"""Integra a locução Algenib ao contrato de jornal do módulo radio.py.

O módulo não ativa a integração sozinho. O chamador escolhe explicitamente
quando usar Algenib; em caso de falha, a função pode devolver o jornal Edge
TTS original. A captura temporária de falas é síncrona e não deve ser chamada
em paralelo no mesmo módulo radio.
"""
from __future__ import annotations

import os
import re
from typing import Any, Callable

from gerar_audio_gemini import VOICE, validate_transcript
from voz_algenib import synthesize_radio_voice


def normalizar_texto_algenib(texto: str) -> str:
    """Corrige a grafia fonética usada pelo Edge para a pronúncia no Gemini."""
    texto = re.sub(r"\bKoromandéu\b", "Coromandéu", texto, flags=re.IGNORECASE)
    texto = re.sub(r"\bCoromandel\b", "Coromandéu", texto, flags=re.IGNORECASE)
    return texto


def criar_cliente_gemini(api_key: str | None = None) -> Any:
    """Cria o cliente Interactions sem ler arquivos de configuração ou expor a chave."""
    chave = (api_key or os.environ.get("GEMINI_API_KEY", "")).strip()
    if not chave:
        raise RuntimeError("GEMINI_API_KEY não configurada no ambiente.")
    try:
        from google import genai
    except ImportError as exc:
        raise RuntimeError("Instale as dependências de fonte/radio/requirements.txt.") from exc
    return genai.Client(api_key=chave, http_options={"api_version": "v1beta"})


def montar_roteiro(radio_module: Any, noticias: Any, *, completo: bool = True,
                   troca: bool = False, clima: str = "") -> str:
    """Executa radio.jornal em modo de captura e devolve um único roteiro textual.

    A função voz original é sempre restaurada, inclusive se radio.jornal falhar.
    Os blocos de fala são separados por parágrafos para manter pausas naturais.
    Vinhetas e pausas musicais não são convertidas em palavras.
    """
    voz_original = getattr(radio_module, "voz", None)
    if not callable(voz_original):
        raise TypeError("O módulo da rádio precisa expor uma função voz().")
    jornal = getattr(radio_module, "jornal", None)
    if not callable(jornal):
        raise TypeError("O módulo da rádio precisa expor uma função jornal().")

    falas: list[str] = []

    def capturar(texto: str, _tmp: Any, voz_: Any = None, tom: Any = None) -> Any:
        normalizado = radio_module.falar_texto(texto) if callable(getattr(radio_module, "falar_texto", None)) else str(texto)
        normalizado = normalizar_texto_algenib(normalizado).strip()
        if normalizado:
            falas.append(normalizado)
        silencio = getattr(radio_module, "silencio", None)
        return silencio(0.01) if callable(silencio) else None

    radio_module.voz = capturar
    try:
        jornal(noticias, None, completo, troca, clima)
    finally:
        radio_module.voz = voz_original

    return validate_transcript("\n\n".join(falas))


def jornal_algenib_ou_edge(
    radio_module: Any,
    noticias: Any,
    tmp: Any,
    *,
    completo: bool = True,
    troca: bool = False,
    clima: str = "",
    client: Any = None,
    api_key: str | None = None,
    fallback_edge: bool = True,
    sintetizar: Callable[..., Any] | None = None,
    registrar: Callable[[str], Any] = print,
) -> list[tuple[str, Any]]:
    """Devolve partes compatíveis com radio.mixar; Edge TTS é o fallback seguro.

    Algenib gera o roteiro inteiro em uma única solicitação. A saída passa pelas
    mesmas etapas R.aparar/R.nivel usadas pela função voz() atual. Nenhuma
    transmissão ou gravação em disco é iniciada por esta função.
    """
    try:
        roteiro = montar_roteiro(
            radio_module, noticias, completo=completo, troca=troca, clima=clima
        )
        cliente = client if client is not None else criar_cliente_gemini(api_key)
        sintetizador = sintetizar or synthesize_radio_voice
        audio = sintetizador(cliente, roteiro, voice=VOICE)
        audio = radio_module.nivel(radio_module.aparar(audio), -16)
        return [("voz", audio)]
    except Exception as exc:
        if not fallback_edge:
            raise
        try:
            registrar(f"Algenib indisponível ({type(exc).__name__}); usando Edge TTS.")
        except Exception:
            pass
        return radio_module.jornal(noticias, tmp, completo, troca, clima)
