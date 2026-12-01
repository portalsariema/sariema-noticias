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


def pncp(cidades, hoje):
    """Licitações abertas, direto do Portal Nacional de Contratações Públicas. Falha aqui nunca derruba a exportação."""
    from datetime import date
    out, cods = [], {m["nome"]: m["id"] for m in json.loads((DATA / "mun31.json").read_text("utf-8"))}
    for c in dict.fromkeys(x for x in cidades if x in cods):
        u = f"https://pncp.gov.br/api/consulta/v1/contratacoes/proposta?dataFinal={(hoje + timedelta(days=60)).strftime('%Y%m%d')}&codigoMunicipioIbge={cods[c]}&pagina=1&tamanhoPagina=50"
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"}), timeout=40) as r:
                L = json.loads(r.read() or b"{}").get("data") or []
        except Exception:
            print("PNCP não respondeu:", c)
            continue
        for x in L:
            try:
                cn = x["orgaoEntidade"]["cnpj"]
                if not re.fullmatch(r"\d{14}", cn) or not x.get("dataEncerramentoProposta"):
                    continue
                v = x.get("valorTotalEstimado")
                out.append(dict(id="p" + re.sub(r"\D", "", x["numeroControlePNCP"])[-11:], titulo=re.sub(r"^\[[^\]]*\]\s*-?\s*", "", x["objetoCompra"]).strip()[:220].capitalize(), orgao=x["orgaoEntidade"]["razaoSocial"].title()[:120], numero=f"{x.get('modalidadeNome', '')} {x.get('numeroCompra', '')}/{x.get('anoCompra', '')}".strip(), valor=f"R$ {v:,.2f}".replace(",", "#").replace(".", ",").replace("#", ".") if v else "", cidade=c, link=f"https://pncp.gov.br/app/editais/{cn}/{int(x['anoCompra'])}/{int(x['sequencialCompra'])}", ate=x["dataEncerramentoProposta"][:10], criado=""))
            except (KeyError, TypeError, ValueError):
                continue
    return out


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
    coment = {}
    for i in get(base, key, "sariema_leitor", {"select": "dados,criado_em", "tipo": "eq.comentario", "status": "eq.aprovado", "order": "criado_em.asc"}):  # contato nunca sai
        coment.setdefault(i["dados"].get("materia", ""), []).append(dict(nome=i["dados"].get("nome", ""), texto=i["dados"].get("texto", ""), data=i["criado_em"][:10]))
    write(DATA / "comentarios.json", coment)
    write(DATA / "telas.json", {re.sub(r"[^0-9a-f]", "", i["id"])[:12]: dict(n=i["dados"].get("nome", ""), m=i["dados"].get("mostrar", ""), a=i["dados"].get("aviso", ""), s=max(4, min(120, int(re.sub(r"\D", "", str(i["dados"].get("segundos") or "")) or 11)))) for i in itens if i["modulo"] == "telas"})
    lidas = {}
    for v in get(base, key, "sariema_visitas", {"select": "pagina,n", "dia": f"gte.{(datetime.now(SP) - timedelta(days=7)).date()}", "order": "dia.asc,pagina.asc"}):
        if v["pagina"].startswith("noticia:"):
            lidas[v["pagina"][8:]] = lidas.get(v["pagina"][8:], 0) + v["n"]
    write(DATA / "maislidas.json", [s for s, _ in sorted(lidas.items(), key=lambda x: (-x[1], x[0]))[:8]])
    # Rádio Sariema: músicas, comerciais e programação enviados no painel (a pasta vai no nome: "[Sertanejo] Música — Artista")
    radio = dict(arquivos=[], grade={})
    for a in get(base, key, "sariema_arquivos", {"select": "id,caminho,nome,tamanho", "ativo": "is.true", "tipo": "eq.audio/mpeg", "order": "criado_em.asc"}):
        m = re.match(r"^\[([^\]]+)\]\s*(.*)$", a.get("nome") or "")
        if not m:
            continue
        if m.group(1) == "grade":
            radio["grade"] = {k: v for k, _, v in (p.partition("=") for p in m.group(2).split(";")) if k}
            continue
        tit, _, art = m.group(2).partition(" — ")
        radio["arquivos"].append(dict(id=re.sub(r"[^0-9a-f]", "", a["id"])[:16], pasta=m.group(1), t=tit.strip(), a=art.strip(),
                                      url=f"{base}/storage/v1/object/public/sariema-media/{a['caminho']}", b=a.get("tamanho") or 0))
    write(DATA / "radio_nuvem.json", radio)
    cfgs = get(base, key, "sariema_config", {"select": "dados", "id": "eq.1"})
    if not cfgs or not isinstance(cfgs[0].get("dados"), dict):
        raise SystemExit("Configuração do portal não encontrada na base.")
    cfg_path = ROOT / "config.json"
    existente = json.loads(cfg_path.read_text("utf-8")) if cfg_path.exists() else {}
    novo = {**existente, **cfgs[0]["dados"]}
    novo["em_teste"] = existente.get("em_teste", True)  # sair do modo de teste é decisão fora do painel
    if novo.get("widgets", {}).get("licitacoes"):
        w = novo.get("wcfg", {}).get("licitacoes", {})
        ext = pncp([w.get("cidade") or "Coromandel", w.get("cidade2"), w.get("cidade3")], datetime.now(SP).date())
        arq = DATA / "mod_licitacoes.json"
        mao = json.loads(arq.read_text("utf-8")) if arq.exists() else []
        links = {x.get("link") for x in mao}
        write(arq, mao + [x for x in ext if x["link"] not in links])
        print("Licitações do PNCP:", len(ext))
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
