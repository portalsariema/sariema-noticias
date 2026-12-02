"""Vigia do portal: roda de hora em hora no GitHub, sem IA e sem o Claude.
Confere o site, a rádio, as cotações, a API e a última atualização. Se algo passageiro falhou, pede uma atualização nova
(conserto automático). Se continuar com problema, abre um aviso (issue) no GitHub, que chega por e-mail; quando volta ao normal, fecha o aviso.
Uso no GitHub: python vigia.py   (variáveis GITHUB_TOKEN e GITHUB_REPOSITORY vêm do próprio GitHub)"""
import json, os, sys, time, urllib.request
from datetime import datetime, timezone

SITE = "https://sariema.com.br"
API = "https://sariema-noticias-api.portalsariema.workers.dev"
REPO = os.environ.get("GITHUB_REPOSITORY", "portalsariema/sariema-noticias")
TK = os.environ.get("GITHUB_TOKEN", "")
TITULO = "Vigia: problema no portal"


def pega(url, cab=None, tempo=30):
    r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (vigia Sariema)", **(cab or {})}), timeout=tempo)
    return r.status, r.read()


def gh(caminho, dados=None, metodo=None):
    req = urllib.request.Request(f"https://api.github.com/repos/{REPO}{caminho}", data=json.dumps(dados).encode() if dados is not None else None,
                                 headers={"Authorization": "Bearer " + TK, "Accept": "application/vnd.github+json", "User-Agent": "vigia-sariema"}, method=metodo)
    with urllib.request.urlopen(req, timeout=30) as r:
        t = r.read()
        return json.loads(t) if t else {}


def checar():
    erros, conserta = [], False
    for p in ["/", "/estilo.css", "/site.js", "/radio.js", "/radio/radio.json", "/rss.xml", "/sitemap.xml", "/cidade/coromandel/"]:
        try:
            st, corpo = pega(SITE + p + "?v=" + str(int(time.time())))
            if st != 200 or len(corpo) < 300:
                erros.append(f"{p} respondeu {st} com {len(corpo)} bytes")
        except Exception as e:
            erros.append(f"{p} não abriu: {e}")
    try:
        _, b = pega(SITE + "/radio/boletim.json?v=" + str(int(time.time())))
        j = json.loads(b)
        if not j:
            raise ValueError("vazio")
    except Exception as e:
        erros.append(f"Rádio sem o Jornal da Sariema (boletim.json): {e}"); conserta = True
    try:
        _, b = pega(SITE + "/dados/cotacoes.json?v=" + str(int(time.time())))
        nomes = {i["n"] for i in json.loads(b)["itens"]}
        if "Dólar" not in nomes:
            erros.append("Faixa de cotações sem o dólar"); conserta = True
    except Exception as e:
        erros.append(f"Cotações não abriram: {e}"); conserta = True
    try:
        st, b = pega(API + "/health", {"Origin": "https://sariema-painel.pages.dev"})
        if st != 200 or not json.loads(b).get("ok"):
            erros.append("API do painel sem resposta certa")
    except Exception as e:
        erros.append(f"API do painel não respondeu: {e}")
    try:  # robô de matérias: no horário de trabalho, não pode passar 3 horas sem publicar
        st, b = pega(API + "/publico/robo-status", {"Origin": "https://sariema-painel.pages.dev"})
        r = json.loads(b)
        if r.get("robo_ligado") and r.get("publicar"):
            h = int(r["agora"][11:13]); ult = r.get("ultima_publicacao_auto")
            horas = (datetime.fromisoformat(r["agora"][:16]) - datetime.fromisoformat(ult[:16])).total_seconds() / 3600 if ult else 99
            if 9 <= h <= 22 and ((horas > 3 and (r.get("motivos") or {}).get("na_fila", 0) > 0) or (h >= 12 and r.get("pautas_hoje", 0) == 0)):  # só avisa se há matéria com foto pronta e parada, ou se o robô não buscou pautas
                erros.append(f"Robô de matérias sem publicar há {horas:.0f} h. Hoje: {r['pautas_hoje']} pautas, {r['reescritas_hoje']} reescritas pela IA, {r['com_capa_hoje']} com capa; prontas paradas: {r['prontas_nao_publicadas']} {r.get('motivos')}; IA ligada: {r.get('ia')}")
    except Exception as e:
        print("robo-status indisponível (cole o worker v38):", e)
    if TK:
        try:
            runs = [r for r in gh("/actions/workflows/deploy-pages.yml/runs?per_page=6")["workflow_runs"] if r["status"] == "completed"]
            if runs and all(r["conclusion"] not in ("success", "cancelled") for r in runs[:2]):
                erros.append(f"As duas últimas atualizações do site falharam ({runs[0]['html_url']})"); conserta = True
            if runs:
                fim = datetime.fromisoformat(runs[0]["updated_at"].replace("Z", "+00:00"))
                if (datetime.now(timezone.utc) - fim).total_seconds() > 3 * 3600:
                    erros.append("O site não se atualiza há mais de 3 horas"); conserta = True
        except Exception as e:
            erros.append(f"Não consegui ler as atualizações no GitHub: {e}")
    return erros, conserta


def main():
    erros, conserta = checar()
    agora = datetime.now(timezone.utc).astimezone().strftime("%d/%m/%Y %H:%M")
    if conserta and TK:
        try:
            gh("/actions/workflows/deploy-pages.yml/dispatches", {"ref": "main"}, "POST")
            print("conserto: pedi uma atualização nova do site")
        except Exception as e:
            print("conserto falhou:", e)
    print("\n".join(erros) if erros else "tudo certo")
    if not TK:
        return
    abertos = [i for i in gh("/issues?state=open&per_page=30") if i.get("title") == TITULO and "pull_request" not in i]
    if erros:
        texto = f"Checagem de {agora} (UTC):\n\n" + "\n".join("- " + x for x in erros) + ("\n\nJá pedi uma atualização nova do site para tentar consertar sozinho." if conserta else "") + "\n\nEste aviso fecha sozinho quando tudo voltar ao normal."
        if abertos:
            gh(f"/issues/{abertos[0]['number']}/comments", {"body": texto}, "POST")
        else:
            gh("/issues", {"title": TITULO, "body": texto}, "POST")
    else:
        for i in abertos:
            gh(f"/issues/{i['number']}/comments", {"body": f"Tudo normal de novo ({agora} UTC). Fechando o aviso."}, "POST")
            gh(f"/issues/{i['number']}", {"state": "closed"}, "PATCH")


if __name__ == "__main__":
    main()
