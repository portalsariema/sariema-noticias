"""Programetes da Rádio Sariema que o robô do GitHub monta sozinho, sem IA:
- tempo(): tempo e temperatura em Coromandel (Open-Meteo, grátis, sem chave), lido no começo do jornal;
- esporte(): Sariema Esportes, com resultados e próximos jogos (placar público da ESPN) e manchetes de tênis, basquete, vôlei e ciclismo (RSS do ge);
- radar(): Radar BR-365, com os dados do painel do movimento (www.movimentobr365.com.br);
- humor(): Hora do Riso da Sariema, com causos e anedotas gravados uma vez (python radio.py preparar --so-humor).
Se uma fonte falhar, o programete fica de fora e a rádio segue."""
import json, re, tempfile, urllib.request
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


def radar(tmp, agora):
    t = pegar("https://www.movimentobr365.com.br/dados.js", True)
    d = json.loads(t[t.index("{"): t.rindex("}") + 1])
    A = d["acidentes"]
    hoje = agora.date()
    dia = lambda a: datetime.strptime(a["data"], "%Y-%m-%d").date()
    sem = sorted([a for a in A if 0 <= (hoje - dia(a)).days <= 7], key=lambda a: (a["data"], a.get("hora") or ""), reverse=True)
    desde = d["config"].get("data_manifestacao", "2026-02-02")
    ano = [a for a in A if a["data"] >= desde]
    mortos = sum(int(a.get("mortos") or 0) for a in ano)
    V, W = R.VOZ, R.VOZ2
    P = [("voz", R.voz("Radar BR três, seis, cinco! O balanço da rodovia, de Uberlândia até a BR zero, quatro, zero.", tmp, V, R.MANCHETE))]
    if sem:
        P.append(("voz", R.voz(f"Nos últimos sete dias, o Radar registrou {len(sem)} {'acidente' if len(sem) == 1 else 'acidentes'} na BR três, seis, cinco.", tmp, W)))
        for i, a in enumerate([a for a in sem if (hoje - dia(a)).days <= 2][:3]):  # só o que é de hoje, ontem e anteontem
            dd = (hoje - dia(a)).days
            q = "Hoje" if dd == 0 else "Ontem" if dd == 1 else f"No dia {dia(a).day}"
            cid = CIDADES.get(a.get("municipio", ""), a.get("municipio", ""))
            tipo = (a.get("tipo") or "acidente").lower()
            tipo = "um acidente" if tipo == "acidente" else tipo
            vit = "com vítimas ainda a confirmar" if a.get("vitimas_pendente") else (
                f"com {a['mortos']} {'morte' if a['mortos'] == 1 else 'mortes'}" if a.get("mortos") else
                f"com {a['feridos']} {'ferido' if a['feridos'] == 1 else 'feridos'}" if a.get("feridos") else "sem feridos informados")
            P += [("sting", None), ("voz", R.voz(f"{q}, no quilômetro {int(float(a['km']))}, em {cid}: {tipo}, {vit}.", tmp, (V, W)[i % 2]))]
    else:
        P.append(("voz", R.voz("Nos últimos sete dias, o Radar não registrou acidente na BR três, seis, cinco. Que continue assim!", tmp, W)))
    m = datetime.strptime(desde, "%Y-%m-%d")
    P += [("sting", None), ("voz", R.voz(f"Desde o protesto de {m.day} de fevereiro, foram {len(ano)} acidentes e {mortos} mortes na rodovia. Pedágio sem obra, não!", tmp, V, R.MANCHETE)),
          ("voz", R.voz("Acompanhe o mapa dos acidentes e cadastre-se para receber os alertas: movimento BR três, seis, cinco ponto com ponto bê érre. E na estrada, todo cuidado é pouco!", tmp, W))]
    return P


# ---------- Hora do Riso (gravada uma vez) ----------
# N = apresentadora; A e B = personagens (o mesmo locutor com tons diferentes). Causos e anedotas populares, contados do nosso jeito.
CAUSOS = [
    [("N", "O Seu Lindolfo foi ao médico pela primeira vez na vida."), ("A", "Seu Lindolfo, o senhor vai ter que parar de comer torresmo, parar com a pinga e dormir cedo."), ("B", "Ô doutor, e com isso eu vou viver mais?"), ("A", "Mais, eu não sei. Mas que vai parecer muito mais tempo, ah, isso vai!")],
    [("N", "O fazendeiro estava vendendo um cavalo."), ("A", "Só aviso uma coisa: esse cavalo não é de muita vista."), ("B", "Não tem problema, eu não quero ele pra enfeite!"), ("N", "Dois dias depois, o comprador volta bravo:"), ("B", "O senhor me enganou! O cavalo é cego!"), ("A", "Uai, eu avisei que ele não era de muita vista!")],
    [("N", "A professora perguntou pro Juquinha:"), ("A", "Juquinha, se eu tenho cinco laranjas numa mão e seis laranjas na outra, o que é que eu tenho?"), ("B", "Uma mão enorme, professora!")],
    [("N", "Dois compadres pescando no rio, desde cedinho."), ("A", "Ô compadre, quantos peixes você já pegou?"), ("B", "Se eu pegar esse que tá beliscando agora, e mais dois... vou ter três!")],
    [("N", "O mineiro chegou no hotel da capital e perguntou na recepção:"), ("B", "Moço, o café da manhã é incluído?"), ("A", "É sim, senhor. Das seis às dez."), ("B", "Uai, e eu vou ter que comer quatro horas seguidas?")],
    [("N", "O Juquinha chegou em casa todo animado:"), ("B", "Pai! Pai! Tirei dez na escola!"), ("A", "Que beleza, filho! Em qual matéria?"), ("B", "Em todas. Dois em português, três em matemática, e cinco em ciências!")],
    [("N", "Por que o tomate foi ao banco?"), ("A", "Pra tirar extrato!")],
    [("N", "O Seu Lindolfo ligou pra companhia de luz:"), ("B", "Moça, a luz aqui de casa acabou."), ("A", "O senhor já olhou o disjuntor?"), ("B", "Olhei não, moça. Tá escuro demais pra olhar qualquer coisa!")],
    [("N", "O caipira entrou na loja de eletrodomésticos:"), ("B", "Moço, quanto custa essa televisão?"), ("A", "Pro senhor eu não vendo."), ("B", "Ué, e por quê?"), ("A", "Porque isso aí é um micro-ondas!")],
    [("N", "A mulher do compadre Tião reclamou:"), ("A", "Tião, você nunca me leva em lugar nenhum!"), ("B", "Ué, mas na semana passada eu te levei no médico!"), ("A", "E isso é passeio, homem?"), ("B", "Do jeito que você demorou lá, eu achei que era!")],
    [("N", "O que é que o pato falou pra pata?"), ("A", "Vem quá!")],
    [("N", "O Juquinha perguntou pro avô:"), ("B", "Vô, o senhor viu o dinossauro quando era pequeno?"), ("A", "Vi não, menino! Eu sou velho, mas não sou fóssil!")],
    [("N", "O compadre Tião foi tirar a carteira de motorista."), ("A", "Seu Tião, o que significa essa placa redonda com um E cortado?"), ("B", "Ah, essa eu sei: proibido Estacionar!"), ("A", "Muito bem! E essa outra, com um caminhãozinho?"), ("B", "Ah, essa aí é fácil: é a que avisa que vem a minha sogra!")],
    [("N", "No ponto de ônibus, o mineiro pergunta:"), ("B", "Moço, esse ônibus vai pra Patos?"), ("A", "Vai sim."), ("B", "E volta?"), ("A", "Volta também."), ("B", "Então eu vou ficar aqui mesmo, que eu economizo a passagem e chego no mesmo lugar!")],
    [("N", "Qual é o animal mais antigo do mundo?"), ("A", "A zebra, porque ainda é em preto e branco!")],
    [("N", "O Seu Lindolfo comprou um celular novo, e o neto foi explicar:"), ("A", "Vô, agora o senhor tem tudo na nuvem."), ("B", "Ah, então é por isso que quando chove não funciona nada!")],
    [("N", "A dona Cotinha foi na feira:"), ("A", "Moço, esse queijo é fresco?"), ("B", "Fresquíssimo, dona! Ele chegou hoje e ainda nem se acostumou com a banca!")],
    [("N", "O professor perguntou:"), ("A", "Juquinha, quanto é dois mais dois?"), ("B", "Quatro, professor."), ("A", "Muito bem!"), ("B", "Muito bem? Eu acerto e o senhor ainda fica surpreso?")],
    [("N", "Por que a vaca foi pro espaço?"), ("A", "Pra se encontrar com a Via Láctea!")],
    [("N", "O compadre Tião chegou na venda:"), ("B", "Seu Zé, tem ovo de pata?"), ("A", "Tem não, compadre. Só de galinha."), ("B", "Ué! E galinha não tem pata?")],
    [("N", "O Juquinha voltou da escola:"), ("B", "Mãe, a professora falou que eu sou muito distraído."), ("A", "Ah, é? E o que você respondeu?"), ("B", "Respondi o quê? Eu tava olhando o passarinho na janela!")],
    [("N", "O que o zero disse para o oito?"), ("A", "Que cinto bonito, hein!")],
    [("N", "O Seu Lindolfo estava no velório do vizinho, e o padre perguntou:"), ("A", "Alguém quer dizer umas palavras sobre o falecido?"), ("N", "Silêncio total. Até que o Seu Lindolfo levantou:"), ("B", "Já que ninguém vai falar nada... eu queria dizer umas palavras sobre o meu milho, que esse ano deu muito bom!")],
    [("N", "O mineiro estava na fila do banco há duas horas, e reclamou:"), ("B", "Ô moça, essa fila anda ou é pra gente morar?"), ("A", "Calma, senhor, já já é a sua vez."), ("B", "Calma eu tenho. O que eu não tenho mais é joelho!")],
    [("N", "Qual é o cúmulo da paciência?"), ("A", "Esperar o ônibus em Coromandel e ainda dar bom dia pro motorista quando ele chega!")],
    [("N", "A dona Cotinha ligou pra rádio:"), ("A", "Alô! Eu queria oferecer uma música pro meu marido."), ("B", "Pois não, minha senhora! E qual é a música?"), ("A", "Qualquer uma, moço. Contanto que ele escute e lembre que o lixo tá esperando lá fora desde ontem!")],
    [("N", "O compadre Tião perguntou pro vizinho:"), ("B", "Compadre, o seu galo canta que horas?"), ("A", "Às cinco em ponto!"), ("B", "Nossa, que galo pontual!"), ("A", "Pontual nada, compadre. É que às cinco eu ligo a Rádio Sariema, e ele acorda pra ouvir a hora certa!")],
    [("N", "Por que o livro de matemática ficou triste?"), ("A", "Porque ele tinha problemas demais!")],
]
APRESENTA = ["É hora do riso! A Hora do Riso da Sariema!", "Vamos rir um pouquinho? Tá começando a Hora do Riso da Sariema!", "Hora do Riso da Sariema! Esse causo é dos bons!"]
FECHA = ["Hahaha! Essa foi boa! Hora do Riso, na Rádio Sariema.", "Essa é das boas! Manda a sua piada pro WhatsApp da Sariema!", "Rir faz bem! Você está ouvindo a Rádio Sariema."]
PERSONAGEM = {"A": dict(rate="+14%", pitch="+10Hz", volume="+12%"), "B": dict(rate="+6%", pitch="-9Hz", volume="+12%")}


def humor():
    """Grava os causos em fonte/radio/humor/ (uma vez, no PC). Devolve a lista para o radio.json."""
    pasta = R.FONTE / "humor"
    pasta.mkdir(parents=True, exist_ok=True)
    cama, ass = R.ler(R.FONTE / "cama.mp3"), R.ler(R.FONTE / "vinhetas" / "assinatura-2.mp3")
    _pop = R.AQUI.parent / "motor" / "trilhas" / "sfx" / "pop.mp3"
    pop = R.nivel(R.ler(_pop), -24) if _pop.exists() else R.silencio(0.12)  # no GitHub não tem o efeito: fica uma pausa
    L = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, causo in enumerate(CAUSOS):
            fala = [R.voz(APRESENTA[i % 3], tmp, R.VOZ2, R.MANCHETE), R.silencio(0.35)]
            for quem, txt in causo:
                fala += [R.voz(txt, tmp, R.VOZ2 if quem == "N" else R.VOZ, R.TOM if quem == "N" else PERSONAGEM[quem]), R.silencio(0.28)]
            fala += [R.silencio(0.25), pop, R.silencio(0.15), R.voz(FECHA[i % 3], tmp, R.VOZ2, R.MANCHETE), R.silencio(0.3)]
            fala = np.concatenate(fala)
            fundo = cama[int(R.SR * 17 * i) % max(1, len(cama) - len(fala) - 1):][: len(fala)] * 0.16
            if len(fundo) < len(fala):
                fundo = np.pad(fundo, ((0, len(fala) - len(fundo)), (0, 0)))
            x = np.concatenate([R.sariema(1.0), fala + R.rampa(fundo, 0.3, 0.8), ass])
            d = R.gravar(x, pasta / f"{i + 1:02d}.mp3", 80)
            L.append(dict(f=f"humor/{i + 1:02d}.mp3", d=d, t="Hora do Riso da Sariema", a=causo[0][1][:60]))
            print("causo", i + 1, d)
    return L
