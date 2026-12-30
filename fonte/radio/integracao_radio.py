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

from gerar_audio_gemini import (
    STYLE, VOICE, require_free_tier_confirmation,
    validate_transcript, validate_voice,
)
from voz_algenib import synthesize_radio_dialogue

MAX_SOLICITACOES_TTS = 12
SPEAKER_PRIMARY = "locutor_principal"
SPEAKER_SECONDARY = "locutor_secundario"
PAUSA_CURTA = "<short pause>"
PAUSA_LONGA = "<long pause>"
STYLE_MANCHETE = (
    "Locução jornalística regional em português brasileiro, com energia de manchete, "
    "dicção clara e ritmo firme, dinâmico e controlado; sem sensacionalismo."
)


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
    require_free_tier_confirmation()
    try:
        from google import genai
    except ImportError as exc:
        raise RuntimeError("Instale as dependências de fonte/radio/requirements.txt.") from exc
    return genai.Client(api_key=chave, http_options={"api_version": "v1beta"})


def _identificar_locutor(radio_module: Any, voz: Any) -> str:
    """Mapeia os dois identificadores Edge do jornal para os papéis Gemini."""
    principal = getattr(radio_module, "VOZ", None)
    secundario = getattr(radio_module, "VOZ2", None)
    if voz is None or voz == principal:
        if principal is None:
            raise ValueError("O módulo da rádio não informa VOZ.")
        return SPEAKER_PRIMARY
    if secundario is not None and voz == secundario:
        return SPEAKER_SECONDARY
    raise ValueError("O jornal solicitou um locutor que não está mapeado para Gemini.")


def _estilo_do_tom(radio_module: Any, tom: Any) -> str:
    """Traduz os dois perfis de locução Edge para instruções de estilo TTS."""
    manchete = getattr(radio_module, "MANCHETE", None)
    if tom is not None and manchete is not None and tom == manchete:
        return STYLE_MANCHETE
    return STYLE


def _mapa_de_vozes(voz_secundaria: str | None = None) -> dict[str, str]:
    """Usa Algenib por padrão; a segunda voz só entra após configuração explícita."""
    candidata = voz_secundaria
    if candidata is None:
        candidata = os.environ.get("RADIO_GEMINI_VOICE_2", "").strip()

    vozes = {SPEAKER_PRIMARY: VOICE}
    if isinstance(candidata, str) and not candidata.strip():
        return vozes

    candidata = validate_voice(candidata)
    if candidata.casefold() == VOICE.casefold():
        raise ValueError("A voz secundária precisa ser diferente de Algenib.")
    vozes[SPEAKER_SECONDARY] = candidata
    return vozes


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

    falas: list[dict[str, str]] = []

    def capturar(texto: str, _tmp: Any, voz_: Any = None, tom: Any = None) -> Any:
        preparar = getattr(radio_module, "falar_texto", None)
        normalizado = preparar(texto) if callable(preparar) else str(texto)
        normalizado = normalizar_texto_algenib(str(normalizado)).strip()
        falas.append({
            "text": validate_transcript(normalizado),
            "speaker": _identificar_locutor(radio_module, voz_),
            "style": _estilo_do_tom(radio_module, tom),
        })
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
            resultado.append(("texto", falas[indice_fala]))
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
    """Agrupa turnos entre stings sem perder locutor nem estilo de cada fala.

    As pausas internas são anexadas ao turno anterior como tags TTS. O tipo
    "dialogo" representa uma única solicitação TTS com um ou vários locutores.
    """
    resultado: list[tuple[str, Any]] = []
    turnos: list[dict[str, str]] = []
    pausa_pendente = False

    def normalizar_turno(valor: Any) -> dict[str, str]:
        if isinstance(valor, str):
            return {
                "text": validate_transcript(valor),
                "speaker": SPEAKER_PRIMARY,
                "style": STYLE,
            }
        if not isinstance(valor, dict):
            raise ValueError("O turno de fala precisa conter texto, locutor e estilo.")
        texto = validate_transcript(valor.get("text"))
        locutor = valor.get("speaker")
        if locutor not in (SPEAKER_PRIMARY, SPEAKER_SECONDARY):
            raise ValueError("O turno contém um locutor não reconhecido.")
        estilo = valor.get("style", STYLE)
        if not isinstance(estilo, str) or not estilo.strip():
            raise ValueError("O estilo de fala precisa ser um texto não vazio.")
        return {"text": texto, "speaker": locutor, "style": estilo.strip()}

    def finalizar_bloco() -> None:
        if turnos:
            resultado.append(("dialogo", [dict(turno) for turno in turnos]))
            turnos.clear()

    for tipo, valor in partes:
        if tipo == "texto":
            turno = normalizar_turno(valor)
            if turnos and not pausa_pendente:
                turnos[-1]["text"] += " " + PAUSA_CURTA
            turnos.append(turno)
            pausa_pendente = False
        elif tipo == "pausa":
            if (
                isinstance(valor, bool)
                or not isinstance(valor, (int, float))
                or not math.isfinite(valor)
                or valor < 0
            ):
                raise ValueError("A duração de uma pausa precisa ser finita e não negativa.")
            if turnos and valor > 0:
                tag = PAUSA_CURTA if valor <= 0.5 else PAUSA_LONGA
                turnos[-1]["text"] += " " + tag
                pausa_pendente = True
            elif not turnos:
                resultado.append(("pausa", float(valor)))
        elif tipo == "sting":
            finalizar_bloco()
            resultado.append(("sting", valor))
            pausa_pendente = False
        else:
            raise ValueError(f"Tipo de parte não suportado para agrupamento: {tipo!r}.")

    finalizar_bloco()
    if not any(tipo == "dialogo" for tipo, _ in resultado):
        raise ValueError("Não há blocos de fala para sintetizar.")
    return resultado


def montar_roteiro(radio_module: Any, noticias: Any, *, completo: bool = True,
                   troca: bool = False, clima: str = "") -> str:
    """Devolve as falas capturadas em texto, mantendo a API auxiliar anterior."""
    partes = montar_partes(
        radio_module, noticias, completo=completo, troca=troca, clima=clima
    )
    return validate_transcript(
        "\n\n".join(
            valor["text"] if isinstance(valor, dict) else str(valor)
            for tipo, valor in partes if tipo == "texto"
        )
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
    sintetizar_dialogo: Callable[..., Any] | None = None,
    voz_secundaria: str | None = None,
    registrar: Callable[[str], Any] = print,
    max_solicitacoes: int = MAX_SOLICITACOES_TTS,
) -> list[tuple[str, Any]]:
    """Devolve partes para radio.mixar(), preservando stings e fallback Edge.

    Cada bloco entre stings gera uma solicitação Gemini. O locutor VOZ usa
    Algenib; VOZ2 só é aceita quando uma segunda voz é configurada explicitamente.
    Sem ela, o jornal inteiro retorna ao Edge antes de criar o cliente Gemini.
    Os turnos preservam estilo e locutor, e os stings continuam separados para radio.mixar().
    O limite padrão de 12 solicitações é verificado antes de criar o cliente.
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
        quantidade = sum(tipo == "dialogo" for tipo, _ in blocos)
        if quantidade > max_solicitacoes:
            raise RuntimeError(
                f"O jornal exige {quantidade} solicitações TTS; limite configurado: {max_solicitacoes}."
            )

        speaker_voices = _mapa_de_vozes(voz_secundaria)
        locutores_necessarios = {
            turno["speaker"]
            for tipo, valor in blocos
            if tipo == "dialogo"
            for turno in valor
        }
        if (
            SPEAKER_SECONDARY in locutores_necessarios
            and SPEAKER_SECONDARY not in speaker_voices
        ):
            raise RuntimeError(
                "RADIO_GEMINI_VOICE_2 não configurada; a segunda voz exige "
                "seleção e aprovação auditiva explícitas."
            )

        # A confirmação também protege clientes pré-criados e sintetizadores injetados.
        # A dependência de teste não pode contornar a barreira operacional de custo.
        require_free_tier_confirmation()
        cliente = client if client is not None else criar_cliente_gemini(api_key)
        sintetizador = sintetizar_dialogo or synthesize_radio_dialogue
        resultado: list[tuple[str, Any]] = []
        for tipo, valor in blocos:
            if tipo == "sting":
                resultado.append(("sting", valor))
            elif tipo == "pausa":
                resultado.append(("pausa", valor))
            elif tipo == "dialogo":
                audio = sintetizador(
                    cliente, valor, speaker_voices=speaker_voices
                )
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
