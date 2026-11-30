"""Exporta os registros Supabase para o formato que gerar.py já consome.

Uso:
  SUPABASE_URL=... SUPABASE_SERVICE_ROLE_KEY=... python cloud/exportar_nuvem.py
O script só escreve arquivos locais no checkout; não publica nem altera GitHub Pages.
"""
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "dados"


def get(base, key, table, query):
    url = base + "/rest/v1/" + table + "?" + urllib.parse.urlencode(query, doseq=True)
    req = urllib.request.Request(url, headers={
        "apikey": key, "authorization": "Bearer " + key,
        "accept": "application/json"
    })
    try:
        with urllib.request.urlopen(req, timeout=45) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:600]
        raise SystemExit(f"Falha ao ler {table}: HTTP {exc.code}: {detail}")


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=1), "utf-8")
    temp.replace(path)


def main():
    base = os.environ.get("SUPABASE_URL", "").rstrip("/")
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")
    if not base.startswith("https://") or not key:
        raise SystemExit("Configure SUPABASE_URL e SUPABASE_SERVICE_ROLE_KEY.")
    rows = get(base, key, "sariema_materias", {
        "select": "slug,titulo,status,conteudo,atualizado_em",
        "status": "eq.publicado", "order": "atualizado_em.desc", "limit": "5000"
    })
    noticias = []
    for row in rows:
        original = row.get("conteudo")
        if not isinstance(original, dict):
            raise SystemExit(f"Conteúdo inválido na matéria {row.get('slug')}.")
        item = dict(original)
        item["slug"] = row.get("slug") or item.get("slug")
        item["titulo"] = row.get("titulo") or item.get("titulo")
        item["status"] = "publicado"
        required = ("slug", "titulo", "linha", "data", "editoria", "cidades", "tags", "fonte", "capa", "corpo", "origem")
        missing = [field for field in required if field not in item]
        if missing:
            raise SystemExit(f"Matéria {item['slug']} sem campos exigidos pelo portal: {', '.join(missing)}.")
        noticias.append(item)

    ads = get(base, key, "sariema_anuncios", {
        "select": "id,empresa,vaga,arte,link,de,ate", "order": "de.asc", "limit": "2000"
    })
    cfg_rows = get(base, key, "sariema_config", {"select": "dados", "id": "eq.1", "limit": "1"})
    if not cfg_rows or not isinstance(cfg_rows[0].get("dados"), dict):
        raise SystemExit("Configuração do portal não encontrada na base.")
    cfg_path = ROOT / "config.json"
    existing_cfg = json.loads(cfg_path.read_text("utf-8")) if cfg_path.exists() else {}
    cloud_cfg = cfg_rows[0]["dados"]
    merged_cfg = {**existing_cfg, **cloud_cfg}
    # Domínio de produção permanece sempre desabilitado nesta prévia.
    merged_cfg["dominio"] = ""
    write(DATA / "noticias.json", noticias)
    write(DATA / "anuncios.json", ads)
    write(cfg_path, merged_cfg)
    print(f"Exportação concluída: {len(noticias)} matérias publicadas e {len(ads)} anúncios.")
    print("Configuração exportada com domínio desativado. Nenhuma publicação foi feita.")


if __name__ == "__main__":
    main()
