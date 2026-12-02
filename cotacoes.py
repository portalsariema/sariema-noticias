"""Cotações para a faixa do portal (e para a rádio): dólar e euro (AwesomeAPI) e indicadores do agro do Cepea/Esalq-USP.
Roda no GitHub a cada atualização do site, sem IA: python cotacoes.py [pasta_saida]
Se uma fonte falhar, mantém o resto; nunca inventa número."""
import json, re, sys, urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

UA = {"User-Agent": "Mozilla/5.0 (compatible; SariemaNoticias/1.0; +https://sariema.com.br)"}
BR = timezone(timedelta(hours=-3))
CEPEA = [("Soja", "soja", "sc 60 kg"), ("Milho", "milho", "sc 60 kg"), ("Café arábica", "cafe", "sc 60 kg"), ("Boi gordo", "boi-gordo", "@"), ("Leite", "leite", "litro")]


def pegar(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read().decode("utf-8", "replace")


def num(s):
    return float(s.replace(".", "").replace(",", "."))


def coletar():
    """Lista de cotações do dia (sem gravar arquivo)."""
    itens = []
    try:
        j = json.loads(pegar("https://economia.awesomeapi.com.br/json/last/USD-BRL,EUR-BRL"))
        for k, n in (("USDBRL", "Dólar"), ("EURBRL", "Euro")):
            x = j[k]
            itens.append(dict(n=n, v=round(float(x["bid"]), 2), var=round(float(x["pctChange"]), 2), un="", fonte="AwesomeAPI"))
    except Exception as e:
        print("câmbio falhou:", e)
    for nome, slug, un in CEPEA:
        try:
            h = pegar(f"https://www.cepea.org.br/br/indicador/{slug}.aspx")
            t = h[h.find('id="imagenet-indicador1"'):]
            linha = re.search(r"<tr>\s*<td>(\d{2}/\d{2}/\d{4})</td>\s*<td>([\d.,]+)</td>\s*<td>([-\d.,]+)%?</td>", t)
            if linha:
                itens.append(dict(n=nome, v=num(linha.group(2)), var=num(linha.group(3)), un=un, d=linha.group(1), fonte="Cepea/Esalq-USP"))
        except Exception as e:
            print(nome, "falhou:", e)
    return itens


def main(saida):
    itens = coletar()
    if not itens:
        sys.exit("nenhuma cotação; mantendo a anterior")
    out = dict(gerado=datetime.now(BR).isoformat(timespec="minutes"), itens=itens)
    p = Path(saida) / "cotacoes.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, ensure_ascii=False), "utf-8")
    print("cotações:", ", ".join(f"{i['n']} {i['v']}" for i in itens))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / "publico" / "dados")
