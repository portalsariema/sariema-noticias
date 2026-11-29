"""Coloca o portal no ar pelo GitHub Pages.
  python no_ar.py conta/repositorio              estreia no endereço do GitHub (fora do Google)
  python no_ar.py dominio sariemanoticias.com.br depois que o domínio apontar para o GitHub: liga o domínio e entra no Google
  python no_ar.py                                só atualiza o que mudou"""
import json, os, re, subprocess, sys, time
from pathlib import Path

import canais

AQUI = Path(__file__).parent
CFG = AQUI / "config.json"


def gravar(p, v):
    p.write_text(json.dumps(v, ensure_ascii=False, indent=2), "utf-8")


def main(a):
    c, k = canais.conf(), json.loads(CFG.read_text("utf-8"))
    if a and a[0] == "dominio":
        d = a[1].lower().removeprefix("https://").removeprefix("www.").strip("/")
        if not re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+", d):
            sys.exit("ERRO: domínio inválido")
        k.update(dominio="www." + d, endereco="https://www." + d, em_teste=False)
        gravar(CFG, k)
    elif a:
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", a[0]):
            sys.exit("ERRO: use conta/repositorio")
        conta, repo = a[0].split("/")
        c["repo"] = a[0]
        gravar(canais.ARQ, c)
        if not k.get("dominio"):
            k.update(endereco=f"https://{conta.lower()}.github.io" + ("" if repo.lower() == f"{conta.lower()}.github.io" else f"/{repo}"), em_teste=True)
            gravar(CFG, k)
    if not canais.ligados()["site"]:
        sys.exit("ERRO: falta a chave GITHUB_TOKEN_PORTAL no config/.env ou o repositório")
    r = subprocess.run([sys.executable, str(AQUI / "gerar.py")], capture_output=True, text=True, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    if r.returncode:
        sys.exit("ERRO: o site não montou\n" + r.stderr[-400:])
    try:
        base, cab = f"{canais.GH}/repos/{canais.conf()['repo']}", {"Authorization": "Bearer " + canais.chave("GITHUB_TOKEN_PORTAL"), "Accept": "application/vnd.github+json"}
        print("arquivos enviados:", canais.subir_site(AQUI / "publico"))
        try:
            canais.pedir(f"{base}/pages", dict(source=dict(branch=canais.conf()["ramo"], path="/")), cab)
            print("GitHub Pages ligado")
        except canais.Erro as ex:
            if str(ex)[:3] != "409":   # 409 = já estava ligado
                print("Ligue à mão: no repositório, Settings > Pages > Deploy from a branch > main. Motivo:", ex)
    except canais.Erro as ex:
        sys.exit(f"ERRO: {ex}")
    end = json.loads(CFG.read_text("utf-8"))["endereco"]
    print("NO AR:" if canais.esperar_no_ar(end + "/", 300) else "Enviado, mas ainda não abriu (o GitHub pode levar alguns minutos):", end)


main(sys.argv[1:])
