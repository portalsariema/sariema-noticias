"""Traz as matérias do zapcoro.com.br (mapa do site) para dados/noticias.json e baixa as capas.
Uso: python importar.py [quantidade]   (só baixa o que ainda não tem)"""
import html, io, json, re, sys, time, urllib.request
from pathlib import Path
from PIL import Image

AQUI = Path(__file__).parent
SITE = "https://www.zapcoro.com.br"
ARQ = AQUI / "dados" / "noticias.json"
IMG = AQUI / "publico" / "img" / "noticias"
QTD = int(sys.argv[1]) if len(sys.argv) > 1 else 50


def baixar(url):
    r = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(r, timeout=40).read()


def limpo(t):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t))).strip()


EDITORIAS = [
    ("estradas", r"\bbr-?\d{3}|\bmgc?-?\d{3}|carreta|rodotrem|capota|colis[aã]o|acidente"),
    ("tempo", r"temporal|el ni[nñ]o|alagament|[aá]rvore cai"),
    ("seguranca", r"pol[ií]cia|\bpm\b|morto a tiros|prende|apreende|vandalismo|crime"),
    ("saude", r"covid|dengue|sa[uú]de|anvisa|intoxica|mpox"),
    ("campo", r"agro|produtor|safra|bioinsumo|embrapa|algod"),
    ("servico", r"iptu|crlv|identidade|ibge|13º|cadastro eleitoral|mega da virada|vagas|[oô]nibus|pe[cç]a"),
    ("poder", r"senado|ccj|cleitinho|governo|pec |prefeitura|c[aâ]mara|icms|cofres"),
]
CIDADES = ["Coromandel", "Patos de Minas", "Patrocínio", "Monte Carmelo", "Presidente Olegário", "São Gotardo",
           "João Pinheiro", "Guimarânia", "Unaí", "Abadia dos Dourados", "Santa Rosa", "Uberlândia"]


def editoria(titulo, linha):
    for alvo in (titulo.lower(), linha.lower()):
        for nome, rx in EDITORIAS:
            if re.search(rx, alvo):
                return nome
    return "cidades"


def corpo(pag):
    i = pag.find('class="post_content"')
    i = i if i >= 0 else pag.find("post_content")
    f = pag.find("post_credits", i)
    f = f if f > 0 else pag.find("class='tags'", i)
    b = pag[i:f if f > 0 else i + 60000]
    k = b.find("google-news-preferred-geo-action")
    if k > 0:
        b = b[k:]
    b = re.sub(r"(?is)<(script|style)\b.*?</\1>", "", b)
    b = re.sub(r"(?is)<div class='related_post'>.*?</div>\s*</div>\s*</div>\s*</div>", "", b)
    b = re.sub(r"(?is)<div class='banner_text'>.*?</div>|<div class='call_ads'>.*?</div>", "", b)
    out = []
    rx = r"(?is)<source[^>]+src=[\"']([^\"']+\.mp4)|<iframe[^>]+src=[\"']([^\"']*youtube[^\"']+)|<p\b[^>]*>(.*?)</p>|<h[2-5][^>]*>(.*?)</h[2-5]>|<li\b[^>]*>(.*?)</li>"
    for m in re.finditer(rx, b):
        if m[1]:
            out.append(["video", m[1]])
        elif m[2]:
            out.append(["youtube", m[2]])
        else:
            t = limpo(m[3] or m[4] or m[5] or "")
            if not t or t == "Publicidade":
                continue
            if re.match(r"(?i)(zap ?cor[oó] [–-]|tem reclama|siga nosso|leia tamb)", t) or "92000-2818" in t:
                continue
            inter = bool(m[4]) or (t.isupper() and len(t) < 110)
            out.append(["li" if m[5] else "h" if inter else "p", t.rstrip(":") if inter else t])
    # tira repetição seguida
    return [x for n, x in enumerate(out) if n == 0 or x != out[n - 1]]


def meta(pag, nome):
    m = re.search(rf'<meta property="{nome}" content="([^"]*)"', pag)
    return html.unescape(m[1]) if m else ""


def main():
    ARQ.parent.mkdir(parents=True, exist_ok=True)
    IMG.mkdir(parents=True, exist_ok=True)
    tem = {n["slug"]: n for n in json.loads(ARQ.read_text("utf-8"))} if ARQ.exists() else {}
    if "--de-novo" in sys.argv:
        tem = {}
    mapa = baixar(SITE + "/sitemap.xml").decode("utf-8")
    itens = re.findall(r"<loc>[^<]*/noticia/([^<]*)</loc>\s*<lastmod>([^<]*)", mapa)
    itens.sort(key=lambda x: x[1], reverse=True)
    for slug, quando in itens[:QTD]:
        if slug in tem:
            continue
        try:
            pag = baixar(f"{SITE}/noticia/{slug}").decode("utf-8", "replace")
        except Exception as e:
            print("PULOU", slug, e); continue
        titulo, linha = meta(pag, "og:title"), meta(pag, "og:description")
        pub = re.search(r"<time pubdate>(\d\d)/(\d\d)/(\d{4}) (\d\d:\d\d)", pag)
        data = f"{pub[3]}-{pub[2]}-{pub[1]}T{pub[4]}" if pub else quando[:16]
        h2 = re.search(r"(?s)</h1>\s*<h2>(.*?)</h2>", pag)
        linha = limpo(h2[1]) if h2 else linha
        tags = [limpo(t) for t in re.findall(r'(?s)<div class="post_tag">(.*?)</div>', pag)]
        cred = re.search(r"(?is)post_credits'>(.*?)</div>", pag)
        fonte = re.sub(r"(?i)^fonte/cr[eé]ditos:\s*", "", limpo(cred[1])) if cred else ""
        alvo = f"{titulo} {linha}"
        cidades = [c for c in CIDADES if c.lower() in alvo.lower()] or (["Coromandel"] if "Coromandel" in tags else [])
        capa = meta(pag, "og:image")
        tem_img = False
        if capa:
            try:
                im = Image.open(io.BytesIO(baixar(capa))).convert("RGB")
                for larg, suf in ((1280, ""), (560, "-p")):
                    c = im.copy()
                    c.thumbnail((larg, larg * 2))
                    c.save(IMG / f"{slug[:80]}{suf}.webp", quality=80)
                tem_img = True
            except Exception as e:
                print("sem capa", slug, e)
        tem[slug] = dict(slug=slug, titulo=titulo, linha=linha, data=data, editoria=editoria(titulo, linha),
                         cidades=cidades, tags=tags, fonte=fonte, capa=slug[:80] if tem_img else "",
                         corpo=corpo(pag), origem=f"{SITE}/noticia/{slug}")
        print("ok", data, tem[slug]["editoria"], len(tem[slug]["corpo"]), titulo[:60])
        time.sleep(0.4)
    lista = sorted(tem.values(), key=lambda n: n["data"], reverse=True)
    ARQ.write_text(json.dumps(lista, ensure_ascii=False, indent=1), "utf-8")
    print(len(lista), "matérias")


main()
