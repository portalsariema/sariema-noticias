"""Artes automáticas de cada matéria: feed (1080x1350) e story (1080x1920), em JPEG."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

AQUI = Path(__file__).parent
TTF = str(AQUI / "fonte" / "Archivo.ttf")


def letra(tam, peso=800, larg=84):
    f = ImageFont.truetype(TTF, tam)
    eixos = f.get_variation_axes()
    v = []
    for e in eixos:
        n = e["name"].decode() if isinstance(e["name"], bytes) else e["name"]
        v.append(min(max(peso if "eight" in n else larg, e["minimum"]), e["maximum"]))
    f.set_variation_by_axes(v)
    return f


def linhas(d, texto, f, larg):
    out, atual = [], ""
    for p in texto.split():
        t = (atual + " " + p).strip()
        if d.textlength(t, f) > larg and atual:
            out.append(atual)
            atual = p
        else:
            atual = t
    return out + [atual]


def arte(noticia, rotulo, destino, story=False):
    cfg = json.loads((AQUI / "config.json").read_text("utf-8"))
    W, H = 1080, 1920 if story else 1350
    fundo = {"verde": "#072a1d", "cinza": "#3a4147", "azul": "#081d3d"}.get(cfg.get("skin"), "#072a1d")  # segue o visual do portal escolhido no painel
    im = Image.new("RGB", (W, H), fundo)
    foto_h = int(H * (.52 if story else .56))
    cap = AQUI / "publico" / "img" / "noticias" / f"{noticia['capa']}.webp"
    if noticia.get("capa") and cap.exists():
        f = Image.open(cap).convert("RGB")
        k = max(W / f.width, foto_h / f.height)
        corte = 1 - min(W / (f.width * k), foto_h / (f.height * k))  # quanto da foto ficaria de fora
        if corte <= .12:  # cabe quase inteira: preenche o espaço
            g = f.resize((round(f.width * k), round(f.height * k)), Image.LANCZOS)
            x, y = (g.width - W) // 2, int((g.height - foto_h) * .12)
            im.paste(g.crop((x, y, x + W, y + foto_h)), (0, 0))
        else:  # foto inteira e centralizada, com fundo desfocado da própria foto (não corta ninguém)
            from PIL import ImageFilter, ImageEnhance
            g = f.resize((round(f.width * k), round(f.height * k)), Image.LANCZOS)
            x, y = (g.width - W) // 2, (g.height - foto_h) // 2
            bg = ImageEnhance.Brightness(g.crop((x, y, x + W, y + foto_h)).filter(ImageFilter.GaussianBlur(28))).enhance(.6)
            c = min(W / f.width, foto_h / f.height)
            h = f.resize((round(f.width * c), round(f.height * c)), Image.LANCZOS)
            bg.paste(h, ((W - h.width) // 2, (foto_h - h.height) // 2))
            im.paste(bg, (0, 0))
    d = ImageDraw.Draw(im)
    m, y = 70, foto_h
    d.rectangle((0, y - 8, W, y), fill="#e2432a")
    fch = letra(40, 720, 92)
    cw = d.textlength(rotulo, fch)
    d.rectangle((m, y - 52, m + cw + 48, y + 24), fill="#e2432a")
    d.text((m + 24, y - 14), rotulo, font=fch, fill="#fff", anchor="lm")
    y += 62
    lim = H - y - (430 if story else 130)
    for tam in range(92, 40, -2):
        ft = letra(tam, 820, 80)
        L = linhas(d, noticia["titulo"], ft, W - 2 * m)
        if len(L) * tam * 1.05 <= lim:
            break
    for l in L:
        d.text((m, y), l, font=ft, fill="#fff")
        y += int(tam * 1.05)
    if noticia.get("ia"):
        d.text((W - 24, 24), "Imagem ilustrativa feita por IA", font=letra(26, 600, 95), fill="#fff", anchor="ra", stroke_width=3, stroke_fill="#000")
    elif str(noticia.get("credito", "")).startswith(("Foto:", "Imagem ilustrativa:")):
        d.text((W - 24, 24), noticia["credito"][:80], font=letra(24, 600, 90), fill="#fff", anchor="ra", stroke_width=3, stroke_fill="#000")
    if noticia.get("patrocinado"):
        d.text((24, 24), "Publicidade", font=letra(30, 700, 95), fill="#fff", anchor="la", stroke_width=3, stroke_fill="#000")
    base = H - (330 if story else 72)
    ic = AQUI / "publico" / "icone-192.png"
    if ic.exists():
        av = Image.open(ic).convert("RGBA").resize((84, 84), Image.LANCZOS)
        masc = Image.new("L", (84, 84), 0)
        ImageDraw.Draw(masc).ellipse((0, 0, 83, 83), fill=255)
        im.paste(av, (m, base - 42), masc)
        m += 100
    d.text((m, base), cfg["nome"], font=letra(52, 850, 80), fill="#6fd6a0", anchor="lm")
    w = d.textlength(cfg["nome"], letra(52, 850, 80))
    sb = cfg.get("simbolo", "")
    if sb:
        fs = letra(22, 600, 95)
        d.text((m + w + 3, base - 18), sb, font=fs, fill="#6fd6a0", anchor="lm")
        w += d.textlength(sb, fs)
    d.text((m + w + 14, base + 3), cfg["sobrenome"], font=letra(34, 600, 95), fill="#fff", anchor="lm")
    d.text((W - 70, base), "@" + cfg["instagram"], font=letra(34, 650, 95), fill="#fff", anchor="rm")
    if story:
        d.text((70, base + 70), "Leia a matéria completa no portal", font=letra(38, 600, 95), fill="#cfe3d7", anchor="lm")
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    im.save(destino, quality=90)
