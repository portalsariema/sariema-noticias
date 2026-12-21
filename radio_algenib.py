"""Ponto de entrada opcional e seguro para usar Algenib no jornal da Rádio Sariema.

O módulo não importa radio.py para evitar uma segunda instância quando o
script principal é executado como __main__. O chamador passa explicitamente
o módulo da rádio. Edge TTS permanece ativo por padrão, inclusive quando
este ponto de entrada é chamado sem configuração.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

RADIO_SOURCE = Path(__file__).resolve().parent / "fonte" / "radio"
if str(RADIO_SOURCE) not in sys.path:
    sys.path.insert(0, str(RADIO_SOURCE))

from integracao_radio import MAX_SOLICITACOES_TTS, jornal_algenib_ou_edge


def habilitado(ambiente: Any = None) -> bool:
    """Retorna True somente quando Algenib foi habilitada explicitamente."""
    env = os.environ if ambiente is None else ambiente
    return str(env.get("RADIO_TTS_PROVIDER", "edge")).strip().lower() == "gemini-algenib"


def jornal(radio_module: Any, noticias: Any, tmp: Any, *, completo: bool = True,
           troca: bool = False, clima: str = "", client: Any = None,
           fallback_edge: bool = True, ambiente: Any = None,
           max_solicitacoes: int = MAX_SOLICITACOES_TTS,
           voz_secundaria: str | None = None) -> list[tuple[str, Any]]:
    """Gera o jornal com Algenib somente se a variável de ambiente autorizar.

    Sem RADIO_TTS_PROVIDER=gemini-algenib, delega diretamente ao jornal Edge
    original. Nesse caminho não cria cliente, não chama o adaptador Gemini e
    não consome quota. O parâmetro ambiente existe para testes determinísticos;
    em produção, o padrão é consultar os.environ.
    """
    if not habilitado(ambiente):
        return radio_module.jornal(noticias, tmp, completo, troca, clima)

    return jornal_algenib_ou_edge(
        radio_module, noticias, tmp, completo=completo, troca=troca,
        clima=clima, client=client, fallback_edge=fallback_edge,
        max_solicitacoes=max_solicitacoes, voz_secundaria=voz_secundaria,
    )
