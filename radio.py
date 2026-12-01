"""Rádio Sariema: uma hora de música e, na virada da hora, o Jornal da Sariema com as matérias do portal.

python radio.py preparar          (uma vez, neste PC) músicas, vinhetas, cama do jornal e hora certa em fonte/radio/
python radio.py boletim [--rss URL] [--saida pasta]
                                  (no GitHub, a cada atualização do site) monta o jornal com as matérias
                                  de dados/noticias.json e grava publico/radio/boletim.mp3 e boletim.json

Músicas: Kevin MacLeod (incompetech.com), licença CC BY 4.0, crédito no player.
Vinhetas: música "Cantou na Sariema", da própria Sariema Notícias.
Voz: Microsoft Edge (edge-tts)."""
import asyncio, json, re, shutil, subprocess, sys, tempfile, unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

AQUI = Path(__file__).parent
FONTE = AQUI / "fonte" / "radio"
ORIG = AQUI / "radio-fonte"
SR = 44100
VOZ = "pt-BR-AntonioNeural"
TOM = dict(rate="+12%", pitch="+1Hz", volume="+10%")  # explicação: firme e clara (a pessoa achou o tom grave "cansado")
MANCHETE = dict(rate="+18%", pitch="+4Hz", volume="+15%")  # manchete: ritmo e força de rádio jornalística
BR = timezone(timedelta(hours=-3))
SITE = "https://sariema.com.br"


def ffmpeg():
    f = shutil.which("ffmpeg")
    if not f:
        sys.exit("ERRO: falta o ffmpeg")
    return f


def ler(arq, ini=0.0, dur=None):
    """Áudio em float32 estéreo 44,1 kHz."""
    cmd = [ffmpeg(), "-v", "error", "-ss", str(ini), *(["-t", str(dur)] if dur else []), "-i", str(arq), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"]
    b = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(b, np.float32).reshape(-1, 2).copy()


def gravar(x, arq, kbps=96):
    arq = Path(arq)
    arq.parent.mkdir(parents=True, exist_ok=True)
    x = np.tanh(x * 1.1) / 1.1  # segura os picos sem estalo
    cmd = [ffmpeg(), "-v", "error", "-y", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "-", "-c:a", "libmp3lame", "-b:a", f"{kbps}k", str(arq)]
    subprocess.run(cmd, input=x.astype(np.float32).tobytes(), check=True)
    return round(len(x) / SR, 2)


def rms_db(x):
    blocos = [x[i:i + SR // 2] for i in range(0, len(x) - SR // 2, SR // 2)] or [x]
    r = np.array([np.sqrt(np.mean(b ** 2)) for b in blocos])
    r = r[r > 10 ** (-50 / 20)]  # ignora os silêncios
    return 20 * np.log10(np.sqrt(np.mean(r ** 2)) + 1e-9) if len(r) else -90


def nivel(x, alvo):
    return x * 10 ** ((alvo - rms_db(x)) / 20)


def rampa(x, ent=0.0, sai=0.0):
    x = x.copy()
    for seg, lado in ((ent, 0), (sai, 1)):
        n = min(int(seg * SR), len(x))
        if n:
            r = np.linspace(0, 1, n)[:, None] ** 1.5
            if lado:
                x[-n:] *= r[::-1]
            else:
                x[:n] *= r
    return x


def aparar(x, limiar=-45):
    a = np.abs(x).max(1)
    ok = np.where(a > 10 ** (limiar / 20))[0]
    return x[ok[0]:ok[-1] + 1] if len(ok) else x


def silencio(seg):
    return np.zeros((int(seg * SR), 2), np.float32)


def slug(t):
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


# ---------- voz ----------
DIG = lambda n: ", ".join("zero um dois três quatro cinco seis sete oito nove".split()[int(c)] for c in n)  # rodovia: dígito por dígito (BR três, cinco, dois)
TROCAS = [
    (r"\bCoromandel\b", "Koromandéu"), (r"\bDER-MG\b", "dê é érre, eme gê"), (r"\bDER\b", "dê é érre"),
    (r"\bDNIT\b", "Dênit"), (r"\bPRF\b", "pê érre éfe"), (r"\bPM\b", "pê eme"), (r"\bMPMG\b", "Ministério Público de Minas"),
    (r"\bEPR\b", "é pê érre"), (r"\bAneel\b", "Aneéu"), (r"\bCemig\b", "Cemíg"), (r"\bCopasa\b", "Copása"), (r"\bBR-?\s?(\d+)", lambda m: "BR " + DIG(m[1])), (r"\bLMG-?\s?(\d+)", lambda m: "éle eme gê " + DIG(m[1])), (r"\bMG-?\s?(\d+)", lambda m: "eme gê " + DIG(m[1])),
    (r"\bkm\b", "quilômetro"), (r"\bn[º°]\s*", "número "), (r"\bR\$\s*([\d.,]+)\s*mi\b", r"\1 milhões de reais"),
    (r"\bSariema\b", "Sariêma"), (r"\bZapCor[oó]\b", "Zapikoró"), (r"\(|\)", ", "), (r"\s*[–—]\s*", ", "), (r"\s+", " "),
]


def falar_texto(t):
    for a, b in TROCAS:
        t = re.sub(a, b, t)
    return t.strip(" ,")


async def _tts(texto, arq, voz, tom):
    import edge_tts
    await edge_tts.Communicate(texto, voz, **tom).save(str(arq))


def voz(texto, tmp, voz_=VOZ, tom=None):
    arq = Path(tmp) / f"v{abs(hash((texto, voz_))) % 10**10}.mp3"
    for tentativa in range(3):
        try:
            asyncio.run(_tts(falar_texto(texto), arq, voz_, tom or TOM))
            break
        except Exception:
            if tentativa == 2:
                raise
    return nivel(aparar(ler(arq)), -16)


def bipes():
    """Sinal de hora certa: três bipes curtos e um longo."""
    t = lambda d: np.arange(int(d * SR)) / SR
    def b(d, f=1000):
        s = 0.35 * np.sin(2 * np.pi * f * t(d)) * np.minimum(1, np.minimum(t(d), d - t(d)) / 0.01)
        return np.repeat(s[:, None], 2, 1).astype(np.float32)
    return np.concatenate([b(0.1), silencio(0.9), b(0.1), silencio(0.9), b(0.1), silencio(0.9), b(0.5, 1250), silencio(0.3)])


# ---------- preparar (uma vez, neste PC) ----------
VINHETAS = {  # cortes do vídeo "Cantou na Sariema" (segundos)
    "abertura": (74.15, 79.05, "As melhores notícias da nossa região, com credibilidade e informação"),
    "assinatura": (101.35, 106.9, "Cantou na Sariema, virou notícia"),
    "assinatura-2": (62.95, 67.7, "Cantou na Sariema, virou notícia"),
    "natal": (69.45, 106.9, "Neste Natal, a informação aproxima pessoas"),
    "natal-longa": (17.3, 68.9, "Neste Natal, a informação aproxima pessoas (com contatos)"),
}


def preparar(so_horas=False):
    FONTE.mkdir(parents=True, exist_ok=True)
    if so_horas:
        meta = json.loads((FONTE / "radio.json").read_text("utf-8"))
        meta["horas"] = horas()
        (FONTE / "radio.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), "utf-8")
        return
    # músicas
    lista = json.loads((ORIG / "musicas.json").read_text("utf-8-sig"))
    musicas = []
    for m in lista:
        x = aparar(ler(ORIG / "originais" / m["arquivo"]))
        x = rampa(nivel(x, -18), 0.05, 1.5)
        nome = slug(m["titulo"]) + ".mp3"
        d = gravar(x, FONTE / "musicas" / nome, 96)
        musicas.append(dict(f="musicas/" + nome, t=m["titulo"], a="Kevin MacLeod", d=d))
        print("música", m["titulo"], d)
    # cama do jornal: trecho de "Presenterator", baixo
    cama = ler(ORIG / "originais" / "Presenterator.mp3", 20, 120)
    gravar(rampa(nivel(cama, -18), 1, 1), FONTE / "cama.mp3", 80)
    # sting entre as notícias (efeitos CC0 do kit, Kenney.nl)
    sfx = AQUI.parent / "motor" / "trilhas" / "sfx"
    a, b = ler(sfx / "whoosh-curto.mp3"), ler(sfx / "pulso.mp3")
    n = max(len(a), len(b) + int(SR * 0.12))
    s = np.zeros((n, 2), np.float32)
    s[: len(a)] += nivel(a, -22)
    s[int(SR * 0.12): int(SR * 0.12) + len(b)] += nivel(b, -20)
    gravar(rampa(s, 0, 0.1), FONTE / "sting.mp3", 96)
    # vinhetas do vídeo, limpas
    vid = ORIG / "video-vinhetas" / "video.mp4"
    vinhetas = {}
    for k, (a, b, txt) in VINHETAS.items():
        x = ler(vid, a, b - a)
        x = rampa(nivel(x, -16), 0.08, 0.9 if k != "abertura" else 0.35)
        d = gravar(x, FONTE / "vinhetas" / f"{k}.mp3", 128)
        vinhetas[k] = dict(f=f"vinhetas/{k}.mp3", d=d, t=txt)
        print("vinheta", k, d)
    meta = dict(musicas=musicas, vinhetas=vinhetas, horas=horas(),
                credito='Músicas: Kevin MacLeod (incompetech.com), licença CC BY 4.0. Vinhetas: "Cantou na Sariema". Voz automática.')
    (FONTE / "radio.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), "utf-8")
    print("pronto:", len(musicas), "músicas,", round(sum(m["d"] for m in musicas) / 60), "min")


def horas():
    """Hora certa (24 trechos): bipes + "São dez horas em Coromandel. Está no ar o Jornal da Sariema!"."""
    with tempfile.TemporaryDirectory() as tmp:
        H = {}
        for h in range(24):
            nome = {0: "É meia-noite", 12: "É meio-dia", 1: "É uma hora"}.get(h) or f"São {h} horas"
            x = np.concatenate([bipes(), voz(f"{nome} em Coromandel!", tmp, tom=MANCHETE), silencio(0.12), voz("Está no ar o Jornal da Sariema!", tmp, tom=MANCHETE), silencio(0.2)])
            H[f"{h:02d}"] = gravar(x, FONTE / "horas" / f"{h:02d}.mp3", 96)
        return H


# ---------- boletim (no GitHub) ----------
def curta_fonte(f):
    f = re.split(r"[;(–—]| - |, e | e apuração", str(f or ""))[0].strip(" .,")
    f = re.sub(r"\s*(publicação oficial|nota oficial).*", "", f, flags=re.I)
    return f if 3 <= len(f) <= 70 else ""


def frases(t, maximo=2):
    p = re.split(r"(?<=[.!?])\s+", str(t or "").strip())
    return " ".join(p[:maximo])


def escolher(noticias, agora):
    def quando(n):
        try:
            return datetime.fromisoformat(n.get("data", "")[:16]).replace(tzinfo=BR)
        except ValueError:
            return datetime(2000, 1, 1, tzinfo=BR)
    L = [n for n in noticias if n.get("titulo") and n.get("status", "publicado") == "publicado" and n.get("editoria") != "publicidade"]
    L.sort(key=quando, reverse=True)
    recentes = [n for n in L if agora - quando(n) < timedelta(hours=36)]
    return (recentes if len(recentes) >= 3 else L)[:5]


def cidade_de(n):
    c = n.get("cidades")
    if isinstance(c, str):
        c = re.findall(r"'([^']+)'", c) or [c]
    return (c or [""])[0]


def boletim(saida, rss=None):
    agora = datetime.now(BR)
    if rss:
        import urllib.request
        x = urllib.request.urlopen(rss, timeout=30).read().decode("utf-8")
        itens = re.findall(r"<item>(.*?)</item>", x, re.S)
        tira = lambda t, s: html_texto((re.search(f"<{t}>(.*?)</{t}>", s, re.S) or [None, ""])[1])
        noticias = [dict(titulo=tira("title", i), linha=tira("description", i), link=tira("link", i),
                         data=datetime.strptime(tira("pubDate", i)[5:25], "%d %b %Y %H:%M:%S").replace(tzinfo=timezone.utc).astimezone(BR).isoformat()[:16]) for i in itens]
    else:
        noticias = json.loads((AQUI / "dados" / "noticias.json").read_text("utf-8"))
    sel = escolher(noticias, agora)
    if not sel:
        sys.exit("ERRO: nenhuma matéria para o jornal")
    with tempfile.TemporaryDirectory() as tmp:
        partes, manchetes = [], []
        partes.append(("voz", voz("Estas são as principais notícias de Coromandel, do Alto Paranaíba, do Triângulo e do Noroeste de Minas.", tmp)))
        for i, n in enumerate(sel):
            cid = cidade_de(n)
            t = n["titulo"].rstrip(".")
            texto = f"{cid}. {t}." if cid and cid.lower() not in t.lower() else f"{t}."
            corpo = frases(n.get("linha"), 2)
            fonte = curta_fonte(n.get("fonte"))
            partes.append(("sting", None))
            partes.append(("voz", voz(texto, tmp, tom=MANCHETE)))
            if corpo:
                partes.append(("pausa", 0.25))
                partes.append(("voz", voz(corpo, tmp)))
            if fonte and fonte.lower() not in ("sariema notícias", "redação sariema notícias"):
                partes.append(("pausa", 0.2))
                partes.append(("voz", voz(f"Fonte: {fonte}.", tmp)))
            link = n.get("link") or f"{SITE}/noticia/{n.get('slug', '')}/"
            manchetes.append(dict(t=n["titulo"], u=link, c=cid))
        partes.append(("sting", None))
        partes.append(("voz", voz("A matéria completa de cada notícia está em sariema ponto com ponto bê érre. Viu alguma coisa acontecendo na sua cidade? Mande para a Sariema pelo WhatsApp: trinta e quatro... nove... vinte, zero quatro... trinta e sete, dezessete.", tmp)))
        partes.append(("pausa", 0.3))
        partes.append(("voz", voz("Você ouviu o Jornal da Sariema. Daqui a uma hora, tem mais.", tmp)))
    # mixagem: vinheta de abertura, voz sobre a cama baixa, sting entre as notícias, assinatura no fim
    sting = rampa(nivel(aparar(ler(AQUI / "fonte" / "radio" / "sting.mp3")), -20), 0, 0.15) if (AQUI / "fonte" / "radio" / "sting.mp3").exists() else silencio(0.4)
    abertura = ler(FONTE / "vinhetas" / "abertura.mp3")
    fala = []
    for tipo, v in partes:
        fala.append(v if tipo == "voz" else sting if tipo == "sting" else silencio(v))
        if tipo == "voz":
            fala.append(silencio(0.18))
    fala = np.concatenate(fala)
    cama = ler(FONTE / "cama.mp3")
    reps = int(np.ceil((len(fala) + SR * 3) / len(cama)))
    cama = np.concatenate([cama] * reps)[: len(fala) + SR * 3]
    env = np.convolve((np.abs(np.pad(fala, ((0, SR * 3), (0, 0)))).max(1) > 0.02).astype(float), np.ones(int(SR * 0.3)) / (SR * 0.3), "same")
    cama = rampa(cama * (0.4 - 0.22 * np.clip(env * 3, 0, 1))[:, None], 1.2, 2.5)  # a música abaixa quando a voz entra
    miolo = cama.copy()
    miolo[: len(fala)] += fala
    assinatura = ler(FONTE / "vinhetas" / "assinatura.mp3")
    # a abertura cruza com o começo da cama
    total = np.concatenate([abertura[: -int(SR * 0.3)], np.zeros((int(SR * 0.3), 2), np.float32)])
    total[-int(SR * 0.3):] += abertura[-int(SR * 0.3):]
    x = np.concatenate([total, miolo[: -int(SR * 1.5)]])
    fim = np.concatenate([miolo[-int(SR * 1.5):], np.zeros((len(assinatura) - int(SR * 1.5), 2), np.float32)]) if len(assinatura) > SR * 1.5 else miolo[-int(SR * 1.5):]
    fim[: len(assinatura)] += assinatura
    x = np.concatenate([x, fim])
    saida = Path(saida)
    d = gravar(x, saida / "boletim.mp3", 96)
    (saida / "boletim.json").write_text(json.dumps(dict(d=d, gerado=agora.isoformat(timespec="minutes"), manchetes=manchetes), ensure_ascii=False), "utf-8")
    print("jornal:", d, "s,", len(manchetes), "notícias")


def html_texto(t):
    import html
    t = re.sub(r"<!\[CDATA\[(.*?)\]\]>", r"\1", t, flags=re.S)
    return html.unescape(re.sub(r"<[^>]+>", " ", t)).strip()


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["preparar"]:
        preparar("--so-horas" in a)
    elif a[:1] == ["boletim"]:
        boletim(a[a.index("--saida") + 1] if "--saida" in a else AQUI / "publico" / "radio", a[a.index("--rss") + 1] if "--rss" in a else None)
    else:
        print(__doc__)
