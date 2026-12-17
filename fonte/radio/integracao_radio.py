"""Integra a locução Algenib ao contrato de jornal do módulo radio.py.

A captura preserva a ordem de voz, sting e pausa do jornal atual. As falas
consecutivas entre stings são agrupadas para reduzir chamadas TTS; pausas
internas são representadas por tags aceitas pelo Gemini TTS. Edge TTS continua
sendo o fallback e a integração só é usada por chamada explícita.
"""
from __future__ import annotations

import math
import os
import re
from typing import Any, Callable

from gerar_audio_gemini import VOICE, validate_transcript
from voz_algenib import synthesize_radio_voice

MAX_SOLICITACOES_TTS = 12
PAUSA_CURTA = "<short pause>"
PAUSA_LONGA = "<long pause>"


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


def montar_partes(radio_module: Any, noticias: Any, *, completo: bool = True,
                  troca: bool = False, clima: str = "") -> list[tuple[str, Any]]:
    """Captura o roteiro sem Edge TTS e mantém stings e pausas na ordem original.

    O resultado usa o tipo "texto" no lugar de "voz"; cada texto corresponde
    exatamente a uma parte de voz retornada por radio.jornal(). A função voz()
    original é restaurada mesmo se a montagem falhar.
    """
    voz_original = getattr(radio_module, "voz", None)
    if not callable(voz_original):
        raise TypeError("O módulo da rádio precisa expor uma função voz().")
    jornal = getattr(radio_module, "jornal", None)
    if not callable(jornal):
        raise TypeError("O módulo da rádio precisa expor uma função jornal().")

    falas: list[str] = []

    def capturar(texto: str, _tmp: Any, voz_: Any = None, tom: Any = None) -> Any:
        preparar = getattr(radio_module, "falar_texto", None)
        normalizado = preparar(texto) if callable(preparar) else str(texto)
        normalizado = normalizar_texto_algenib(str(normalizado)).strip()
        falas.append(normalizado)
        silencio = getattr(radio_module, "silencio", None)
        return silencio(0.01) if callable(silencio) else None

    radio_module.voz = capturar
    try:
        partes_originais = jornal(noticias, None, completo, troca, clima)
    finally:
        radio_module.voz = voz_original

    if not isinstance(partes_originais, (list, tuple)):
        raise TypeError("radio.jornal() precisa retornar uma lista de partes.")

    resultado: list[tuple[str, Any]] = []
    indice_fala = 0
    for parte in partes_originais:
        if not isinstance(parte, (list, tuple)) or len(parte) != 2:
            raise ValueError("radio.jornal() retornou uma parte em formato inválido.")
        tipo, valor = parte
        if tipo == "voz":
            if indice_fala >= len(falas):
                raise ValueError("A quantidade de falas capturadas não corresponde ao jornal.")
            resultado.append(("texto", validate_transcript(falas[indice_fala])))
            indice_fala += 1
        elif tipo == "sting":
            resultado.append(("sting", valor))
        elif tipo == "pausa":
            if (
                isinstance(valor, bool)
                or not isinstance(valor, (int, float))
                or not math.isfinite(valor)
                or valor < 0
            ):
                raise ValueError("A duração de uma pausa do jornal precisa ser finita e não negativa.")
            resultado.append(("pausa", float(valor)))
        else:
            raise ValueError(f"Tipo de parte do jornal não suportado: {tipo!r}.")

    if indice_fala != len(falas):
        raise ValueError("O jornal capturou falas que não aparecem na lista de partes.")
    if not any(tipo == "texto" for tipo, _ in resultado):
        raise ValueError("O jornal não produziu nenhuma fala para Algenib.")
    return resultado


def agrupar_falas_por_sting(partes: list[tuple[str, Any]]) -> list[tuple[str, Any]]:
    """Agrupa falas consecutivas entre stings, preservando os stings originais.

    Uma pausa explícita vira <short pause> (até 0,5 s) ou <long pause>.
    Quando duas falas aparecem sem pausa explícita, insere <short pause> para
    representar o respiro de 0,32 s que radio.mixar() acrescenta após cada voz.
    """
    resultado: list[tuple[str, Any]] = []
    texto_bloco: list[str] = []
    pausa_pendente = False

    def finalizar_bloco() -> None:
        if texto_bloco:
            resultado.append(("texto", validate_transcript(" ".join(texto_bloco))))
            texto_bloco.clear()

    for tipo, valor in partes:
        if tipo == "texto":
            if texto_bloco and not pausa_pendente:
                texto_bloco.append(PAUSA_CURTA)
            texto_bloco.append(validate_transcript(valor))
            pausa_pendente = False
        elif tipo == "pausa":
            if texto_bloco and valor > 0:
                texto_bloco.append(PAUSA_CURTA if valor <= 0.5 else PAUSA_LONGA)
                pausa_pendente = True
            elif not texto_bloco:
                resultado.append(("pausa", valor))
        elif tipo == "sting":
            finalizar_bloco()
            resultado.append(("sting", valor))
            pausa_pendente = False
        else:
            raise ValueError(f"Tipo de parte não suportado para agrupamento: {tipo!r}.")

    finalizar_bloco()
    if not any(tipo == "texto" for tipo, _ in resultado):
        raise ValueError("Não há blocos de fala para sintetizar.")
    return resultado


def montar_roteiro(radio_module: Any, noticias: Any, *, completo: bool = True,
                   troca: bool = False, clima: str = "") -> str:
    """Devolve as falas capturadas em texto, mantendo a API auxiliar anterior."""
    partes = montar_partes(
        radio_module, noticias, completo=completo, troca=troca, clima=clima
    )
    return validate_transcript(
        "\n\n".join(valor for tipo, valor in partes if tipo == "texto")
    )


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
    max_solicitacoes: int = MAX_SOLICITACOES_TTS,
) -> list[tuple[str, Any]]:
    """Devolve partes para radio.mixar(), preservando stings e fallback Edge.

    Cada bloco entre stings gera uma solicitação Algenib. Isso preserva os
    stings do jornal e reduz chamadas em relação à síntese de cada frase.
    O limite padrão de 12 solicitações é verificado antes de criar o cliente
    Gemini. As pausas dentro de um bloco são aproximadas por tags TTS.
    """
    if (
        isinstance(max_solicitacoes, bool)
        or not isinstance(max_solicitacoes, int)
        or max_solicitacoes <= 0
    ):
        raise ValueError("max_solicitacoes precisa ser um inteiro positivo.")

    try:
        capturadas = montar_partes(
            radio_module, noticias, completo=completo, troca=troca, clima=clima
        )
        blocos = agrupar_falas_por_sting(capturadas)
        quantidade = sum(tipo == "texto" for tipo, _ in blocos)
        if quantidade > max_solicitacoes:
            raise RuntimeError(
                f"O jornal exige {quantidade} solicitações TTS; limite configurado: {max_solicitacoes}."
            )

        cliente = client if client is not None else criar_cliente_gemini(api_key)
        sintetizador = sintetizar or synthesize_radio_voice
        resultado: list[tuple[str, Any]] = []
        for tipo, valor in blocos:
            if tipo == "sting":
                resultado.append(("sting", valor))
            elif tipo == "pausa":
                resultado.append(("pausa", valor))
            elif tipo == "texto":
                audio = sintetizador(cliente, valor, voice=VOICE)
                audio = radio_module.nivel(radio_module.aparar(audio), -16)
                resultado.append(("voz", audio))
            else:
                raise ValueError(f"Tipo de bloco inesperado: {tipo!r}.")
        return resultado
    except Exception as exc:
        if not fallback_edge:
            raise
        try:
            registrar(f"Algenib indisponível ({type(exc).__name__}); usando Edge TTS.")
        except Exception:
            pass
        return radio_module.jornal(noticias, tmp, completo, troca, clima)
