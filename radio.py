"""Rádio Sariema: uma hora de música e, na virada da hora, o Jornal da Sariema com as matérias do portal.

python radio.py preparar          (uma vez, neste PC) músicas, vinhetas, cama do jornal e hora certa em fonte/radio/
python radio.py boletim [--rss URL] [--saida pasta]
                                  (no GitHub, a cada atualização do site) monta o jornal com as matérias
                                  de dados/noticias.json e grava publico/radio/boletim.mp3 e boletim.json
                                  (só notícia que ainda não foi ao ar: o histórico fica em publico/radio/historico.json)
python radio.py roteiro           ensaio: mostra o texto do próximo jornal, sem gerar áudio

Músicas: Kevin MacLeod (incompetech.com), licença CC BY 4.0, crédito no player.
Vinhetas: música "Cantou na Sariema", da própria Sariema Notícias.
Voz: Microsoft Edge (edge-tts), dupla de locutores (Antonio e Francisca)."""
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
    (r"\bkm\b", "quilômetro"), (r"\bR\$\s*([\d.,]+)\s*mil\b", r"\1 mil reais"), (r"\bR\$\s*([\d.,]+)\s*(milhões|milhão|bilhões|bilhão)\b", r"\1 \2 de reais"), (r"\bR\$\s*([\d.,]+)\s*mi\b", r"\1 milhões de reais"),
    (r"\bR\$\s*([\d.]+),00\b", r"\1 reais"), (r"\bR\$\s*([\d.,]+)", r"\1 reais"), (r"\b(\d{1,2})h(\d{2})\b", r"\1 e \2"), (r"\b(\d{1,2})h\b", r"\1 horas"), (r"\bn[º°]\s*", "número "), (r"\bR\$\s*([\d.,]+)\s*mi\b", r"\1 milhões de reais"),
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
# Dupla de locutores, no estilo radiojornal: frases curtas, um completa o outro.
ELE = ("pt-BR-AntonioNeural", TOM)
ELA = ("pt-BR-FranciscaNeural", dict(rate="+10%", pitch="-4Hz", volume="+10%"))  # voz feminina um pouco mais grave
MANCHETE_ELA = dict(rate="+16%", pitch="-1Hz", volume="+15%")
HIST_URL = SITE + "/radio/historico.json"
COROMANDEL = (-18.47, -47.20)

ABERTURAS = [
    ("Essas são as últimas notícias do Sariema Notícias!", "Aqui você confere tudo o que tá rolando, pra você ficar bem antenado."),
    ("Tá no ar o Sariema Notícias!", "As informações mais quentes da nossa região, agora."),
    ("Sariema Notícias! A informação que não para.", "Fica com a gente, que tem novidade."),
]
LIGACOES = ["E atenção...", "Mudando de assunto...", "Agora, olha só...", "E tem mais...", "Seguindo aqui...", "Outra informação importante..."]
PASSAGENS = [("Você tá ligado no Sariema Notícias...", "...levando música e informação pra você!"),
             ("Sariema Notícias...", "...informação de verdade, a qualquer hora!")]
FECHOS = [("E essas foram as notícias desta hora no Sariema Notícias.", "A matéria completa tá no site: sariema ponto com ponto bê érre. Valeu, e até já!"),
          ("Mais detalhes de cada notícia no site: sariema ponto com ponto bê érre.", "Viu alguma coisa acontecendo na sua cidade? Manda pra gente no WhatsApp: trinta e quatro... nove... vinte, zero quatro... trinta e sete, dezessete."),
          ("Sariema Notícias. Você bem informado, o tempo todo.", "Tudo em detalhes no site, sariema ponto com ponto bê érre. A gente volta já já!")]
SIGLAS = [(r"\bDER(?:-MG)?\b", "Departamento de Estradas de Rodagem", "DER"),
          (r"\bDNIT\b", "Departamento Nacional de Infraestrutura de Transportes", "DNIT")]


def frases(t, maximo=2):
    p = re.split(r"(?<=[.!?])\s+", str(t or "").strip())
    return " ".join(p[:maximo])


def quando(n):
    try:
        return datetime.fromisoformat(str(n.get("data", ""))[:16]).replace(tzinfo=BR)
    except ValueError:
        return datetime(2000, 1, 1, tzinfo=BR)


def chave(n):
    return n.get("slug") or n.get("link") or slug(n.get("titulo", ""))


def escolher(noticias, agora, hist, maximo=6):
    """Só o que ainda não foi ao ar. O primeiro jornal (sem histórico) traz a sequência completa do que há de recente."""
    L = [n for n in noticias if n.get("titulo") and n.get("status", "publicado") == "publicado" and n.get("editoria") != "publicidade"]
    L.sort(key=quando, reverse=True)
    ja = set(hist.get("noticias", {}))
    recentes = [n for n in L if agora - quando(n) < timedelta(hours=48) and quando(n) <= agora + timedelta(minutes=5)]
    novas = [n for n in recentes if chave(n) not in ja]
    return novas[: (8 if not ja else maximo)]


def siglas_extenso(t, ditas):
    """Na primeira vez no jornal, a sigla vai com o nome completo ("do Departamento ..., o DER,"); depois, só a sigla."""
    for padrao, nome, sigla in SIGLAS:
        if sigla not in ditas and re.search(padrao, t):
            t = re.sub(padrao, f"{nome}, o {sigla},", t, count=1)
            t = re.sub(r",\s*([.,;:!?])", r"\1", t)
            ditas.add(sigla)
    return t


def baixar_json(u, timeout=20):
    import urllib.request
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (Sariema Noticias radio)", "Accept": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8"))


def reais(v):
    v = float(v or 0)
    if v >= 1e6:
        m = round(v / 1e6, 1)
        return (f"{m:.1f}".replace(".", ",").replace(",0", "") + (" milhão" if m < 2 else " milhões") + " de reais")
    return f"{int(round(v)):,}".replace(",", ".") + " reais"


def mega_sena(hist, agora):
    """Resultado da Mega-Sena: vai ao ar no máximo três vezes por concurso, nas horas seguintes ao sorteio."""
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
    if r.get("acumulado"):
        fim = f"Ninguém acertou as seis dezenas, e o prêmio acumulou: a estimativa para o próximo sorteio é de {reais(r.get('valorEstimadoProximoConcurso'))}."
    else:
        fim = "Teve ganhador nas seis dezenas! Confira o seu bilhete."
    return [("vinheta-loteria", None),
            (ELA, f"Deu na sorte! Os números da Mega-Sena, concurso {num}."),
            (ELE, "Anota aí: " + ", ".join(dez[:-1]) + " e " + dez[-1] + "."),
            (ELA, fim)]


def tempo(hist, agora, forcar=False):
    """Previsão do tempo em Coromandel, no máximo a cada três horas (ou quando não há notícia nova)."""
    ult = hist.get("tempo")
    if not forcar and ult and agora - datetime.fromisoformat(ult) < timedelta(hours=3):
        return []
    try:
        la, lo = COROMANDEL
        r = baixar_json(f"https://api.open-meteo.com/v1/forecast?latitude={la}&longitude={lo}&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max&timezone=America%2FSao_Paulo&forecast_days=2")
        d = r["daily"]
        i = 1 if agora.hour >= 18 else 0
        quando_ = "Amanhã" if i else "Hoje"
        mx, mn, ch = round(d["temperature_2m_max"][i]), round(d["temperature_2m_min"][i]), d["precipitation_probability_max"][i]
    except Exception as e:
        print("tempo indisponível:", e)
        return []
    hist["tempo"] = agora.isoformat(timespec="minutes")
    chuva = "com boa chance de chuva, então leva o guarda-chuva" if (ch or 0) >= 60 else "com possibilidade de pancadas de chuva" if (ch or 0) >= 30 else "sem previsão de chuva forte"
    return [("sting", None),
            (ELE, f"E a previsão do tempo em Coromandel..."),
            (ELA, f"{quando_}, a mínima fica em {mn} graus e a máxima chega a {mx}, {chuva}.")]


def roteiro(noticias, agora, hist):
    """Monta o texto do jornal: lista de (falante, texto), ("sting", None) e ("vinheta-loteria", None)."""
    sel = escolher(noticias, agora, hist)
    r, manchetes, ditas = [], [], set()
    rot = agora.hour + agora.day
    a, b = ABERTURAS[rot % len(ABERTURAS)]
    r += [(ELE, a), (ELA, b)]
    for i, n in enumerate(sel):
        quem, outro = (ELE, ELA) if i % 2 == 0 else (ELA, ELE)
        cid = cidade_de(n)
        t = siglas_extenso(n["titulo"].rstrip("."), ditas)
        manchete = f"{cid}: {t}." if cid and cid.lower() not in t.lower() else f"{t}."
        corpo = siglas_extenso(frases(n.get("linha"), 2), ditas)
        r.append(("sting", None))
        if i:
            manchete = LIGACOES[(rot + i) % len(LIGACOES)] + " " + manchete
        r.append((quem, manchete, "manchete"))
        if corpo:
            r.append((outro, corpo))
        if i == 2 and len(sel) > 4:
            p, q = PASSAGENS[rot % len(PASSAGENS)]
            r += [("sting", None), (ELE, p), (ELA, q)]
        link = n.get("link") or f"{SITE}/noticia/{n.get('slug', '')}/"
        manchetes.append(dict(t=n["titulo"], u=link, c=cid))
        hist.setdefault("noticias", {})[chave(n)] = agora.isoformat(timespec="minutes")
    r += mega_sena(hist, agora)
    r += tempo(hist, agora, forcar=not sel)
    if not sel:
        r.insert(2, (ELA, "Nesta hora, sem novidade nas manchetes. Mas fica ligado, que a qualquer momento tem notícia nova no site."))
    f1, f2 = FECHOS[rot % len(FECHOS)]
    r += [("sting", None), (ELE, f1), (ELA, f2)]
    # histórico só dos últimos 3 dias
    lim = (agora - timedelta(days=3)).isoformat()
    hist["noticias"] = {k: v for k, v in hist.get("noticias", {}).items() if v >= lim}
    return r, manchetes


def cidade_de(n):
    c = n.get("cidades")
    if isinstance(c, str):
        c = re.findall(r"'([^']+)'", c) or [c]
    return (c or [""])[0]


def ler_historico(saida):
    try:
        return baixar_json(HIST_URL)
    except Exception:
        f = Path(saida) / "historico.json"
        return json.loads(f.read_text("utf-8")) if f.exists() else {}


def carregar_noticias(rss=None):
    if not rss:
        return json.loads((AQUI / "dados" / "noticias.json").read_text("utf-8"))
    import urllib.request
    x = urllib.request.urlopen(rss, timeout=30).read().decode("utf-8")
    itens = re.findall(r"<item>(.*?)</item>", x, re.S)
    tira = lambda t, s: html_texto((re.search(f"<{t}>(.*?)</{t}>", s, re.S) or [None, ""])[1])
    return [dict(titulo=tira("title", i), linha=tira("description", i), link=tira("link", i),
                 data=datetime.strptime(tira("pubDate", i)[5:25], "%d %b %Y %H:%M:%S").replace(tzinfo=timezone.utc).astimezone(BR).isoformat()[:16]) for i in itens]


def mostrar_roteiro(rss=None):
    """Ensaio: imprime o texto do próximo jornal, sem gerar áudio nem gravar o histórico."""
    agora = datetime.now(BR)
    r, _ = roteiro(carregar_noticias(rss), agora, ler_historico(AQUI / "publico" / "radio"))
    for quem, txt, *_ in r or []:
        print("   ~~~" if quem == "sting" else "   [vinheta da loteria]" if quem == "vinheta-loteria" else f"{'ELE' if quem == ELE else 'ELA'}: {falar_texto(txt)}")


def boletim(saida, rss=None):
    agora = datetime.now(BR)
    hist = ler_historico(saida)
    r, manchetes = roteiro(carregar_noticias(rss), agora, hist)
    if not r:
        sys.exit("ERRO: nada para o jornal")
    with tempfile.TemporaryDirectory() as tmp:
        partes = []
        for quem, txt, *tipo in r:
            if quem in ("sting", "vinheta-loteria"):
                partes.append(("sting", None))
            else:
                tom = (MANCHETE if quem == ELE else MANCHETE_ELA) if tipo else quem[1]
                partes.append(("voz", voz(txt, tmp, quem[0], tom)))
    # mixagem: vinheta de abertura, voz sobre a cama baixa, sting entre as notícias, assinatura no fim
    sting = rampa(nivel(aparar(ler(AQUI / "fonte" / "radio" / "sting.mp3")), -20), 0, 0.15) if (AQUI / "fonte" / "radio" / "sting.mp3").exists() else silencio(0.4)
    abertura = ler(FONTE / "vinhetas" / "abertura.mp3")
    fala = []
    for tipo, v in partes:
        fala.append(v if tipo == "voz" else sting)
        if tipo == "voz":
            fala.append(silencio(0.15))  # respiro curto: conversa, não leitura
    fala = np.concatenate(fala)
    cama = ler(FONTE / "cama.mp3")
    reps = int(np.ceil((len(fala) + SR * 3) / len(cama)))
    cama = np.concatenate([cama] * reps)[: len(fala) + SR * 3]
    env = np.convolve((np.abs(np.pad(fala, ((0, SR * 3), (0, 0)))).max(1) > 0.02).astype(float), np.ones(int(SR * 0.3)) / (SR * 0.3), "same")
    cama = rampa(cama * (0.4 - 0.22 * np.clip(env * 3, 0, 1))[:, None], 1.2, 2.5)  # a música abaixa quando a voz entra
    miolo = cama.copy()
    miolo[: len(fala)] += fala
    assinatura = ler(FONTE / "vinhetas" / "assinatura.mp3")
    total = np.concatenate([abertura[: -int(SR * 0.3)], np.zeros((int(SR * 0.3), 2), np.float32)])
    total[-int(SR * 0.3):] += abertura[-int(SR * 0.3):]
    x = np.concatenate([total, miolo[: -int(SR * 1.5)]])
    fim = np.concatenate([miolo[-int(SR * 1.5):], np.zeros((len(assinatura) - int(SR * 1.5), 2), np.float32)]) if len(assinatura) > SR * 1.5 else miolo[-int(SR * 1.5):]
    fim[: len(assinatura)] += assinatura
    x = np.concatenate([x, fim])
    saida = Path(saida)
    d = gravar(x, saida / "boletim.mp3", 96)
    (saida / "boletim.json").write_text(json.dumps(dict(d=d, gerado=agora.isoformat(timespec="minutes"), manchetes=manchetes), ensure_ascii=False), "utf-8")
    (saida / "historico.json").write_text(json.dumps(hist, ensure_ascii=False), "utf-8")
    print("jornal:", d, "s,", len(manchetes), "notícias novas")


def html_texto(t):
    import html
    t = re.sub(r"<!\[CDATA\[(.*?)\]\]>", r"\1", t, flags=re.S)
    return html.unescape(re.sub(r"<[^>]+>", " ", t)).strip()


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["preparar"]:
        preparar("--so-horas" in a)
    elif a[:1] == ["roteiro"]:
        mostrar_roteiro(a[a.index("--rss") + 1] if "--rss" in a else None)
    elif a[:1] == ["boletim"]:
        boletim(a[a.index("--saida") + 1] if "--saida" in a else AQUI / "publico" / "radio", a[a.index("--rss") + 1] if "--rss" in a else None)
    else:
        print(__doc__)
