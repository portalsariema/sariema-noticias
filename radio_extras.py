"""Programetes da Rádio Sariema que o robô do GitHub monta sozinho, sem IA:
- tempo(): tempo e temperatura em Coromandel (Open-Meteo, grátis, sem chave), lido no começo do jornal;
- esporte(): Sariema Esportes, com resultados e próximos jogos (placar público da ESPN) e manchetes de tênis, basquete, vôlei e ciclismo (RSS do ge);
- radar(): Radar BR-365, com os dados do painel do movimento (www.movimentobr365.com.br);
- humor(): Hora do Riso da Sariema, com causos e anedotas gravados uma vez (python radio.py preparar --so-humor).
Se uma fonte falhar, o programete fica de fora e a rádio segue."""
import json, re, shutil, tempfile, urllib.request
from datetime import datetime, timedelta, timezone

import numpy as np

import radio as R

UA = {"User-Agent": "RadioSariema/1.0"}
DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]


def pegar(url, texto=False):
    x = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read().decode("utf-8", "replace")
    return x if texto else json.loads(x)


def as_horas(d):
    h, m = d.hour, d.minute
    nome = {0: "meia-noite", 12: "meio-dia"}.get(h) or R.HORA.get(h, str(h))
    if h in (0, 12):
        return f"à {nome}" + (f" e {m}" if m else "")
    return f"às {nome}" + (f" e {m}" if m else (" hora" if h == 1 else " horas"))


def quando(d, agora):
    dd = (d.date() - agora.date()).days
    return {0: "hoje", 1: "amanhã", -1: "ontem"}.get(dd, DIAS[d.weekday()] + ("-feira" if d.weekday() < 5 else ""))


# ---------- tempo ----------
CEU = {0: "céu limpo", 1: "poucas nuvens", 2: "céu parcialmente nublado", 3: "céu nublado", 45: "neblina", 48: "neblina",
       51: "garoa", 53: "garoa", 55: "garoa", 61: "chuva fraca", 63: "chuva", 65: "chuva forte", 80: "pancadas de chuva",
       81: "pancadas de chuva", 82: "chuva forte", 95: "trovoada", 96: "trovoada com granizo", 99: "trovoada com granizo"}


def tempo():
    w = pegar("https://api.open-meteo.com/v1/forecast?latitude=-18.47&longitude=-47.2&current=temperature_2m,weather_code"
              "&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max&timezone=America/Sao_Paulo&forecast_days=1")
    c, d = w["current"], w["daily"]
    t, mx, mn, ch = round(c["temperature_2m"]), round(d["temperature_2m_max"][0]), round(d["temperature_2m_min"][0]), d["precipitation_probability_max"][0] or 0
    chuva = "Chance de chuva alta, leve o guarda-chuva!" if ch >= 60 else "Pode chover." if ch >= 30 else "Chance de chuva baixa."
    graus = lambda n: f"{n} grau" if abs(n) == 1 else f"{n} graus"
    return f"O tempo agora em Coromandel: {graus(t)}, {CEU.get(c['weather_code'], 'tempo firme')}. Máxima de {graus(mx)} e mínima de {graus(mn)}. {chuva}"


# ---------- Sariema Esportes ----------
LIGAS = [("soccer/bra.1", "Brasileirão"), ("soccer/bra.copa_do_brazil", "Copa do Brasil"), ("soccer/conmebol.libertadores", "Libertadores"),
         ("soccer/conmebol.sudamericana", "Sul-Americana"), ("soccer/bra.2", "Série B"), ("soccer/uefa.champions", "Liga dos Campeões"),
         ("soccer/eng.1", "Campeonato Inglês"), ("soccer/esp.1", "Campeonato Espanhol"), ("basketball/nba", "NBA")]
RSS = [("tênis", "https://ge.globo.com/rss/ge/tenis/"), ("basquete", "https://ge.globo.com/rss/ge/basquete/"),
       ("vôlei", "https://ge.globo.com/rss/ge/volei/"), ("ciclismo", "https://ge.globo.com/rss/ge/ciclismo/")]


def jogos(agora):
    res, prox = [], []
    for liga, nome in LIGAS:
        try:
            evs = pegar(f"https://site.api.espn.com/apis/site/v2/sports/{liga}/scoreboard").get("events", [])
        except Exception:
            continue
        r, p = [], []
        for e in evs:
            try:
                d = datetime.fromisoformat(e["date"].replace("Z", "+00:00")).astimezone(R.BR)
                cs = sorted(e["competitions"][0]["competitors"], key=lambda c: c.get("homeAway") != "home")
                nomes = [c["team"].get("shortDisplayName") or c["team"]["displayName"] for c in cs]
                st = e["status"]["type"]["state"]
                if st == "post" and agora - d < timedelta(hours=40):
                    g = [int(float(c.get("score") or 0)) for c in cs]
                    if g[0] == g[1]:
                        r.append(f"{nomes[0]} e {nomes[1]} empataram em {g[0]} a {g[1]}.")
                    else:
                        v, pe = (0, 1) if g[0] > g[1] else (1, 0)
                        r.append(f"{nomes[v]} {'bateu' if len(r) % 2 else 'venceu'} {'o ' if 'nba' not in liga else 'o '}{nomes[pe]} por {g[v]} a {g[pe]}.")
                elif st == "pre" and timedelta(0) < d - agora < timedelta(hours=48):
                    p.append(f"{quando(d, agora).capitalize()}, {as_horas(d)}: {nomes[0]} e {nomes[1]}.")
            except Exception:
                continue
        if r:
            res.append((nome, r[:4]))
        if p:
            prox.append((nome, p[:4]))
    return res, prox


def manchetes_rss(agora):
    out = []
    for esp, url in RSS:
        try:
            x = pegar(url, True)
        except Exception:
            continue
        L = []
        for it in re.findall(r"<item>(.*?)</item>", x, re.S):
            tit = R.html_texto((re.search(r"<title>(.*?)</title>", it, re.S) or [None, ""])[1])
            dt = (re.search(r"<pubDate>(.*?)</pubDate>", it) or [None, ""])[1]
            try:
                d = datetime.strptime(dt[5:25], "%d %b %Y %H:%M:%S").replace(tzinfo=timezone.utc)
            except ValueError:
                continue
            if tit and agora - d < timedelta(hours=30) and "assista" not in tit.lower() and "vídeo" not in tit.lower():
                L.append(tit.rstrip(".") + ".")
        if L:
            out.append((esp, L[:2]))
    return out


def esporte(tmp, agora):
    res, prox = jogos(agora)
    mch = manchetes_rss(agora)
    if not (res or prox or mch):
        return None
    A, B = R.VOZ, R.VOZ2
    P = [("voz", R.voz("Tá no ar o Sariema Esportes! Os resultados, os próximos jogos e o que rolou no esporte.", tmp, A, R.MANCHETE))]
    if res:
        P += [("sting", None), ("voz", R.voz("Vamos aos resultados!", tmp, B, R.MANCHETE))]
        for i, (liga, L) in enumerate(res[:5]):
            P.append(("voz", R.voz(f"{'Na' if liga in ('NBA', 'Libertadores', 'Copa do Brasil', 'Série B', 'Sul-Americana', 'Liga dos Campeões') else 'No'} {liga}: " + " ".join(L), tmp, (A, B)[i % 2])))
    if prox:
        P += [("sting", None), ("voz", R.voz("E vem jogo por aí! Anota na agenda:", tmp, A, R.MANCHETE))]
        for i, (liga, L) in enumerate(prox[:5]):
            P.append(("voz", R.voz(f"{liga}. " + " ".join(L), tmp, (B, A)[i % 2])))
    if mch:
        P += [("sting", None), ("voz", R.voz("E nos outros esportes:", tmp, B, R.MANCHETE))]
        for i, (esp, L) in enumerate(mch):
            P.append(("voz", R.voz(f"No {esp}: " + " ".join(L), tmp, (A, B)[i % 2])))
        P.append(("voz", R.voz("Com informações do portal gê é.", tmp, B)))
    P += [("sting", None), ("voz", R.voz("Esse foi o Sariema Esportes. A gente volta já, já, com mais!", tmp, A, R.MANCHETE))]
    return P


# ---------- Radar BR-365 ----------
CIDADES = {"Uberlandia": "Uberlândia", "Indianopolis": "Indianópolis", "Patrocinio": "Patrocínio", "Sao Goncalo do Abaete": "São Gonçalo do Abaeté",
           "Varjao de Minas": "Varjão de Minas", "Guimarania": "Guimarânia", "Presidente Olegario": "Presidente Olegário", "Joao Pinheiro": "João Pinheiro",
           "Irai de Minas": "Iraí de Minas", "Romaria": "Romaria"}


def tarifa_epr():
    """Valor da tarifa (carro de passeio) e a data de vigência, lidos do PDF mais novo publicado pela EPR. Sem dado, devolve None."""
    import io
    h = pegar("https://eprtriangulo.com.br/historico-de-tarifas/", True)
    pdfs = re.findall(r'href="([^"]+?\.pdf)"', h)
    if not pdfs:
        return None
    import pypdf
    b = urllib.request.urlopen(urllib.request.Request(pdfs[0], headers=UA), timeout=40).read()
    t = " ".join(p.extract_text() or "" for p in pypdf.PdfReader(io.BytesIO(b)).pages)
    v = re.search(r"Valor da Tarifa\s+(\d{1,3},\d{2})", t)
    d = re.search(r"Vigente desde (\d{2})/(\d{2})/(\d{4})", t)
    if not v:
        return None
    return v.group(1), (d.groups() if d else None)


MESES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
TIPO_EPR = {"Conservação": "serviço de conservação", "Operações Especiais": "operação especial", "Obras": "obra", "Acidente": "acidente", "Pane": "veículo com pane",
            "Interdição": "interdição", "Animal na pista": "animal na pista", "Incêndio": "incêndio às margens"}


def radar(tmp, agora):
    """Radar BR-365: o trecho com pedágio (Patrocínio a Uberlândia, concessão da EPR Triângulo): pista agora, acidentes recentes, tarifa e cuidado."""
    V, W = R.VOZ, R.VOZ2
    P = [("voz", R.voz("Radar BR três meia cinco! O boletim da rodovia no trecho com pedágio, entre Patrocínio e Uberlândia.", tmp, V, R.MANCHETE))]
    # condições da pista, informadas pela concessionária
    try:
        c = json.loads(pegar("https://eprtriangulo.com.br/wp-json/trbx-tor/v1/condicoes", True))
        itens = [i for i in c.get("itens", []) if i.get("nome_rodovia") == "BR-365"]
        if itens:
            frases = []
            for i in sorted(itens, key=lambda i: float(i.get("km") or 0))[:4]:
                tp = TIPO_EPR.get(i.get("tipo") or "", (i.get("tipo") or "ocorrência").lower())
                frases.append(f"{tp} no quilômetro {int(float(i['km']))}" + (", com interdição" if i.get("interdicao") else ""))
            P += [("sting", None), ("voz", R.voz(f"Como está a pista agora, segundo a concessionária EPR Triângulo: {len(itens)} {'ponto com atendimento' if len(itens) == 1 else 'pontos com atendimento'} na BR três meia cinco. "
                                                  + "; ".join(frases) + ". Atenção redobrada nesses trechos!", tmp, W))]
        else:
            P += [("sting", None), ("voz", R.voz("Segundo a concessionária EPR Triângulo, neste momento não há ocorrência informada na pista da BR três meia cinco.", tmp, W))]
    except Exception as e:
        print("radar: condições da EPR falharam", e)
    # acidentes recentes no trecho com pedágio, pelos dados do Movimento BR-365
    try:
        t = pegar("https://www.movimentobr365.com.br/dados.js", True)
        d = json.loads(t[t.index("{"): t.rindex("}") + 1])
        hoje = agora.date()
        dia = lambda a: datetime.strptime(a["data"], "%Y-%m-%d").date()
        conc = [a for a in d["acidentes"] if 474.6 <= float(a.get("km") or 0) <= 615]
        sem = sorted([a for a in conc if 0 <= (hoje - dia(a)).days <= 7], key=lambda a: (a["data"], a.get("hora") or ""), reverse=True)
        if sem:
            P += [("sting", None), ("voz", R.voz(f"Nos últimos sete dias, foram {len(sem)} {'acidente' if len(sem) == 1 else 'acidentes'} no trecho com pedágio.", tmp, V))]
            for i, a in enumerate([a for a in sem if (hoje - dia(a)).days <= 2][:3]):
                dd = (hoje - dia(a)).days
                q = "Hoje" if dd == 0 else "Ontem" if dd == 1 else f"No dia {dia(a).day}"
                cid = CIDADES.get(a.get("municipio", ""), a.get("municipio", ""))
                tipo = (a.get("tipo") or "acidente").lower()
                tipo = "um acidente" if tipo == "acidente" else tipo
                vit = "com vítimas ainda a confirmar" if a.get("vitimas_pendente") else (
                    f"com {a['mortos']} {'morte' if a['mortos'] == 1 else 'mortes'}" if a.get("mortos") else
                    f"com {a['feridos']} {'ferido' if a['feridos'] == 1 else 'feridos'}" if a.get("feridos") else "sem feridos informados")
                P.append(("voz", R.voz(f"{q}, no quilômetro {int(float(a['km']))}, em {cid}: {tipo}, {vit}.", tmp, (W, V)[i % 2])))
        else:
            P += [("sting", None), ("voz", R.voz("Nos últimos sete dias, nenhum acidente registrado no trecho com pedágio. Que continue assim!", tmp, V))]
    except Exception as e:
        print("radar: dados do movimento falharam", e)
    # tarifa em vigor (só fala se leu do documento da EPR)
    try:
        tf = tarifa_epr()
        if tf:
            v, vg = tf
            reais, cent = v.split(",")
            quando = f", em vigor desde {int(vg[0])} de {MESES[int(vg[1]) - 1]}" if vg else ""
            P += [("sting", None), ("voz", R.voz(f"O pedágio para carro de passeio está em {reais} reais e {int(cent)} centavos{quando}, nas praças de Monte Carmelo e de Indianópolis.", tmp, W))]
    except Exception as e:
        print("radar: tarifa falhou", e)
    P += [("sting", None), ("voz", R.voz("Motorista: reduza a velocidade nos trechos com obra, respeite a sinalização, não ultrapasse na faixa contínua e use sempre o cinto. Na estrada, todo cuidado é pouco!", tmp, V, R.MANCHETE)),
          ("voz", R.voz("Acompanhe o mapa dos acidentes no site do Movimento BR três meia cinco. Pedágio sem obra, não!", tmp, W))]
    return P


# ---------- Hora do Riso (gravada uma vez; python radio.py preparar --so-humor) ----------
# Piadas populares, contadas com personagens, suspense antes do final, "ba-dum-tss", risada de plateia e efeitos de cena.
# Quem fala: N = contador (Antonio), A = homem agudo, B = homem grave, F = mulher (Thalita), K = criança (Joãozinho).
# ("fx", nome) = efeito; ("...",) = suspense antes da piada final.
VOZES = {"N": ("pt-BR-AntonioNeural", dict(rate="+12%", pitch="+3Hz", volume="+12%")),
         "A": ("pt-BR-AntonioNeural", dict(rate="+16%", pitch="+12Hz", volume="+12%")),
         "B": ("pt-BR-AntonioNeural", dict(rate="+4%", pitch="-10Hz", volume="+12%")),
         "F": ("pt-BR-FranciscaNeural", dict(rate="+10%", pitch="+2Hz", volume="+10%")),
         "K": ("pt-BR-FranciscaNeural", dict(rate="+16%", pitch="+28Hz", volume="+10%"))}
CAUSOS = [
    [("N", "A professora pergunta pro Joãozinho:"), ("F", "Joãozinho, me diga cinco animais da África."), ("K", "Fácil, professora!"), ("...",), ("K", "Quatro leões e uma girafa!")],
    [("fx", "porta"), ("N", "O sujeito chega no restaurante, prova a sopa e chama:"), ("A", "Garçom! Garçom! Tem uma mosca na minha sopa!"), ("...",), ("B", "Fala baixo, moço, senão todo mundo vai querer!")],
    [("N", "O paciente entra no consultório:"), ("A", "Doutor, todo mundo me ignora!"), ("...",), ("B", "Próximo!")],
    [("fx", "relogio"), ("N", "Quatro da manhã. O marido chega em casa, e a mulher tá esperando na porta:"), ("F", "Isso é hora de chegar?!"), ("...",), ("B", "Claro que não, querida... mas é que todo lugar já fechou!")],
    [("N", "No médico:"), ("A", "Doutor, eu acho que eu sou um cachorro."), ("B", "Hum... e desde quando o senhor sente isso?"), ("...",), ("A", "Desde filhote, doutor!")],
    [("N", "A mãe do Joãozinho pergunta:"), ("F", "Filho, como foi na escola hoje?"), ("K", "Mãe, eu fui o único da sala que respondeu a pergunta da professora!"), ("F", "Que orgulho, meu filho! E qual era a pergunta?"), ("...",), ("K", "Quem quebrou a janela?")],
    [("fx", "porta"), ("N", "O sujeito entra na farmácia, todo nervoso:"), ("A", "Moço, o senhor tem remédio pra soluço?"), ("N", "O farmacêutico pula do balcão e grita:"), ("B", "BUUU!"), ("fx", "susto"), ("B", "Pronto! Passou o soluço?"), ("...",), ("A", "Não é pra mim não, moço! É pra minha mulher, que tá lá no carro!")],
    [("N", "O pescador chega todo orgulhoso:"), ("A", "Compadre, o peixe que eu peguei era deste tamanho!"), ("B", "E cadê a foto?"), ("...",), ("A", "A foto? Só a foto pesava dois quilos!")],
    [("fx", "telefone"), ("N", "A sogra liga pro genro:"), ("F", "Genro querido, eu vou passar quinze dias aí na sua casa!"), ("...",), ("B", "Que maravilha, sogrinha! E vai ficar hospedada onde?")],
    [("fx", "vento"), ("N", "Dois amigos atravessando o deserto. Um deles vai carregando a porta de um carro nas costas."), ("A", "Compadre, pra que essa porta de carro?"), ("...",), ("B", "Uai, se esquentar demais, é só eu abrir a janela!")],
    [("fx", "telefone"), ("N", "A mulher liga pro marido:"), ("F", "Amor, o carro tá com água no carburador."), ("B", "Água no carburador? Como é que você sabe?"), ("...",), ("F", "Porque ele tá dentro do lago!"), ("fx", "agua")],
    [("N", "O caipira vai no médico:"), ("B", "Doutor, dói quando eu aperto aqui... dói quando eu aperto aqui... e dói quando eu aperto aqui!"), ("...",), ("A", "O senhor quebrou o dedo!")],
    [("N", "O pai pergunta pro filho:"), ("B", "Filho, o que você quer ser quando crescer?"), ("K", "Lixeiro, pai!"), ("B", "Lixeiro? E por quê?"), ("...",), ("K", "Porque só trabalha uma vez por semana!")],
    [("N", "No restaurante, o cliente reclama:"), ("A", "Garçom! Esse frango tá cru!"), ("B", "Cru? Como é que o senhor sabe?"), ("...",), ("A", "Ele comeu metade do meu arroz!")],
    [("N", "O paciente desabafa:"), ("A", "Doutor, eu tô com um problema sério de memória."), ("B", "Desde quando?"), ("...",), ("A", "Desde quando o quê, doutor?")],
    [("N", "A professora explica o verbo:"), ("F", "Joãozinho, conjugue o verbo andar no presente."), ("K", "Eu ando, tu andas, ele anda..."), ("F", "Mais depressa, Joãozinho!"), ("...",), ("K", "Eu corro, tu corres, ele corre!"), ("fx", "correr")],
    [("N", "O que é que o pato falou pra pata?"), ("...",), ("A", "Vem quá!")],
    [("N", "Por que a vaca foi pro espaço?"), ("...",), ("A", "Pra se encontrar com a Via Láctea!")],
    [("N", "O Joãozinho chega atrasado na escola:"), ("F", "Joãozinho, por que você chegou atrasado?"), ("K", "Culpa da placa, professora!"), ("F", "Que placa?"), ("...",), ("K", "Tava escrito: Escola, devagar!")],
    [("N", "O bêbado tá procurando a chave embaixo do poste."), ("A", "O senhor perdeu a chave aqui?"), ("B", "Não... perdi lá do outro lado da rua."), ("A", "E por que tá procurando aqui?"), ("...",), ("B", "Porque aqui tá clarinho, uai!")],
    [("N", "O sujeito liga pro corpo de bombeiros:"), ("fx", "telefone"), ("A", "Alô, bombeiro? Pegou fogo na minha casa!"), ("B", "Calma! Como é que a gente chega aí?"), ("...",), ("A", "Uai, de caminhão vermelho, não é não?")],
    [("N", "Na sala de aula:"), ("F", "Joãozinho, se você tem dez reais e pede mais dez pro seu pai, com quanto você fica?"), ("K", "Com dez reais, professora."), ("F", "Você não sabe matemática, Joãozinho!"), ("...",), ("K", "A senhora é que não conhece o meu pai!")],
    [("N", "O sujeito chega no hotel:"), ("A", "Moço, quanto é a diária?"), ("B", "Cem reais no primeiro andar, oitenta no segundo e cinquenta no terceiro."), ("...",), ("A", "Ah, não... o seu hotel é que não é alto o suficiente pra mim!")],
    [("N", "O cachorro do vizinho late a noite inteira."), ("fx", "latido"), ("A", "Compadre, esse seu cachorro não deixa ninguém dormir!"), ("...",), ("B", "Pois é, compadre... nem ele!")],
]
APRESENTA = ["É hora da Hora do Riso da Sariema!", "Atenção, que tá começando a Hora do Riso da Sariema!", "Hora do Riso da Sariema! Prepara que essa é boa!"]
FECHA = ["Essa foi da Hora do Riso da Sariema! Manda a sua piada pro nosso WhatsApp!", "Hahaha! Hora do Riso, aqui na Rádio Sariema!", "Rir faz bem! Você tá ouvindo a Rádio Sariema!"]


def _sintese():
    """Efeitos feitos aqui mesmo (sem licença de terceiros): ba-dum-tss, boing, apito de suspense, telefone, água, vento."""
    sr, rng = R.SR, np.random.default_rng(7)
    t = lambda s: np.arange(int(sr * s)) / sr
    def st(x):
        x = np.asarray(x, np.float32)
        return np.stack([x, x], 1)
    def tambor(f0, dur=0.22):
        tt = t(dur); return np.sin(2 * np.pi * f0 * tt * (1 - 0.35 * tt / dur)) * np.exp(-tt * 18) + 0.25 * rng.standard_normal(len(tt)) * np.exp(-tt * 40)
    prato = (rng.standard_normal(int(sr * 1.1)) * np.exp(-t(1.1) * 3.2))
    prato = np.convolve(prato, [1, -1], "same") * 0.35
    bdt = np.zeros(int(sr * 1.5))
    for ini, x in ((0.0, tambor(190)), (0.17, tambor(150)), (0.36, prato)):
        i = int(sr * ini); bdt[i: i + len(x)] += x[: len(bdt) - i]
    tt = t(0.6); boing = np.sin(2 * np.pi * (300 - 160 * tt) * tt + 4 * np.sin(2 * np.pi * 9 * tt)) * np.exp(-tt * 4)
    tt = t(0.9); apito = np.sin(2 * np.pi * np.cumsum(500 + 700 * tt / 0.9) / sr) * np.minimum(1, (0.9 - tt) * 8) * 0.5
    tt = t(1.6); toque = (np.sin(2 * np.pi * 440 * tt) + np.sin(2 * np.pi * 480 * tt)) * ((tt % 0.8) < 0.5) * 0.25
    agua = np.convolve(rng.standard_normal(int(sr * 0.9)), np.ones(40) / 40, "same") * np.exp(-t(0.9) * 4) * 2.5
    vento = np.convolve(rng.standard_normal(int(sr * 2.2)), np.ones(300) / 300, "same") * np.sin(np.pi * t(2.2) / 2.2) * 6
    corre = np.concatenate([np.concatenate([tambor(90, 0.09) * 0.5, np.zeros(int(sr * 0.06))]) for _ in range(8)])
    return {k: R.nivel(st(v), n) for k, v, n in (("badumtss", bdt, -17), ("boing", boing, -20), ("suspense", apito, -24), ("telefone", toque, -22), ("agua", agua, -22), ("vento", vento, -26), ("correr", corre, -22))}


def humor():
    """Grava os causos em fonte/radio/humor/ (uma vez, no PC). Devolve a lista para o radio.json."""
    pasta = R.FONTE / "humor"
    shutil.rmtree(pasta, ignore_errors=True)
    pasta.mkdir(parents=True, exist_ok=True)
    sfx = R.AQUI.parent / "motor" / "trilhas" / "sfx"
    ef = R.ORIG / "efeitos"
    FX = _sintese()
    FX.update(porta=R.nivel(R.ler(sfx / "porta-ar.mp3"), -24), susto=R.nivel(R.ler(sfx / "impacto.mp3"), -18), relogio=R.nivel(R.ler(sfx / "tique-relogio.mp3"), -24),
              latido=FX["boing"])
    risadas = [R.rampa(R.nivel(R.aparar(R.ler(ef / n)), -19), 0.05, 1.2) for n in ("risada-curta.wav", "risada.wav", "risada-palmas.wav")]
    risadas = [r[: int(R.SR * 5.5)] if len(r) > R.SR * 5.5 else r for r in risadas]
    risadas = [R.rampa(r, 0.05, 1.0) for r in risadas]
    musica = R.ler(R.ORIG / "originais" / "Happy Bee.mp3", 8, 9)  # vinheta: Kevin MacLeod, CC BY
    vin = R.rampa(R.nivel(musica, -17), 0.2, 1.5)
    eco = lambda x: x + 0.32 * np.pad(x, ((int(R.SR * 0.13), 0), (0, 0)))[: len(x)] + 0.16 * np.pad(x, ((int(R.SR * 0.26), 0), (0, 0)))[: len(x)]
    L = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, causo in enumerate(CAUSOS):
            # abertura: música + voz com eco por cima
            chamada = eco(R.voz(APRESENTA[i % 3], tmp, R.VOZ, dict(rate="+14%", pitch="+5Hz", volume="+20%")))
            ab = vin.copy()
            ab[int(R.SR * 0.6): int(R.SR * 0.6) + len(chamada)] = ab[int(R.SR * 0.6): int(R.SR * 0.6) + len(chamada)] * 0.45 + chamada[: len(ab) - int(R.SR * 0.6)]
            partes = [R.sariema(0.9), ab[: int(R.SR * 0.6) + len(chamada) + int(R.SR * 1.4)], R.silencio(0.2)]
            for item in causo:
                if item[0] == "fx":
                    partes += [FX[item[1]], R.silencio(0.1)]
                elif item[0] == "...":
                    partes += [R.silencio(0.35), FX["suspense"][: int(R.SR * 0.5)] * 0.6, R.silencio(0.25)]
                else:
                    v, tom = VOZES[item[0]]
                    partes += [R.voz(item[1], tmp, v, tom), R.silencio(0.22)]
            # final: ba-dum-tss + plateia rindo + recado
            partes += [R.silencio(0.15), FX["badumtss"], risadas[i % 3] * 0.9, R.voz(FECHA[i % 3], tmp, R.VOZ2, R.MANCHETE), R.silencio(0.2)]
            x = np.concatenate([np.asarray(p, np.float32) for p in partes])
            d = R.gravar(R.rampa(x, 0, 0.4), pasta / f"{i + 1:02d}.mp3", 96)
            L.append(dict(f=f"humor/{i + 1:02d}.mp3", d=d, t="Hora do Riso da Sariema", a=causo[0][1][:60] if causo[0][0] != "fx" else causo[1][1][:60]))
            print("causo", i + 1, d)
    return L


# ---------- Vinhetas de Natal (gravadas uma vez; python radio.py preparar --so-natal) ----------
NATAL_FALAS = [
    [("N", "Neste Natal..."), ("V", "a Rádio Sariema toca com você!")],
    [("V", "Rádio Sariema!"), ("N", "Boas festas, Coromandel!")],
    [("N", "É Natal na Rádio Sariema:"), ("V", "música, notícia e muita alegria!")],
    [("V", "A Sariema cantou, a notícia chegou..."), ("N", "e neste Natal, a festa chegou!")],
    [("P", "Ho ho ho! Até o Papai Noel tá ouvindo a Rádio Sariema!")],   # numa fala só: o corte das vozes novas separa nas pausas
    [("N", "Rádio Sariema."), ("V", "A sua companhia nas festas, em Coromandel e em toda a região!")],
    [("V", "Feliz Natal"), ("N", "e um Ano Novo cheio de boas notícias!"), ("V", "Rádio Sariema!")],
    [("N", "Rádio Sariema:"), ("V", "a trilha sonora do seu fim de ano!")],
]
NATAL_VOZ = {"V": ("pt-BR-AntonioNeural", dict(rate="+10%", pitch="+3Hz", volume="+20%")),
             "N": ("pt-BR-FranciscaNeural", dict(rate="+8%", pitch="+3Hz", volume="+18%")),
             "P": ("pt-BR-AntonioNeural", dict(rate="-6%", pitch="-16Hz", volume="+20%"))}


def _sino(f, dur, sr):
    t = np.arange(int(sr * dur)) / sr
    return sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t * d) for k, a, d in ((1, 1, 3.5), (2.76, 0.45, 6), (5.4, 0.25, 9), (8.9, 0.12, 14)))


def trilha_natal(seg=8.0, tom=0):
    """Carrilhão tocando o refrão de 'Jingle Bells' (J. L. Pierpont, 1857, domínio público) + guizos de trenó + acorde de fundo."""
    sr = R.SR
    n = int(sr * seg)
    x = np.zeros(n)
    rng = np.random.default_rng(11 + tom)
    semi = lambda s: 659.25 * 2 ** ((s + tom) / 12)  # Mi5 de base
    # Jingle bells, jingle bells, jingle all the way (E E E | E E E | E G C D E)
    notas = [(0, .25), (0, .25), (0, .5), (0, .25), (0, .25), (0, .5), (0, .25), (3, .25), (-4, .375), (-2, .125), (0, 1.0)]
    t0 = 0.25
    for s, d in notas:
        i = int(sr * t0)
        b = _sino(semi(s), 1.6, sr) * 0.5
        x[i:i + len(b)] += b[: max(0, n - i)]
        t0 += d * 0.62
    # guizos: ruído agudo em colcheias
    for k in range(int(seg / 0.155)):
        i = int(sr * (0.25 + k * 0.155))
        m = min(int(sr * 0.06), n - i)
        if m > 0:
            r = rng.standard_normal(m)
            r = r - np.convolve(r, np.ones(6) / 6, "same")
            x[i:i + m] += r * np.exp(-np.arange(m) / sr * 60) * (0.22 if k % 2 else 0.14)
    # acorde de fundo (Dó maior, suave)
    t = np.arange(n) / sr
    x += sum(np.sin(2 * np.pi * f * t) for f in (130.81, 196.0, 261.63, 329.63)) * 0.05 * np.minimum(1, t / 0.8) * np.minimum(1, (seg - t) / 1.2)
    x = np.stack([x, x], 1).astype(np.float32)
    return R.rampa(R.nivel(x, -17), 0.05, 1.0)


# ---------- Réveillon (31/12 a 6/1; pedido dela em 07/12/2026: Natal até o dia 30, depois Ano Novo) ----------
REVEILLON_FALAS = [
    [("V", "Rádio Sariema!"), ("N", "Feliz Ano Novo, Coromandel!")],
    [("N", "É Réveillon na Rádio Sariema:"), ("V", "música, notícia e muita alegria!")],
    [("V", "A Sariema cantou..."), ("N", "e o Ano Novo chegou!")],
    [("N", "Que o ano que chega traga saúde, paz e boas notícias."), ("V", "Rádio Sariema!")],
    [("V", "Contagem regressiva na Rádio Sariema!"), ("N", "Feliz Ano Novo!")],
    [("N", "Rádio Sariema:"), ("V", "a trilha sonora da sua virada, em Coromandel e em toda a região!")],
]


def vinhetas_reveillon():
    return vinhetas_natal(REVEILLON_FALAS, "reveillon", "vinheta de Réveillon")


def vinhetas_natal(FALAS=None, nome="natal", rotulo="vinheta de Natal"):
    FALAS = FALAS or NATAL_FALAS
    pasta = R.FONTE / "vinhetas" / nome
    shutil.rmtree(pasta, ignore_errors=True)
    pasta.mkdir(parents=True, exist_ok=True)
    sfx = R.AQUI.parent / "motor" / "trilhas" / "sfx"
    whoosh, brilho = R.nivel(R.ler(sfx / "whoosh.mp3"), -20), R.nivel(R.ler(sfx / "brilho.mp3"), -21)
    eco = lambda v: v + 0.35 * np.pad(v, ((int(R.SR * 0.14), 0), (0, 0)))[: len(v)] + 0.18 * np.pad(v, ((int(R.SR * 0.28), 0), (0, 0)))[: len(v)]
    L = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, falas in enumerate(FALAS):
            voz = []
            for quem, txt in falas:
                v, tom = NATAL_VOZ[quem]
                voz += [R.voz(txt, tmp, v, tom), R.silencio(0.12)]
            voz = R.nivel(np.concatenate(voz), -14)   # sem eco (pedido dela, 07/12)
            cama = trilha_natal(max(6.0, len(voz) / R.SR + 3.2), tom=(0, 2, -3, 5)[i % 4])
            x = cama * 0.55
            ini = int(R.SR * 1.1)
            fim = min(len(x), ini + len(voz))
            x[ini:fim] += voz[: fim - ini]
            x[ini:fim] *= 1.0  # voz por cima
            cab = np.concatenate([R.sariema(0.8) * 0.8, whoosh[: int(R.SR * 0.6)]])
            out = np.concatenate([cab, x, brilho[: int(R.SR * 1.2)]])
            d = R.gravar(R.rampa(out * (0.89 / max(np.abs(out).max(), 1e-6)), 0, 0.5), pasta / f"{i + 1}.mp3", 128)
            L.append(dict(f=f"vinhetas/{nome}/{i + 1}.mp3", d=d, t="Rádio Sariema", a=" ".join(t for _, t in falas)[:70]))
            print(rotulo, i + 1, d)
    return L



# ---------- As Presepadas do Doutor Pequi (personagem próprio da Rádio Sariema; textos originais) ----------
# P = Doutor Pequi (rápido, confiante, sabe-tudo); F = atendente/mulher; A = homem; B = homem grave; N = locutor da vinheta.
PEQUI_VOZ = {"P": ("pt-BR-AntonioNeural", dict(rate="+20%", pitch="-4Hz", volume="+16%")),
             "F": ("pt-BR-FranciscaNeural", dict(rate="+10%", pitch="+4Hz", volume="+12%")),
             "A": ("pt-BR-AntonioNeural", dict(rate="+12%", pitch="+14Hz", volume="+12%")),
             "B": ("pt-BR-AntonioNeural", dict(rate="+2%", pitch="-14Hz", volume="+12%")),
             "N": ("pt-BR-AntonioNeural", dict(rate="+8%", pitch="+4Hz", volume="+20%"))}
PEQUI = [
    [("fx", "telefone"), ("F", "Pizzaria Forno Quente, boa noite!"), ("P", "Boa noite, minha filha! Aqui é o Doutor Pequi. Eu quero uma pizza grande, sem massa, sem queijo e sem molho."), ("F", "Uai... e vai o quê, então?"), ("P", "Só o cheirinho. Tô de dieta, mas não sou de ferro!"), ("F", "E como é que eu vou entregar o cheiro, senhor?"), ("...",), ("P", "Manda pelo WhatsApp, ué! Áudio caprichado!")],
    [("fx", "telefone"), ("A", "Suporte da internet, bom dia. Já tentou reiniciar o roteador?"), ("P", "Meu filho, eu reiniciei o roteador, a geladeira, a televisão e o micro-ondas!"), ("A", "E aí, voltou?"), ("...",), ("P", "Voltou tudo! Só a internet que não. E agora o micro-ondas tá pegando o canal de novela!")],
    [("fx", "porta"), ("P", "Bom dia, aluna! Aqui é o Doutor Pequi, instrutor de autoescola há vinte anos... e sem nenhum acidente!"), ("F", "Nossa, que beleza, professor!"), ("P", "Pois é! Porque eu nunca entro no carro. Eu ensino daqui da calçada!"), ("F", "Professor, coloquei a primeira!"), ("...",), ("P", "Essa não é a primeira, minha filha, essa é a ré! E aquele ali atrás é o meu carro!"), ("fx", "susto")],
    [("P", "Atenção, Coromandel! Rifa do Doutor Pequi! Prêmio: um fusca zero quilômetro!"), ("B", "Zero quilômetro, Doutor? Um fusca?"), ("P", "Zero quilômetro rodado esse ano!"), ("B", "E por quê?"), ("...",), ("P", "Porque ele tá sem motor desde mil novecentos e noventa e oito!")],
    [("fx", "porta"), ("B", "Doutor Pequi, o senhor é o novo síndico do prédio. Qual é a pauta da reunião?"), ("P", "Item um: o cachorro do apartamento trezentos e dois tá latindo em inglês."), ("B", "Em inglês?!"), ("P", "Só pode! Ele late, late, e ninguém entende nada!"), ("...",), ("P", "Item dois: contratar um professor de inglês pro cachorro. Votação aberta!")],
    [("P", "Olha o gás! Olha o gás! O Doutor Pequi chegou com o gás!"), ("F", "Moço! Moço! Cadê o botijão?"), ("P", "Ah, minha senhora, hoje eu tô vendendo só a musiquinha."), ("F", "Só a musiquinha?"), ("...",), ("P", "É promoção! O botijão vem na semana que vem, e a musiquinha a senhora já leva hoje!")],
    [("fx", "porta"), ("A", "Doutor Pequi, o senhor quer um empréstimo no banco. Qual é a garantia?"), ("P", "A garantia é a minha palavra de honra!"), ("A", "E qual é a sua palavra de honra?"), ("...",), ("P", "Eu garanto que, se eu não pagar, eu fico muito sem graça!")],
    [("fx", "telefone"), ("F", "Alô, Rádio Sariema!"), ("P", "Alô, aqui é o Doutor Pequi! Eu quero pedir uma música."), ("F", "Pois não! Qual música?"), ("P", "Aquela que tem violão, que o moço canta, que fala de amor..."), ("F", "Mas qual, Doutor?"), ("...",), ("P", "Toca todas! Que hoje eu acordei romântico e com tempo sobrando!")],
    [("P", "Bom dia, turma! Aula de culinária com o Doutor Pequi! Hoje, ovo frito."), ("A", "Doutor, quanto tempo deixa o ovo na frigideira?"), ("P", "Até ficar pronto!"), ("A", "E como é que eu sei que ficou pronto?"), ("...",), ("P", "Quando o detector de fumaça apitar!"), ("fx", "suspense")],
    [("fx", "vento"), ("B", "Doutor Pequi, o senhor é guia de turismo. Onde a gente tá?"), ("P", "Esse aqui é o famoso Mirante do Doutor Pequi! Daqui dá pra ver três cidades!"), ("B", "Mas eu não tô vendo nada, Doutor, tá tudo cheio de neblina!"), ("...",), ("P", "Pois é! Por isso que eu cobro barato: a vista vem com a imaginação incluída!")],
    [("fx", "correr"), ("A", "Doutor Pequi, o senhor é técnico do time da cidade. Qual é o esquema tático?"), ("P", "É o quatro, quatro, dois!"), ("A", "Quatro na defesa, quatro no meio e dois no ataque?"), ("...",), ("P", "Não! Quatro correndo, quatro descansando e dois procurando a bola no mato!")],
    [("fx", "telefone"), ("F", "Pronto atendimento, boa tarde!"), ("P", "Moça, aqui é o Doutor Pequi. Eu engoli uma moeda de um real!"), ("F", "Calma, senhor! E o senhor tá sentindo alguma coisa?"), ("...",), ("P", "Tô sentindo que eu tô mais rico por dentro!")],
]
PEQUI_ABRE = ["Tá no ar: As Presepadas do Doutor Pequi!", "Atenção, que lá vem ele! O Doutor Pequi!", "Agora, na Rádio Sariema: As Presepadas do Doutor Pequi!"]
PEQUI_FECHA = ["Doutor Pequi: formado na faculdade da vida!", "Doutor Pequi: resolve o que não tem problema e complica o que tem solução!", "Essa foi mais uma do Doutor Pequi, aqui na Rádio Sariema!"]


def pequi():
    """Grava as esquetes do Doutor Pequi em fonte/radio/humor/ (uma vez, no PC). Devolve a lista para o radio.json."""
    pasta = R.FONTE / "humor"
    shutil.rmtree(pasta, ignore_errors=True)
    pasta.mkdir(parents=True, exist_ok=True)
    sfx = R.AQUI.parent / "motor" / "trilhas" / "sfx"
    ef = R.ORIG / "efeitos"
    FX = _sintese()
    FX.update(porta=R.nivel(R.ler(sfx / "porta-ar.mp3"), -24), susto=R.nivel(R.ler(sfx / "impacto.mp3"), -18))
    risadas = [R.rampa(R.nivel(R.aparar(R.ler(ef / n)), -19)[: int(R.SR * 4.5)], 0.05, 1.0) for n in ("risada-curta.wav", "risada.wav", "risada-palmas.wav")]
    vin = R.rampa(R.nivel(R.ler(R.ORIG / "originais" / "Happy Bee.mp3", 8, 7), -17), 0.1, 1.4)
    eco = lambda x: x + 0.32 * np.pad(x, ((int(R.SR * 0.13), 0), (0, 0)))[: len(x)] + 0.16 * np.pad(x, ((int(R.SR * 0.26), 0), (0, 0)))[: len(x)]
    L = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, esq in enumerate(PEQUI):
            v, tom = PEQUI_VOZ["N"]
            chamada = eco(R.voz(PEQUI_ABRE[i % 3], tmp, v, tom))
            ab = vin.copy()
            k = int(R.SR * 0.5)
            fim = min(len(ab), k + len(chamada))
            ab[k:fim] = ab[k:fim] * 0.4 + chamada[: fim - k]
            partes = [FX["boing"] * 0.7, ab[: max(fim, k + len(chamada)) + int(R.SR * 0.8)], R.silencio(0.15)]
            for item in esq:
                if item[0] == "fx":
                    partes += [FX[item[1]], R.silencio(0.08)]
                elif item[0] == "...":
                    partes += [R.silencio(0.3), FX["suspense"][: int(R.SR * 0.45)] * 0.5, R.silencio(0.2)]
                else:
                    vz, tm = PEQUI_VOZ[item[0]]
                    partes += [R.voz(item[1], tmp, vz, tm), R.silencio(0.18)]
            v, tom = PEQUI_VOZ["P"]
            partes += [R.silencio(0.1), FX["badumtss"], risadas[i % 3] * 0.9, eco(R.voz(PEQUI_FECHA[i % 3], tmp, v, tom)), R.silencio(0.3)]
            x = np.concatenate([np.asarray(p, np.float32) for p in partes])
            d = R.gravar(R.rampa(np.tanh(x * 1.1) / np.tanh(1.1), 0, 0.4), pasta / f"{i + 1:02d}.mp3", 112)
            fala1 = next(t for q, t in esq if q not in ("fx", "...") and q != "...")
            L.append(dict(f=f"humor/{i + 1:02d}.mp3", d=d, t="As Presepadas do Doutor Pequi", a=fala1[:60]))
            print("esquete", i + 1, d)
    return L



# ---------- Momento de Fé (6h, 12h e 18h): reflexões próprias e orações tradicionais (domínio público) ----------
FE_VOZ = {"A": ("pt-BR-AntonioNeural", dict(rate="-6%", pitch="-2Hz", volume="+12%")),
          "F": ("pt-BR-FranciscaNeural", dict(rate="-6%", pitch="+0Hz", volume="+10%"))}
PAI_NOSSO = ("Pai nosso, que estais nos céus, santificado seja o vosso nome. Venha a nós o vosso reino. Seja feita a vossa vontade, assim na terra como no céu. "
             "O pão nosso de cada dia nos dai hoje. Perdoai as nossas ofensas, assim como nós perdoamos a quem nos tem ofendido. "
             "E não nos deixeis cair em tentação, mas livrai-nos do mal. Amém.")
AVE_MARIA = ("Ave Maria, cheia de graça, o Senhor é convosco. Bendita sois vós entre as mulheres, e bendito é o fruto do vosso ventre, Jesus. "
             "Santa Maria, Mãe de Deus, rogai por nós, pecadores, agora e na hora da nossa morte. Amém.")
SAO_FRANCISCO = ("Senhor, fazei de mim um instrumento da vossa paz. Onde houver ódio, que eu leve o amor. Onde houver ofensa, que eu leve o perdão. "
                 "Onde houver discórdia, que eu leve a união. Onde houver dúvida, que eu leve a fé. Onde houver erro, que eu leve a verdade. "
                 "Onde houver desespero, que eu leve a esperança. Onde houver tristeza, que eu leve a alegria. Onde houver trevas, que eu leve a luz. "
                 "Ó Mestre, fazei que eu procure mais consolar que ser consolado, compreender que ser compreendido, amar que ser amado. "
                 "Pois é dando que se recebe, é perdoando que se é perdoado, e é morrendo que se vive para a vida eterna. Amém.")
REFLEXOES = [  # uma para cada dia da semana (segunda a domingo); textos próprios da Rádio Sariema
    "Segunda-feira é recomeço. Antes de olhar a lista de tarefas, agradeça pelo ar que você respira e pelas mãos que vão trabalhar hoje. Quem começa a semana agradecendo, carrega menos peso e enxerga mais caminhos.",
    "Ninguém colhe o que não plantou. Hoje, plante uma palavra boa em alguém: no vizinho, no colega, em quem te atende na padaria. Gentileza é semente pequena que vira sombra grande.",
    "Na correria do dia, pare um minuto. Respire fundo. Deus não fala só no barulho dos grandes acontecimentos; muitas vezes, ele fala no silêncio de um coração que se aquieta.",
    "Quinta-feira, meio da caminhada. Se o cansaço bater, lembre: a sariema do Cerrado anda léguas no chão quente e não desiste. Fé é isso: continuar andando, mesmo quando o horizonte ainda não aparece.",
    "Perdoar não é esquecer, é decidir não carregar mais a pedra. Hoje, solte uma mágoa. O coração mais leve dorme melhor, trabalha melhor e ama melhor.",
    "Sábado é dia de família, de mesa cheia, de visita. Ligue para quem você não vê há tempos. Às vezes, uma voz conhecida do outro lado da linha é a oração que alguém estava esperando.",
    "Domingo é dia de descanso e gratidão. Olhe para trás e veja quantas vezes você achou que não ia dar conta, e deu. A mão que te sustentou até aqui vai continuar com você na próxima semana.",
]


def trilha_fe(seg=60.0):
    """Música de fundo suave (acordes longos, tipo órgão/piano), feita em código."""
    sr = R.SR
    t = np.arange(int(sr * seg)) / sr
    acordes = [(196.0, 246.94, 293.66), (174.61, 220.0, 261.63), (164.81, 196.0, 246.94), (174.61, 220.0, 293.66)]
    x = np.zeros_like(t)
    dur = 6.0
    for k in range(int(seg / dur) + 1):
        a, b = int(k * dur * sr), int(min(seg, (k + 1) * dur + 1.5) * sr)
        if a >= len(t):
            break
        tt = t[a:b] - t[a]
        env = np.minimum(1, tt / 1.5) * np.exp(-np.maximum(0, tt - dur) * 2)
        x[a:b] += sum(np.sin(2 * np.pi * f * tt) * 0.6 + 0.2 * np.sin(4 * np.pi * f * tt) for f in acordes[k % len(acordes)]) * env * 0.08
    x = np.stack([x, x], 1).astype(np.float32)
    return R.rampa(R.nivel(x, -22), 1.0, 2.5)


def momento_fe():
    """Grava os programetes de fé em fonte/radio/fe/: 7 de manhã (um por dia da semana), Ângelus e Ave Maria."""
    pasta = R.FONTE / "fe"
    shutil.rmtree(pasta, ignore_errors=True)
    pasta.mkdir(parents=True, exist_ok=True)
    sino = _sino(523.25, 3.0, R.SR) * 0.3 + _sino(392.0, 3.0, R.SR) * 0.2
    sino = R.nivel(np.stack([sino, sino], 1).astype(np.float32), -20)
    def monta(falas, nome, tmp):
        voz = []
        for quem, txt in falas:
            v, tom = FE_VOZ[quem]
            voz += [R.voz(txt, tmp, v, tom), R.silencio(0.7)]
        voz = R.nivel(np.concatenate(voz), -15)
        cama = trilha_fe(len(voz) / R.SR + 6)
        x = cama.copy()
        ini = int(R.SR * 3.0)
        x[ini:ini + len(voz)] += voz[: len(x) - ini]
        out = np.concatenate([sino, x])
        return R.gravar(R.rampa(out, 0, 2.0), pasta / nome, 112)
    M, L = {}, []
    with tempfile.TemporaryDirectory() as tmp:
        dias = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
        for i, ref in enumerate(REFLEXOES):
            d = monta([("F", "Bom dia! Começa agora o Bom Dia com Fé, na Rádio Sariema."), ("A", ref), ("F", "Vamos rezar juntos o Pai Nosso."), ("A", PAI_NOSSO),
                       ("F", "Que Deus abençoe o seu dia, a sua família e a nossa Coromandel. Bom dia com Fé, na Rádio Sariema.")], f"manha-{i + 1}.mp3", tmp)
            L.append(dict(f=f"fe/manha-{i + 1}.mp3", d=d, t="Bom Dia com Fé", a="Reflexão de " + dias[i]))
            print("fé manhã", i + 1, d)
        M["manha"] = L
        d = monta([("A", "Meio-dia na Rádio Sariema. É o Momento do Ângelus: uma pausa para agradecer."), ("F", AVE_MARIA),
                   ("A", "Obrigado, Senhor, pela metade do dia que já passou. Abençoe o alimento da nossa mesa e o trabalho da tarde. Amém.")], "angelus.mp3", tmp)
        M["angelus"] = dict(f="fe/angelus.mp3", d=d, t="Momento do Ângelus", a="Oração do meio-dia")
        print("ângelus", d)
        d = monta([("F", "Seis horas da tarde. É a Hora da Ave Maria, na Rádio Sariema."), ("A", AVE_MARIA), ("F", "E agora, a oração de São Francisco."), ("A", SAO_FRANCISCO),
                   ("F", "Boa noite, e que a paz esteja em cada lar de Coromandel e região. Hora da Ave Maria, na Rádio Sariema.")], "ave-maria.mp3", tmp)
        M["ave"] = dict(f="fe/ave-maria.mp3", d=d, t="Hora da Ave Maria", a="Oração das 18 horas")
        print("ave maria", d)
    return M



# ---------- Vinhetas do slogan da rádio: "A Sariema cantou, a notícia chegou!" ----------
SLOGAN_FALAS = [
    [("V", "A Sariema cantou..."), ("N", "a notícia chegou!")],
    [("N", "Rádio Sariema."), ("V", "A Sariema cantou, a notícia chegou!")],
    [("V", "Aconteceu em Coromandel?"), ("N", "A Sariema cantou..."), ("V", "a notícia chegou!")],
    [("N", "Notícia boa, notícia rápida."), ("V", "A Sariema cantou, a notícia chegou! Rádio Sariema!")],
]


def vinhetas_slogan():
    pasta = R.FONTE / "vinhetas" / "slogan"
    shutil.rmtree(pasta, ignore_errors=True)
    pasta.mkdir(parents=True, exist_ok=True)
    sfx = R.AQUI.parent / "motor" / "trilhas" / "sfx"
    whoosh, impacto = R.nivel(R.ler(sfx / "whoosh.mp3"), -20), R.nivel(R.ler(sfx / "impacto.mp3"), -19)
    eco = lambda v: v + 0.35 * np.pad(v, ((int(R.SR * 0.14), 0), (0, 0)))[: len(v)] + 0.18 * np.pad(v, ((int(R.SR * 0.28), 0), (0, 0)))[: len(v)]
    cama0 = R.ler(R.FONTE / "cama.mp3")
    L = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, falas in enumerate(SLOGAN_FALAS):
            voz = []
            for quem, txt in falas:
                v, tom = NATAL_VOZ[quem]
                voz += [R.voz(txt, tmp, v, tom), R.silencio(0.1)]
            voz = R.nivel(np.concatenate(voz), -14)   # sem eco (pedido dela, 07/12)
            n = len(voz) + int(R.SR * 2.2)
            cama = np.concatenate([cama0] * (n // len(cama0) + 1))[:n] * 0.6
            cama = R.rampa(cama, 0.05, 1.0)
            ini = int(R.SR * 0.5)
            cama[ini:ini + len(voz)] += voz[: n - ini]
            out = np.concatenate([R.sariema(0.9) * 0.8, whoosh[: int(R.SR * 0.5)], cama, impacto[: int(R.SR * 0.8)]])
            d = R.gravar(R.rampa(out * (0.89 / max(np.abs(out).max(), 1e-6)), 0, 0.4), pasta / f"{i + 1}.mp3", 128)
            L.append(dict(f=f"vinhetas/slogan/{i + 1}.mp3", d=d, t="Rádio Sariema", a="A Sariema cantou, a notícia chegou!"))
            print("vinheta slogan", i + 1, d)
    return L


# ---------- Oferecimento da hora cheia (enquanto não há anunciantes: Radar BR-365, ZapCoró e Sariema Notícias) ----------
OFERECE = [
    [("V", "Neste Natal, esta hora da Rádio Sariema tem o oferecimento de:"), ("N", "Radar BR três meia cinco: o mapa dos acidentes da rodovia, em movimento BR três meia cinco ponto com ponto bê érre."),
     ("V", "ZapCoró: as notícias de Coromandel na palma da sua mão."), ("N", "E Sariema Notícias: a Sariema cantou, a notícia chegou!")],
    [("N", "Hora cheia na Rádio Sariema, com o oferecimento de:"), ("V", "Sariema Notícias: a Sariema cantou, a notícia chegou!"), ("N", "ZapCoró: Coromandel informada o dia inteiro."),
     ("V", "E Radar BR três meia cinco: na estrada, todo cuidado é pouco. Boas festas!")],
]


def oferecimento():
    pasta = R.FONTE / "vinhetas" / "oferece"
    shutil.rmtree(pasta, ignore_errors=True)
    pasta.mkdir(parents=True, exist_ok=True)
    brilho = R.nivel(R.ler(R.AQUI.parent / "motor" / "trilhas" / "sfx" / "brilho.mp3"), -21)
    L = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, falas in enumerate(OFERECE):
            voz = []
            for quem, txt in falas:
                v, tom = NATAL_VOZ[quem]
                voz += [R.voz(txt, tmp, v, tom), R.silencio(0.25)]
            voz = R.nivel(np.concatenate(voz), -14)
            cama = trilha_natal(len(voz) / R.SR + 3.0, tom=(0, 3)[i]) * 0.5
            ini = int(R.SR * 1.2)
            fim = min(len(cama), ini + len(voz))
            cama[ini:fim] += voz[: fim - ini]
            out = np.concatenate([R.sariema(0.8) * 0.8, cama, brilho[: int(R.SR * 1.0)]])
            d = R.gravar(R.rampa(out * (0.89 / max(np.abs(out).max(), 1e-6)), 0, 0.5), pasta / f"{i + 1}.mp3", 128)
            L.append(dict(f=f"vinhetas/oferece/{i + 1}.mp3", d=d, t="Oferecimento", a="Radar BR-365, ZapCoró e Sariema Notícias"))
            print("oferecimento", i + 1, d)
    return L


# ---------- Vinhetas rápidas com a assinatura da rádio (3 a 6 segundos, tema de Natal) ----------
RAPIDAS = [[("V", "Rádio Sariema!")], [("N", "Sariema!"), ("V", "A notícia chegou!")], [("V", "Rádio Sariema."), ("N", "Boas festas!")],
           [("N", "Tá ouvindo a Rádio Sariema!")], [("V", "Sariema!"), ("N", "Música e notícia!")], [("N", "Rádio Sariema:"), ("V", "a Sariema cantou!")],
           [("V", "Feliz Natal!"), ("N", "Rádio Sariema!")], [("N", "Coromandel e região:"), ("V", "Rádio Sariema!")]]


def vinhetas_rapidas():
    pasta = R.FONTE / "vinhetas" / "rapidas"
    shutil.rmtree(pasta, ignore_errors=True)
    pasta.mkdir(parents=True, exist_ok=True)
    sfx = R.AQUI.parent / "motor" / "trilhas" / "sfx"
    whoosh, brilho, impacto = R.nivel(R.ler(sfx / "whoosh-curto.mp3"), -20), R.nivel(R.ler(sfx / "brilho.mp3"), -22), R.nivel(R.ler(sfx / "impacto.mp3"), -20)
    eco = lambda v: v + 0.35 * np.pad(v, ((int(R.SR * 0.12), 0), (0, 0)))[: len(v)] + 0.18 * np.pad(v, ((int(R.SR * 0.24), 0), (0, 0)))[: len(v)]
    L = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, falas in enumerate(RAPIDAS):
            voz = []
            for quem, txt in falas:
                v, tom = NATAL_VOZ[quem]
                voz += [R.voz(txt, tmp, v, dict(tom, rate="+14%")), R.silencio(0.05)]
            voz = R.nivel(np.concatenate(voz), -13)   # sem eco (pedido dela, 07/12)
            guizo = trilha_natal(len(voz) / R.SR + 1.2, tom=(0, 2, 4, 5)[i % 4]) * 0.4
            guizo[int(R.SR * 0.15): int(R.SR * 0.15) + len(voz)] += voz[: len(guizo) - int(R.SR * 0.15)]
            cab = [R.sariema(0.6) * 0.7] if i % 2 == 0 else [whoosh]
            out = np.concatenate(cab + [guizo, (impacto if i % 3 == 0 else brilho)[: int(R.SR * 0.7)]])
            d = R.gravar(R.rampa(out * (0.89 / max(np.abs(out).max(), 1e-6)), 0, 0.3), pasta / f"{i + 1}.mp3", 128)
            L.append(dict(f=f"vinhetas/rapidas/{i + 1}.mp3", d=d, t="Rádio Sariema", a=" ".join(t for _, t in falas)))
            print("rápida", i + 1, d)
    return L


# ---------- Sariema Agro (no estilo de programa rural): estradas rurais, cotações, campo da região e de Minas, agro do Brasil ----------
AGRO_PALAVRAS = re.compile(r"agro|agricult|pecu[aá]r|produtor|lavoura|safra|colheita|plantio|soja|milho|caf[eé]|gado|boi|leite|bovin|su[ií]n|frango|ovos|irriga|emater|\bima\b|embrapa|cooperativ|fazend|zona rural|rural|vicina|seca|chuva|cerrado", re.I)
RURAIS = re.compile(r"estrada(s)? (rura|vicina)|vicina(l|is)|zona rural|estrada de terra|cascalh|ponte|mata-burro|patrolamento|patrol|\bDER\b|DNIT|rodovia|asfalt|pavimenta|\bBR-\d|\bMG-\d|\bLMG-\d", re.I)  # estradas rurais, estaduais (DER), federais (DNIT) e municipais


def _rss(url, agora, horas=36):
    x = pegar(url, True)
    out = []
    for it in re.findall(r"<item>(.*?)</item>", x, re.S):
        tit = R.html_texto((re.search(r"<title>(.*?)</title>", it, re.S) or [None, ""])[1])
        desc = R.html_texto((re.search(r"<description>(.*?)</description>", it, re.S) or [None, ""])[1])
        dt = (re.search(r"<pubDate>(.*?)</pubDate>", it) or [None, ""])[1]
        try:
            d = datetime.strptime(dt[5:25], "%d %b %Y %H:%M:%S").replace(tzinfo=timezone.utc)
            if dt[26:31] and dt[26] in "+-":
                d = d - timedelta(hours=int(dt[26:29]), minutes=int(dt[26] + dt[29:31]))
        except ValueError:
            continue
        if tit and agora - d < timedelta(hours=horas):
            out.append(dict(t=tit.rstrip(".") + ".", txt=tit + " " + desc))
    return out


def _reais(v):
    r, c = int(v), int(round((v - int(v)) * 100))
    return f"{r} reais" + (f" e {c} centavos" if c else "")


def agro(tmp, agora):
    A, B = R.VOZ, R.VOZ2
    P = [("voz", R.voz("Tá no ar o Sariema Agro! O campo, a estrada rural e o mercado, para quem produz em Coromandel e região.", tmp, A, R.MANCHETE))]
    # 1) estradas rurais e campo da região (portal Sariema), das últimas 48 horas
    try:
        nots = json.loads((R.AQUI / "dados" / "noticias.json").read_text("utf-8"))
        rec = []
        for n in nots:
            try:
                d = datetime.fromisoformat(n.get("data", "")[:16]).replace(tzinfo=R.BR)
            except ValueError:
                continue
            txt = n.get("titulo", "") + " " + str(n.get("linha", ""))
            if agora - d < timedelta(hours=48) and (n.get("editoria") == "campo" or RURAIS.search(txt) or (n.get("editoria") == "estradas" and AGRO_PALAVRAS.search(txt))):
                rec.append(n)
        rec.sort(key=lambda n: (not RURAIS.search(n.get("titulo", "") + " " + str(n.get("linha", ""))), n.get("data", "")), reverse=False)
        if rec:
            P += [("sting", None), ("voz", R.voz("Primeiro, as notícias da nossa região.", tmp, B, R.MANCHETE))]
            for i, n in enumerate(rec[:3]):
                P.append(("voz", R.voz(n["titulo"].rstrip(".") + ". " + R.frases(n.get("linha"), 1), tmp, (A, B)[i % 2])))
    except Exception as e:
        print("agro: portal falhou", e)
    # 2) cotações do dia (Cepea/Esalq-USP e câmbio)
    try:
        import cotacoes
        C = {i["n"]: i for i in cotacoes.coletar()}
        frases = []
        for nome, unid in (("Soja", "a saca de sessenta quilos"), ("Milho", "a saca"), ("Café arábica", "a saca do café arábica"), ("Boi gordo", "a arroba do boi gordo")):
            if nome in C:
                x = C[nome]
                mov = "estável" if abs(x["var"]) < 0.05 else (f"alta de {str(abs(x['var'])).replace('.', ',')} por cento" if x["var"] > 0 else f"queda de {str(abs(x['var'])).replace('.', ',')} por cento")
                frases.append(f"{unid if nome != 'Soja' else 'A soja, ' + unid}: {_reais(x['v'])}, {mov}")
        if "Dólar" in C:
            frases.append(f"E o dólar: {_reais(C['Dólar']['v'])}")
        if frases:
            P += [("sting", None), ("voz", R.voz("No mercado, segundo o Cepea, da Esalq-USP: " + ". ".join(frases) + ".", tmp, A))]
    except Exception as e:
        print("agro: cotações falharam", e)
    # 3) agro de Minas (Agência Minas, só o que é do campo) e do Brasil (Canal Rural)
    try:
        mg = [x for x in _rss("https://agenciaminas.mg.gov.br/rss", agora) if AGRO_PALAVRAS.search(x["txt"])]
        mg.sort(key=lambda x: not RURAIS.search(x["txt"]))
        if mg:
            P += [("sting", None), ("voz", R.voz("Em Minas Gerais: " + " ".join(x["t"] for x in mg[:2]), tmp, B))]
    except Exception as e:
        print("agro: Agência Minas falhou", e)
    try:
        br = _rss("https://www.canalrural.com.br/feed/", agora, 24)
        if br:
            P += [("sting", None), ("voz", R.voz("No Brasil: " + " ".join(x["t"] for x in br[:3]), tmp, A))]
    except Exception as e:
        print("agro: Canal Rural falhou", e)
    if len(P) < 3:
        return None
    P += [("sting", None), ("voz", R.voz("Esse foi o Sariema Agro. Bom trabalho, produtor! E se a estrada aí da roça precisa de atenção, manda foto pra Sariema Notícias no Instagram.", tmp, B, R.MANCHETE))]
    return P


NUM = ["zero", "um", "dois", "três", "quatro", "cinco", "meia", "sete", "oito", "nove"]


def _tel(z):
    """WhatsApp falado como no rádio: DDD e os números de um em um, em grupos."""
    z = re.sub(r"\D", "", str(z or ""))
    if len(z) < 10:
        return ""
    d = lambda t: " ".join(NUM[int(c)] for c in t)
    return f"{d(z[:2])}... {d(z[2:-4])}... {d(z[-4:])}"


def classificados(tmp, agora):
    """Quadro Classificados Sariema: os anúncios aprovados mais novos, lidos no ar, e a chamada para anunciar grátis.
    O anunciante aceitou no formulário que o WhatsApp aparece para os interessados."""
    A, B = R.VOZ, R.VOZ2
    try:
        L = json.loads((R.AQUI / "dados" / "mod_classificados.json").read_text("utf-8"))
    except Exception:
        L = []
    hoje = agora.strftime("%Y-%m-%d")
    L = [i for i in L if not i.get("pendente") and not i.get("suspenso") and str(i.get("ate") or "9999") >= hoje and i.get("titulo")]
    L.sort(key=lambda i: str(i.get("aprovado") or i.get("criado_em") or ""), reverse=True)
    P = [("voz", R.voz("Tá no ar o Classificados Sariema! Quem vende, quem compra e quem troca em Coromandel e região.", tmp, A, R.MANCHETE))]
    for k, i in enumerate(L[:6]):
        partes = [f"{i.get('negocio') or 'Anúncio'}: {i['titulo'].rstrip('.')}", f"em {i['cidade']}" if i.get("cidade") else "", i.get("preco") and f"Valor: {i['preco']}", _tel(i.get("zap")) and "Chama no WhatsApp: " + _tel(i.get("zap"))]
        P += [("sting", None) if k else ("pausa", 0.3), ("voz", R.voz(". ".join(p for p in partes if p) + ".", tmp, (B, A)[k % 2]))]
    P += [("sting", None), ("voz", R.voz("Quer anunciar também? Por só cinco reais, seu anúncio fica quinze dias no portal, na Rádio Sariema e nas redes. Entra em sariema.com.br, toca em Classificados e depois em Anunciar agora. A Sariema cantou, o cliente chegou!", tmp, A, R.MANCHETE))]
    return P

