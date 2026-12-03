"""Guia comercial da Sariema a partir dos dados abertos do CNPJ (Receita Federal). Roda no GitHub uma vez por mês, sem IA.
Baixa os arquivos do mês mais recente, um por vez, e guarda só as empresas ATIVAS das 85 cidades do mapa.
Fica de fora quem é MEI ou empresário individual: o endereço e o nome costumam ser da própria pessoa (LGPD).
Saída: dados/guia/<cidade>.json e dados/guia/indice.json.   Uso: python guia_cnpj.py [--partes=0,1] [--pasta=tmp]"""
import csv, io, json, os, re, sys, tempfile, time, unicodedata, urllib.request, zipfile
from base64 import b64encode
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).parent
SAIDA = AQUI / "dados" / "guia"
BASE = "https://arquivos.receitafederal.gov.br/public.php/webdav/Dados/Cadastros/CNPJ/"
TOKEN = os.environ.get("RFB_TOKEN", "gn672Ad4CF8N6TK")  # código público da pasta de dados abertos da Receita
CAB = {"Authorization": "Basic " + b64encode((TOKEN + ":").encode()).decode(), "User-Agent": "SariemaNoticias-guia/1.0 (+https://sariema.com.br)"}
csv.field_size_limit(10 ** 7)

RAMOS = ["Comer e beber", "Mercados e padarias", "Saúde", "Campo e agro", "Carro e moto", "Casa e construção", "Moda e beleza", "Lojas",
         "Educação", "Hospedagem", "Lazer e cultura", "Transporte", "Imóveis", "Bancos e finanças", "Tecnologia", "Atacado e distribuição", "Indústria", "Serviços", "Outros"]
REGRAS = [  # prefixo do CNAE -> ramo (o mais comprido vence)
    ("56", "Comer e beber"), ("1091", "Mercados e padarias"), ("4711", "Mercados e padarias"), ("4712", "Mercados e padarias"), ("472", "Mercados e padarias"),
    ("4771", "Saúde"), ("4772", "Saúde"), ("4773", "Saúde"), ("4774", "Saúde"), ("86", "Saúde"), ("87", "Saúde"), ("88", "Saúde"),
    ("01", "Campo e agro"), ("02", "Campo e agro"), ("03", "Campo e agro"), ("75", "Campo e agro"), ("1066", "Campo e agro"), ("4623", "Campo e agro"), ("4683", "Campo e agro"), ("4692", "Campo e agro"), ("4661", "Campo e agro"),
    ("45", "Carro e moto"), ("4731", "Carro e moto"), ("4732", "Carro e moto"),
    ("41", "Casa e construção"), ("42", "Casa e construção"), ("43", "Casa e construção"), ("474", "Casa e construção"), ("475", "Casa e construção"), ("4679", "Casa e construção"),
    ("478", "Moda e beleza"), ("9602", "Moda e beleza"), ("14", "Moda e beleza"), ("15", "Moda e beleza"),
    ("47", "Lojas"), ("85", "Educação"), ("55", "Hospedagem"), ("90", "Lazer e cultura"), ("91", "Lazer e cultura"), ("92", "Lazer e cultura"), ("93", "Lazer e cultura"),
    ("49", "Transporte"), ("50", "Transporte"), ("51", "Transporte"), ("52", "Transporte"), ("53", "Transporte"), ("68", "Imóveis"),
    ("64", "Bancos e finanças"), ("65", "Bancos e finanças"), ("66", "Bancos e finanças"), ("61", "Tecnologia"), ("62", "Tecnologia"), ("63", "Tecnologia"),
    ("46", "Atacado e distribuição")] + [(f"{i:02d}", "Indústria") for i in range(5, 34)] + [(f"{i:02d}", "Serviços") for i in list(range(35, 40)) + list(range(69, 83)) + [94, 95, 96, 97]]
REGRAS.sort(key=lambda r: -len(r[0]))
MIUDAS = {"de", "da", "do", "das", "dos", "e", "em", "a", "o", "para", "com"}
SIGLAS = re.compile(r"^(ltda|me|epp|eireli|s/?a|cia|mg|br|ii|iii|iv|cpf|cnpj|sa)$", re.I)


def tira_acento(t):
    return unicodedata.normalize("NFD", t).encode("ascii", "ignore").decode().upper().strip()


def slugar(t):
    return re.sub(r"[^a-z0-9]+", "-", tira_acento(t).lower()).strip("-")


def bonito(t):
    t = re.sub(r"\s+", " ", (t or "").strip())
    if not t or not t.isupper():
        return t
    out = []
    for i, p in enumerate(t.lower().split(" ")):
        out.append(p.upper() if SIGLAS.match(p) else p if (i and p in MIUDAS) else p[:1].upper() + p[1:])
    return " ".join(out)


def ramo(cnae):
    for pre, r in REGRAS:
        if cnae.startswith(pre):
            return RAMOS.index(r)
    return RAMOS.index("Outros")


def pega(url, destino, tentativas=4):
    for k in range(tentativas):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=CAB), timeout=120) as r, open(destino, "wb") as f:
                while True:
                    b = r.read(1 << 20)
                    if not b:
                        return
                    f.write(b)
        except Exception as e:
            print("  tentativa", k + 1, "falhou:", e)
            time.sleep(10 * (k + 1))
    raise SystemExit("ERRO: não consegui baixar " + url)


def ultimo_mes():
    req = urllib.request.Request(BASE, method="PROPFIND", headers={**CAB, "Depth": "1"})
    x = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
    return sorted(set(re.findall(r"(\d{4}-\d{2})/?</d:href>", x)))[-1]


def linhas(zipado):
    with zipfile.ZipFile(zipado) as z:
        with z.open(z.namelist()[0]) as f:
            yield from csv.reader(io.TextIOWrapper(f, encoding="latin-1", newline=""), delimiter=";", quotechar='"')


def baixa_todos(url, nomes, tmp):
    """Baixa os arquivos, 3 por vez; se a conexão cair, continua de onde parou (a Receita corta downloads longos)."""
    import shutil as sh, subprocess as sp
    from concurrent.futures import ThreadPoolExecutor
    if not sh.which("curl"):
        for n in nomes:
            pega(url + n, tmp / n)
        return
    def um(n):
        for k in range(8):
            r = sp.run(["curl", "-sS", "-L", "-C", "-", "--retry", "5", "--retry-all-errors", "--retry-delay", "15", "--speed-limit", "20000", "--speed-time", "90",
                        "-u", TOKEN + ":", "-A", CAB["User-Agent"], "-o", str(tmp / n), url + n])
            if r.returncode == 0:
                print("  baixado", n, (tmp / n).stat().st_size // 2**20, "MB", flush=True)
                return
            print("  ", n, "caiu (código", r.returncode, "), tentativa", k + 1, "de 8; continuando de onde parou", flush=True)
            time.sleep(20)
        raise SystemExit("ERRO: não consegui baixar " + n)
    with ThreadPoolExecutor(3) as ex:
        list(ex.map(um, nomes))


def filtra(zipado, padrao=None, arq_padroes=None):
    """Linhas do CSV de dentro do zip; no Linux, o grep separa antes (bem mais rápido que o Python)."""
    import shutil as sh, subprocess as sp
    if sh.which("unzip") and sh.which("grep"):
        g = ["grep", "-a", "-F"] + (["-f", str(arq_padroes)] if arq_padroes else [padrao])
        un = sp.Popen(["unzip", "-p", str(zipado)], stdout=sp.PIPE)
        gr = sp.Popen(g, stdin=un.stdout, stdout=sp.PIPE); un.stdout.close()
        yield from csv.reader(io.TextIOWrapper(gr.stdout, encoding="latin-1", newline=""), delimiter=";", quotechar='"')
        gr.wait(); un.wait()
    else:
        for c in linhas(zipado):
            if (padrao and padrao.strip(";").strip('"') in c) or arq_padroes:
                yield c


def main():
    arg = dict(a.lstrip("-").split("=", 1) for a in sys.argv[1:] if "=" in a)
    partes = [int(x) for x in arg.get("partes", "0,1,2,3,4,5,6,7,8,9").split(",")]
    tmp = Path(arg.get("pasta") or tempfile.mkdtemp(prefix="cnpj-"))
    tmp.mkdir(parents=True, exist_ok=True)
    mes = ultimo_mes(); url = BASE + mes + "/"
    print("Base da Receita:", mes, flush=True)
    cidades = json.loads((AQUI / "dados" / "mapa.json").read_text("utf-8"))
    alvo = {tira_acento(c): c for c in cidades}
    # municípios: código da Receita -> nossa cidade (só MG)
    pega(url + "Municipios.zip", tmp / "Municipios.zip")
    todos = {cod: nome for cod, nome in linhas(tmp / "Municipios.zip")}
    pega(url + "Cnaes.zip", tmp / "Cnaes.zip")
    cnaes = {cod: bonito(d) for cod, d in linhas(tmp / "Cnaes.zip")}
    # 1) estabelecimentos ativos em MG nas nossas cidades
    baixa_todos(url, [f"Estabelecimentos{i}.zip" for i in partes] + [f"Empresas{i}.zip" for i in partes] + ["Simples.zip"], tmp)
    print("arquivos baixados", flush=True)
    est = {}
    for i in partes:
        arq = tmp / f"Estabelecimentos{i}.zip"
        for c in filtra(arq, ';"MG";'):
            if len(c) < 28 or c[19] != "MG" or c[5] != "02":
                continue
            cid = alvo.get(tira_acento(todos.get(c[20], "")))
            if cid:
                est.setdefault(c[0], []).append((cid, c))
        arq.unlink()
        print("  parte", i, "até agora:", sum(len(v) for v in est.values()), "estabelecimentos ativos nas nossas cidades", flush=True)
    pad = tmp / "basicos.txt"
    pad.write_text("".join(f'"{b}";\n' for b in est), "latin-1")
    # 2) tira MEI
    mei = {c[0] for c in filtra(tmp / "Simples.zip", arq_padroes=pad) if c and c[0] in est and len(c) > 4 and c[4] == "S"}
    (tmp / "Simples.zip").unlink()
    print("MEI fora:", len(mei), flush=True)
    # 3) razão social e natureza jurídica (empresário individual fica fora)
    razao = {}
    for i in partes:
        arq = tmp / f"Empresas{i}.zip"
        for c in filtra(arq, arq_padroes=pad):
            if c and c[0] in est and c[0] not in mei:
                razao[c[0]] = (c[1], c[2])
        arq.unlink()
    print("empresas com razão social:", len(razao), flush=True)
    por = {}
    for base, L in est.items():
        if base in mei or base not in razao:
            continue
        rs, nat = razao[base]
        if not nat.startswith("2") or nat in ("2135", "2305"):  # só empresas (2xxx); fora empresário individual e Eireli
            continue
        for cid, c in L:
            nome = bonito(c[4]) or bonito(rs)
            end = " ".join(x for x in (bonito(c[13]), bonito(c[14])) if x) + (", " + c[15] if c[15] and c[15] != "S/N" else "")
            tel = f"({c[21]}) {c[22][:-4]}-{c[22][-4:]}" if c[21] and len(c[22]) >= 8 else ""
            tel2 = f"({c[23]}) {c[24][:-4]}-{c[24][-4:]}" if c[23] and len(c[24]) >= 8 else ""
            cnpj = f"{c[0][:2]}.{c[0][2:5]}.{c[0][5:8]}/{c[1]}-{c[2]}"
            item = {"n": nome, "r": ramo(c[11]), "a": cnaes.get(c[11], ""), "e": end, "b": bonito(c[17]), "t": tel, "j": cnpj, "m": c[3] == "1"}
            if tel2 and tel2 != tel:
                item["t2"] = tel2  # segundo telefone da Receita (muitas vezes é o celular/WhatsApp)
            por.setdefault(cid, []).append(item)
    SAIDA.mkdir(parents=True, exist_ok=True)
    for f in SAIDA.glob("*.json"):
        f.unlink()
    indice = {"mes": mes, "gerado": datetime.now().isoformat(timespec="minutes"), "ramos": RAMOS, "cidades": {}}
    for cid in cidades:
        L = sorted(por.get(cid, []), key=lambda x: (x["r"], x["n"]))
        (SAIDA / f"{slugar(cid)}.json").write_text(json.dumps(L, ensure_ascii=False, separators=(",", ":")), "utf-8")
        cont = {}
        for x in L:
            cont[x["r"]] = cont.get(x["r"], 0) + 1
        indice["cidades"][cid] = {"n": len(L), "ramos": cont}
    (SAIDA / "indice.json").write_text(json.dumps(indice, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print("Guia pronto:", sum(v["n"] for v in indice["cidades"].values()), "empresas em", sum(1 for v in indice["cidades"].values() if v["n"]), "cidades")


if __name__ == "__main__":
    main()
