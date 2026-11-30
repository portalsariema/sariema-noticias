"""Importa anúncios e configurações do portal local para o Supabase.

Execute com SUPABASE_URL e SUPABASE_SERVICE_ROLE_KEY no ambiente.
Não envie a chave pelo chat e não a salve no repositório.
"""
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Por segurança, só acrescenta o que ainda não existe na nuvem. Para sobrescrever: --atualizar
MODO = "merge" if "--atualizar" in sys.argv else "ignore"


def send(base, key, table, rows, conflict=""):
    if not rows:
        print(f"{table}: nada para importar.")
        return
    query = "?on_conflict=" + conflict if conflict else ""
    req = urllib.request.Request(
        base + "/rest/v1/" + table + query,
        data=json.dumps(rows, ensure_ascii=False).encode("utf-8"),
        method="POST",
        headers={
            "apikey": key,
            "authorization": "Bearer " + key,
            "content-type": "application/json",
            "prefer": f"resolution={MODO}-duplicates,return=minimal"
        }
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            print(f"{table}: {len(rows)} registro(s) importado(s), HTTP {response.status}.")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise SystemExit(f"Falha em {table}: HTTP {exc.code}: {detail}")


def main():
    base = os.environ.get("SUPABASE_URL", "").rstrip("/")
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")
    if not base.startswith("https://") or not key:
        raise SystemExit("Configure SUPABASE_URL e SUPABASE_SERVICE_ROLE_KEY nas variáveis de ambiente.")

    ads_path = ROOT / "dados" / "anuncios.json"
    cfg_path = ROOT / "config.json"
    ads = json.loads(ads_path.read_text("utf-8")) if ads_path.exists() else []
    cfg = json.loads(cfg_path.read_text("utf-8")) if cfg_path.exists() else {}
    normalized = []
    for a in ads:
        if not a.get("id") or not a.get("empresa") or not a.get("vaga") or not a.get("de") or not a.get("ate"):
            print("Anúncio ignorado por falta de campos obrigatórios.")
            continue
        normalized.append({
            "id": str(a["id"]), "empresa": str(a["empresa"]), "vaga": str(a["vaga"]),
            "arte": str(a.get("arte") or ""), "link": str(a.get("link") or ""),
            "de": str(a["de"]), "ate": str(a["ate"]),
            "valor": max(0, int(a.get("valor") or 0)),
            "pago": "sim" if a.get("pago") == "sim" else "nao"
        })
    send(base, key, "sariema_anuncios", normalized, "id")
    if cfg:
        ler = urllib.request.Request(base + "/rest/v1/sariema_config?id=eq.1&select=dados", headers={"apikey": key, "authorization": "Bearer " + key})
        with urllib.request.urlopen(ler, timeout=30) as r:
            ja = json.loads(r.read())
        if ja and ja[0].get("dados") and MODO == "ignore":
            print("Configurações: já existem na nuvem, não mexi.")
            return
        req = urllib.request.Request(
            base + "/rest/v1/sariema_config?on_conflict=id",
            data=json.dumps({"id": 1, "dados": {k: v for k, v in cfg.items() if k not in ("em_teste", "dominio")}}, ensure_ascii=False).encode("utf-8"),
            method="POST",
            headers={
                "apikey": key, "authorization": "Bearer " + key,
                "content-type": "application/json",
                "prefer": "resolution=merge-duplicates,return=minimal"
            }
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                print(f"Configurações: importadas, HTTP {response.status}.")
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:500]
            raise SystemExit(f"Falha nas configurações: HTTP {exc.code}: {detail}")


if __name__ == "__main__":
    main()
