"""Mapa estático da capa: municípios do Alto Paranaíba, Triângulo Mineiro e Noroeste de Minas (limites oficiais do IBGE).
Gera dados/mapa.json (lista) e dados/mapa.svg (desenho que o gerar.py põe dentro da capa)."""
import json, math, re, unicodedata, urllib.request
from pathlib import Path

AQUI = Path(__file__).parent
MICRO = {"Patrocínio": "Alto Paranaíba", "Patos de Minas": "Alto Paranaíba", "Araxá": "Alto Paranaíba", "Ituiutaba": "Triângulo Mineiro", "Uberlândia": "Triângulo Mineiro", "Frutal": "Triângulo Mineiro", "Uberaba": "Triângulo Mineiro", "Unaí": "Noroeste de Minas", "Paracatu": "Noroeste de Minas"}
PRINCIPAIS = {"Patos de Minas", "Patrocínio", "Uberlândia", "Uberaba", "Araxá", "Ituiutaba", "Frutal", "Paracatu", "Unaí", "João Pinheiro", "Araguari", "Iturama", "Monte Carmelo", "Buritis"}
slug = lambda t: re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFD", t.lower()).encode("ascii", "ignore").decode()).strip("-")


def baixar(nome, u):
    p = AQUI / "dados" / nome
    if not p.exists():
        p.write_bytes(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0", "Accept-Encoding": "identity"}), timeout=90).read())
    return json.loads(p.read_text("utf-8"))


def dp(p, tol):
    """Simplifica o contorno (Douglas-Peucker)."""
    if len(p) < 3:
        return p
    (ax, ay), (bx, by) = p[0], p[-1]
    d = math.hypot(bx - ax, by - ay)
    k, m = 0, 0
    for i in range(1, len(p) - 1):
        q = abs((bx - ax) * (ay - p[i][1]) - (ax - p[i][0]) * (by - ay)) / d if d > 1e-6 else math.hypot(p[i][0] - ax, p[i][1] - ay)
        if q > m:
            k, m = i, q
    return dp(p[:k + 1], tol)[:-1] + dp(p[k:], tol) if m > tol else [p[0], p[-1]]


def dentro(x, y, p):
    r = False
    for k in range(len(p)):
        (x1, y1), (x2, y2) = p[k - 1], p[k]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            r = not r
    return r


def cabe(x, y, w, h, p):
    return all(dentro(x + a * w / 2, y + b * h / 2, p) for a in (-1, -.5, 0, .5, 1) for b in (-1, 0, 1))


def rotulo(nome, p):
    """Maior letra que cabe dentro da divisa, com quebra de linha."""
    pal = nome.split(" ")
    quebras = {nome: [nome]}
    for i in range(1, len(pal)):
        quebras[str(i)] = [" ".join(pal[:i]), " ".join(pal[i:])]
        for j in range(i + 1, len(pal)):
            quebras[f"{i}{j}"] = [" ".join(pal[:i]), " ".join(pal[i:j]), " ".join(pal[j:])]
    xs, ys = [q[0] for q in p], [q[1] for q in p]
    cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
    for fs in (22, 20, 18, 16, 14.5, 13, 12, 11, 10, 9.2, 8.5, 7.8, 7.2):
        achou = []
        for L in quebras.values():
            w, h = max(len(t) for t in L) * fs * .54, len(L) * fs * 1.02
            for i in range(1, 36):
                for j in range(1, 36):
                    x, y = min(xs) + (max(xs) - min(xs)) * i / 36, min(ys) + (max(ys) - min(ys)) * j / 36
                    if cabe(x, y, w, h, p):
                        achou.append((math.hypot(x - cx, y - cy) + len(L) * 6, x, y, L))
        if achou:
            _, x, y, L = min(achou, key=lambda a: a[0])
            return fs, x, y, L
    return 7.2, cx, cy, pal if len(pal) < 4 else [nome]


REG = {}
nomes = {}
for m in baixar("mun31.json", "https://servicodados.ibge.gov.br/api/v1/localidades/estados/31/municipios"):
    mi = (m.get("microrregiao") or {}).get("nome")
    if mi in MICRO:
        nomes[str(m["id"])] = m["nome"]
        REG[m["nome"]] = MICRO[mi]
itens = []
for f in baixar("malha31.json", "https://servicodados.ibge.gov.br/api/v3/malhas/estados/31?formato=application/vnd.geo+json&qualidade=intermediaria&intrarregiao=municipio")["features"]:
    n = nomes.get(str(f["properties"]["codarea"]))
    if n:
        g = f["geometry"]
        itens.append((n, max((p[0] for p in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]])), key=len)))
print({r: sum(v == r for v in REG.values()) for r in set(REG.values())})
k = math.cos(math.radians(18.6))
P = lambda q: (q[0] * k, -q[1])
tudo = [P(q) for _, a in itens for q in a]
x0, x1, y0, y1 = min(q[0] for q in tudo), max(q[0] for q in tudo), min(q[1] for q in tudo), max(q[1] for q in tudo)
esc = 1000 / (x1 - x0)
alt = (y1 - y0) * esc
R = lambda q: ((P(q)[0] - x0) * esc, (P(q)[1] - y0) * esc)
mapa = []
for n, a in itens:
    pts = [R(q) for q in a]
    m = len(pts) // 2
    s = dp(pts[:m + 1], 1.1)[:-1] + dp(pts[m:], 1.1)
    mapa.append((n, s[:-1] if s[0] == s[-1] else s))
mapa.sort(key=lambda d: (d[0] == "Coromandel", d[0]))
d = lambda p: "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in p) + "Z"
base = "".join(f'<path d="{d(p)}"/>' for _, p in mapa)
corpo = letras = ""
ROT = {}
for n, p in mapa:
    sede = n == "Coromandel"
    fs, x, y, L = rotulo(n, p)
    if sede:
        xs, ys = [q[0] for q in p], [q[1] for q in p]
        fs, L = 21, [n]
        x, y = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2 + 40
        # leva o nome para a faixa mais larga do município
        op = [(i, j) for i in range(int(min(xs)), int(max(xs)), 4) for j in range(int(min(ys)) + 40, int(max(ys)), 4) if cabe(i, j, 122, 20, p)]
        if op:
            x, y = min(op, key=lambda q: math.hypot(q[0] - x, q[1] - y))
    fs = max(fs, 10)  # nenhuma cidade fica sem nome
    t = "".join(f'<tspan x="{x:.1f}" dy="{1.02 if i else .34 - (len(L) - 1) * .51:.2f}em">{l}</tspan>' for i, l in enumerate(L))
    pin = f'<g class="pin" transform="translate({x:.1f} {y - 18:.1f}) scale(1.15)"><ellipse cx="0" cy="0" rx="9" ry="3"/><path d="M0 0C-5-12-17-20-17-33a17 17 0 1 1 34 0C17-20 5-12 0 0z"/><circle cx="0" cy="-33" r="6.500"/></g>' if sede else ""
    cl = "sede" if sede else "pri" if n in PRINCIPAIS else "sec"
    corpo += f'<a href="cidade/{slug(n)}/" class="mu {cl} r-{slug(REG[n])}" aria-label="{n}"><title>{n}</title><path d="{d(p)}"/></a>'
    ROT[n] = [round(x, 1), round(y - len(L) * fs * .51 - 2, 1), slug(n)]  # ponta do pino: logo acima do nome
    letras += f'<g class="{cl}{"" if fs >= 13 else " mini"}" data-c="{slug(n)}"><text y="{y:.1f}" font-size="{fs}">{t}</text>{pin}</g>'
svg = f'<svg class="mapa" viewBox="-8 -8 1016 {alt + 34:.0f}" role="group" aria-label="Mapa dos municípios do Alto Paranaíba, Triângulo Mineiro e Noroeste de Minas"><g class="fundo" transform="translate(0 16)">{base}</g>{corpo}<g class="nm" aria-hidden="true">{letras}</g></svg>'
(AQUI / "dados" / "mapa.svg").write_text(svg, "utf-8")
(AQUI / "dados" / "mapa_pinos.json").write_text(json.dumps(ROT, ensure_ascii=False), "utf-8")
print(sorted((v for v in [(rotulo(n, p)[0], n) for n, p in mapa] if v[0] < 11)))
(AQUI / "dados" / "regioes.json").write_text(json.dumps(REG, ensure_ascii=False), "utf-8")
(AQUI / "dados" / "mapa_pontos.json").write_text(json.dumps({n: [[round(x, 1), round(y, 1)] for x, y in p] for n, p in mapa}, ensure_ascii=False), "utf-8")
(AQUI / "dados" / "mapa.json").write_text(json.dumps([n for n, _ in reversed(mapa)], ensure_ascii=False), "utf-8")
print(len(mapa), "municípios,", len(svg) // 1024, "KB, altura", round(alt))
