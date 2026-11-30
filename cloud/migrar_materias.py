"""Migra matérias do arquivo local para a tabela sariema_materias do Supabase.

Uso no computador da redação:
  SUPABASE_URL=... SUPABASE_SERVICE_ROLE_KEY=... python cloud/migrar_materias.py

No Windows PowerShell:
  $env:SUPABASE_URL="https://....supabase.co"
  $env:SUPABASE_SERVICE_ROLE_KEY="..."
  python cloud/migrar_materias.py

A chave service_role é segredo: não a envie pelo chat nem a salve no Git.
O script acrescenta pela coluna slug e mantém o registro original inteiro em conteudo.
Matéria que já está na nuvem não é mexida, a não ser com --atualizar.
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
SOURCE = ROOT / "dados" / "noticias.json"


def main():
    base = os.environ.get("SUPABASE_URL", "").rstrip("/")
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")
    if not base.startswith("https://") or not key:
        raise SystemExit("Configure SUPABASE_URL e SUPABASE_SERVICE_ROLE_KEY nas variáveis de ambiente.")
    if not SOURCE.is_file():
        raise SystemExit(f"Arquivo não encontrado: {SOURCE}")
    materias = json.loads(SOURCE.read_text("utf-8"))
    if not isinstance(materias, list):
        raise SystemExit("O arquivo de notícias não contém uma lista.")
    enviados = 0
    for n in materias:
        slug = str(n.get("slug") or "").strip()
        titulo = str(n.get("titulo") or "").strip()
        if not slug or not titulo:
            print("Ignorada matéria sem slug ou título.")
            continue
        payload = json.dumps({
            "slug": slug,
            "titulo": titulo,
            "status": n.get("status", "publicado"),
            "conteudo": n
        }, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            base + "/rest/v1/sariema_materias?on_conflict=slug",
            data=payload,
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
                if response.status not in (200, 201, 204):
                    raise RuntimeError(f"HTTP {response.status}")
            enviados += 1
            print(f"OK: {slug}")
        except urllib.error.HTTPError as exc:
            raise SystemExit(f"Falha ao importar {slug}: HTTP {exc.code}")
        except Exception as exc:
            raise SystemExit(f"Falha ao importar {slug}: {exc}")
    print(f"Concluído: {enviados} matéria(s) enviadas/atualizadas.")


if __name__ == "__main__":
    main()
