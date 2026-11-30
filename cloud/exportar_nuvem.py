"""Exporta o Supabase para o formato que gerar.py já consome. NÃO publica nada: só escreve no checkout local.

Uso:  SUPABASE_URL=... SUPABASE_SERVICE_ROLE_KEY=... python cloud/exportar_nuvem.py
Opções: --com-dominio mantém o domínio da configuração (nesta fase fica sempre desligado).
"""
import io
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA, PUB = ROOT / "dados", ROOT / "publico"
SP = timezone(timedelta(hours=-3))
EXIGIDOS = dict(slug="", titulo="", linha="", data="", editoria="cidades", cidades=[], tags=[], fonte="", capa="", corpo=[], origem="")
MODULOS_PRIVADOS = {"clientes"}


def abrir(url, key):
    req = urllib.request.Request(url, headers={"apikey": key, "authorization": "Bearer " + key, "accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def get(base, key, table, query):
    """Lê a tabela inteira, de mil em mil."""
    out, pulo = [], 0
    while True:
        url = base + "/rest/v1/" + table + "?" + urllib.parse.urlencode({**query, "limit": "1000", "offset": str(pulo)})
        try:
            parte = json.loads(abrir(url, key))
        except urllib.error.HTTPError as exc:
            raise SystemExit(f"Falha ao ler {table}: HTTP {exc.code}")  # sem detalhe: pode ir para registro público
        out += parte
        if len(parte) < 1000:
            return out
        pulo += 1000


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=1), "utf-8")
    temp.replace(path)


class Imagens:
    """Baixa do Storage só o que a página usa e grava no formato do portal."""

    def __init__(self, base, key):
        self.base, self.key, self.falhas = base, key, []
        self.caminho = {"nuvem-" + a["id"]: a["caminho"] for a in get(base, key, "sariema_arquivos", {"select": "id,caminho", "order": "criado_em.asc"})}

    def salvar(self, ident, destino, tamanhos):
        from PIL import Image, ImageOps
        if all(destino.with_name(destino.name + s + ".webp").exists() for _, s in tamanhos):
            return True
        cam = self.caminho.get(ident, "")
        if not re.fullmatch(r"[0-9a-f-]{36}\.(jpg|png|webp)", cam):
            self.falhas.append(ident)
            return False
        try:
            im = ImageOps.exif_transpose(Image.open(io.BytesIO(abrir(f"{self.base}/storage/v1/object/public/sariema-media/{cam}", self.key)))).convert("RGB")
        except Exception:
            self.falhas.append(ident)
            return False
        destino.parent.mkdir(parents=True, exist_ok=True)
        for larg, suf in tamanhos:
            c = im.copy()
            c.thumbnail((larg, larg * 2))
            c.save(destino.with_name(destino.name + suf + ".webp"), quality=82)
        return True


def materias(rows, agora):
    """Publicadas e agendadas cuja hora chegou. Um registro ruim não derruba os outros."""
    boas, fora, vistos = [], [], set()
    for row in rows:
        c = row.get("conteudo")
        if row.get("status") == "agendada" and not (isinstance(c, dict) and c.get("agendar") and c["agendar"] <= agora):
            continue
        if not isinstance(c, dict) or not row.get("slug") or not row.get("titulo") or not isinstance(c.get("corpo"), list) or not c["corpo"] or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d.*", str(c.get("data") or "")):
            fora.append(row.get("slug") or "?")
            continue
        n = {**EXIGIDOS, **c, "slug": row["slug"], "titulo": row["titulo"], "status": "publicado"}
        if row["status"] == "agendada":
            n["data"] = c["agendar"]
        n["data"] = n["data"][:16]
        for k in ("autor", "agendar"):
            n.pop(k, None)
        for k in ("linha", "fonte", "capa", "origem"):
            n[k] = str(n.get(k) or "")
        if n["slug"] not in vistos:
            vistos.add(n["slug"])
            boas.append(n)
    boas.sort(key=lambda n: n["data"], reverse=True)
    for k in ("destaque", "urgente"):  # só a mais nova fica
        achou = False
        for n in boas:
            if n.get(k):
                n[k], achou = not achou, True
    return boas, fora


def main():
    base, key = os.environ.get("SUPABASE_URL", "").rstrip("/"), os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")
    if not base.startswith("https://") or not key:
        raise SystemExit("Configure SUPABASE_URL e SUPABASE_SERVICE_ROLE_KEY.")
    agora = datetime.now(SP).strftime("%Y-%m-%dT%H:%M")
    noticias, fora = materias(get(base, key, "sariema_materias", {"select": "slug,titulo,status,conteudo", "status": "in.(publicado,agendada)", "order": "criado_em.asc"}), agora)
    atual = json.loads((DATA / "noticias.json").read_text("utf-8")) if (DATA / "noticias.json").exists() else []
    if not noticias or (len(atual) > 10 and len(noticias) < len(atual) / 2):
        raise SystemExit(f"Parei por segurança: a nuvem tem {len(noticias)} matérias e o portal tem {len(atual)}. Confira a migração.")
    img = Imagens(base, key)
    sys.path.insert(0, str(ROOT))
    for n in noticias:
        if n["capa"].startswith("nuvem-") and not img.salvar(n["capa"], PUB / "img" / "noticias" / n["capa"], ((1280, ""), (560, "-p"))):
            n["capa"] = ""
        if not n["capa"]:
            import capas
            n["capa"] = f"arte-{n['slug'][:70]}"
            capas.capa(n["slug"], n["editoria"], n["cidades"], PUB / "img" / "noticias" / n["capa"])
            n["credito"] = n.get("credito") or "Arte: Sariema Notícias"
    ads = []
    for a in get(base, key, "sariema_anuncios", {"select": "id,empresa,vaga,arte,link,de,ate", "ativo": "is.true", "order": "de.asc"}):  # valor e pagamento nunca saem
        if a["arte"].startswith("nuvem-"):
            if not img.salvar(a["arte"], PUB / "img" / "anuncios" / a["arte"], ((1200, ""),)):
                continue
            a["arte"] = f"img/anuncios/{a['arte']}.webp"
        ads.append(a)
    import modulos
    itens = get(base, key, "sariema_itens", {"select": "id,modulo,dados,criado_em", "ativo": "is.true", "order": "criado_em.desc"})
    for m, M in modulos.MODULOS.items():
        if m in MODULOS_PRIVADOS:
            continue
        lista = []
        for i in itens:
            if i["modulo"] != m:
                continue
            d = {**i["dados"], "id": re.sub(r"[^0-9a-f]", "", i["id"])[:12], "criado": i["criado_em"][:16]}
            for c in M["campos"]:
                if c[2] == "foto" and str(d.get(c[0]) or "").startswith("nuvem-"):
                    d[c[0]] = f"img/modulos/{d[c[0]]}.webp" if img.salvar(d[c[0]], PUB / "img" / "modulos" / d[c[0]], ((1200, ""),)) else ""
            lista.append(d)
        write(DATA / f"mod_{m}.json", lista)
    cfgs = get(base, key, "sariema_config", {"select": "dados", "id": "eq.1"})
    if not cfgs or not isinstance(cfgs[0].get("dados"), dict):
        raise SystemExit("Configuração do portal não encontrada na base.")
    cfg_path = ROOT / "config.json"
    existente = json.loads(cfg_path.read_text("utf-8")) if cfg_path.exists() else {}
    novo = {**existente, **cfgs[0]["dados"]}
    novo["em_teste"] = existente.get("em_teste", True)  # sair do modo de teste é decisão fora do painel
    if "--com-dominio" not in sys.argv:
        novo["dominio"] = ""
    write(DATA / "noticias.json", noticias)
    write(DATA / "anuncios.json", ads)
    write(cfg_path, novo)
    print(f"Exportação concluída: {len(noticias)} matérias, {len(ads)} anúncios, {len(itens)} itens de módulos.")
    if fora:
        print("Ficaram de fora, com dados incompletos:", ", ".join(fora))
    if img.falhas:
        print("Imagens que não vieram:", len(img.falhas))
    print("Nenhuma publicação foi feita.")


if __name__ == "__main__":
    main()
