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
VOZ2 = "pt-BR-ThalitaMultilingualNeural"  # dupla de locutores: alternar deixa menos robótico
TOM = dict(rate="+12%", pitch="+1Hz", volume="+10%")  # explicação: firme e clara (a pessoa achou o tom grave "cansado")
HORA_TOM = dict(rate="+14%", pitch="-6Hz", volume="+20%")  # hora certa: voz mais grave e com peso, mas animada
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


def gravar(x, arq, kbps=96, mono=False):
    arq = Path(arq)
    arq.parent.mkdir(parents=True, exist_ok=True)
    x = np.tanh(x * 1.1) / 1.1  # segura os picos sem estalo
    cmd = [ffmpeg(), "-v", "error", "-y", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "-", *(["-ac", "1", "-ar", "22050"] if mono else []), "-c:a", "libmp3lame", "-b:a", f"{kbps}k", str(arq)]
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
DIG = lambda n: " ".join("zero um dois três quatro cinco seis sete oito nove".split()[int(c)] for c in n)  # rodovia: dígito por dígito, de uma vez só (BR três cinco dois), sem pausa entre os números
TROCAS = [
    (r"\bCoromandel\b", "Koromandéu"), (r"\bDER-MG\b", "dê é érre, eme gê"), (r"\bDER\b", "dê é érre"),
    (r"\bDNIT\b", "Denít"), (r"\bPRF\b", "pê érre éfe"), (r"\bPM\b", "pê eme"), (r"\bMPMG\b", "Ministério Público de Minas"),
    (r"\bEPR\b", "é pê érre"), (r"\bAneel\b", "Aneéu"), (r"\bCemig\b", "Cemíg"), (r"\bCopasa\b", "Copása"), (r"\bBR-?\s?(\d+)", lambda m: "BR " + DIG(m[1])), (r"\bLMG-?\s?(\d+)", lambda m: "éle eme gê " + DIG(m[1])), (r"\bMG-?\s?(\d+)", lambda m: "eme gê " + DIG(m[1])),
    (r"\bkm/h\b", "quilômetros por hora"), (r"\bkm\b", "quilômetro"), (r"\bn[º°]\s*", "número "), (r"\bR\$\s*([\d.,]+)\s*mi\b", r"\1 milhões de reais"),
    (r"\bR\$\s*([\d.,]*\d)\s*mil\b", r"\1 mil reais"), (r"\bR\$\s*([\d.,]*\d)\s*(milhões|milhão|bilhões|bilhão)\b", r"\1 \2 de reais"),
    (r"\bR\$\s*([\d.]+),00\b", r"\1 reais"), (r"\bR\$\s*([\d.,]*\d)", r"\1 reais"), (r"(\d)\s*%", r"\1 por cento"), (r"\b(\d{1,2})h(\d{2})\b", r"\1 e \2"), (r"\b(\d{1,2})h\b", r"\1 horas"),
    (r"(?:www\.)?sariema\.com\.br", "www.sariêma.com.br"), (r"\bSariema\b", "Sariêma"), (r"\bZapCor[oó]\b", "Zapikoró"), (r"\(|\)", ", "), (r"\s*[–—]\s*", ", "), (r"\s+", " "),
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
        meta["relogio"], meta["chamadas"] = relogio(), chamadas()
        gravar(np.concatenate([sariema(), bipes()]), FONTE / "bipes.mp3", 96)
        meta["bipes"] = dict(f="bipes.mp3", d=round(len(sariema()) / SR + len(bipes()) / SR, 2))
        for k in ("horas", "meias"):
            meta.pop(k, None)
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
    # sting entre as notícias: whoosh do kit (CC0, Kenney.nl) + grito curto da sariema (Zyoute, CC BY-SA 4.0)
    sfx = AQUI.parent / "motor" / "trilhas" / "sfx"
    a, g = ler(sfx / "whoosh-curto.mp3"), aparar(ler(AQUI / "fonte" / "som" / "grito.mp3"))[: int(SR * 0.9)]
    n = max(len(a), len(g) + int(SR * 0.08))
    s = np.zeros((n, 2), np.float32)
    s[: len(a)] += nivel(a, -22)
    s[int(SR * 0.08): int(SR * 0.08) + len(g)] += rampa(nivel(g, -21), 0.01, 0.25)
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
    gravar(np.concatenate([sariema(), bipes()]), FONTE / "bipes.mp3", 96)
    meta = dict(musicas=musicas, vinhetas=vinhetas, relogio=relogio(), chamadas=chamadas(), bipes=dict(f="bipes.mp3", d=round(len(sariema()) / SR + len(bipes()) / SR, 2)),
                credito='Músicas: Kevin MacLeod (incompetech.com), licença CC BY 4.0. Canto da sariema: gravação de Zyoute (Wikimedia Commons), CC BY-SA 4.0. Vinhetas: "Cantou na Sariema". Locução automática.')
    (FONTE / "radio.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), "utf-8")
    print("pronto:", len(musicas), "músicas,", round(sum(m["d"] for m in musicas) / 60), "min")


HORA = {0: "meia-noite", 1: "uma", 2: "duas", 12: "meio-dia", 21: "vinte e uma", 22: "vinte e duas"}
saudacao = lambda h: "Bom dia" if 5 <= h < 12 else "Boa tarde" if 12 <= h < 18 else "Boa noite"


def sariema(seg=1.3):
    return rampa(nivel(aparar(ler(AQUI / "fonte" / "som" / "chamado.mp3"))[: int(SR * seg)], -19), 0.01, 0.3)


def horas():
    """Hora certa da hora cheia (24 trechos): sariema + bipes + "Bom dia! São dez horas em Coromandel! Está no ar o Jornal da Sariema!"."""
    with tempfile.TemporaryDirectory() as tmp:
        H = {}
        for h in range(24):
            nome = "É " + HORA[h] if h in (0, 12) else "É uma hora" if h == 1 else f"São {HORA.get(h, h)} horas"
            x = np.concatenate([sariema(), bipes(), voz(f"{saudacao(h)}! {nome} em Coromandel!", tmp, tom=MANCHETE), silencio(0.1), voz("Está no ar o Jornal da Sariema!", tmp, VOZ2, MANCHETE), silencio(0.2)])
            H[f"{h:02d}"] = gravar(x, FONTE / "horas" / f"{h:02d}.mp3", 96)
        return H


def meias():
    """Hora certa da meia hora: "Dez e meia em Coromandel! Você está ouvindo a Rádio Sariema."."""
    with tempfile.TemporaryDirectory() as tmp:
        M = {}
        for h in range(24):
            nome = {0: "Meia-noite e meia", 12: "Meio-dia e meia"}.get(h) or f"{str(HORA.get(h, h)).capitalize()} e meia"
            v = (VOZ, VOZ2)[h % 2]
            x = np.concatenate([sariema(1.0), voz(f"{nome} em Coromandel!", tmp, v, MANCHETE), silencio(0.08), voz("Você está ouvindo a Rádio Sariema.", tmp, v), silencio(0.25)])
            M[f"{h:02d}"] = gravar(x, FONTE / "meias" / f"{h:02d}.mp3", 96)
        return M


def hora_falada(h, m):
    H = {0: "Meia-noite", 12: "Meio-dia"}.get(h) or str(HORA.get(h, h)).capitalize()
    if m == 0:
        return f"{H} em ponto" if h in (0, 12) else f"{H} {'hora' if h == 1 else 'horas'} em ponto"
    return f"{H} e um minuto" if m == 1 else f"{H} e {m}"


async def _lote(itens, voz_, tom, n=8):
    import edge_tts
    sem = asyncio.Semaphore(n)
    async def um(txt, arq):
        async with sem:
            for k in range(4):
                try:
                    return await edge_tts.Communicate(falar_texto(txt), voz_, **tom).save(str(arq))
                except Exception:
                    await asyncio.sleep(1 + k)
            raise RuntimeError("voz falhou: " + txt)
    await asyncio.gather(*(um(t, a) for t, a in itens))


def relogio():
    """Hora certa de cada minuto do dia: 24 arquivos (um por hora) com 60 falas e silêncio entre elas.
    O player toca o trecho do minuto certo. Ex.: "Em Coromandel... dez e vinte e sete!" (voz grave, pra cima, estilo radiojornal)."""
    R = {}
    with tempfile.TemporaryDirectory() as tmp:
        for h in range(24):
            itens = [(f"Em Coromandel... {hora_falada(h, m)[0].lower() + hora_falada(h, m)[1:]}!", Path(tmp) / f"{h}-{m}.mp3") for m in range(60)]
            asyncio.run(_lote(itens, VOZ, HORA_TOM))
            pedacos, marcas, t = [], [], 0.0
            for _, arq in itens:
                x = nivel(aparar(ler(arq)), -16)
                marcas.append([round(t, 2), round(len(x) / SR, 2)])
                pedacos += [x, silencio(0.8)]
                t += len(x) / SR + 0.8
            gravar(np.concatenate(pedacos), FONTE / "relogio" / f"{h:02d}.mp3", 32, mono=True)
            R[f"{h:02d}"] = marcas
            print("relógio", h)
    return R


CHAMADAS = [
    "Siga a Sariema Notícias no Instagram: arroba sariema notícias! É lá que as notícias de Coromandel e da região chegam primeiro.",
    "Curta a página da Sariema Notícias no Facebook, e compartilhe com quem é daqui. Notícia boa é notícia que corre!",
    "Viu alguma coisa acontecendo na sua cidade? Grava, fotografa e manda pelo WhatsApp da Sariema: trinta e quatro, nove vinte zero quatro, trinta e sete dezessete!",
    "Notícia de Coromandel e região, a qualquer hora: www.sariema.com.br. Entra lá e baixa o nosso aplicativo!",
    "Quer anunciar a sua empresa para toda a região? Fale com a Sariema Notícias: www.sariema.com.br, na página Anuncie.",
]


def chamadas():
    """Chamadas da casa: sariema + voz sobre a cama + assinatura "Cantou na Sariema, virou notícia"."""
    cama, ass = ler(FONTE / "cama.mp3"), ler(FONTE / "vinhetas" / "assinatura.mp3")
    C = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, txt in enumerate(CHAMADAS):
            fala = np.concatenate([silencio(0.5), voz(txt, tmp, (VOZ2, VOZ)[i % 2], MANCHETE), silencio(0.3)])
            fundo = rampa(cama[int(SR * 30 * i) % len(cama):][: len(fala)] * 0.22, 0.3, 0.6)
            if len(fundo) < len(fala):
                fundo = np.pad(fundo, ((0, len(fala) - len(fundo)), (0, 0)))
            x = np.concatenate([sariema(1.0), fala + fundo, ass])
            d = gravar(x, FONTE / "chamadas" / f"{i + 1}.mp3", 96)
            C.append(dict(f=f"chamadas/{i + 1}.mp3", d=d, t="Sariema Notícias", a=txt.split(":")[0].split("!")[0]))
        return C


# Comerciais "Anuncie na Sariema": um para cada cidade-polo. Coromandel entra com mais frequência (ver radio.js).
CIDADES_COMERCIAL = ["Coromandel", "Patos de Minas", "Patrocínio", "Monte Carmelo", "Abadia dos Dourados", "Guarda-Mor",
                     "Lagoa Formosa", "Carmo do Paranaíba", "Presidente Olegário", "Uberlândia", "Uberaba", "Araxá", "Paracatu", "Unaí"]
FONE = "trinta e quatro, nove vinte zero quatro, trinta e sete dezessete"


def comerciais():
    """Vinheta comercial por cidade: sariema + dupla de locutores sobre a cama + assinatura."""
    cama, ass = ler(FONTE / "cama.mp3"), ler(FONTE / "vinhetas" / "assinatura.mp3")
    C = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, cid in enumerate(CIDADES_COMERCIAL):
            A, B = (VOZ, VOZ2) if i % 2 == 0 else (VOZ2, VOZ)
            casa = cid == "Coromandel"
            f1 = (f"Você que tem comércio em {cid}: coloque a sua marca na Sariema Notícias!" if not casa else
                  "Coromandel, a Sariema é daqui! Coloque a sua marca no portal que mais fala da nossa cidade!")
            f2 = f"Anúncio no portal www.sariema.com.br, na rádio e nas redes sociais, falando com {cid} e com toda a região."
            f3 = f"Chama no WhatsApp comercial: {FONE}. Sariema Notícias: anuncie aqui!"
            fala = np.concatenate([silencio(0.4), voz(f1, tmp, A, MANCHETE), silencio(0.08), voz(f2, tmp, B), silencio(0.08), voz(f3, tmp, A, MANCHETE), silencio(0.3)])
            fundo = rampa(np.resize(cama[int(SR * 20 * i) % len(cama):], (len(fala), 2)) * 0.22, 0.3, 0.6)
            x = np.concatenate([sariema(1.0), fala + fundo, ass])
            nome = slug(cid)
            d = gravar(x, FONTE / "comerciais" / f"{nome}.mp3", 96)
            C.append(dict(f=f"comerciais/{nome}.mp3", d=d, t="Anuncie na Sariema", a=cid))
            print("comercial", cid, d)
    return C


# ---------- informação local para cada ouvinte (no GitHub, de hora em hora) ----------
def centros():
    """Centro aproximado (lat, lon) de cada cidade do mapa, pela malha do IBGE."""
    nomes = set(json.loads((AQUI / "dados" / "mapa.json").read_text("utf-8")))
    ids = {str(m["id"]): m["nome"] for m in json.loads((AQUI / "dados" / "mun31.json").read_text("utf-8")) if m["nome"] in nomes}
    C = {}
    for f in json.loads((AQUI / "dados" / "malha31.json").read_text("utf-8"))["features"]:
        nome = ids.get(f["properties"].get("codarea"))
        if not nome:
            continue
        g = f["geometry"]
        anel = g["coordinates"][0] if g["type"] == "Polygon" else max((p[0] for p in g["coordinates"]), key=len)
        C[nome] = (round(sum(y for _, y in anel) / len(anel), 3), round(sum(x for x, _ in anel) / len(anel), 3))
    return C


def locais(saida):
    """Para cada cidade do mapa: "Você tá no Sariema Notícias! Agora faz 27 graus em Patos de Minas."
    O player escolhe a cidade de quem está ouvindo e toca logo depois da hora certa."""
    C = centros()
    nomes = sorted(C)
    T = {}
    for i in range(0, len(nomes), 40):
        parte = nomes[i:i + 40]
        la = ",".join(str(C[n][0]) for n in parte); lo = ",".join(str(C[n][1]) for n in parte)
        r = baixar_json(f"https://api.open-meteo.com/v1/forecast?latitude={la}&longitude={lo}&current=temperature_2m,precipitation&daily=precipitation_probability_max&timezone=America%2FSao_Paulo&forecast_days=1", 40)
        for n, x in zip(parte, r if isinstance(r, list) else [r]):
            T[n] = (round(x["current"]["temperature_2m"]), x["current"].get("precipitation") or 0, x["daily"]["precipitation_probability_max"][0] or 0)
    saida = Path(saida) / "local"
    saida.mkdir(parents=True, exist_ok=True)
    itens, frases_ = [], {}
    for k, n in enumerate(nomes):
        if n not in T:
            continue
        t, agora_chove, chance = T[n]
        extra = " E tá chovendo por aí, viu? Cuidado!" if agora_chove > 0.2 else " Com chance de chuva hoje." if chance >= 60 else ""
        txt = f"Você tá no Sariema Notícias! Agora faz {t} graus em {n}.{extra}"
        frases_[n] = txt
        itens.append((txt, saida / (slug(n) + ".mp3")))
    if not itens:
        raise SystemExit("ERRO: sem temperatura")
    for voz_, grupo in ((VOZ, itens[0::2]), (VOZ2, itens[1::2])):
        asyncio.run(_lote(grupo, voz_, MANCHETE))
    out = {}
    for txt, arq in itens:
        x = nivel(aparar(ler(arq)), -16)
        d = gravar(np.concatenate([silencio(0.1), x, silencio(0.15)]), arq, 64, mono=True)
        n = next(c for c in nomes if slug(c) + ".mp3" == arq.name)
        out[slug(n)] = dict(c=n, la=C[n][0], lo=C[n][1], f="local/" + arq.name, d=d)
    (saida / "local.json").write_text(json.dumps(dict(gerado=datetime.now(BR).isoformat(timespec="minutes"), cidades=out), ensure_ascii=False), "utf-8")
    print("informação local:", len(out), "cidades")


# ---------- músicas novas (no GitHub) ----------
NOVAS = AQUI / "radio-novas"
MINIMO_PARA_TIRAR_INSTRUMENTAIS = 12


# Masterização de rádio para cada arquivo que entra: corta o grave que só embola, dá corpo ao grave,
# brilho e presença na voz, compressão suave, volume padronizado (-14 LUFS) e limitador para não estourar.
MASTER = ("highpass=f=32,equalizer=f=90:t=q:w=1.0:g=1.5,equalizer=f=300:t=q:w=1.2:g=-1.5,"
          "equalizer=f=3200:t=q:w=1.4:g=1.8,equalizer=f=11000:t=h:w=3000:g=2,"
          "acompressor=threshold=-20dB:ratio=2.5:attack=15:release=220:makeup=2,"
          "loudnorm=I=-14:TP=-1.2:LRA=8,alimiter=limit=0.9:level=disabled")


def masterizar(arq):
    """Áudio tratado (equalização, compressão, volume padrão), em float32 estéreo 44,1 kHz."""
    cmd = [ffmpeg(), "-v", "error", "-i", str(arq), "-af", MASTER, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"]
    b = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(b, np.float32).reshape(-1, 2).copy()


AUDIO = (".mp3", ".m4a", ".ogg", ".wav", ".flac", ".aac", ".opus")


def _importar(pasta, destino, kbps=160):
    """Masteriza os arquivos de uma pasta de entrada e devolve [(nome do arquivo sem extensão, caminho relativo, duração)]."""
    out = []
    for arq in sorted(pasta.glob("*")):
        if arq.suffix.lower() not in AUDIO:
            continue
        nome = arq.stem.replace("_", " ").strip()
        try:
            x = rampa(aparar(masterizar(arq)), 0.03, 0.8)
        except Exception as e:
            print("não consegui ler", arq.name, e)
            continue
        f = f"{destino}/{slug(nome)}.mp3"
        d = gravar(x, FONTE / f, kbps)
        arq.unlink()
        out.append((nome, f, d))
        print(destino, nome, d, "s")
    return out


def importar_musicas():
    """Coloca na programação o que foi subido em radio-novas/ (pelo Painel da Rádio ou pelo GitHub):
    radio-novas/*.mp3 = músicas ("Artista - Título.mp3"); radio-novas/propagandas/ = anúncios ("Anunciante.mp3");
    radio-novas/vinhetas/ = vinhetas próprias. As instrumentais antigas saem quando houver 12 músicas novas."""
    meta = json.loads((FONTE / "radio.json").read_text("utf-8"))
    musicas = meta.get("musicas", [])
    for nome, f, d in _importar(NOVAS, "musicas"):
        artista, titulo = (x.strip() for x in nome.split(" - ", 1)) if " - " in nome else ("", nome)
        musicas = [m for m in musicas if m["f"] != f] + [dict(f=f, t=titulo, a=artista or "Rádio Sariema", d=d, nova=True)]
    for nome, f, d in _importar(NOVAS / "propagandas", "propagandas", 128):
        meta["propagandas"] = [x for x in meta.get("propagandas", []) if x["f"] != f] + [dict(f=f, t="Publicidade", a=nome, d=d)]
    for nome, f, d in _importar(NOVAS / "vinhetas", "extras", 128):
        meta["extras"] = [x for x in meta.get("extras", []) if x["f"] != f] + [dict(f=f, t="Rádio Sariema", a=nome, d=d)]
    novas = [m for m in musicas if m.get("a") != "Kevin MacLeod"]
    if len(novas) >= MINIMO_PARA_TIRAR_INSTRUMENTAIS and len(novas) < len(musicas):
        for m in musicas:
            if m.get("a") == "Kevin MacLeod":
                (FONTE / m["f"]).unlink(missing_ok=True)
        musicas = novas
        meta["credito"] = re.sub(r"Músicas: Kevin MacLeod[^.]*\. ", "", meta.get("credito", ""))
        print("instrumentais retiradas")
    meta["musicas"] = musicas
    (FONTE / "radio.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), "utf-8")
    print(len(musicas), "músicas,", len(meta.get("propagandas", [])), "propagandas,", len(meta.get("extras", [])), "vinhetas próprias")


# ---------- boletim (no GitHub) ----------
def curta_fonte(f):
    f = re.split(r"[;(–—]| - |, e | e apuração", str(f or ""))[0].strip(" .,")
    f = re.sub(r"\s*(publicação oficial|nota oficial).*", "", f, flags=re.I)
    return f if 3 <= len(f) <= 70 else ""


def frases(t, maximo=2):
    p = re.split(r"(?<=[.!?])\s+", str(t or "").strip())
    return " ".join(p[:maximo])


def escolher(noticias, agora, total=8):
    def quando(n):
        try:
            return datetime.fromisoformat(n.get("data", "")[:16]).replace(tzinfo=BR)
        except ValueError:
            return datetime(2000, 1, 1, tzinfo=BR)
    L = [n for n in noticias if n.get("titulo") and n.get("status", "publicado") == "publicado" and n.get("editoria") != "publicidade"]
    L.sort(key=quando, reverse=True)
    recentes = [n for n in L if agora - quando(n) < timedelta(hours=36)]
    base = recentes if len(recentes) >= 3 else L
    coro = [n for n in L if "Coromandel" in cidades_de(n) and agora - quando(n) < timedelta(days=4)][:3]  # Coromandel abre o jornal
    return coro + [n for n in base if n not in coro][: total - len(coro)]


def quando_(n):
    try:
        return datetime.fromisoformat(str(n.get("data", ""))[:16]).replace(tzinfo=BR)
    except ValueError:
        return datetime(2000, 1, 1, tzinfo=BR)


def cidades_de(n):
    c = n.get("cidades")
    if isinstance(c, str):
        c = re.findall(r"'([^']+)'", c) or [c]
    return list(c or [])


def cidade_de(n):
    c = cidades_de(n)
    return "Coromandel" if "Coromandel" in c else (c or [""])[0]


def resumo(n, limite=620):
    """Coromandel: linha fina + começo da matéria, até uns 40 segundos, cortado no fim de uma frase."""
    ps = [v for k, v in n.get("corpo") or [] if k == "p" and len(v) > 40]
    txt, out = " ".join([str(n.get("linha") or "")] + ps[:4]), ""
    for fr in re.split(r"(?<=[.!?])\s+", txt):
        if len(out) + len(fr) > limite:
            break
        out += fr + " "
    return out.strip() or frases(n.get("linha"), 2)


SIGLAS = [(r"\bDER(?:-MG)?\b", "Departamento de Estradas de Rodagem", "DER"),
          (r"\bDNIT\b", "Departamento Nacional de Infraestrutura de Transportes", "DNIT")]
HIST_URL = SITE + "/radio/historico.json"


def siglas_extenso(t, ditas):
    """Na primeira vez no jornal, a sigla vai com o nome completo ("do Departamento ..., o DER,"); depois, só a sigla."""
    for padrao, nome, sigla in SIGLAS:
        if sigla not in ditas and re.search(padrao, t):
            t = re.sub(padrao, f"{nome}, o {sigla},", t, count=1)
            t = re.sub(r",\s*([.,;:!?])", r"\1", t)
            ditas.add(sigla)
    return t


def chave(n):
    return n.get("slug") or n.get("link") or slug(n.get("titulo", ""))


def baixar_json(u, timeout=20):
    import urllib.request
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (Sariema Noticias radio)", "Accept": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8"))


def ler_historico(saida):
    """Notícias que já foram ao ar (fica no site, em radio/historico.json)."""
    try:
        return baixar_json(HIST_URL)
    except Exception:
        f = Path(saida) / "historico.json"
        return json.loads(f.read_text("utf-8")) if f.exists() else {}


def reais(v):
    v = float(v or 0)
    if v >= 1e6:
        m = round(v / 1e6, 1)
        return f"{m:.1f}".replace(".", ",").replace(",0", "") + (" milhão" if m < 2 else " milhões") + " de reais"
    return f"{int(round(v)):,}".replace(",", ".") + " reais"


def mega_sena(hist, agora):
    """Resultado da Mega-Sena: entra no máximo três vezes por concurso, até dois dias depois do sorteio."""
    try:
        r = baixar_json("https://servicebus2.caixa.gov.br/portaldeloterias/api/megasena/")
        num, dez = r.get("numero"), [str(int(d)) for d in r.get("listaDezenas") or []]
        data = datetime.strptime(r.get("dataApuracao", ""), "%d/%m/%Y").replace(tzinfo=BR)
    except Exception as e:
        print("mega-sena indisponível:", e)
        return []
    vezes = hist.setdefault("mega", {}).get(str(num), 0)
    if not dez or vezes >= 3 or agora - data > timedelta(days=2):
        return []
    hist["mega"] = {str(num): vezes + 1}
    fim = (f"Ninguém acertou as seis dezenas, e o prêmio acumulou: a estimativa para o próximo sorteio é de {reais(r.get('valorEstimadoProximoConcurso'))}."
           if r.get("acumulado") else "Teve ganhador nas seis dezenas! Confira o seu bilhete.")
    return [("A", f"Deu na sorte! Os números da Mega-Sena, concurso {num}."), ("B", "Anota aí: " + ", ".join(dez[:-1]) + " e " + dez[-1] + "."), ("A", fim)]


# Coromandel primeiro, depois os vizinhos do Alto Paranaíba e um giro pelo Triângulo e pelo Noroeste
CIDADES_TEMPO = [("Coromandel", -18.47, -47.20), ("Patos de Minas", -18.58, -46.52), ("Patrocínio", -18.94, -46.99),
                 ("Uberlândia", -18.92, -48.28), ("Paracatu", -17.22, -46.87)]


def chuva_txt(ch):
    return "com boa chance de chuva" if ch >= 60 else "com possibilidade de pancadas de chuva" if ch >= 30 else "sem previsão de chuva forte"


def tempo(hist, agora, forcar=False):
    """Previsão do tempo de Coromandel e da região: no máximo a cada três horas (ou quando não há notícia nova)."""
    ult = hist.get("tempo")
    if not forcar and ult and agora - datetime.fromisoformat(ult) < timedelta(hours=3):
        return []
    try:
        la = ",".join(str(c[1]) for c in CIDADES_TEMPO); lo = ",".join(str(c[2]) for c in CIDADES_TEMPO)
        r = baixar_json(f"https://api.open-meteo.com/v1/forecast?latitude={la}&longitude={lo}&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max&timezone=America%2FSao_Paulo&forecast_days=2")
        r = r if isinstance(r, list) else [r]
        i = 1 if agora.hour >= 18 else 0
        P = [(c[0], round(x["daily"]["temperature_2m_min"][i]), round(x["daily"]["temperature_2m_max"][i]), x["daily"]["precipitation_probability_max"][i] or 0) for c, x in zip(CIDADES_TEMPO, r)]
    except Exception as e:
        print("tempo indisponível:", e)
        return []
    hist["tempo"] = agora.isoformat(timespec="minutes")
    dia = "amanhã" if i else "hoje"
    (_, mn, mx, ch), viz = P[0], P[1:]
    fala = [("A", f"E a previsão do tempo pra {dia} em Coromandel..."),
            ("B", f"A mínima fica em {mn} graus e a máxima chega a {mx}, {chuva_txt(ch)}." + (" Então não esquece o guarda-chuva!" if ch >= 60 else ""))]
    giro = "; ".join(f"em {c}, máxima de {x} graus, {chuva_txt(h)}" for c, _, x, h in viz)
    fala.append(("A", f"Na região: {giro}."))
    return fala


GANCHO = ["Agora, em {c}.", "Em {c}.", "De {c}.", "Lá em {c}.", "Atenção, {c}."]


def jornal(sel, tmp, completo=True, troca=False, servico=()):
    """Monta a fala do jornal. completo: resumo das de Coromandel; troca: inverte os locutores; servico: tempo e loteria.
    A fonte não é dita no ar: quem quiser, vê a matéria completa no site."""
    A, B = (VOZ2, VOZ) if troca else (VOZ, VOZ2)
    partes, ditas = [], set()
    tem_coro = any(cidade_de(n) == "Coromandel" for n in sel)
    partes.append(("voz", voz("Essas são as últimas notícias do Sariema Notícias!", tmp, A, MANCHETE)))
    partes.append(("voz", voz("Aqui você confere tudo o que tá rolando, pra você ficar bem antenado." + (" E a gente começa por Coromandel!" if tem_coro else ""), tmp, B)))
    if not sel:
        partes.append(("voz", voz("Nesta hora, sem novidade nas manchetes. Mas fica ligado, que a qualquer momento tem notícia nova no site.", tmp, B)))
    for i, n in enumerate(sel):
        v = (B, A)[i % 2]
        cid = cidade_de(n)
        t = siglas_extenso(n["titulo"].rstrip("."), ditas)
        coro = cid == "Coromandel"
        gancho = "" if (coro and i == 0) or not cid or cid.lower() in t.lower() else GANCHO[(i + troca) % len(GANCHO)].format(c=cid) + " "
        corpo = siglas_extenso(resumo(n) if coro and completo else frases(n.get("linha"), 2 if completo else 1), ditas)
        if i and not coro and cidade_de(sel[i - 1]) == "Coromandel":
            partes.append(("sting", None))
            partes.append(("voz", voz("E agora, as notícias da região!", tmp, A, MANCHETE)))
        if i == 3 and len(sel) > 5:
            partes.append(("sting", None))
            partes.append(("voz", voz("Você tá ligado no Sariema Notícias...", tmp, A, MANCHETE)))
            partes.append(("voz", voz("...levando música e informação pra você!", tmp, B, MANCHETE)))
        partes.append(("sting", None))
        partes.append(("voz", voz(gancho + t + ("!" if coro else "."), tmp, v, MANCHETE)))
        if corpo:
            partes.append(("pausa", 0.05))
            partes.append(("voz", voz(corpo, tmp, v)))
    if servico:
        partes.append(("sting", None))
        for quem, txt in servico:
            partes.append(("voz", voz(txt, tmp, A if quem == "A" else B)))
    partes.append(("sting", None))
    partes.append(("voz", voz("A matéria completa tá em www.sariema.com.br. Baixa o nosso aplicativo, e siga a Sariema Notícias no Instagram e no Facebook!", tmp, B, MANCHETE)))
    partes.append(("voz", voz("Viu alguma coisa acontecendo na sua cidade? Manda pro WhatsApp da Sariema: trinta e quatro, nove vinte zero quatro, trinta e sete dezessete.", tmp, B)))
    partes.append(("pausa", 0.1))
    partes.append(("voz", voz("Sariema Notícias. Você bem informado, o tempo todo. Daqui a pouco, tem mais!", tmp, A, MANCHETE)))
    return partes


def mixar(partes):
    """Vinheta de abertura, voz sobre a cama (que abaixa quando a voz entra), sting entre as notícias, assinatura no fim."""
    sting = rampa(nivel(aparar(ler(FONTE / "sting.mp3")), -20), 0, 0.15) if (FONTE / "sting.mp3").exists() else silencio(0.4)
    abertura = ler(FONTE / "vinhetas" / "abertura.mp3")
    fala = []
    for tipo, v in partes:
        fala.append(v if tipo == "voz" else sting if tipo == "sting" else silencio(v))
        if tipo == "voz":
            fala.append(silencio(0.07))  # respiro curto: conversa corrida, não leitura
    fala = np.concatenate(fala)
    cama = ler(FONTE / "cama.mp3")
    cama = np.concatenate([cama] * int(np.ceil((len(fala) + SR * 3) / len(cama))))[: len(fala) + SR * 3]
    env = np.convolve((np.abs(np.pad(fala, ((0, SR * 3), (0, 0)))).max(1) > 0.02).astype(float), np.ones(int(SR * 0.3)) / (SR * 0.3), "same")
    cama = rampa(cama * (0.4 - 0.22 * np.clip(env * 3, 0, 1))[:, None], 1.2, 2.5)
    miolo = cama.copy()
    miolo[: len(fala)] += fala
    ass = ler(FONTE / "vinhetas" / "assinatura.mp3")
    c = int(SR * 0.3)
    total = np.concatenate([abertura[:-c], np.zeros((c, 2), np.float32)])
    total[-c:] += abertura[-c:]
    k = int(SR * 1.5)
    fim = np.concatenate([miolo[-k:], np.zeros((max(0, len(ass) - k), 2), np.float32)])
    fim[: len(ass)] += ass
    return np.concatenate([total, miolo[:-k], fim])


def boletim(saida, rss=None):
    """Dois jornais de uns 4 a 5 minutos, que se alternam na grade: o completo (Coromandel com resumo) e o giro."""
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
    saida = Path(saida)
    saida.mkdir(parents=True, exist_ok=True)
    # não repetir: cada jornal novo só traz o que ainda não foi ao ar (o primeiro traz a sequência completa)
    hist = ler_historico(saida)
    ja = set(hist.get("noticias", {}))
    novas = [n for n in noticias if chave(n) not in ja]
    sel = escolher(novas, agora) if novas else []
    sel = [n for n in sel if agora - quando_(n) < timedelta(days=4)] if ja else sel
    resto = [n for n in escolher(novas, agora, 16) if n not in sel and agora - quando_(n) < timedelta(days=4)] if novas else []
    sel2 = resto[:6]
    if not sel2 and len(sel) >= 4:  # pouca notícia nova: divide entre os dois jornais, em vez de repetir
        sel, sel2 = sel[: (len(sel) + 1) // 2], sel[(len(sel) + 1) // 2:]
    serv_a = mega_sena(hist, agora) + tempo(hist, agora, forcar=not sel)
    serv_b = [] if sel2 else tempo(hist, agora - timedelta(hours=3), forcar=True) if not serv_a else serv_a
    for n in sel + sel2:
        hist.setdefault("noticias", {})[chave(n)] = agora.isoformat(timespec="minutes")
    lim = (agora - timedelta(days=5)).isoformat()
    hist["noticias"] = {k: v for k, v in hist.get("noticias", {}).items() if v >= lim}
    out = dict(gerado=agora.isoformat(timespec="minutes"))
    with tempfile.TemporaryDirectory() as tmp:
        for k, s, completo, serv in (("a", sel, True, serv_a), ("b", sel2, False, serv_b)):
            nome = "boletim.mp3" if k == "a" else "boletim2.mp3"
            d = gravar(mixar(jornal(s, tmp, completo, troca=k == "b", servico=serv)), saida / nome, 96)
            out[k] = dict(f=nome, d=d, manchetes=[dict(t=n["titulo"], u=n.get("link") or f"{SITE}/noticia/{n.get('slug', '')}/", c=cidade_de(n)) for n in s])
            print("jornal", k, d, "s,", len(s), "notícias")
    out.update(d=out["a"]["d"], manchetes=out["a"]["manchetes"])
    (saida / "boletim.json").write_text(json.dumps(out, ensure_ascii=False), "utf-8")
    (saida / "historico.json").write_text(json.dumps(hist, ensure_ascii=False), "utf-8")

def html_texto(t):
    import html
    t = re.sub(r"<!\[CDATA\[(.*?)\]\]>", r"\1", t, flags=re.S)
    return html.unescape(re.sub(r"<[^>]+>", " ", t)).strip()


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["preparar"]:
        preparar("--so-horas" in a)
    elif a[:1] == ["chamadas"]:  # regrava as chamadas da casa e os comerciais (roda no GitHub)
        meta = json.loads((FONTE / "radio.json").read_text("utf-8"))
        meta["chamadas"] = chamadas()
        meta["comerciais"] = comerciais()
        (FONTE / "radio.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), "utf-8")
    elif a[:1] == ["relogio"]:  # regrava a hora certa de todos os minutos (roda no GitHub, uns 10 min)
        meta = json.loads((FONTE / "radio.json").read_text("utf-8"))
        meta["relogio"] = relogio()
        (FONTE / "radio.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), "utf-8")
    elif a[:1] == ["locais"]:
        locais(a[a.index("--saida") + 1] if "--saida" in a else AQUI / "publico" / "radio")
    elif a[:1] == ["musicas"]:
        importar_musicas()
    elif a[:1] == ["boletim"]:
        boletim(a[a.index("--saida") + 1] if "--saida" in a else AQUI / "publico" / "radio", a[a.index("--rss") + 1] if "--rss" in a else None)
    else:
        print(__doc__)
