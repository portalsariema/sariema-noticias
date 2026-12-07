"""Jornal da Sariema com as vozes do Google Gemini (Fenrir e Fola) nas edições principais (07/12/2026).

O plano grátis do Gemini só dá 10 gravações de voz por dia em cada modelo. Por isso o jornal inteiro sai numa
gravação só, com os dois locutores conversando, e só nas edições principais (EDICOES). Nas outras horas, ou se o
Gemini falhar, a rádio segue com a voz de sempre (edge-tts).

A chave: variável GEMINI_API_KEY (no GitHub, um segredo com esse nome); neste PC, a linha GEMINI_API_KEY= em
config/.env da pasta FluxoViral. Este script lê a chave sozinho e nunca a mostra.

python radio_gemini.py demo      grava uma demonstração em radio-demo/jornal-gemini-demo.mp3, com as matérias de hoje
"""
import base64, json, os, subprocess, sys, tempfile, urllib.error, urllib.request
from pathlib import Path

import numpy as np

import radio as R

EDICOES = (7, 12, 18)          # horas das edições principais com Fenrir e Fola
LOCUTOR, LOCUTORA = "Fenrir", "Fola"
API = "https://generativelanguage.googleapis.com/v1beta"
ESTILO = ("Leia como o Jornal da Sariema, uma rádio do interior de Minas Gerais. Dois locutores de rádio jornalística, "
          "com sotaque mineiro, voz clara, energia de manchete e a segurança de quem explica a notícia. "
          "Ritmo de rádio FM, sem correria, sorrindo na voz. Leia exatamente o texto abaixo, sem acrescentar nada.")
# modelos novos (3.8): o estilo vai em cada fala (speechMetadata.style), não num texto à parte
ESTILO_FALA = ("locutor de rádio jornalística do interior de Minas, sotaque mineiro, voz clara e confiante, "
               "energia de manchete, ritmo de FM sem correria, sorrindo na voz")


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


def _pedir(url, corpo=None, k=None):
    req = urllib.request.Request(url, data=json.dumps(corpo).encode() if corpo else None,
                                 headers={"Content-Type": "application/json", "x-goog-api-key": k})
    return json.loads(urllib.request.urlopen(req, timeout=300).read())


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
    por_fala = {"contents": [{"role": "user", "parts": [{"text": t, "speechMetadata": {"speaker": q, "style": ESTILO_FALA}} for q, t in falas]}],
                "generationConfig": config}
    conversa = {"contents": [{"parts": [{"text": ESTILO + "\n\n" + "\n".join(f"{q}: {t}" for q, t in falas)}]}],
                "generationConfig": config}
    erros = []
    for m in modelos(k):
        try:
            try:
                r = _pedir(f"{API}/models/{m}:generateContent", por_fala, k)
            except urllib.error.HTTPError as e:
                if e.code != 400:
                    raise
                try:
                    erros.append(f"{m} (por fala): " + json.loads(e.read()).get("error", {}).get("message", "")[:200])
                except Exception:
                    pass
                r = _pedir(f"{API}/models/{m}:generateContent", conversa, k)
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
    def manter():  # a edição gravada hoje continua no ar até a hora dela terminar
        if not no_ar or no_ar.get("dia") != dia or no_ar.get("h", -1) < agora.hour:
            return None
        try:
            (Path(saida) / no_ar["f"]).write_bytes(urllib.request.urlopen(f"{R.SITE}/radio/{no_ar['f']}", timeout=60).read())
            return no_ar
        except Exception:
            return None
    if alvo is None or (no_ar and no_ar.get("dia") == dia and no_ar.get("h") == alvo):
        return manter()
    if not chave():
        return None
    nome = "principal.mp3"
    d = R.gravar(R.mixar(jornal(sel, tmp, True, False, clima)), Path(saida) / nome, 128)
    print("edição principal (Gemini):", alvo, "h,", d, "s")
    return dict(f=nome, d=d, h=alvo, dia=dia, t="Jornal da Sariema",
                manchetes=[dict(t=n["titulo"], u=n.get("link") or f"{R.SITE}/noticia/{n.get('slug', '')}/", c=R.cidade_de(n)) for n in sel])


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


if __name__ == "__main__":
    if sys.argv[1:2] == ["demo"]:
        demo()
    else:
        print(__doc__)
