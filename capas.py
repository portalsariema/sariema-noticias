"""Capas com a identidade da Sariema, para quando não há foto própria ou autorizada.
Desenho original: mapa da região com a cidade acesa + símbolo da editoria. Nunca parte da foto de outro veículo."""
import json, math, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

AQUI = Path(__file__).parent
K = 2
CORES = dict(cidades=("#0b5233", "#1fa862"), estradas=("#1b1e1c", "#f6c915"), servico=("#14597d", "#58b7e0"), seguranca=("#3a1512", "#f28b73"), poder=("#3b2a5c", "#b79bea"), saude=("#0d4f4c", "#4fd0bd"),
             campo=("#5a3a12", "#f0b429"), tempo=("#173a63", "#7cc4f5"), esporte=("#0b5233", "#f6c915"), lazer=("#6b1d4a", "#ff9ecb"), negocios=("#8e1f0d", "#f6c915"))


def icone(d, ed, cx, cy, r, c, f):
    """Símbolos simples, feitos à mão para cada editoria. c = cor do traço, f = cor do fundo."""
    L = lambda *p, w=.13: d.line([(cx + x * r, cy + y * r) for x, y in p], fill=c, width=int(w * r), joint="curve")
    P = lambda *p, q=c: d.polygon([(cx + x * r, cy + y * r) for x, y in p], fill=q)
    E = lambda x, y, a, b=None, q=c: d.ellipse((cx + (x - a) * r, cy + (y - (b or a)) * r, cx + (x + a) * r, cy + (y + (b or a)) * r), fill=q)
    R = lambda x0, y0, x1, y1, q=c, rd=.05: d.rounded_rectangle((cx + x0 * r, cy + y0 * r, cx + x1 * r, cy + y1 * r), int(rd * r), fill=q)
    if ed == "estradas":
        P((-.22, -.8), (.22, -.8), (.8, .85), (-.8, .85))
        for y, h, w in ((-.62, .2, .035), (-.22, .28, .05), (.3, .42, .075)):
            P((-w, y), (w, y), (w * 1.35, y + h), (-w * 1.35, y + h), q=f)
    elif ed == "saude":
        R(-.24, -.8, .24, .8); R(-.8, -.24, .8, .24)
    elif ed == "seguranca":
        P((0, -.85), (.72, -.58), (.66, .15), (0, .88), (-.66, .15), (-.72, -.58)); L((-.3, 0), (-.06, .26), (.36, -.28), w=.15) if False else None
        d.line([(cx - .3 * r, cy), (cx - .06 * r, cy + .26 * r), (cx + .36 * r, cy - .28 * r)], fill=f, width=int(.15 * r), joint="curve")
    elif ed == "poder":
        P((0, -.85), (.85, -.35), (-.85, -.35)); R(-.85, .62, .85, .82)
        for x in (-.62, -.21, .21, .62):
            R(x - .09, -.25, x + .09, .55)
    elif ed == "campo":
        L((0, .85), (0, -.5), w=.09)
        for y in (-.5, -.15, .2):
            for s in (-1, 1):
                P((0, y + .3), (s * .2, y + .02), (s * .52, y - .12), (s * .4, y + .2))
        P((0, -.9), (.16, -.6), (0, -.35), (-.16, -.6))
    elif ed == "tempo":
        E(-.28, -.1, .36); E(.2, -.2, .44); E(.55, .06, .28); R(-.6, -.05, .8, .3, rd=.17)
        for x in (-.35, .05, .45):
            L((x, .45), (x - .14, .82), w=.11)
    elif ed == "servico":
        R(-.6, -.82, .6, .85)
        for y, w in ((-.48, .36), (-.12, .36), (.24, .1)):
            d.line([(cx - .36 * r, cy + y * r), (cx + w * r, cy + y * r)], fill=f, width=int(.11 * r))
        d.line([(cx + .02 * r, cy + .48 * r), (cx + .17 * r, cy + .64 * r), (cx + .42 * r, cy + .3 * r)], fill=f, width=int(.11 * r), joint="curve")
    elif ed == "esporte":
        E(0, 0, .82)
        pent = [(math.sin(a) * .3, -math.cos(a) * .3) for a in (i * 2 * math.pi / 5 for i in range(5))]
        P(*pent, q=f)
        for x, y in pent:
            d.line([(cx + x * r, cy + y * r), (cx + x * 2.6 * r, cy + y * 2.6 * r)], fill=f, width=int(.07 * r))
    elif ed == "lazer":
        P((-.85, -.4), (.85, -.4), (.6, .85), (-.6, .85))
        for x in (-.5, 0, .5):
            E(x, -.52, .27)
    elif ed == "negocios":
        R(-.7, -.1, .7, .85); P((-.75, -.8), (.75, -.8), (.9, -.2), (-.9, -.2))
        R(-.5, .12, -.02, .85, q=f); R(.14, .12, .5, .5, q=f)
    else:
        R(-.85, -.15, -.3, .85); R(-.22, -.8, .3, .85); R(.38, .1, .85, .85)
        for x in (-.1, .12):
            for y in (-.55, -.2, .15):
                R(x, y, x + .1, y + .18, q=f, rd=.01)
        R(-.68, .1, -.46, .32, q=f, rd=.01); R(.52, .34, .72, .54, q=f, rd=.01)


def capa(slug, editoria, cidades, destino):
    W, H = 1280 * K, 720 * K
    fundo, viva = CORES.get(editoria, CORES["cidades"])
    G = json.loads((AQUI / "dados" / "mapa_pontos.json").read_text("utf-8"))
    alvo = next((c for c in cidades if c in G), "Coromandel" if not cidades else None)
    rnd = random.Random(slug)
    im = Image.new("RGB", (W, H), fundo)
    base = G.get(alvo or "Coromandel")
    xs, ys = [p[0] for p in base], [p[1] for p in base]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    z = min(H * .74 / (max(ys) - min(ys)), W * .4 / (max(xs) - min(xs)))
    ox, oy = W * rnd.uniform(.66, .71) - cx * z, H * .47 - cy * z
    T = lambda p: [(x * z + ox, y * z + oy) for x, y in p]
    claro = tuple(int(int(fundo[i:i + 2], 16) * .78 + 255 * .12) for i in (1, 3, 5))
    d = ImageDraw.Draw(im)
    for n, p in G.items():
        q = T(p)
        d.polygon(q, fill=claro if n != alvo else viva)
        d.line(q + [q[0]], fill="#ffffff" if n == alvo else tuple(min(255, v + 46) for v in claro), width=7 * K if n == alvo else 2 * K, joint="curve")
    # sombra à esquerda para o símbolo
    s = Image.new("L", (W, H), 0)
    ImageDraw.Draw(s).rectangle((0, 0, int(W * .36), H), fill=255)
    s = s.filter(ImageFilter.GaussianBlur(120 * K))
    im.paste(Image.new("RGB", (W, H), fundo), (0, 0), s)
    d = ImageDraw.Draw(im)
    icone(d, editoria, W * .21, H * .47, H * .27, "#ffffff", fundo)
    if alvo:   # pino
        px, py = cx * z + ox, cy * z + oy + 40 * K
        r = 34 * K
        d.polygon([(px, py), (px - r * .93, py - r * 1.75), (px + r * .93, py - r * 1.75)], fill="#e2432a")
        d.ellipse((px - r, py - r * 2.95, px + r, py - r * .95), fill="#e2432a")
        d.ellipse((px - r * .4, py - r * 2.35, px + r * .4, py - r * 1.55), fill="#fff")
    d.rectangle((0, H - 18 * K, W, H), fill=viva)
    im = im.resize((1280, 720), Image.LANCZOS)
    Path(destino).parent.mkdir(parents=True, exist_ok=True)
    im.save(f"{destino}.webp", quality=86)
    im.resize((560, 315), Image.LANCZOS).save(f"{destino}-p.webp", quality=84)
