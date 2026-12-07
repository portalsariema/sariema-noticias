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
VOZ2 = "pt-BR-FranciscaNeural"  # dupla de locutores: alternar deixa menos robótico
TOM = dict(rate="+3%", pitch="+2Hz", volume="+10%")  # ritmo de FM adulta (Antena 1, Alpha FM): calmo, sorridente, com credibilidade; pedido de 01/12: "muito corrido"
#  # explicação: firme e clara (a pessoa achou o tom grave "cansado")
MANCHETE = dict(rate="+8%", pitch="+4Hz", volume="+15%")  # manchete com energia, sem correria
#  # manchete: ritmo e força de rádio jornalística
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
DIG = lambda n: " ".join("zero um dois três quatro cinco meia sete oito nove".split()[int(c)] for c in n)  # rodovia: dígito por dígito (BR três, cinco, dois; o 6 é "meia": BR três, meia, cinco)
# pronúncia de rádio (02/12/2026): siglas como as rádios e TVs falam; o que não estiver aqui e for sigla é soletrado e anotado em SIGLAS_NOVAS
SIGLAS = {"SUS": "Sus", "INSS": "i ene esse esse", "IBGE": "i bê gê é", "IPVA": "i pê vê á", "IPTU": "i pê tê u", "ENEM": "Enêm", "SAMU": "Samu", "UPA": "Upa",
    "UBS": "u bê esse", "CAPS": "Cáps", "PMMG": "Polícia Militar de Minas", "PCMG": "Polícia Civil de Minas", "CBMMG": "Corpo de Bombeiros de Minas", "DETRAN": "Detrã",
    "STF": "esse tê éfe", "STJ": "esse tê jota", "TSE": "tê esse é", "TRE": "tê érre é", "TJMG": "Tribunal de Justiça de Minas", "ALMG": "Assembleia de Minas", "MPF": "eme pê éfe",
    "CPI": "cê pê i", "ONG": "ônge", "PIX": "Píks", "CPF": "cê pê éfe", "CNPJ": "cê ene pê jota", "CNH": "cê ene agá", "IML": "i eme éle", "BO": "boletim de ocorrência",
    "UFU": "u éfe u", "UFV": "u éfe vê", "UFTM": "u éfe tê eme", "IFTM": "i éfe tê eme", "UNIPAM": "Unipãm", "CDL": "cê dê éle", "SEBRAE": "Sebrái", "SENAI": "Senái",
    "SENAR": "Senár", "SESC": "Sésqui", "SESI": "Sési", "FIEMG": "Fiêmgui", "FAEMG": "Faêmgui", "IMA": "i eme á", "MAPA": "Ministério da Agricultura", "CONAB": "Conábi",
    "CEPEA": "Cepéia", "ESALQ": "Esálqui", "USP": "u esse pê", "EPAMIG": "Epamígui", "COPASA": "Copása", "CEMIG": "Cemígui", "ANEEL": "Aneéu", "ANP": "a ene pê",
    "CISALP": "Cisálpi", "CISTRI": "Cístri", "CISPAR": "Cispár", "AMAPAR": "Amapár", "AMM": "Associação Mineira de Municípios", "UTI": "u tê i", "OAB": "ó á bê",
    "PL": "pê éle", "PT": "pê tê", "MDB": "eme dê bê", "PSD": "pê esse dê", "PSDB": "pê esse dê bê", "PP": "pê pê", "PSB": "pê esse bê", "PDT": "pê dê tê", "PRD": "pê érre dê",
    "COVID": "Cóvid", "IPCA": "i pê cê á", "PIB": "Píbi", "FGTS": "éfe gê tê esse", "CLT": "cê éle tê", "MEI": "Mêi", "ICMS": "i cê eme esse", "ISS": "i esse esse", "ECA": "Éca",
    "BR": "bê érre", "SP": "São Paulo", "MG": "Minas Gerais", "GO": "Goiás", "DF": "Distrito Federal", "EUA": "Estados Unidos", "ONU": "Onú", "TV": "tê vê", "PC": "Polícia Civil"}
LETRA = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", ["á", "bê", "cê", "dê", "é", "éfe", "gê", "agá", "i", "jota", "cá", "éle", "eme", "ene", "ó", "pê", "quê", "érre", "esse", "tê", "u", "vê", "dáblio", "xis", "ípsilon", "zê"]))
SIGLAS_NOVAS = set()


def _sigla(m):
    w = m[0]
    if w in SIGLAS:
        return SIGLAS[w]
    if w.upper() in SIGLAS and w[:1].isupper():
        return SIGLAS[w.upper()]
    if len(w) <= 5 and w.isupper() and w.isalpha():
        SIGLAS_NOVAS.add(w)
        return " ".join(LETRA.get(c, c) for c in w)
    return w


PRONUNCIA = [
    (r"\b(\d{1,2})h(\d{2})\b", lambda m: f"{int(m[1])} e {m[2]}" if m[2] != "00" else f"{int(m[1])} horas"), (r"\b(\d{1,2})h\b", lambda m: f"{int(m[1])} hora" + ("" if int(m[1]) == 1 else "s")),
    (r"\bkm/h\b", "quilômetros por hora"), (r"(\d)\s*°\s*C\b", r"\1 graus"), (r"(\d)\s*%", r"\1 por cento"), (r"\bR\$\s*([\d.,]+)\s*mil\b", r"\1 mil reais"),
    (r"\bR\$\s*([\d.,]+)\s*bi\b", r"\1 bilhões de reais"), (r"\bAv\.\s", "avenida "), (r"\bDr\.\s", "doutor "), (r"\bDra\.\s", "doutora "), (r"\bSr\.\s", "senhor "),
    (r"\bSra\.\s", "senhora "), (r"\bProf\.\s", "professor "), (r"\bPe\.\s", "padre "), (r"\bLtda\.?", "limitada"), (r"#(\w+)", r"\1"), (r"https?://\S+", ""),
]

TROCAS = [
    (r"\bCoromandel\b", "Koromandéu"), (r"\bDER-MG\b", "dê é érre, eme gê"), (r"\bDER\b", "dê é érre"),
    (r"\bDNIT\b", "Dênite"), (r"\bEMATER\b|\bEmater\b", "Émáter"), (r"sariema\.com\.br", "sariema ponto com ponto bê érre"), (r"-MG\b", " eme gê"), (r"\bPRF\b", "pê érre éfe"), (r"\bPM\b", "pê eme"), (r"\bMPMG\b", "Ministério Público de Minas"),
    (r"\bEPR\b", "é pê érre"), (r"\bAneel\b", "Aneéu"), (r"\bCemig\b", "Cemíg"), (r"\bCopasa\b", "Copása"), (r"\bBR-?\s?(\d+)", lambda m: "BR " + DIG(m[1])), (r"\bLMG-?\s?(\d+)", lambda m: "éle eme gê " + DIG(m[1])), (r"\bMG-?\s?(\d+)", lambda m: "eme gê " + DIG(m[1])),
    (r"\bkm\b", "quilômetro"), (r"\bn[º°]\s*", "número "), (r"\bR\$\s*([\d.,]+)\s*mi\b", r"\1 milhões de reais"),
    (r"\bSariema\b", "Sariêma"), (r"\bZapCor[oó]\b", "Zapikoró"), (r"\(|\)", ", "), (r"\s*[–—]\s*", ", "), (r"\s+", " "),
]


def falar_texto(t):
    for a, b in PRONUNCIA:
        t = re.sub(a, b, t)
    for a, b in TROCAS:  # as trocas da casa (Koromandéu, Dênite, BR três meia cinco...) vêm antes das siglas
        t = re.sub(a, b, t)
    t = re.sub(r"\b[A-ZÁÉÍÓÚÂÊÔÃÕÇ]{2,6}\b|\b(?:Covid|Pix|Enem|Samu|Sebrae|Senai|Cepea|Esalq|Epamig|Cisalp|Cistri)\b", _sigla, t)
    return re.sub(r"\s+", " ", t).strip(" ,")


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


def preparar_musicas():
    """Músicas: niveladas e leves (80 kbps) para não travar no celular. Cada uma leva o crédito do artista."""
    lista = json.loads((ORIG / "musicas.json").read_text("utf-8-sig"))
    musicas, usados = [], set()
    shutil.rmtree(FONTE / "musicas", ignore_errors=True)
    for m in lista:
        try:
            x = aparar(ler(ORIG / "originais" / m["arquivo"]))
        except Exception as e:
            print("pulada", m["titulo"], e)
            continue
        x = rampa(nivel(x, -18), 0.05, 1.5)
        nome = slug(m["titulo"])[:50] if m.get("fonte") != "ccmixter" else slug(m.get("artista", "") + " " + m["titulo"])[:60]
        while nome in usados:
            nome += "-2"
        usados.add(nome)
        d = gravar(x, FONTE / "musicas" / (nome + ".mp3"), 80)
        musicas.append(dict(f=f"musicas/{nome}.mp3", t=m["titulo"], a=m.get("artista", "Kevin MacLeod"), d=d, l=m.get("licenca", ""), p=m.get("pagina", "")))
        print("música", m["titulo"], d)
    return musicas


CREDITO = ('Músicas: Kevin MacLeod (incompetech.com) e artistas do ccMixter (ccmixter.org), licenças Creative Commons de atribuição (CC BY); '
           'a lista completa com cada artista está na página da rádio. Canto da sariema: gravação de Zyoute (Wikimedia Commons), CC BY-SA 4.0. '
           'Vinhetas e slogan: Rádio Sariema. Locução automática.')


def preparar(so_horas=False, so_musicas=False):
    FONTE.mkdir(parents=True, exist_ok=True)
    if so_musicas:
        meta = json.loads((FONTE / "radio.json").read_text("utf-8"))
        meta["musicas"], meta["credito"] = preparar_musicas(), CREDITO
        (FONTE / "radio.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), "utf-8")
        print("pronto:", len(meta["musicas"]), "músicas,", round(sum(m["d"] for m in meta["musicas"]) / 60), "min")
        return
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
    musicas = preparar_musicas()
    # cama do jornal: trecho de "Presenterator", baixo
    gravar(trilha_jornal(), FONTE / "cama.mp3", 128)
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
                credito=CREDITO)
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
    O player toca o trecho do minuto certo. Ex.: "Dez e vinte e sete, em Coromandel!"."""
    R = {}
    with tempfile.TemporaryDirectory() as tmp:
        for h in range(24):
            itens = [(f"{hora_falada(h, m)}, em Coromandel!", Path(tmp) / f"{h}-{m}.mp3") for m in range(60)]
            asyncio.run(_lote(itens, (VOZ, VOZ2)[h % 2], MANCHETE))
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
    "Viu alguma coisa acontecendo na sua cidade? Grava, tira foto e manda pra Sariema Notícias, no Instagram ou no Facebook!",
    "Notícia de Coromandel e região, a qualquer hora: sariema ponto com ponto bê érre. Entra lá, e baixa o aplicativo!",
    "Quer anunciar a sua empresa para toda a região? Fale com a Sariema Notícias: sariema ponto com ponto bê érre, na página Anuncie.",
    "Sua loja merece ser ouvida! Anuncie na Rádio Sariema: a rádio que toca o dia todo em Coromandel e região. Chama a Sariema Notícias no Instagram!",
    "Atenção, comerciante! Enquanto você lê isso, tem gente ouvindo a Rádio Sariema. Que tal o nome da sua empresa aqui, entre uma música e outra? Rádio Sariema: anúncio que vira cliente.",
    "Promoção, inauguração, liquidação? Conte pra cidade inteira! Comercial na Rádio Sariema e no portal Sariema Notícias, num pacote só. Fale com a gente: sariema ponto com ponto bê érre, página Anuncie.",
    "A Sariema cantou, o cliente chegou! Anuncie na Rádio Sariema e coloque a sua marca na boca do povo de Coromandel e região.",
]


def chamadas():
    """Chamadas da casa: sariema + voz sobre a cama + assinatura "Cantou na Sariema, virou notícia"."""
    cama, ass = ler(FONTE / "cama.mp3"), ler(FONTE / "vinhetas" / "slogan" / "1.mp3")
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
    # sempre do dia (pedido da pessoa): até 24 h; se tiver pouca coisa, até 36 h; nunca matéria velha
    recentes = [n for n in L if agora - quando(n) < timedelta(hours=24)]
    base = recentes if len(recentes) >= 4 else [n for n in L if agora - quando(n) < timedelta(hours=36)] or L[:3]
    coro = [n for n in L if "Coromandel" in cidades_de(n) and agora - quando(n) < timedelta(days=2)][:3]  # Coromandel abre o jornal
    return coro + [n for n in base if n not in coro][: total - len(coro)]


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


GANCHO = ["Agora, em {c}.", "Em {c}.", "De {c}.", "Lá em {c}.", "Atenção, {c}."]


def jornal(sel, tmp, completo=True, troca=False, clima=""):
    """Monta a fala do jornal. completo: resumo das de Coromandel; troca: inverte os locutores; clima: tempo de agora."""
    A, B = (VOZ2, VOZ) if troca else (VOZ, VOZ2)
    partes = []
    tem_coro = any(cidade_de(n) == "Coromandel" for n in sel)
    partes.append(("voz", voz("Está no ar o Jornal da Sariema! As notícias que importam para você, de Coromandel e de toda a região.", tmp, A, MANCHETE)))
    if clima:
        partes.append(("voz", voz(clima, tmp, B)))
    if tem_coro:
        partes.append(("voz", voz("E a gente começa por Coromandel!", tmp, A, MANCHETE)))
    for i, n in enumerate(sel):
        v = (B, A)[i % 2]
        cid = cidade_de(n)
        t = n["titulo"].rstrip(".")
        coro = cid == "Coromandel"
        gancho = "" if (coro and i == 0) or not cid or cid.lower() in t.lower() else GANCHO[(i + troca) % len(GANCHO)].format(c=cid) + " "
        corpo = resumo(n) if coro and completo else frases(n.get("linha"), 2 if completo else 1)
        fonte = curta_fonte(n.get("fonte"))
        if i and not coro and cidade_de(sel[i - 1]) == "Coromandel":
            partes.append(("sting", None))
            partes.append(("voz", voz("E agora, as notícias da região!", tmp, A, MANCHETE)))
        partes.append(("sting", None))
        partes.append(("voz", voz(gancho + t + ("!" if coro else "."), tmp, v, MANCHETE)))
        if corpo:
            partes.append(("pausa", 0.15))
            partes.append(("voz", voz(corpo, tmp, v)))
        # a fonte não é lida no ar (pedido da pessoa em 01/12/2026); ela continua na matéria do site
    partes.append(("sting", None))
    partes.append(("voz", voz("A matéria completa está em sariema ponto com ponto bê érre. E siga a Sariema Notícias no Instagram e no Facebook!", tmp, B, MANCHETE)))
    partes.append(("voz", voz("Viu alguma coisa acontecendo na sua cidade? Manda pra Sariema Notícias, no Instagram ou no Facebook.", tmp, B)))
    partes.append(("pausa", 0.2))
    partes.append(("voz", voz("Você ouviu o Jornal da Sariema. Daqui a pouco, tem mais!", tmp, A, MANCHETE)))
    return partes


def trilha_jornal(seg=32.0):
    """Trilha de telejornal: pulso de redação (tique-taque), baixo marcando o tempo e acordes graves. Feita em código, 32 s em loop."""
    sr, bpm = SR, 120
    t = np.arange(int(sr * seg)) / sr
    batida = 60 / bpm
    rng = np.random.default_rng(3)
    acordes = [(220.0, 261.63, 329.63), (174.61, 220.0, 261.63), (196.0, 246.94, 293.66), (164.81, 207.65, 246.94)]  # Lá m, Fá, Sol, Mi
    pad = np.zeros_like(t)
    compasso = batida * 4
    for i, ac in enumerate(acordes * int(np.ceil(seg / (compasso * 2 * len(acordes))) + 1)):
        a, b = int(i * compasso * 2 * sr), int((i + 1) * compasso * 2 * sr)
        if a >= len(t):
            break
        tt = t[a:b] - t[a]
        env = np.minimum(1, tt / 0.4) * np.minimum(1, (compasso * 2 - tt) / 0.4)
        pad[a:b] += sum(np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt) for f in ac) * env * 0.12
        baixo = ac[0] / 2
        for k in range(8):
            ia = a + int(k * batida * sr)
            n = min(int(0.35 * sr), len(t) - ia)
            if n > 0:
                tb = np.arange(n) / sr
                pad[ia:ia + n] += np.sin(2 * np.pi * baixo * tb) * np.exp(-tb * 7) * 0.5
    tique = np.zeros_like(t)
    for k in range(int(seg / (batida / 4))):
        ia = int(k * batida / 4 * sr)
        n = min(int(0.03 * sr), len(t) - ia)
        if n > 0:
            ruido = rng.standard_normal(n)
            ruido = ruido - np.convolve(ruido, np.ones(8) / 8, "same")  # só o agudo
            tique[ia:ia + n] += ruido * np.exp(-np.arange(n) / sr * 140) * (0.55 if k % 4 == 0 else 0.3)
    x = pad + tique * 0.6
    x = np.stack([x, x], 1).astype(np.float32)
    return rampa(nivel(x, -18), 0.5, 0.5)


def mixar(partes):
    """Vinheta de abertura, voz sobre a cama (que abaixa quando a voz entra), sting entre as notícias, assinatura no fim."""
    sting = rampa(nivel(aparar(ler(FONTE / "sting.mp3")), -20), 0, 0.15) if (FONTE / "sting.mp3").exists() else silencio(0.4)
    abertura = ler(FONTE / "vinhetas" / "abertura.mp3")
    fala = []
    for tipo, v in partes:
        fala.append(v if tipo == "voz" else sting if tipo == "sting" else silencio(v))
        if tipo == "voz":
            fala.append(silencio(0.32))  # respiro entre as frases
    fala = nivel(np.concatenate(fala), -15)  # voz sempre na frente, bem clara
    cama = ler(FONTE / "cama.mp3")
    cama = np.concatenate([cama] * int(np.ceil((len(fala) + SR * 3) / len(cama))))[: len(fala) + SR * 3]
    env = np.convolve((np.abs(np.pad(fala, ((0, SR * 3), (0, 0)))).max(1) > 0.02).astype(float), np.ones(int(SR * 0.3)) / (SR * 0.3), "same")
    cama = rampa(cama * (0.34 - 0.29 * np.clip(env * 3, 0, 1))[:, None], 1.2, 2.5)  # com voz, a trilha fica bem baixinha
    miolo = cama.copy()
    miolo[: len(fala)] += fala
    ass = ler(FONTE / "vinhetas" / "slogan" / "2.mp3") if (FONTE / "vinhetas" / "slogan" / "2.mp3").exists() else ler(FONTE / "vinhetas" / "assinatura.mp3")  # fecha com o slogan novo
    c = int(SR * 0.3)
    total = np.concatenate([abertura[:-c], np.zeros((c, 2), np.float32)])
    total[-c:] += abertura[-c:]
    k = int(SR * 1.5)
    fim = np.concatenate([miolo[-k:], np.zeros((max(0, len(ass) - k), 2), np.float32)])
    fim[: len(ass)] += ass
    return np.tanh(np.concatenate([total, miolo[:-k], fim]) * 1.1) / np.tanh(1.1)  # sem estourar


def giro(noticias, agora, por_regiao=2):
    """Giro de notícias: Alto Paranaíba, Triângulo Mineiro e Noroeste de Minas, as de mais destaque (manchete e mais lidas), sorteadas."""
    import random
    try:
        reg = json.loads((AQUI / "dados" / "regioes.json").read_text("utf-8"))
    except Exception:
        return []
    mais = []
    try:
        mais = json.loads((AQUI / "dados" / "maislidas.json").read_text("utf-8"))
    except Exception:
        pass
    def quando(n):
        try:
            return datetime.fromisoformat(n.get("data", "")[:16]).replace(tzinfo=BR)
        except ValueError:
            return datetime(2000, 1, 1, tzinfo=BR)
    L = [n for n in noticias if n.get("titulo") and n.get("status", "publicado") == "publicado" and n.get("editoria") != "publicidade"]
    for horas in (36, 72, 24 * 7):
        rec = [n for n in L if agora - quando(n) < timedelta(hours=horas)]
        if len(rec) >= 6:
            break
    rnd = random.Random(agora.strftime("%Y%m%d%H"))
    nota = lambda n: (3 if n.get("destaque") else 0) + (2.5 - mais.index(n.get("slug")) * 0.3 if n.get("slug") in mais else 0) + rnd.random()
    out = []
    for r in ("Alto Paranaíba", "Triângulo Mineiro", "Noroeste de Minas"):
        c = sorted([n for n in rec if any(reg.get(x) == r for x in cidades_de(n)) and n not in out], key=nota, reverse=True)[:4]
        out += rnd.sample(c, min(por_regiao, len(c)))
    rnd.shuffle(out)
    return out


def arquivo(saida, out, agora):
    """Guarda os programetes das últimas 48 horas para ouvir depois (um a cada 3 horas), copiando os antigos do site no ar."""
    import urllib.request
    try:
        velho = json.loads(urllib.request.urlopen(SITE + "/radio/boletim.json", timeout=20).read()).get("hist", [])
    except Exception:
        velho = []
    hist = []
    for h in velho:
        try:
            if agora - datetime.fromisoformat(h["g"]) > timedelta(hours=48):
                continue
            if not (saida / h["f"]).exists():
                (saida / h["f"]).write_bytes(urllib.request.urlopen(f"{SITE}/radio/{h['f']}", timeout=60).read())
            hist.append(h)
        except Exception:
            pass
    for k in ("e", "r", "a", "g"):
        if k not in out:
            continue
        ult = max((datetime.fromisoformat(h["g"]) for h in hist if h["k"] == k), default=None)
        if ult and agora - ult < timedelta(hours=3):
            continue
        nome = f"arquivo/{k}-{agora:%Y%m%d-%H%M}.mp3"
        (saida / "arquivo").mkdir(exist_ok=True)
        shutil.copy(saida / out[k]["f"], saida / nome)
        hist.append(dict(k=k, f=nome, d=out[k]["d"], g=agora.isoformat(timespec="minutes")))
    out["hist"] = sorted(hist, key=lambda h: h["g"], reverse=True)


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
    sel = escolher(noticias, agora)
    if not sel:
        sys.exit("ERRO: nenhuma matéria para o jornal")
    coro = [n for n in sel if cidade_de(n) == "Coromandel"]
    resto = [n for n in escolher(noticias, agora, 14) if n not in sel and cidade_de(n) != "Coromandel"]
    sel2 = giro(noticias, agora) or coro + (resto[:6] if len(resto) >= 3 else [n for n in sel if n not in coro][::-1])
    saida = Path(saida)
    saida.mkdir(parents=True, exist_ok=True)
    out = dict(gerado=agora.isoformat(timespec="minutes"))
    import radio_extras as X
    try:
        clima = X.tempo()
        print("tempo:", clima)
    except Exception as e:
        clima = ""
        print("tempo falhou:", e)
    with tempfile.TemporaryDirectory() as tmp:
        for k, s, completo in (("a", sel, True), ("b", sel2, False)):
            nome = "boletim.mp3" if k == "a" else "boletim2.mp3"
            d = gravar(mixar(jornal(s, tmp, completo, troca=k == "b", clima=clima)), saida / nome, 128)
            out[k] = dict(f=nome, d=d, manchetes=[dict(t=n["titulo"], u=n.get("link") or f"{SITE}/noticia/{n.get('slug', '')}/", c=cidade_de(n)) for n in s])
            print("jornal", k, d, "s,", len(s), "notícias")
        # programetes do dia: Sariema Esportes e Radar BR-365 (se a fonte falhar, fica de fora)
        for k, nome, fazer, tit in (("e", "esporte.mp3", X.esporte, "Sariema Esportes"), ("r", "radar.mp3", X.radar, "Radar BR-365"), ("g", "agro.mp3", X.agro, "Sariema Agro"), ("c", "classificados.mp3", X.classificados, "Classificados Sariema")):
            try:
                import radio_gemini
                novo = radio_gemini.programete(k, nome, fazer, tit, saida, tmp, agora)   # 07/12: vozes novas, 1 gravação por dia
                if novo:
                    out[k] = novo
                    continue
                p = fazer(tmp, agora)
                if p:
                    out[k] = dict(f=nome, d=gravar(mixar(p), saida / nome, 128), t=tit)
                    print(tit, out[k]["d"], "s")
            except Exception as e:
                print(tit, "falhou:", e)
        # edições principais (7h, 12h e 18h) com o Fenrir e a Fola do Gemini; se falhar, toca o jornal de sempre
        try:
            import radio_gemini
            p = radio_gemini.edicao(saida, sel, agora, clima, tmp)
            if p:
                out["p"] = p
        except Exception as e:
            print("edição principal (Gemini) falhou:", e)
    out.update(d=out["a"]["d"], manchetes=out["a"]["manchetes"])
    try:
        arquivo(saida, out, agora)
    except Exception as e:
        print("arquivo falhou:", e)
    (saida / "boletim.json").write_text(json.dumps(out, ensure_ascii=False), "utf-8")

def nuvem(saida):
    """Músicas, comerciais e programação enviados no painel da rádio (dados/radio_nuvem.json, exportado do Supabase).
    Cada arquivo é baixado e nivelado uma vez só (fica em radio-cache/, guardado entre as rodadas do GitHub)."""
    import urllib.request
    arq = AQUI / "dados" / "radio_nuvem.json"
    j = json.loads(arq.read_text("utf-8")) if arq.exists() else {}
    cache, saida = AQUI / "radio-cache", Path(saida)
    cache.mkdir(exist_ok=True)
    (saida / "nuvem").mkdir(parents=True, exist_ok=True)
    out = dict(musicas=[], comerciais=[], grade=j.get("grade", {}))
    for a in j.get("arquivos", []):
        com = a["pasta"] == "Comerciais"
        dest, meta = cache / f"{a['id']}.mp3", cache / f"{a['id']}.json"
        try:
            if not (dest.exists() and meta.exists()):
                with tempfile.TemporaryDirectory() as tmp:
                    t = Path(tmp) / "x.mp3"
                    t.write_bytes(urllib.request.urlopen(urllib.request.Request(a["url"], headers={"User-Agent": "RadioSariema/1.0"}), timeout=120).read()[: 21 * 2 ** 20])
                    x = aparar(ler(t))
                    x = rampa(nivel(x, -16 if com else -18), 0.02 if com else 0.05, 0.3 if com else 1.5)
                    meta.write_text(json.dumps(dict(d=gravar(x, dest, 96 if com else 80))), "utf-8")
            d = json.loads(meta.read_text("utf-8"))["d"]
            shutil.copy(dest, saida / "nuvem" / dest.name)
            (out["comerciais"] if com else out["musicas"]).append(dict(f=f"nuvem/{dest.name}", t=a["t"], a=a["a"] or ("Comercial" if com else ""), d=d, p=a["pasta"]))
        except Exception as e:
            print("rádio: não deu para usar", a.get("t"), e)
    (saida / "nuvem.json").write_text(json.dumps(out, ensure_ascii=False), "utf-8")
    print("rádio do painel:", len(out["musicas"]), "músicas,", len(out["comerciais"]), "comerciais, grade", out["grade"])


def html_texto(t):
    import html
    t = re.sub(r"<!\[CDATA\[(.*?)\]\]>", r"\1", t, flags=re.S)
    return html.unescape(re.sub(r"<[^>]+>", " ", t)).strip()


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["preparar"]:
        if "--so-fe" in a:
            import radio_extras
            meta = json.loads((FONTE / "radio.json").read_text("utf-8"))
            meta["fe"] = radio_extras.momento_fe()
            (FONTE / "radio.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), "utf-8")
        elif "--so-pequi" in a:
            import radio_extras
            meta = json.loads((FONTE / "radio.json").read_text("utf-8"))
            meta["humor"] = radio_extras.pequi()
            (FONTE / "radio.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), "utf-8")
        elif "--so-natal" in a:
            import radio_extras
            meta = json.loads((FONTE / "radio.json").read_text("utf-8"))
            meta["natal"] = radio_extras.vinhetas_natal()
            (FONTE / "radio.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), "utf-8")
        elif "--so-humor" in a:
            import radio_extras
            meta = json.loads((FONTE / "radio.json").read_text("utf-8"))
            meta["humor_guardado"] = radio_extras.humor()  # fora do ar até a versão nova (pedido de 01/12)
            (FONTE / "radio.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), "utf-8")
        else:
            preparar("--so-horas" in a, "--so-musicas" in a)
    elif a[:1] == ["nuvem"]:
        nuvem(a[1] if len(a) > 1 else AQUI / "publico" / "radio")
    elif a[:1] == ["boletim"]:
        boletim(a[a.index("--saida") + 1] if "--saida" in a else AQUI / "publico" / "radio", a[a.index("--rss") + 1] if "--rss" in a else None)
    else:
        print(__doc__)
