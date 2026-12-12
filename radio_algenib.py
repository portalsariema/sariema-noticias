"""Ponto de entrada opcional para usar Algenib no jornal da Rádio Sariema.

O módulo não importa radio.py para evitar uma segunda instância quando o
script principal é executado como __main__. O chamador passa o módulo da rádio.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

RADIO_SOURCE = Path(__file__).resolve().parent / "fonte" / "radio"
if str(RADIO_SOURCE) not in sys.path:
    sys.path.insert(0, str(RADIO_SOURCE))

from integracao_radio import jornal_algenib_ou_edge


def habilitado(ambiente: Any = None) -> bool:
    """Retorna True somente quando a opção Algenib foi habilitada explicitamente."""
    env = os.environ if ambiente is None else ambiente
    return str(env.get("RADIO_TTS_PROVIDER", "edge")).strip().lower() == "gemini-algenib"


def jornal(radio_module: Any, noticias: Any, tmp: Any, *, completo: bool = True,
           troca: bool = False, clima: str = "", client: Any = None,
           fallback_edge: bool = True) -> list[tuple[str, Any]]:
    """Gera partes de jornal usando Algenib, com fallback Edge por padrão."""
    return jornal_algenib_ou_edge(
        radio_module, noticias, tmp, completo=completo, troca=troca,
        clima=clima, client=client, fallback_edge=fallback_edge,
    )
