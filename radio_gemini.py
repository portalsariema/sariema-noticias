"""Jornal da Sariema com as vozes do Google Gemini (Fenrir e Fola) nas edições principais (07/12/2026).

O plano grátis do Gemini só dá 10 gravações de voz por dia em cada modelo. Por isso o jornal inteiro sai numa
gravação só, com os dois locutores conversando, e só nas edições principais (EDICOES). Nas outras horas, ou se o
Gemini falhar, a rádio segue com a voz de sempre (edge-tts).

A chave: variável GEMINI_API_KEY (no GitHub, um segredo com esse nome); neste PC, a linha GEMINI_API_KEY= em
config/.env da pasta FluxoViral. Este script lê a chave sozinho e nunca a mostra.

python radio_gemini.py demo      grava uma demonstração em radio-demo/jornal-gemini-demo.mp3, com as matérias de hoje
"""
import re
import base64, json, os, subprocess, sys, tempfile, time, urllib.error, urllib.request
from datetime import timedelta
from pathlib import Path

import numpy as np

import radio as R

EDICOES = (7, 12, 18)          # horas das edições principais com Fenrir e Fola
LOCUTOR, LOCUTORA = "Fenrir", "Fola"
API = "https://generativelanguage.googleapis.com/v1beta"
ESTILO = ("Leia como o Jornal da Sariema, uma rádio do interior de Minas Gerais. Dois locutores de rádio jornalística, "
          "com sotaque mineiro, voz clara, energia de manchete e a segurança de quem explica a notícia. "
          "Ritmo de rádio FM, sem correria, sorrindo na voz. Coromandéu, o nome da cidade, é uma palavra só: ko-ro-man-DÉU. Leia exatamente o texto abaixo, sem acrescentar nada.")
# modelos novos (3.8): o estilo vai em cada fala (speechMetadata.style), não num texto à parte
ESTILO_FALA = ("locutor de rádio jornalística do interior de Minas, sotaque mineiro, voz clara e confiante, "
               "energia de manchete, ritmo de FM sem correria, sorrindo na voz; Coromandéu é o nome da cidade: uma palavra só, ko-ro-man-DÉU")


# pronúncia (07/12, correção dela: "a pronúncia é Koromandéu"): o Gemini partia "Koromandéu" em "Coro Mandel";
# escrito "Coromandéu", numa palavra só, ele lê ko-ro-man-DÉU. Só para as vozes novas: o Edge continua com "Koromandéu".
PRONUNCIA_GEMINI = [(r"\bKoromandéu\b", "Coromandéu"), (r"\bCoromandel\b", "Coromandéu")]


def texto_gemini(t):
    for a, b in PRONUNCIA_GEMINI:
        t = re.sub(a, b, t)
    return t


def chave():
    k = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if k:
        return k.strip()
    env = R.AQUI.parent / "config" / ".env"
    if env.exists():
        for linha in env.read_text("utf-8", errors="ignore").splitlines():
            nome, _, valor = linha.partition("=")
            if nome.strip() in ("GEMINI_API_KEY", "GOOGLE_API_KEY") and valor.strip():
                return valor.strip().strip('"').strip("'")
    return None


def _pedir(url, corpo=None, k=None, espera=60):
    req = urllib.request.Request(url, data=json.dumps(corpo).encode() if corpo else None,
                                 headers={"Content-Type": "application/json", "x-goog-api-key": k})
    return json.loads(urllib.request.urlopen(req, timeout=espera).read())


def modelos(k):
    """Modelos de voz (TTS) da conta, o mais novo primeiro; os Lite e os Pro (sem cota grátis) por último."""
    try:
        lista = [m["name"].split("/", 1)[1] for m in _pedir(f"{API}/models?pageSize=200", k=k).get("models", [])
                 if "tts" in m["name"].lower() and "generateContent" in m.get("supportedGenerationMethods", [])]
    except Exception:
        lista = []
    peso = lambda n: ("pro" in n, "lite" in n, [-int(x) if x.isdigit() else 0 for x in n.replace("-", ".").split(".")])
    return sorted(lista, key=peso) or ["gemini-2.5-flash-preview-tts"]


def roteiro(sel, completo=True, troca=False, clima=""):
    """As falas do jornal na ordem, sem gravar: (quem, texto). Usa o mesmo texto do jornal de sempre (radio.jornal)."""
    falas, orig = [], R.voz
    R.voz = lambda texto, tmp, voz_=R.VOZ, tom=None: (falas.append((LOCUTOR if voz_ == R.VOZ else LOCUTORA, R.falar_texto(texto))), R.silencio(0.01))[1]
    try:
        R.jornal(sel, None, completo, troca, clima)
    finally:
        R.voz = orig
    return falas


def gravar_falas(falas, tmp):
    """Uma gravação só, com os dois locutores. Devolve o áudio no formato da rádio, ou lança erro."""
    k = chave()
    if not k:
        raise RuntimeError("falta a chave GEMINI_API_KEY")
    voz = {"languageCode": "pt-BR", "multiSpeakerVoiceConfig": {"speakerVoiceConfigs": [
        {"speaker": q, "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": q}}} for q in (LOCUTOR, LOCUTORA)]}}
    config = {"responseModalities": ["AUDIO"], "speechConfig": voz}
    # dois jeitos de pedir: os modelos novos querem cada fala marcada com quem fala; os antigos, a conversa num texto só
    falas = [(q, texto_gemini(t)) for q, t in falas]
    por_fala = {"contents": [{"role": "user", "parts": [{"text": t, "speechMetadata": {"speaker": q, "style": ESTILO_FALA}} for q, t in falas]}],
                "generationConfig": config}
    conversa = {"contents": [{"parts": [{"text": ESTILO + "\n\n" + "\n".join(f"{q}: {t}" for q, t in falas)}]}],
                "generationConfig": config}
    erros, prazo = [], time.time() + 200   # no máximo uns 3 min no Gemini: o GitHub corta o passo do jornal em 9 min
    for m in modelos(k)[:1]:   # só o modelo mais novo (07/12): o Fola só existe nele e o Fenrir muda de timbre nos antigos
        espera = int(prazo - time.time())
        if espera < 30:
            erros.append("sem tempo para outro modelo")
            break
        try:
            try:
                r = _pedir(f"{API}/models/{m}:generateContent", por_fala, k, espera)
            except urllib.error.HTTPError as e:
                if e.code != 400:
                    raise
                try:
                    erros.append(f"{m} (por fala): " + json.loads(e.read()).get("error", {}).get("message", "")[:200])
                except Exception:
                    pass
                r = _pedir(f"{API}/models/{m}:generateContent", conversa, k, max(30, int(prazo - time.time())))
            parte = r["candidates"][0]["content"]["parts"][0]["inlineData"]
            pcm = Path(tmp) / "gemini.pcm"
            pcm.write_bytes(base64.b64decode(parte["data"]))
            taxa = int((parte.get("mimeType", "").split("rate=") + ["24000"])[1].split(";")[0])
            wav = Path(tmp) / "gemini.wav"
            subprocess.run([R.ffmpeg(), "-v", "error", "-y", "-f", "s16le", "-ar", str(taxa), "-ac", "1", "-i", str(pcm), str(wav)], check=True)
            print("voz Gemini:", m)
            return R.nivel(R.aparar(R.ler(wav)), -16)
        except urllib.error.HTTPError as e:
            try:
                motivo = json.loads(e.read()).get("error", {}).get("message", "")[:200]
            except Exception:
                motivo = ""
            erros.append(f"{m}: {e.code} {motivo}")   # 429 = cota do dia acabou nesse modelo; tenta o próximo
        except Exception as e:
            erros.append(f"{m}: {e}")
    raise RuntimeError("Gemini não gravou (" + "; ".join(erros) + ")")


def jornal(sel, tmp, completo=True, troca=False, clima=""):
    """Mesmo formato de radio.jornal (partes para radio.mixar), com a fala toda numa gravação do Gemini."""
    return [("voz", gravar_falas(roteiro(sel, completo, troca, clima), tmp))]


def edicao(saida, sel, agora, clima, tmp):
    """Edição principal para o boletim.json (chave "p"): grava na hora anterior a cada edição (e nos 10 primeiros
    minutos dela, se o GitHub atrasar), uma vez só por edição. Fora disso, mantém no ar a edição do dia já gravada."""
    dia =agora.strftime("%Y-%m-%d")
    alvo = next((e for e in EDICOES if agora.hour == e - 1 or (agora.hour == e and agora.minute < 10)), None)
    try:
        no_ar = json.loads(urllib.request.urlopen(R.SITE + "/radio/boletim.json", timeout=20).read()).get("p")
    except Exception:
        no_ar = None
    def manter():  # 07/12 (decisão dela): a última edição fica no ar e repete em toda hora até a próxima; a das 18h vai até as 7h do dia seguinte
        ontem = (agora - timedelta(days=1)).strftime("%Y-%m-%d")
        if not no_ar or not (no_ar.get("dia") == dia or (no_ar.get("dia") == ontem and agora.hour < EDICOES[0])):
            return None
        try:
            (Path(saida) / no_ar["f"]).write_bytes(urllib.request.urlopen(f"{R.SITE}/radio/{no_ar['f']}", timeout=60).read())
            return no_ar
        except Exception:
            return None
    if alvo is None or (no_ar and no_ar.get("dia") == dia and no_ar.get("h") == alvo):
        ficou = manter()
        if ficou or not chave() or alvo is not None:
            return ficou
        alvo = agora.hour   # 07/12: nenhuma edição nova no ar (primeira vez ou falhou): grava já, para não tocar a voz antiga
    if not chave():
        return None
    nome = "principal.mp3"
    d = R.gravar(R.mixar(jornal(sel, tmp, True, False, clima)), Path(saida) / nome, 128)
    print("edição principal (Gemini):", alvo, "h,", d, "s")
    return dict(f=nome, d=d, h=alvo, dia=dia, t="Jornal da Sariema",
                manchetes=[dict(t=n["titulo"], u=n.get("link") or f"{R.SITE}/noticia/{n.get('slug', '')}/", c=R.cidade_de(n)) for n in sel])


# ---------- programetes com as vozes novas, 1 gravação por dia cada (07/12/2026, pedido dela: tudo nas vozes novas) ----------
PROGRAMETES = {"e": 8, "g": 9, "r": 10, "c": 13}   # hora do dia em que cada um é gravado; repete até a gravação do dia seguinte
_bol = {}


def _no_ar():
    if "b" not in _bol:
        try:
            _bol["b"] = json.loads(urllib.request.urlopen(R.SITE + "/radio/boletim.json", timeout=20).read())
        except Exception:
            _bol["b"] = {}
    return _bol["b"]


def programete(k, nome, fazer, tit, saida, tmp, agora):
    """Esporte, agro, radar e classificados com Fenrir e Fola. Grava uma vez por dia (no máximo um por rodada do GitHub,
    e nunca na hora de gravar o jornal), e no resto do tempo repete a última gravação. Sem gravação nova, devolve None."""
    dia, ontem = agora.strftime("%Y-%m-%d"), (agora - timedelta(days=1)).strftime("%Y-%m-%d")
    atual = _no_ar().get(k) or {}
    feito_hoje = atual.get("gem") == dia
    pode = (not feito_hoje and agora.hour >= PROGRAMETES[k] and chave() and not _bol.get("gravou")
            and not any(agora.hour == e - 1 for e in EDICOES))
    if pode:
        falas, orig = [], R.voz
        R.voz = lambda texto, tmp_, voz_=R.VOZ, tom=None: (falas.append((LOCUTOR if voz_ == R.VOZ else LOCUTORA, R.falar_texto(texto))), R.silencio(0.01))[1]
        try:
            ok = fazer(tmp, agora)
        finally:
            R.voz = orig
        if ok and falas:
            _bol["gravou"] = True
            try:
                d = R.gravar(R.mixar([("voz", gravar_falas(falas, tmp))]), Path(saida) / nome, 128)
                print(tit, "(vozes novas):", d, "s")
                return dict(f=nome, d=d, t=tit, gem=dia)
            except Exception as e:
                print(tit, "(vozes novas) falhou:", e)
    if atual.get("gem") in (dia, ontem):
        try:
            (Path(saida) / nome).write_bytes(urllib.request.urlopen(f"{R.SITE}/radio/{atual['f']}", timeout=60).read())
            return atual
        except Exception:
            pass
    return None


def demo():
    from datetime import datetime
    noticias = json.loads((R.AQUI / "dados" / "noticias.json").read_text("utf-8"))
    sel = R.escolher(noticias, datetime.now(R.BR))
    if not sel:
        sys.exit("ERRO: nenhuma matéria para o jornal")
    saida = R.AQUI / "radio-demo" / "jornal-gemini-demo.mp3"
    with tempfile.TemporaryDirectory() as tmp:
        d = R.gravar(R.mixar(jornal(sel, tmp)), saida, 128)
    print(f"ok: {saida} ({d:.0f} s, {len(sel)} notícias)")


# ---------- hora certa com as vozes novas (07/12/2026) ----------
def _falar(texto, voz_cfg, tmp, nome, prazo=280):
    """Uma gravação do Gemini (um locutor só); devolve o áudio cru (sem aparar)."""
    k = chave()
    if not k:
        raise RuntimeError("falta a chave GEMINI_API_KEY")
    texto = texto_gemini(texto)
    corpo = {"contents": [{"parts": [{"text": texto}]}],
             "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"languageCode": "pt-BR", "voiceConfig": voz_cfg}}}
    erros = []
    for m in modelos(k)[:1]:   # só o modelo mais novo (07/12): o Fola só existe nele e o Fenrir muda de timbre nos antigos
        try:
            parte = _pedir(f"{API}/models/{m}:generateContent", corpo, k, prazo)["candidates"][0]["content"]["parts"][0]["inlineData"]
            pcm, wav = Path(tmp) / f"{nome}.pcm", Path(tmp) / f"{nome}.wav"
            pcm.write_bytes(base64.b64decode(parte["data"]))
            taxa = int((parte.get("mimeType", "").split("rate=") + ["24000"])[1].split(";")[0])
            subprocess.run([R.ffmpeg(), "-v", "error", "-y", "-f", "s16le", "-ar", str(taxa), "-ac", "1", "-i", str(pcm), str(wav)], check=True)
            print("  modelo:", m)
            return R.ler(wav)
        except urllib.error.HTTPError as e:
            erros.append(f"{m}: {e.code} {e.read()[:150]}")
        except Exception as e:
            erros.append(f"{m}: {e}")
    raise RuntimeError("Gemini não gravou (" + "; ".join(erros) + ")")


def cortar(x, n, minimo=0.35):
    """Corta a gravação nas pausas e devolve exatamente n falas (ou None se não achar n)."""
    mono = np.abs(x).mean(axis=1) if x.ndim > 1 else np.abs(x)
    jan = int(R.SR * 0.02)
    env = np.array([mono[i:i + jan].max() for i in range(0, len(mono), jan)])
    voz = env > max(env.max() * 0.04, 1e-3)
    blocos, ini, quieto = [], None, 0
    for i, v in enumerate(voz):
        if v:
            if ini is None:
                ini = i
            quieto = 0
        elif ini is not None:
            quieto += 1
            if quieto * 0.02 >= minimo:
                blocos.append((ini, i - quieto + 1)); ini, quieto = None, 0
    if ini is not None:
        blocos.append((ini, len(voz)))
    blocos = [b for b in blocos if (b[1] - b[0]) * 0.02 > 0.25]   # tira estalos
    while len(blocos) > n:   # junta a menor pausa (uma fala que saiu com respiro no meio)
        g = min(range(len(blocos) - 1), key=lambda i: blocos[i + 1][0] - blocos[i][1])
        blocos[g:g + 2] = [(blocos[g][0], blocos[g + 1][1])]
    if len(blocos) != n:
        return None
    return [x[max(0, a * jan - int(R.SR * 0.04)):min(len(x), b * jan + int(R.SR * 0.08))] for a, b in blocos]


def relogio_hora(h, tmp):
    """60 falas da hora h ("Dez e vinte e sete, em Coromandel!") numa gravação só, cortadas nas pausas."""
    quem = (LOCUTOR, LOCUTORA)[h % 2]
    falas = [R.falar_texto(f"{R.hora_falada(h, m)}, em Coromandel!") for m in range(60)]
    texto = ("Locutor de rádio jornalística, voz clara e confiante, energia de hora certa, sotaque mineiro leve. "
             "Leia cada linha abaixo como uma hora certa separada, com uma pausa de um segundo inteiro entre uma linha e outra. "
             "Leia exatamente as linhas, na ordem, sem acrescentar nada.\n\n" + "\n".join(falas))
    for tent in range(2):
        x = _falar(texto, {"prebuiltVoiceConfig": {"voiceName": quem}}, tmp, f"h{h}")
        partes = cortar(x, 60) or cortar(x, 60, 0.25) or cortar(x, 60, 0.5)
        # trava (07/12): fala curta ou longa demais = dois minutos emendados ou um cortado ao meio (aconteceu na 5h)
        if partes and all(0.9 < len(a) / R.SR < 4.0 for a in partes):
            return partes
        print("  não deu 60 falas certinhas; tentando de novo")
    raise RuntimeError(f"hora {h}: não consegui cortar as 60 falas")


def relogio(horas):
    """Regrava a hora certa das horas pedidas e atualiza fonte/radio/radio.json (as outras horas ficam como estão)."""
    meta_arq = R.FONTE / "radio.json"
    meta = json.loads(meta_arq.read_text("utf-8"))
    with tempfile.TemporaryDirectory() as tmp:
        for h in horas:
            partes = relogio_hora(h, tmp)
            pedacos, marcas, t = [], [], 0.0
            for x in partes:
                x = R.nivel(R.aparar(x), -16)
                marcas.append([round(t, 2), round(len(x) / R.SR, 2)])
                pedacos += [x, R.silencio(0.8)]
                t += len(x) / R.SR + 0.8
            R.gravar(np.concatenate(pedacos), R.FONTE / "relogio" / f"{h:02d}.mp3", 32, mono=True)
            meta["relogio"][f"{h:02d}"] = marcas
            meta.setdefault("relogio_gemini", [])
            if h not in meta["relogio_gemini"]:
                meta["relogio_gemini"].append(h)
            meta_arq.write_text(json.dumps(meta, ensure_ascii=False), "utf-8")
            print(f"hora certa {h:02d}h: ok")


if __name__ == "__main__":
    if sys.argv[1:2] == ["demo"]:
        demo()
    elif sys.argv[1:2] == ["relogio"]:   # python radio_gemini.py relogio 7 8 9  (ou "falta": as que ainda estão na voz antiga)
        a = sys.argv[2:]
        if a == ["falta"]:
            feitas = set(json.loads((R.FONTE / "radio.json").read_text("utf-8")).get("relogio_gemini", []))
            a = [h for h in range(24) if h not in feitas][:3]
        relogio([int(h) for h in a])
    else:
        print(__doc__)
