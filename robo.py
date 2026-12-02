"""Robô de pautas do portal.
  python robo.py coletar         lê as fontes e guarda pautas novas das cidades do mapa (sem IA, sem gasto do plano)
  python robo.py pendentes [n]   mostra as pautas novas, as melhores primeiro
  python robo.py criar a.json    recebe matéria escrita com palavras próprias, confere e guarda (rascunho ou no ar)
Regras: nunca copia texto nem foto da fonte; assunto delicado sempre espera aprovação da pessoa."""
import hashlib, html, json, os, re, sys, time, unicodedata, urllib.request
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urljoin, urlsplit

AQUI = Path(__file__).parent
DADOS = Path(os.environ.get("PORTAL_TESTE_DADOS", AQUI / "dados"))
PAU, CONF, NOT = DADOS / "pautas.json", DADOS / "robo.json", DADOS / "noticias.json"
PADRAO = dict(modo="rascunho", por_dia=5, fontes=[
    ["Jornal de Coromandel", "https://jornaldecoromandel.com.br/feed/", "Coromandel", "imprensa"],
    ["Paranaíba Agora", "https://paranaibaagora.com.br/feed/", "", "imprensa"],
    ["Patos Notícias", "https://patosnoticias.com.br/feed/", "Patos de Minas", "imprensa"],
    ["Patos Hoje", "https://patoshoje.com.br/", "Patos de Minas", "imprensa"],
    ["Jornal de Patrocínio", "https://www.jornaldepatrocinio.com/", "Patrocínio", "imprensa"],
    ["Prefeitura de Coromandel", "https://www.coromandel.mg.gov.br/", "Coromandel", "oficial"],
    ["Prefeitura de Patrocínio", "https://www.patrocinio.mg.gov.br/", "Patrocínio", "oficial"],
    ["Prefeitura de Patos de Minas", "https://www.patosdeminas.mg.gov.br/", "Patos de Minas", "oficial"],
    ["Prefeitura de Monte Carmelo", "https://www.montecarmelo.mg.gov.br/", "Monte Carmelo", "oficial"],
    ["Diário de Uberlândia", "https://diariodeuberlandia.com.br/", "Uberlândia", "imprensa"],
    ["Agência Minas", "https://www.agenciaminas.mg.gov.br/", "", "oficial"]])
CIDADES = json.loads((AQUI / "dados" / "mapa.json").read_text("utf-8"))
AMBIGUAS = {"Patrocínio", "Romaria", "Araguari", "Prata", "Fronteira", "Conquista", "Delta", "Sacramento", "Formoso", "Planura", "Tiros", "Buritis", "Perdizes", "Centralina", "Estrela do Sul", "Pirajuba", "Veríssimo"}
DELICADO = r"mort|morre|óbito|obito|corpo|vítima|vitima|ferid|acident|colis|capot|atropel|pres[oa]\b|prende|prisão|suspeit|acusa|crime|assassin|homic|estupr|abus|viol[eê]n|agress|facad|tiro|baleado|droga|tráfico|trafico|furto|roub|golpe|criança|adolescente|menor|menin[oa]|suic|justiça|processo|denúnci|denunci|investig|mp[mf]|cpi|cassa|prefeit[oa]\b|vereador|deputad|senador|governador|candidat|eleiç|partido|câmara|polícia|policia|pm\b|prf\b|incêndio|desaparec"
ler = lambda p, d: json.loads(p.read_text("utf-8")) if p.exists() else d
conf = lambda: {**PADRAO, **ler(CONF, {})}
agora = lambda: datetime.now().strftime("%Y-%m-%dT%H:%M")


def gravar(p, v):
    t = p.with_suffix(".novo")
    t.write_text(json.dumps(v, ensure_ascii=False, indent=1), "utf-8")
    os.replace(t, p)


def limpo(t):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(script|style|svg)\b.*?</\1>", " ", t or "")))).strip()


def baixar(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (leitor de pautas)"}), timeout=25) as r:
        return r.read(3_000_000).decode(r.headers.get_content_charset() or "utf-8", "replace")


def palavras(t):
    t = unicodedata.normalize("NFD", t.lower()).encode("ascii", "ignore").decode()
    return {p for p in re.findall(r"[a-z0-9]{4,}", t)}


def miolo(h):
    """Texto principal da página, sem menu nem rodapé."""
    h = re.sub(r"(?is)<(script|style|svg|nav|header|footer|aside|form|noscript)\b.*?</\1>", " ", h)
    m = re.search(r"(?is)<article\b.*?</article>", h) or re.search(r"(?is)<main\b.*?</main>", h)
    ps = [limpo(x) for x in re.findall(r"(?is)<(?:p|li|h[1-4])\b[^>]*>(.*?)</(?:p|li|h[1-4])>", m[0] if m else h)]
    t = "\n".join(x for x in ps if len(x) > 25)
    return t if len(t) > 350 else limpo(m[0] if m else h)


def marcar(pid, estado):
    P = ler(PAU, [])
    for p in P:
        if p["id"] == pid:
            p["estado"] = estado
    gravar(PAU, P)


def foto_fonte(pag, link):
    """Localiza a fotografia real da matéria na própria fonte; nunca cria uma capa substituta."""
    candidatos = []

    # Primeiro, a imagem destacada declarada pelo próprio veículo.
    for tag in re.findall(r"(?is)<meta\b[^>]*>", pag):
        attrs = dict((k.lower(), html.unescape(v)) for k, _, v in re.findall(r"""([\w:-]+)\s*=\s*(['"])(.*?)\2""", tag))
        chave = (attrs.get("property") or attrs.get("name") or "").lower()
        if chave in ("og:image", "og:image:url", "twitter:image", "twitter:image:src") and attrs.get("content"):
            candidatos.append(attrs["content"])

    # Se não houver metadado aproveitável, procura imagens no corpo editorial.
    artigo = re.search(r"(?is)<article\b.*?</article>", pag) or re.search(r"(?is)<main\b.*?</main>", pag)
    area = artigo.group(0) if artigo else pag
    for tag in re.findall(r"(?is)<img\b[^>]*>", area):
        attrs = dict((k.lower(), html.unescape(v)) for k, _, v in re.findall(r"""([\w:-]+)\s*=\s*(['"])(.*?)\2""", tag))
        src = attrs.get("src") or attrs.get("data-src") or attrs.get("data-lazy-src") or attrs.get("data-original")
        if not src and attrs.get("srcset"):
            src = attrs["srcset"].split(",")[-1].strip().split()[0]
        if src:
            candidatos.append(src)

    vistos = set()
    for bruto in candidatos:
        u = urljoin(link, bruto.strip())
        if u in vistos:
            continue
        vistos.add(u)
        if urlsplit(u).scheme not in ("http", "https") or re.search(
            r"logo|brasao|favicon|avatar|placeholder|default|sprite|banner|icone|icon\b|pixel|\.svg(?:$|\?)",
            u, re.I
        ):
            continue
        try:
            import io
            from PIL import Image
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (compatible; SariemaNoticias/1.0)"})
            with urllib.request.urlopen(req, timeout=20) as r:
                tipo = r.headers.get("Content-Type", "").lower()
                if tipo and not tipo.startswith("image/"):
                    continue
                dados = r.read(12_000_001)
            if len(dados) > 12_000_000:
                continue
            im = Image.open(io.BytesIO(dados))
            im.load()
            im = im.convert("RGB")
            if im.width >= 700 and im.height >= 350 and 1.15 <= im.width / im.height <= 3.5:
                return im
        except Exception:
            continue
    return None


def parecido(a, b):
    a, b = palavras(a), palavras(b)
    return len(a & b) / max(1, min(len(a), len(b)))


def itens_da(nome, url):
    t = baixar(url)
    if "<rss" in t[:600] or "<feed" in t[:600]:
        for it in re.findall(r"(?s)<item\b.*?</item>", t):
            p = lambda g: (re.search(rf"(?s)<{g}\b[^>]*>\s*(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?\s*</{g}>", it) or [0, ""])[1]
            try:
                d = parsedate_to_datetime(p("pubDate").strip())
            except Exception:
                d = None
            yield limpo(p("title")), p("link").strip(), limpo(p("description"))[:300], d
    else:
        casa, vistos = urlsplit(url).netloc.removeprefix("www."), set()
        for m in re.finditer(r"(?is)<a\b[^>]*href=[\"']([^\"'#]+)[\"'][^>]*>(.*?)</a>", t):
            u, tx = urljoin(url, html.unescape(m[1])), limpo(m[2])
            if urlsplit(u).scheme in ("http", "https") and urlsplit(u).netloc.removeprefix("www.") == casa and 32 <= len(tx) <= 190 and len(tx.split()) >= 5 and u not in vistos:
                vistos.add(u)
                yield tx, u, "", None


def coletar():
    P, falhas, novas = ler(PAU, []), [], 0
    vistos = {p["link"] for p in P}
    feitas = [n["titulo"] for n in ler(NOT, [])[:150]]
    primeira = {f[0] for f in conf()["fontes"]} - {p["fonte"] for p in P}
    for nome, url, cidade, tipo in conf()["fontes"]:
        try:
            achados = list(itens_da(nome, url))
        except Exception as ex:
            falhas.append(f"{nome} ({getattr(ex, 'code', type(ex).__name__)})")
            continue
        for tit, link, res, data in achados:
            if link in vistos or not tit:
                continue
            vistos.add(link)
            if data and data < datetime.now(timezone.utc) - timedelta(hours=48):
                continue
            alvo = f"{tit} {res}"
            cs = [c for c in CIDADES if re.search(rf"(?<!\w){re.escape(c)}(?!\w)", alvo) and (c not in AMBIGUAS or cidade or re.search(rf"(em|de|para) {c}\b", alvo))]
            cs = cs or ([cidade] if cidade else [])
            if not cs:
                continue
            velha = not data and nome in primeira   # página sem data na 1ª leitura: não dá para saber se é de hoje
            P.append(dict(id=hashlib.sha1(link.encode()).hexdigest()[:10], titulo=tit[:200], link=link, resumo=res, fonte=nome, tipo=tipo, cidades=cs[:4], visto=agora(), data=data.astimezone().strftime("%Y-%m-%dT%H:%M") if data else "",
                          delicado=bool(re.search(DELICADO, alvo, re.I)), estado="velha" if velha else "ja-temos" if any(parecido(tit, f) > .7 for f in feitas) else "nova"))
            novas += P[-1]["estado"] == "nova"
        time.sleep(.5)
    nv = [p for p in P if p["estado"] == "nova"]
    for p in nv:
        p["fontes_iguais"] = sorted({q["fonte"] for q in nv if q is not p and parecido(p["titulo"], q["titulo"]) > .6})
    lim = (datetime.now() - timedelta(days=4)).strftime("%Y-%m-%dT%H:%M")
    for p in nv:
        if p["visto"] < lim:
            p["estado"] = "velha"
    gravar(PAU, sorted(P, key=lambda p: p["visto"], reverse=True)[:1500])
    r = dict(quando=agora(), novas=novas, falhas=falhas)
    gravar(DADOS / "robo-ultima.json", r)
    return r


def nota(p):
    return len(p.get("fontes_iguais", [])) * 3 + (4 if "Coromandel" in p["cidades"] else 0) + (2 if p["tipo"] == "oficial" else 0) + (1 if p["data"] else 0)


def pendentes(n=20):
    return sorted((p for p in ler(PAU, []) if p["estado"] == "nova"), key=nota, reverse=True)[:n]


def copiou(texto, fonte):
    """Acha trecho de 9 palavras seguidas igual ao da fonte (fora de aspas)."""
    f = lambda t: re.findall(r"\w+", unicodedata.normalize("NFD", t.lower()).encode("ascii", "ignore").decode())
    a, b = f(re.sub(r"[\"“][^\"”]{0,400}[\"”]", " ", texto)), f(fonte)
    g = {tuple(b[i:i + 9]) for i in range(len(b) - 8)}
    return next((" ".join(a[i:i + 9]) for i in range(len(a) - 8) if tuple(a[i:i + 9]) in g), "")


def criar(m, rascunho=False):
    """m: {pauta, titulo, linha, texto, editoria, cidades, tags, fonte, links:[...]}. Devolve o que fez."""
    import painel
    P = ler(PAU, [])
    p = next((x for x in P if x["id"] == m.get("pauta")), None)
    if not p:
        return dict(ok=False, motivo="pauta não encontrada")
    if p["estado"] != "nova":
        return dict(ok=False, motivo="pauta já usada")
    casas = {urlsplit(f[1]).netloc.removeprefix("www.") for f in conf()["fontes"]}
    links = list(dict.fromkeys([p["link"], *m.get("links", [])]))
    if any(urlsplit(l).netloc.removeprefix("www.") not in casas for l in links):
        return dict(ok=False, motivo="link fora da lista de fontes")
    if len(m.get("texto", "").split()) < 90:
        return dict(ok=False, motivo="texto curto demais (mínimo 90 palavras)")
    if not m.get("fonte"):
        return dict(ok=False, motivo="falta dizer a fonte")
    lido, paginas = 0, {}
    for l in links:
        try:
            pag = baixar(l)
            paginas[l] = pag
            c = copiou(m["titulo"] + ". " + m.get("linha", "") + ". " + m["texto"], limpo(pag))
            lido += 1
        except Exception:
            continue
        if c:
            return dict(ok=False, motivo=f"trecho igual ao da fonte: {c}")
    tudo = f"{p['titulo']} {p['resumo']} {m['titulo']} {m.get('linha', '')} {m['texto']}"
    delicado = p["delicado"] or bool(re.search(DELICADO, tudo, re.I))
    C = conf()
    hoje = sum(1 for n in ler(NOT, []) if n.get("robo") and n["data"][:10] == agora()[:10] and n.get("status") == "publicado")
    direto = not rascunho and C["modo"] == "automatico" and not delicado and lido == len(links) and (p["tipo"] == "oficial" or lido > 1) and hoje < C["por_dia"]
    n = painel.salvar_noticia({k: m.get(k) for k in ("titulo", "linha", "texto", "editoria", "cidades", "tags", "fonte") if m.get(k)})
    with painel.TRAVA:
        L = ler(NOT, [])
        x = next(q for q in L if q["slug"] == n["slug"])
        # Use a fotografia real da página consultada, seja fonte oficial ou veículo jornalístico.
        # Se a fonte não oferecer foto editorial válida, publique sem imagem em vez de inventar uma.
        im, link_foto = None, ""
        for l in links:
            im = foto_fonte(paginas.get(l, ""), l)
            if im:
                link_foto = l
                break
        nome = f"{x['slug']}-r"
        if im:
            from PIL import Image
            for larg, suf in ((1280, ""), (560, "-p")):
                c = im.copy()
                c.thumbnail((larg, larg * 2), Image.LANCZOS)
                c.save(painel.PUB / "img" / "noticias" / f"{nome}{suf}.webp", quality=82)
            x.update(capa=nome, credito=f"Foto: {p['fonte']}", foto_origem=link_foto)
        else:
            x.update(capa="", credito="")
        x.update(robo=True, links=links)
        if direto:
            x.update(status="publicado", data=agora())
        painel.gravar(NOT, L)
    p.update(estado="feita", slug=n["slug"])
    gravar(PAU, P)
    if direto:
        painel.montar()
    return dict(ok=True, slug=n["slug"], situacao="publicada" if direto else "rascunho", motivo="assunto delicado" if delicado else "" if direto else "modo rascunho ou falta segunda fonte")


if __name__ == "__main__":
    a = sys.argv[1:] or ["pendentes"]
    r = coletar() if a[0] == "coletar" else pendentes(int(a[1]) if len(a) > 1 else 20) if a[0] == "pendentes" else criar(json.loads(Path(a[1]).read_text("utf-8")))
    print(json.dumps(r, ensure_ascii=False, indent=1))
