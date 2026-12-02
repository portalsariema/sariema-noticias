"""Vídeo curto (Reels) das matérias mais novas, a partir da arte vertical do story.
8 s, 1080x1920, aproximação suave da arte e a trilha de jornal da Rádio Sariema (feita em código, sem direitos de terceiros).
Roda no GitHub depois do gerar.py:  python reels.py [quantas]   (precisa de ffmpeg e numpy)
Saída: publico/img/redes/<slug>-reel.mp4, que o Auto Share manda para o Reels do Instagram e do Facebook."""
import json, subprocess, sys, tempfile, wave
from pathlib import Path
import numpy as np

AQUI = Path(__file__).parent
PASTA = AQUI / "publico" / "img" / "redes"
SEG, FPS = 8, 30


def trilha(destino):
    sys.path.insert(0, str(AQUI))
    import radio
    a = radio.trilha_jornal(SEG + 1.0)[: int(radio.SR * SEG)]
    if a.ndim > 1:
        a = a.mean(axis=1)
    n = len(a)
    env = np.minimum(1, np.arange(n) / (radio.SR * 0.3)) * np.minimum(1, (n - np.arange(n)) / (radio.SR * 0.8))
    a = a * env
    a = a / (np.abs(a).max() or 1) * 0.6
    with wave.open(str(destino), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(radio.SR)
        w.writeframes((a * 32767).astype("<i2").tobytes())


def video(arte, som, saida):
    q = SEG * FPS
    filtro = (f"[0]scale=2160:-1,zoompan=z='1+0.06*on/{q}':x='iw/2-(iw/zoom/2)':y='(ih/2-(ih/zoom/2))*0.7':d={q}:s=1080x1920:fps={FPS},"
              f"fade=in:st=0:d=0.4,fade=out:st={SEG - 0.5}:d=0.5,format=yuv420p[v]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(arte), "-i", str(som), "-filter_complex", filtro,
                    "-map", "[v]", "-map", "1:a", "-t", str(SEG), "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-r", str(FPS),
                    "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", str(saida)], check=True)


def main():
    quantas = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    ordem = PASTA / "ordem.json"
    if not ordem.exists():
        print("reels: sem artes ainda"); return
    with tempfile.TemporaryDirectory() as t:
        som = Path(t) / "trilha.wav"
        trilha(som)
        feitos = 0
        for slug in json.loads(ordem.read_text("utf-8"))[:quantas]:
            arte = PASTA / f"{slug}-story.jpg"
            if not arte.exists():
                continue
            try:
                video(arte, som, PASTA / f"{slug}-reel.mp4"); feitos += 1
            except Exception as ex:
                print("reels", slug[:40], type(ex).__name__)
    print("reels feitos:", feitos)


if __name__ == "__main__":
    main()
