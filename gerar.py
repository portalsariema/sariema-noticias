"""Monta o portal em publico/ a partir de config.json e dados/. Uso: python gerar.py"""
import html, json, re, shutil, unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

AQUI = Path(__file__).parent
PUB = AQUI / "publico"
import marcas, modulos
CFG = json.loads((AQUI / "config.json").read_text("utf-8"))
# 07/12/2026: o (34) 92004-3717 deixou de ser da Sariema (virou do Vazei). Mesmo que o painel (Config) ainda mande esse número, ele não aparece mais.
if re.sub(r"\D", "", str(CFG.get("whatsapp", ""))).endswith("920043717"):
    CFG["whatsapp"], CFG["whatsapp_mostra"] = "", ""
TEM_ZAP = bool(re.sub(r"\D", "", str(CFG.get("whatsapp", ""))))
CONTATO = f"WhatsApp {CFG['whatsapp_mostra']}" if TEM_ZAP else f"Direct do Instagram @{CFG['instagram']}"
NOME, SOBRE = CFG["nome"], CFG["sobrenome"]
TM = f'<sup class="tm">{CFG.get("simbolo", "")}</sup>'
W = lambda k: CFG.get("widgets", {}).get(k, next(w[3] for w in marcas.WIDGETS if w[0] == k))
WC = lambda k, c, p="": (CFG.get("wcfg", {}).get(k) or {}).get(c) or p
CANAIS = json.loads((AQUI / "dados" / "canais.json").read_text("utf-8")) if (AQUI / "dados" / "canais.json").exists() else {}
TITULAR = CFG.get("titular") or f"{NOME} {SOBRE}"
e = lambda t: html.escape(t or "", quote=True)

EDIT = {"cidades": "Cidades", "estradas": "Estradas", "servico": "Serviço", "seguranca": "Segurança",
        "poder": "Poder", "saude": "Saúde", "campo": "Campo", "tempo": "Tempo", "esporte": "Esporte", "lazer": "Cultura e lazer", "negocios": "Negócios"}
CATS = [c for c in CFG.get("cats") or [] if isinstance(c, dict) and re.fullmatch(r"[a-z0-9-]{2,30}", str(c.get("k", "")))]
EDIT = {**{c["k"]: str(c["n"])[:40] for c in CATS}, **{k: v for k, v in EDIT.items() if k not in {c["k"] for c in CATS}}}
MODS = CFG.get("mods") or {}
EXTRA_MENU = [(str(x.get("t", ""))[:30], str(x.get("u", ""))) for x in CFG.get("menu") or [] if re.match(r"https?://", str(x.get("u", "")))]
NOMES_CIDADE = ["Coromandel", "Patos de Minas", "Patrocínio", "Monte Carmelo", "Presidente Olegário",
                "São Gotardo", "João Pinheiro", "Guimarânia", "Abadia dos Dourados"]
NOMES_MAPA = json.loads((AQUI / "dados" / "mapa.json").read_text("utf-8"))
MAPA = (AQUI / "dados" / "mapa.svg").read_text("utf-8")
MAPA = re.sub(r"<text(?=[^>]*>(?:<tspan[^>]*>)?Patos de)", '<text class="lp"', MAPA)


def _enxuga(d):
    """Mesmo desenho do mapa, em números inteiros e relativos: a capa fica com menos da metade do peso."""
    if re.search(r"[^MLZz\d\s.,-]", d):
        return d
    out, x, y = "", 0, 0
    for cmd, nums in re.findall(r"([MLZz])([^MLZz]*)", d):
        if cmd in "Zz":
            out += "z"; continue
        v = [round(float(t)) for t in re.findall(r"-?\d+(?:\.\d+)?", nums)]
        for i in range(0, len(v) - 1, 2):
            if cmd == "M" and i == 0:
                out += f"M{v[i]} {v[i+1]}l"
            elif (v[i], v[i + 1]) != (x, y):
                out += f" {v[i]-x} {v[i+1]-y}"
            x, y = v[i], v[i + 1]
    return re.sub(r"l\s+|\s+(?=-)", lambda m: "l" if m.group(0).startswith("l") else "", out).replace("lz", "z")


MAPA = re.sub(r'(<path[^>]*\sd=")([^"]+)"', lambda m: m.group(1) + _enxuga(m.group(2)) + '"', MAPA)
PINOS = json.loads((AQUI / "dados" / "mapa_pinos.json").read_text("utf-8"))
REGIAO = json.loads((AQUI / "dados" / "regioes.json").read_text("utf-8"))
REGIOES = ["Alto Paranaíba", "Triângulo Mineiro", "Noroeste de Minas"]
AMBIGUO = {"Patrocínio", "Romaria", "Araguari", "Prata", "Fronteira", "Conquista", "Delta", "Sacramento", "Formoso", "Planura", "Tiros", "Buritis", "Perdizes", "Centralina", "Estrela do Sul", "Pirajuba", "Veríssimo"}
FORA = {"economista-de-plano-real-acusa-bc-de-causar-rombo-fiscal-via-juros"}
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()
PROPRIOS = ["Coromandel", "Santa Rosa", "Patos de Minas", "Patrocínio", "Minas Gerais", "Polícia Civil", "Senado",
            "Café Hora de Minas", "Bombeiros", "Corolla", "Justiça", "Matriz", "BR", "MG", "PM", "PEC", "IBGE", "TSE",
            "SAMU", "Samu", "IPTU", "São Gotardo", "Covid"]


def slugar(t):
    t = unicodedata.normalize("NFD", t.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def caixa(t):
    """Título todo em maiúsculas vira frase normal, devolvendo os nomes próprios."""
    t = re.sub(r"[\U0001F000-\U0001FAFF☀-➿️⏰]", "", t).strip()

    def baixa(s):
        s = s.lower()
        for p in PROPRIOS:
            s = re.sub(rf"(?<!\w){re.escape(p.lower())}(?!\w)", p, s)
        return s[:1].upper() + s[1:]
    letras = [c for c in t if c.isalpha()]
    if letras and sum(c.isupper() for c in letras) / len(letras) > 0.6:
        return baixa(t)
    m = re.match(r"^([^a-zà-ú:]{12,}):\s*(.+)$", t)
    return f"{baixa(m[1])}: {m[2]}" if m else t


def carregar():
    L = json.loads((AQUI / "dados" / "noticias.json").read_text("utf-8"))
    titulos = {n["titulo"] for n in L}
    out = []
    for n in L:
        if n.get("status", "publicado") != "publicado" or n["data"] < "2026-11" or n["slug"] in FORA or "Exemplo de conteúdo" in n["fonte"]:
            continue
        n["corpo"] = [[k, v.replace(", na [ENDEREÇO],", "")] for k, v in n["corpo"] if v not in titulos
                      and not re.search(r"(?i)acompanhe o zap ?cor|entre em contato com noss[ao]|siga o zap|mande no whats|@zapcor|navegador não suporta|^fonte:", v)]
        alvo = n["titulo"] + " " + n["linha"]
        achadas = [c for c in dict.fromkeys(NOMES_CIDADE + NOMES_MAPA) if re.search((r"(?i:\b(?:em|de|para|e|entre|prefeitura de)\s+)" if c in AMBIGUO else r"(?<!\w)") + rf"(?:{re.escape(c)}|{re.escape(c.upper())})(?!\w)", alvo)]
        n["cidades"] = list(dict.fromkeys(n["cidades"] + [c for c in achadas if c != "Coromandel" or n["tags"]]))
        n["titulo"] = caixa(n["titulo"])
        n["editoria"] = n["editoria"] if n["editoria"] in EDIT else "cidades"
        n["fonte"] = re.sub(r"(?i)^fontes?:\s*", "", n["fonte"])
        if n["slug"].startswith("barro-invade"):
            n["editoria"] = "cidades"
        out.append(n)
    return sorted(out, key=lambda n: n["data"], reverse=True)


PARCEIRO = CFG.get("parceiro") or {"nome": "Vazei", "texto": "Corridas e entregas de Coromandel e região", "link": "https://www.appvazei.com.br"}
SELO_PARC = (f'<a class="parceiro" href="{PARCEIRO["link"]}" target="_blank" rel="noopener"><small>Aplicativo parceiro</small><b>{PARCEIRO["nome"]}</b><span>{PARCEIRO["texto"]}</span></a>') if PARCEIRO.get("link") else ""
N = carregar()
# 07/12/2026: o telefone antigo sai também do texto das matérias já publicadas (troca de número)
_TEL = re.compile(r"(?:(?:pelo|no|via)\s+)?(?:WhatsApp|whatsapp|Zap|telefone)?[\s:,]*\(?\b34\)?\s*9?\s*2004[\s.-]?3717", re.I)
def _sem_tel(v):
    if isinstance(v, str):
        return _TEL.sub(" pelo direct do Instagram @" + CFG["instagram"], v).replace("  ", " ") if "3717" in v else v
    if isinstance(v, list):
        return [_sem_tel(x) for x in v]
    if isinstance(v, dict):
        return {k: _sem_tel(x) for k, x in v.items()}
    return v
N = [_sem_tel(n) for n in N]
COM = {n["editoria"] for n in N}
MENU = {k: v for k, v in EDIT.items() if (k in COM or k in ("cidades", "estradas")) and not any(c["k"] == k and c.get("menu") is False for c in CATS)}
URL = CFG.get("endereco", "").rstrip("/")  # endereço público; vazio enquanto não há domínio
VERSAO = datetime.now().strftime("%m%d%H%M%S")


def quando(n, hora=True):
    d = datetime.fromisoformat(n["data"])
    return f"{d.day} {MESES[d.month-1]}" + (f", {d:%H}h{d:%M}" if hora else "")


AVE = marcas.LOGOS.get(CFG.get("logo"), marcas.LOGOS["ave"])[1]
# Natal (1º de dezembro a 6 de janeiro, liga e desliga sozinho): a sariema ganha gorro de Papai Noel e o site, luzinhas no alto
_hj = datetime.now(__import__("datetime").timezone(timedelta(hours=-3)))
LEMA = CFG["lema"].strip() + ("" if CFG["lema"].strip()[-1:] in ".!?" else ".")  # slogan com a pontuação da pessoa (A Sariema cantou, a notícia chegou!)
SKIN = CFG.get("skin") if CFG.get("skin") in ("verde", "cinza", "azul") else "verde"  # visual do portal, escolhido no painel (Config > Visual do portal)
NATAL = _hj.month == 12 or (_hj.month == 1 and _hj.day <= 6)
if NATAL and 'class="ave"' in AVE:
    AVE = re.sub(r'<g fill="none" stroke="currentColor"[^>]*>.*?</g>', "", AVE, count=1, flags=re.S).replace(
        "</svg>", '<g class="gorro"><path fill="#d1232a" d="M28.500 20.500C27.500 12.500 23.500 6.500 16 3.500c9.500-1.500 22 3 31 11z"/>'
                  '<path d="M28 21.500Q37 15.200 47.500 14" fill="none" stroke="#fff" stroke-width="5.200" stroke-linecap="round"/>'
                  '<circle cx="15.800" cy="3.800" r="3.600" fill="#fff"/></g></svg>')
IC = {
    "sino": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 10v4h4l5 4V6L8 10z"/><path d="M16.500 9.500q2 2.500 0 5M19.500 7q4 5 0 10"/></svg>',
    "zap": '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 2a10 10 0 0 0-8.600 15L2 22l5.200-1.400A10 10 0 1 0 12 2zm0 18.200c-1.500 0-3-.4-4.200-1.200l-.3-.2-3.100.8.8-3-.2-.3A8.200 8.200 0 1 1 12 20.200zm4.700-6.100c-.3-.1-1.500-.8-1.800-.8-.2-.1-.4-.1-.6.1l-.8 1c-.2.2-.3.2-.6.1a6.700 6.700 0 0 1-3.300-2.900c-.3-.4.3-.4.7-1.300.1-.2 0-.3 0-.5l-.8-1.900c-.2-.5-.4-.4-.6-.4h-.5c-.2 0-.5.1-.7.3-.9.9-1.100 2.200-.3 3.600 1.500 2.600 3.300 4.300 5.900 5.200 1.700.6 2.600.2 3.200-.2.500-.4.9-1 1-1.600 0-.3 0-.5-.2-.6z"/></svg>',
    "ig": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.300" cy="6.700" r=".6" fill="currentColor"/></svg>',
    "busca": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.200" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="6.500"/><path d="m16 16 5 5"/></svg>',
    "som": '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M7 4.500v15l13-7.500z"/></svg>',
}


def VISITA(destino):
    """Nome da página para a contagem, sem nada do leitor."""
    if not W("estatisticas"):
        return ""
    d = destino.replace("index.html", "").strip("/")
    return "capa" if not d else "noticia:" + d.split("/")[1] if d.startswith("noticia/") else "pagina:" + d if re.fullmatch(r"[a-z0-9/-]{1,60}", d) else ""


def zap(texto):
    """Contato da redação: WhatsApp se houver número em config.json; sem número, o direct do Instagram (07/12/2026, troca de telefone)."""
    if TEM_ZAP:
        return f"https://wa.me/{CFG['whatsapp']}?text={quote(texto)}"
    return f"https://ig.me/m/{CFG['instagram']}"


TOLDO = '<svg viewBox="0 0 120 92" aria-hidden="true"><path class="d1" d="M14 40h92v50H14z"/><path class="d2" d="M22 50h34v40H22zM64 50h34v24H64z"/><path class="d3" d="M10 6h100l8 30a11 11 0 0 1-22 0 11 11 0 0 1-22 0 11 11 0 0 1-22 0 11 11 0 0 1-22 0 11 11 0 0 1-28 0z"/><path class="d4" d="M30 6h20l-2 30a11 11 0 0 1-22 0zM70 6h20l6 30a11 11 0 0 1-22 0z"/></svg>'
CANTA = AVE.replace('viewBox="0 0 66 64"', 'viewBox="0 0 96 64"').replace("</svg>", '<g fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round"><path d="M71 22q5 8 0 16"/><path d="M80 15q9 15 0 30"/><path d="M89 8q13 22 0 44"/></g></svg>')
PINO = '<svg viewBox="0 0 60 84" aria-hidden="true"><path class="d3" d="M30 82C24 64 3 52 3 29a27 27 0 1 1 54 0c0 23-21 35-27 53z"/><circle class="d1" cx="30" cy="29" r="12"/></svg>'
CESTO = '<svg viewBox="0 0 110 92" aria-hidden="true"><path class="d2" d="M22 46C20 20 34 6 55 6s35 14 33 40" fill="none" stroke="currentColor" stroke-width="6"/><path class="d3" d="M6 42h98l-12 48H18z"/><path class="d4" d="M28 52h8l3 28h-7zM51 52h8v28h-8zM74 52h8l-4 28h-7z"/></svg>'
# anúncios da casa: ocupam o espaço vazio e vendem o próprio espaço (frase, apoio, botão, cor, desenho)
CASA = {
    "topo": [("A Sariema cantou, o cliente chegou.", "Sua loja na primeira tela que a região abre.", "Quero este lugar", "c-bico", CANTA),
             ("A cidade inteira passa por aqui. Cadê a sua placa?", "Faixa de abertura, vaga para a sua empresa.", "Pôr minha placa", "c-sol", TOLDO)],
    "faixa": [("Quem não canta, o freguês não acha.", "Ponha o nome da sua empresa no meio da notícia.", "Cantar minha oferta", "c-mata", CANTA),
              ("O pão saiu. Avisa o povo!", "Oferta do dia, inauguração, promoção: cabe tudo nesta faixa.", "Avisar a região", "c-sol", CESTO),
              ("Ponto comercial vago, sem aluguel e sem IPTU.", "Vitrine aberta 24 horas, na palma da mão.", "Ocupar o ponto", "c-bico", TOLDO)],
    "lateral": [("Esta esquina está vaga.", "Monte a sua vitrine aqui.", "Alugar a esquina", "c-sol", TOLDO),
                ("Aqui cabe o seu balcão.", "E o freguês já está do outro lado da tela.", "Abrir meu balcão", "c-mata", CESTO),
                ("Você está aqui.", "Seu cliente também. Só falta a sua marca.", "Aparecer no mapa", "c-bico", PINO)],
    "materia": [("Você parou para ler. Seu cliente também para.", "Anúncio dentro da matéria, marcado como publicidade.", "Entrar na leitura", "c-ceu", PINO),
                ("Intervalo comercial. Só falta o comercial.", "Trinta segundos da atenção de quem mora aqui.", "Fazer meu comercial", "c-mata", CANTA)],
}
_vez = {}


DURO = re.compile(r"mort|morre|morto|óbito|obito|vítima|vitima|ferid|acident|tragédia|tragedia|colis|estupr|assassin|abus|criança|menin[oa]|luto|crime", re.I)
SERIO = ("Sua empresa apoia o jornalismo da região.", "Espaço para anunciante.", "Anunciar", "c-mata", PINO)


def vaga(tipo, medida, rotulo, classe="", serio=False):
    """Espaço de mídia: vazio, mostra um anúncio da casa; ocupado, o site.js põe o anunciante."""
    L = CASA[tipo]
    _vez[tipo] = _vez.get(tipo, -1) + 1
    frase, apoio, bot, cor, des = SERIO if serio else L[_vez[tipo] % len(L)]   # nada de brincadeira ao lado de tragédia
    return (f'<aside class="vaga vaga-{tipo} {classe}" data-vaga="{tipo}" aria-label="Publicidade"><small>Publicidade</small>'
            f'<a class="livre {cor}" href="{zap(f"Olá! Quero anunciar no portal {NOME} {SOBRE}. Espaço: {rotulo} ({medida}).")}" target="_blank" rel="noopener">'
            f'<span class="desenho">{des}</span><span class="fala"><b>{frase}</b><span>{apoio}</span></span><i>{bot}</i></a></aside>')


def URG(raiz):
    u = next((n for n in N if n.get("urgente")), None)
    return f'<a class="urgente" href="{raiz}noticia/{u["slug"]}/"><span class="caixa"><b>Urgente</b>{e(u["titulo"])}</span></a>' if u else ""


_n = re.sub(r"\D", "", WC("botao_zap", "numero", CFG["whatsapp"]))
_n = "" if _n.endswith("920043717") else _n
BT_ZAP = "" if not _n else f'<a class="zapf" href="https://wa.me/{_n if len(_n) > 11 else "55" + _n}?text={quote(WC("botao_zap", "frase", "Olá! Vim pelo portal."))}" target="_blank" rel="noopener" aria-label="Falar no WhatsApp">{IC["zap"]}</a>' if W("botao_zap") else ""
LEITOR_LGPD = "<tr><td>Nome, contato e mensagem que você envia em Participe ou nos comentários, guardados no Supabase</td><td>Responder, publicar o comentário aprovado ou manter a lista</td><td>Consentimento (art. 7º, I)</td></tr><tr><td>Código embaralhado da conexão, ao votar ou enviar</td><td>Impedir voto em dobro e abuso</td><td>Legítimo interesse (art. 7º, IX)</td></tr>"
API = str(CFG.get("api") or "https://sariema-noticias-api.portalsariema.workers.dev").rstrip("/")
_audio = WC("radio", "audio", CFG.get("radio", ""))
_vid = re.search(r"(?:v=|youtu\.be/|live/|embed/)([\w-]{11})", WC("radio", "video"))
RADIO = f'<div class="radio"><b>{e(WC("radio", "titulo", "Rádio ao vivo"))}</b><audio controls preload="none" src="{e(_audio)}"></audio></div>' if W("radio") and _audio and not WC("radio", "modo").startswith("Capa") else ""
TEM_RADIO = (AQUI / "fonte" / "radio" / "radio.json").exists()
_PLAY = '<svg class="i-play" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M8 5.500v13l10.500-6.500z"/></svg><svg class="i-pausa" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M7 5h3.500v14H7zM13.500 5H17v14h-3.500z"/></svg>'
RADIO_BARRA = lambda raiz: f'<div class="radiof" role="region" aria-label="Rádio Sariema"><button type="button" class="rp" data-radio-play aria-pressed="false" aria-label="Ouvir a Rádio Sariema ao vivo">{_PLAY}</button><a href="{raiz}radio/"><b><i class="aovivo" aria-hidden="true"></i>Rádio Sariema</b><small data-radio-estado>Música e notícia o dia todo</small></a></div><script src="{raiz}radio.js?v={VERSAO}" defer></script>' if TEM_RADIO else ""
RADIO_TOPO = lambda raiz: f'<div class="rtopo"><div class="caixa"><button type="button" class="rlive" data-radio-play aria-pressed="false" aria-label="Ouvir a Rádio Sariema ao vivo">{_PLAY}<span><i class="aovivo" aria-hidden="true"></i>Rádio Sariema <em>ao vivo</em></span></button><span class="restado"><span data-radio-estado aria-live="polite">Música e notícia o dia todo</span><small data-radio-seguinte></small></span><button type="button" class="rjornal" data-radio-jornal><svg viewBox="0 0 24 24" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" d="M4 14v-2a8 8 0 0 1 16 0v2M4 14h3v6H4zM17 14h3v6h-3z"/></svg>Ouvir as últimas notícias</button><label class="rvol" title="Volume da rádio"><span aria-hidden="true">🔊</span><input type="range" min="0" max="100" value="100" data-radio-vol aria-label="Volume da rádio"></label><a class="rmais" href="{raiz}radio/">Programação</a></div></div>' if TEM_RADIO else ""
AOVIVO = f'<section class="sec vid"><div class="caixa"><div class="cab"><h2>{e(WC("radio", "titulo", "Ao vivo"))}</h2></div><div class="yt" data-yt="{_vid[1]}"><button type="button">Assistir ao vivo</button><small>Ao tocar, o YouTube recebe dados do seu acesso.</small></div></div></section>' if W("radio") and _vid and WC("radio", "modo").startswith("Capa") else ""
APURA = f'<a class="urgente apura" href="{e(WC("eleicoes", "link"))}" target="_blank" rel="noopener"><span class="caixa"><b>Eleições</b>{e(WC("eleicoes", "titulo", "Acompanhe a apuração"))}</span></a>' if W("eleicoes") and WC("eleicoes", "link") else ""
TRAD = '<span class="trad">' + "".join(f'<a data-tr="{k}" href="https://translate.google.com/" target="_blank" rel="noopener" lang="{k}">{v}</a>' for k, v in (("en", "English"), ("es", "Español"))) + "</span>" if W("tradutor") else ""
TR_TOPO = TRAD if WC("tradutor", "posicao", "Topo") == "Topo" else ""
OS_ID = WC("notificacoes", "app_id") if W("notificacoes") and re.fullmatch(r"[0-9a-f-]{36}", WC("notificacoes", "app_id")) else ""
SINO = f'<button type="button" id="push" data-app="{OS_ID}">Receber avisos no celular</button>' if OS_ID else ""
BLOQ = f'<div id="bloq" data-m="{e(WC("adblock", "mensagem", "Os anúncios mantêm este portal de graça. Considere liberar o bloqueador aqui."))}" hidden></div><div class="adsbox ad-banner pub_300x250" aria-hidden="true"></div>' if W("adblock") else ""
_tc = WC("tempo", "cidade", "Coromandel") if WC("tempo", "cidade", "Coromandel") in marcas.TEMPO else "Coromandel"
_la, _lo = marcas.TEMPO[_tc]


def pagina(destino, titulo, miolo, desc="", raiz="", img="", extra="", classe=""):
    menu = "".join(f'<a href="{raiz}editoria/{k}/">{v}</a>' for k, v in MENU.items())
    cid = "".join(f'<a href="{raiz}cidade/{slugar(c)}/">{c}</a>' for c in NOMES_CIDADE)
    robo = '<meta name="robots" content="noindex">' if CFG["em_teste"] else '<meta name="robots" content="max-image-preview:large">'
    if URL:
        robo += f'<link rel="canonical" href="{URL}/{destino.replace("index.html", "")}"><meta property="og:url" content="{URL}/{destino.replace("index.html", "")}"><meta property="og:site_name" content="{NOME} {SOBRE}"><meta property="og:locale" content="pt_BR"><meta property="og:type" content="{"article" if destino.startswith("noticia/") else "website"}">' 
    ogimg = f'<meta property="og:image" content="{img if re.match(r"^https?://", img) else (URL + "/" + re.sub(r"^(\.\./)+", "", img)) if URL else raiz + img}"><meta name="twitter:card" content="summary_large_image">' if img else ""  # sem "../" no endereço absoluto (o WhatsApp e o Facebook não acham a imagem)
    t = f"{titulo} | {NOME} {SOBRE}" if titulo else f"{NOME} {SOBRE}: notícias de Coromandel, Alto Paranaíba, Triângulo e Noroeste de Minas"
    doc = f'''<!doctype html><html lang="pt-BR"{' class="natal"' if NATAL else ""} data-raiz="{raiz}" data-api="{API}"{" data-sw" if W("app") and not OS_ID else ""}><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(t)}</title><meta name="description" content="{e(desc or CFG['descricao'])}">{robo}<meta property="og:title" content="{e(titulo or t)}"><meta property="og:description" content="{e(desc)}">{ogimg}{"".join(f'<meta name="{k}" content="{e(CFG[c])}">' for k, c in (("google-site-verification", "google_verificacao"), ("msvalidate.01", "bing_verificacao")) if CFG.get(c) and not raiz)}<meta name="theme-color" content="{ {"azul": "#0d3f7f", "cinza": "#e9ecef"}.get(SKIN, "#0b5233") }">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self'{' https://cdn.onesignal.com https://api.onesignal.com' if OS_ID else ''}; style-src 'self' 'unsafe-inline'; img-src 'self' data:; media-src 'self' https://fxhweyshnyzozubbtglu.supabase.co https://www.zapcoro.com.br{(' ' + '/'.join(_audio.split('/')[:3])) if RADIO else ''}; frame-src 'self' https://www.youtube-nocookie.com; connect-src 'self' {API} https://api.open-meteo.com{' https://onesignal.com https://api.onesignal.com' if OS_ID else ''}; base-uri 'self'; form-action 'self'"><meta name="referrer" content="strict-origin-when-cross-origin">
<link rel="icon" href="{raiz}icone.svg"><link rel="apple-touch-icon" href="{raiz}icone-180.png"><meta name="apple-mobile-web-app-title" content="{NOME} {SOBRE}">{f'<link rel="manifest" href="{raiz}manifest.json">' if W("app") else ""}<link rel="alternate" type="application/rss+xml" title="{NOME} {SOBRE}" href="{raiz}rss.xml"><link rel="preload" as="font" type="font/woff2" href="{raiz}fontes/archivo.woff2" crossorigin>
<link rel="stylesheet" href="{raiz}estilo.css?v={VERSAO}">{extra}</head><body class="{(classe + " ") if classe else ""}skin-{SKIN}" data-v="{VISITA(destino)}" data-oi="{1 if W("grito_entrada") else 0}">
<a class="pular" href="#miolo">Ir para o conteúdo</a>
{"" if destino == "radio/index.html" else RADIO_TOPO(raiz)}<header class="topo"><div class="linha caixa"><span id="data"></span>{f'<a class="clima" id="clima" data-c="{_tc}" data-la="{_la}" data-lo="{_lo}" href="{raiz}editoria/tempo/">{_tc}</a><span class="pat" data-patrocinio="clima"></span>' if W("tempo") else ""}
{TR_TOPO}<span class="redes">{f'<button type="button" id="grito" aria-pressed="false">{IC["sino"]}<span>Gritar notícia nova</span></button>' if W("grito_novo") else ""}<a href="https://www.instagram.com/{CFG['instagram']}/" target="_blank" rel="noopener">{IC['ig']}@{CFG['instagram']}</a><a href="{zap('Olá! Tenho uma notícia para mandar.')}" target="_blank" rel="noopener">{IC['zap' if TEM_ZAP else 'ig']}Mandar notícia</a><a class="red" href="{raiz}redacao/" rel="nofollow">Painel</a></span></div>
<div class="marca caixa"><a class="logo" href="{raiz}index.html" aria-label="{NOME} {SOBRE}, início">{AVE}<span><b>{NOME}{TM}</b><em>{SOBRE}</em></span></a><p class="lema">{LEMA}{'<span class="festas">Boas festas!</span>' if NATAL else ""}</p>
<form class="busca" role="search" action="{raiz}busca/"><label class="so-leitor" for="q">Buscar notícia</label><input id="q" name="q" type="search" placeholder="Buscar notícia"><button aria-label="Buscar">{IC['busca']}</button></form>
<a class="bt anun" href="{raiz}anuncie/">Anuncie</a><button class="abre" aria-expanded="false" aria-controls="menu">Menu</button></div>
<nav id="menu" class="menu" aria-label="Editorias"><div class="caixa">{menu}<a href="{raiz}classificados/">Classificados</a><a href="{raiz}guia/">Guia comercial</a><a href="{raiz}servicos/">Utilidades</a>{f'<a href="{raiz}radio/">Rádio ao vivo</a>' if TEM_RADIO else ""}{f'<a href="{raiz}app/">Baixe o app</a>' if W("app") else ""}{"".join(f'<a href="{e(u)}" target="_blank" rel="noopener">{e(t)}</a>' for t, u in EXTRA_MENU)}{f'<a href="{PARCEIRO["link"]}" target="_blank" rel="noopener">{PARCEIRO["nome"]}: app parceiro</a>' if SELO_PARC else ""}<a class="radar-l" href="{CFG['radar']}" target="_blank" rel="noopener">Radar BR-365</a></div></nav>
<div class="cidades" aria-label="Cidades"><div class="caixa"><span>Sua região</span>{"".join(f'<a class="rg" href="{raiz}regiao/{slugar(r)}/">{r}</a>' for r in REGIOES)}<span>Sua cidade</span>{cid}</div></div></header>{URG(raiz)}{APURA}
<main id="miolo">{miolo}</main>
<footer class="pe"><div class="caixa"><div><span class="logo claro">{AVE}<span><b>{NOME}{TM}</b><em>{SOBRE}</em></span></span><p class="slogan">{LEMA}</p><p>Jornalismo do Cerrado mineiro, feito em Coromandel.</p>{'<p class="natalmsg">🎄 A Sariema Notícias deseja a você e à sua família um Feliz Natal e um Ano Novo de muitas boas notícias!</p>' if NATAL else ""}</div>
<div><h2>Editorias</h2>{menu}</div><div><h2>Conecte-se</h2><a href="https://www.instagram.com/{CFG['instagram']}/">Instagram @{CFG['instagram']}</a><a href="{zap('Olá!')}">{CONTATO}</a>{"".join(f'<a href="{e(u)}" target="_blank" rel="noopener">{r}</a>' for r, u in (("Facebook", CFG.get("facebook")), ("YouTube", CFG.get("youtube")), ("TikTok @" + CFG.get("tiktok", ""), "https://www.tiktok.com/@" + CFG["tiktok"] if CFG.get("tiktok") else "")) if u)}<a href="{CFG['radar']}">Radar BR-365</a><a href="{raiz}links/">Todos os canais</a><a href="{raiz}rss.xml">RSS</a><a href="{raiz}leve/">Leve para o seu site</a></div>
{SELO_PARC}<div><h2>Sua empresa</h2><a href="{raiz}anuncie/">Anuncie no portal</a><a href="{raiz}classificados/">Sariema Classificados</a><a href="{raiz}guia/">Guia comercial</a>{f'<a href="{raiz}participe/">Participe</a>' if W("leitor_painel") else ""}{f'<a href="{raiz}app/">Baixe o app</a>' if W("app") else ""}<a href="{raiz}privacidade/">Privacidade e LGPD</a><a href="{raiz}termos/">Termos de uso</a>{'<button type="button" id="mudo">Tirar o grito da entrada</button>' if W("grito_entrada") else ""}</div></div>
<nav class="caixa inst" aria-label="Institucional"><a href="{raiz}sobre/">Quem somos</a><a href="{raiz}sobre/#principios">Princípios editoriais</a><a href="{raiz}sobre/#correcoes">Correções</a><a href="{raiz}sobre/#expediente">Expediente</a><a href="{raiz}sobre/#contato">Fale com a redação</a><span>Coromandel, Minas Gerais</span></nav>{SINO}{"" if TR_TOPO else TRAD}<p class="caixa cred">Canto da sariema: <a href="https://commons.wikimedia.org/wiki/File:Cariama_cristata_call.flac">gravação de Zyoute</a>, trechos editados, licença <a href="https://creativecommons.org/licenses/by-sa/4.0/deed.pt-br">CC BY-SA 4.0</a>. Mapa: IBGE. Tempo: <a href="https://open-meteo.com/">Open-Meteo</a>.</p><p class="caixa dir">© {datetime.now().year} {TITULAR}{", " + CFG["documento"] if CFG.get("documento") else ""}. Todos os direitos reservados. {NOME} {SOBRE}{CFG.get("simbolo", "")} e a logo da sariema são marcas do portal. É proibido copiar matérias, fotos e artes sem autorização; para citar, use um trecho curto com o link. Fotos e textos de terceiros pertencem aos seus autores e são creditados.</p></footer>
{'<aside class="vaga vaga-rodape" data-vaga="rodape" aria-label="Publicidade" hidden></aside>' if W("rodape_anuncio") else ""}{BT_ZAP}{RADIO}{"" if destino == "radio/index.html" else RADIO_BARRA(raiz)}{BLOQ}
{'<aside id="nova" role="status" hidden></aside>' if W("grito_novo") else ""}<script src="{raiz}site.js?v={VERSAO}" defer></script><script src="{raiz}som.js?v={VERSAO}" defer></script></body></html>'''
    p = PUB / destino
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(doc, "utf-8")


def url_capa(n, raiz="", pequena=False):
    """Aceita foto local do portal ou URL de fotografia real da fonte."""
    c = str(n.get("capa") or "")
    if not c:
        return ""
    if re.match(r"^https?://", c, re.I):
        return c
    return f'{raiz}img/noticias/{c}{"-p" if pequena else ""}.webp'


def capa(n, raiz, g=False, cedo=False):
    if not n["capa"]:
        return '<span class="semcapa">' + AVE + "</span>"
    s = url_capa(n, raiz, not g)
    return f'<img src="{e(s)}" alt="" width="1280" height="720" {"fetchpriority=high" if cedo else "loading=lazy"}>'


def chapeu(n):
    if n.get("patrocinado"):
        return f'<span class="chapeu patroc">Patrocinado</span><span class="lugar">{e(n["patrocinado"])}</span>'
    lugar = n["cidades"][0] if n["cidades"] else "Minas"
    return f'<span class="chapeu ed-{n["editoria"]}">{e(n.get("chapeu")) or EDIT[n["editoria"]]}</span><span class="lugar">{lugar}</span>'


def card(n, raiz, tipo="card", linha=False, g=False, h="h3"):
    if n.get("patrocinado"):
        linha = False
    return (f'<article class="{tipo}"><a href="{raiz}noticia/{n["slug"]}/"><span class="foto">{capa(n, raiz, g, tipo == "manchete")}</span>'
            f'<span class="txt"><span class="meta">{chapeu(n)}</span><{h}>{e(n["titulo"])}</{h}>'
            + (f'<p>{e(n["linha"])}</p>' if linha and n["linha"] else "") + f'<time datetime="{n["data"]}">{quando(n)}</time></span></a></article>')


# um canto por seção. Segurança, Estradas e Saúde ficam sem: ali há morte e acidente.
CANTO = {"Coromandel": ("dueto", "Dueto da sariema"), "Pela região": ("longe", "Canto ao longe"), "Em vídeo": ("chamado", "Chamado da sariema"), "Resolva a vida": ("chamado", "Chamado da sariema"),
         "Cidades": ("dueto", "Dueto da sariema"), "Serviço": ("chamado", "Chamado da sariema"), "Campo": ("canto", "Canto da manhã"), "Tempo": ("chuva", "Sariema na chuva"), "Cultura e lazer": ("dueto", "Dueto da sariema"), "Esporte": ("grito", "Grito da sariema"), "Guia comercial": ("filhote", "Chamado curto da sariema")}


def pia(tit):
    if not W("aves"):
        return ""
    if tit in NOMES_MAPA and tit not in CANTO:
        k = ("longe", "Canto ao longe")
    elif tit in CANTO:
        k = CANTO[tit]
    else:
        return ""
    return f'<button type="button" class="pia" data-som="{k[0]}" title="{k[1]}" aria-label="Ouvir: {k[1]}">{AVE}<i></i><i></i><i></i></button>'


def secao(tit, itens, raiz, link="", classe="", extra=""):
    ver = f'<a href="{raiz}{link}">Ver todas</a>' if link else ""
    return f'<section class="sec {classe}"><div class="caixa"><div class="cab"><h2>{tit}</h2>{pia(tit)}{extra}{ver}</div>{itens}</div></section>'


def home():
    usados = set()

    def pega(fn, q):
        r = [n for n in N if n["slug"] not in usados and not n.get("patrocinado") and fn(n)][:q]
        usados.update(n["slug"] for n in r)
        return r
    hoje = datetime.now().strftime("%Y-%m-%d")
    limite = (datetime.now() - timedelta(hours=6)).strftime("%Y-%m-%dT%H:%M")  # manchete marcada vale 6 horas; depois, a capa é sempre a mais nova
    man = (pega(lambda n: n.get("destaque") and n["data"] >= limite, 1) or pega(lambda n: True, 1))[0]
    irmas = [n for n in N if n["slug"] != man["slug"] and (n["editoria"] == man["editoria"] or set(n["cidades"]) & set(man["cidades"]))][:2]
    segunda = pega(lambda n: True, 4)
    ult = [n for n in N if n["slug"] != man["slug"]][:6]
    rel = "".join(f'<li><a href="noticia/{n["slug"]}/"><time datetime="{n["data"]}">{quando(n)}</time><b>{e(n["titulo"])}</b></a></li>' for n in ult)
    cor = pega(lambda n: "Coromandel" in n["cidades"], 5)
    est = pega(lambda n: n["editoria"] == "estradas", 5)
    ser = pega(lambda n: n["editoria"] == "servico" and not n["slug"].startswith("ibge-"), 4)
    seg = pega(lambda n: n["editoria"] == "seguranca", 3)
    reg = pega(lambda n: "Coromandel" not in n["cidades"], 4)
    vid = [n for n in N if any(k in ("video", "youtube") for k, _ in n["corpo"])][:4]
    pat = [n for n in N if n.get("patrocinado")][:4]
    cont = {}
    for n in N[:40]:
        for t in (t.strip(" .") for t in n["tags"]):
            if 3 < len(t) < 26 and slugar(t) not in {slugar(c) for c in NOMES_CIDADE}:
                cont.setdefault(slugar(t), [t, 0])[1] += 1
    temas = [t for t, q in sorted(cont.values(), key=lambda x: -x[1]) if q > 1][:8]
    alta = "".join(f'<a href="busca/?q={quote(t)}">{e(t)}</a>' for t in temas)
    falas = [n["titulo"] for n in [man] + segunda]
    canto = (f'<section class="canto"><div class="caixa"><button class="toca" id="toca">{IC["som"]}<span class="so-leitor">Ouvir</span></button><div><h2>O canto de hoje</h2>'
             f'<p id="cantodiz">Cinco manchetes em um minuto, lidas em voz alta.</p></div><span class="onda" aria-hidden="true">{"<i></i>"*28}</span><span class="pat grande" data-patrocinio="canto"></span></div>'
             f'<script type="application/json" id="falas">{json.dumps(falas, ensure_ascii=False).replace("<", "\\u003c")}</script></section>')
    ult5 = sorted(N, key=lambda n: n.get("data", ""), reverse=True)[:5]  # destaque rotativo: as 5 últimas publicadas; quem ainda não leu vê primeiro (site.js)
    slides = "".join(f'<a class="hslide{" on" if k == 0 else ""}" href="noticia/{x["slug"]}/" data-slug="{x["slug"]}"{"" if k == 0 else " aria-hidden=" + chr(34) + "true" + chr(34) + " tabindex=" + chr(34) + "-1" + chr(34)}>{f'<span class="foto">{capa(x, "", True, k == 0)}</span>' if x["capa"] else ""}<span class="meta">{chapeu(x)}<time datetime="{x["data"]}">{quando(x)}</time></span><h2>{e(x["titulo"])}</h2><p>{e(x["linha"])}</p></a>' for k, x in enumerate(ult5))
    pontos = "".join(f'<button type="button" aria-label="Notícia {k + 1} de {len(ult5)}"{" class=" + chr(34) + "on" + chr(34) if k == 0 else ""}></button>' for k in range(len(ult5)))
    m = f'''<h1 class="so-leitor">{NOME} {SOBRE}</h1>
<section class="heroi{"" if W("mapa") else " semmapa"}"><div class="caixa"><article class="hm"><div class="hroda" aria-roledescription="carrossel" aria-label="Últimas notícias">{slides}<div class="hpontos">{pontos}</div></div>
<ul>{"".join(f'<li><a href="noticia/{x["slug"]}/">{e(x["titulo"])}</a></li>' for x in irmas)}</ul></article>
{"" if not W("mapa") else f"""<div class="hmapa">{mapa_vivo()}<p class="lg"><b><i class="r-alto-paranaiba"></i>Alto Paranaíba</b><b><i class="r-triangulo-mineiro"></i>Triângulo Mineiro</b><b><i class="r-noroeste-de-minas"></i>Noroeste de Minas</b><b class="lgp"><svg viewBox="-27 -70 54 74" aria-hidden="true">{AVE_PINO}</svg>Notícia nova</b><span>Toque na sua cidade. Limites: IBGE.</span></p></div>"""}</div></section>
{f'<div class="alta"><div class="caixa"><b>Em alta</b>{alta}</div></div>' if W("alta") and alta else ""}
<div class="caixa">{vaga("topo", "970 × 250", "Faixa de abertura")}</div>
<section class="abre-dia"><div class="caixa"><div class="col1"><div class="dupla quad">{"".join(card(n, "") for n in segunda)}</div></div>
<div class="ultimas"><h2>Últimas</h2><ol>{rel}</ol></div></div></section>{canto if W("canto") else ""}'''
    m += secao("Coromandel", f'<div class="mosaico">{card(cor[0], "", "card alto", True, True)}<div class="quatro">{"".join(card(n, "") for n in cor[1:])}</div></div>', "", "cidade/coromandel/")
    m += f'<div class="caixa">{vaga("faixa", "970 × 250", "Faixa do meio")}</div>'
    if est:
        m += secao("Estradas", f'<div class="estr">{card(est[0], "", "card alto", True, True)}<div class="lista">{"".join(card(n, "", "deitado") for n in est[1:])}</div>'
               f'<a class="radar" href="{CFG["radar"]}" target="_blank" rel="noopener"><b>Radar BR-365</b><span>Acidentes quilômetro por quilômetro, de Uberlândia à BR-040.</span><svg viewBox="0 0 200 120" aria-hidden="true"><path d="M2 112C50 108 40 62 92 60s44-42 106-50" fill="none" stroke="currentColor" stroke-width="13"/><path d="M2 112C50 108 40 62 92 60s44-42 106-50" fill="none" stroke="#f6c915" stroke-width="1.800" stroke-dasharray="9 7"/></svg><i>Abrir o mapa</i></a></div>',
               "", "editoria/estradas/", "escura", '<span class="pat" data-patrocinio="estradas"></span>')
    m += f'<section class="sec"><div class="caixa duas"><div><div class="cab"><h2>Resolva a vida</h2>{pia("Resolva a vida")}<a href="editoria/servico/">Ver todas</a></div><div class="lista">{"".join(card(n, "", "deitado", True) for n in ser)}</div></div><div class="lado">{vaga("lateral", "300 × 250", "Quadro lateral")}<div class="cab"><h2>Segurança</h2></div><div class="lista curta">{"".join(card(n, "", "deitado") for n in seg)}</div></div></div></section>'
    m += AOVIVO
    m += utilidades() if W("utilidades") else ""
    if vid:
        m += secao("Em vídeo", f'<div class="quatro larga videos">{"".join(card(n, "") for n in vid)}</div>', "", "", "vid")
    m += secao("Pela região", f'<div class="quatro larga">{"".join(card(n, "") for n in reg)}</div>', "")
    if MODS.get("classificados") is not False:  # faixa do Sariema Classificados na capa (pedido de 02/12/2026)
        cl, tps = vivos("classificados"), modulos.MODULOS["classificados"]["campos"][1][3].split("|")
        chips = "".join('<a href="classificados/#t-%s">%s <b>%d</b></a>' % (slugar(t), e(t), sum(1 for i in cl if i.get("tipo") == t)) for t in tps)
        m += ('<section class="sec cfaixa"><div class="caixa"><div class="cab"><h2>Sariema Classificados</h2><a href="classificados/">Ver todos</a></div>'
              '<p>Compre, venda e troque em Coromandel e região. Anuncie por só R$ 5, no portal, na rádio e nas redes.</p><nav class="catalhos">' + chips + '</nav>'
              '<a class="bt" href="classificados/">Abrir os classificados</a></div></section>')
    if pat:
        m += secao("Conteúdo de marca", f'<div class="quatro larga">{"".join(card(n, "") for n in pat)}</div>', "", "", "clara")
    m += f'''<section class="conecta"><div class="caixa"><div><h2>Viu algo na sua rua?</h2><p>Mande foto ou vídeo. A redação confere e publica. <a href="privacidade/#envio">Como cuidamos do que você manda</a>.</p></div><a class="bt" href="{zap("Olá! Tenho uma notícia para mandar.")}" target="_blank" rel="noopener">{IC["zap" if TEM_ZAP else "ig"]}{CONTATO}</a><a class="bt oco" href="https://www.instagram.com/{CFG["instagram"]}/" target="_blank" rel="noopener">{IC["ig"]}@{CFG["instagram"]}</a></div></section>'''
    rs = [f"https://www.instagram.com/{CFG['instagram']}/"] + ([CFG["facebook"]] if str(CFG.get("facebook", "")).startswith("https://") else [])
    g = dados_ld({"@type": "NewsMediaOrganization", "name": f"{NOME} {SOBRE}", "url": URL + "/", "logo": URL + "/icone-512.png", "sameAs": rs, "areaServed": [{"@type": "City", "name": f"{c}, Minas Gerais"} for c in NOMES_MAPA]}, {"@type": "WebSite", "name": f"{NOME} {SOBRE}", "url": URL + "/", "inLanguage": "pt-BR", "potentialAction": {"@type": "SearchAction", "target": URL + "/busca/?q={search_term_string}", "query-input": "required name=search_term_string"}}) if URL else ""
    pagina("index.html", "", m, "Notícias de Coromandel, Patos de Minas, Patrocínio, Uberlândia e de 85 cidades do Alto Paranaíba, Triângulo Mineiro e Noroeste de Minas, todos os dias.", extra=g)


CONVITE = "".join(f'<a class="cta conv" href="{e(u)}" target="_blank" rel="noopener">{IC["zap"] if "what" in u else ""}<span><b>{a}</b>{b}</span></a>' for u, a, b in ((WC("canais", "whatsapp", CANAIS.get("canal_zap")), "Siga o canal no WhatsApp", "As notícias da região no seu celular."), (WC("canais", "comunidade", CANAIS.get("comunidade")), "Entre na comunidade", "Avisos de Coromandel e região."), (WC("canais", "telegram"), "Siga no Telegram", "Receba cada notícia nova."), (WC("canais", "facebook"), "Siga no Facebook", "Comente e compartilhe.")) if u) if W("canais") else ""


SV = lambda d: f'<svg viewBox="0 0 24 24" aria-hidden="true">{d}</svg>'
REDE = dict(fb=SV('<path fill="currentColor" d="M13.500 22v-8h2.800l.5-3.500h-3.300V8.300c0-1 .4-1.800 1.900-1.800H17V3.300C16.600 3.200 15.600 3 14.500 3 12 3 10.200 4.500 10.200 7.700v2.800H7V14h3.200v8z"/>'), x=SV('<path fill="currentColor" d="M3 3h5.200l4.300 6 5.200-6H20l-6.500 7.500L21 21h-5.200l-4.700-6.500L5.500 21H3.200l7-8z"/>'), tg=SV('<path fill="currentColor" d="M21.500 3.500 2.800 10.800c-1 .4-1 1.500 0 1.800l4.600 1.500 1.800 5.600c.3.8 1.200 1 1.800.4l2.600-2.500 4.800 3.500c.7.5 1.600.1 1.800-.8L23 4.700c.2-1-.6-1.600-1.500-1.200zM9.500 13.700l8.600-6-6.700 7-.4 3z"/>'), ig=SV('<g fill="none" stroke="currentColor" stroke-width="2"><rect x="3.500" y="3.500" width="17" height="17" rx="5"/><circle cx="12" cy="12" r="4"/></g><circle cx="17" cy="7" r="1.300" fill="currentColor"/>'), lk=SV('<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M10 14a4 4 0 0 0 6 .4l3-3a4 4 0 0 0-5.700-5.700l-1 1"/><path d="M14 10a4 4 0 0 0-6-.4l-3 3a4 4 0 0 0 5.700 5.700l1-1"/></g>'), mais=SV('<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 15V3M8 6.500 12 3l4 3.500"/><path d="M6 11H4.500v10h15V11H18"/></g>'))


def compartilhar(n, link, raiz, fim=False):
    u, t = quote(link, safe=""), quote(n["titulo"], safe="")
    arte = f' data-arte="{raiz}img/redes/{n["slug"]}-story.jpg"' if n in N[:24] else ""
    a = lambda k, href, nome, ic: f'<a class="r-{k}" href="{href}" target="_blank" rel="noopener" aria-label="Compartilhar no {nome}">{ic}<span>{nome}</span></a>'
    ig = f'<button type="button" class="r-ig" aria-label="Levar a arte para o Instagram">{REDE["ig"]}<span>Instagram</span></button>' if arte else ""
    return (f'<div class="compart" data-link="{e(link)}" data-titulo="{e(n["titulo"])}"{arte}><b>{"Gostou? Passe adiante" if fim else "Compartilhar"}</b><div>'
            + a("wa", f"https://wa.me/?text={t}%0A%0A{u}", "WhatsApp", IC["zap"]) + a("fb", f"https://www.facebook.com/sharer/sharer.php?u={u}", "Facebook", REDE["fb"]) + ig
            + a("tg", f"https://t.me/share/url?url={u}&text={t}", "Telegram", REDE["tg"]) + a("x", f"https://x.com/intent/post?text={t}&url={u}", "X", REDE["x"])
            + f'<button type="button" class="r-lk">{REDE["lk"]}<span>Copiar link</span></button><button type="button" class="r-mais" hidden>{REDE["mais"]}<span>Mais</span></button></div><p role="status"></p></div>')


def materia(n):
    raiz = "../../"
    serio = bool(DURO.search(n["titulo"] + " " + n["linha"]))
    blocos, ps, abriu = [], 0, False
    for k, v in n["corpo"]:
        bul = k == "li" or v.startswith("•")
        if bul and not abriu:
            blocos.append("<ul>"); abriu = True
        if not bul and abriu:
            blocos.append("</ul>"); abriu = False
        if bul:
            blocos.append(f"<li>{e(v.lstrip('• '))}</li>")
        elif k == "p":
            ps += 1
            blocos.append(f"<p>{e(v)}</p>")
            if ps == 3:
                blocos.append(vaga("materia", "900 × 350", "Dentro da matéria", serio=serio))
        elif k == "h":
            blocos.append(f"<h2>{e(caixa(v))}</h2>")
        elif k == "audio" and re.match(r"arquivos/[\w.-]+\.mp3$", v):
            blocos.append(f'<audio controls preload="none" src="{raiz}{e(v)}"></audio>')
        elif k == "audio" and v.startswith("https://fxhweyshnyzozubbtglu.supabase.co/storage/v1/object/public/sariema-media/"):
            blocos.append(f'<audio controls preload="none" src="{e(v)}"></audio>')
        elif k == "video" and re.match(r"arquivos/[\w.-]+\.mp4$", v):
            blocos.append(f'<video controls preload="none" src="{raiz}{e(v)}"></video>')
        elif k == "video":
            blocos.append(f'<video controls preload="none" src="{e(v)}"></video>')
        elif k == "youtube" and re.match(r"(https?:)?//(www\.)?youtube(-nocookie)?\.com/embed/", v):
            blocos.append(f'<div class="yt" data-yt="{e(v.split("/embed/")[1].split("?")[0])}"><button type="button">Ver o vídeo do YouTube</button><small>Ao tocar, o YouTube recebe dados do seu acesso.</small></div>')
    if abriu:
        blocos.append("</ul>")
    par = [x for x in N if x["slug"] != n["slug"] and (x["editoria"] == n["editoria"] or set(x["cidades"]) & set(n["cidades"]))][:4]
    link = f'{URL or CFG["origem"]}/noticia/{n["slug"]}/'
    # o que os grandes portais mostram para dar confiança: trilha, autor, publicado e atualizado, tempo de leitura e como a notícia foi feita
    palavras = sum(len(v.split()) for k, v in n["corpo"] if k in ("p", "li", "h"))
    pub, mud = datetime.fromisoformat(n["data"]), datetime.fromisoformat(n.get("mudou") or n["data"])
    ed = EDIT[n["editoria"]]
    trilha = f'<nav class="trilha" aria-label="Você está em"><a href="{raiz}index.html">Início</a><a href="{raiz}editoria/{n["editoria"]}/">{ed}</a>' + (f'<a href="{raiz}cidade/{slugar(n["cidades"][0])}/">{e(n["cidades"][0])}</a>' if n["cidades"] and n["cidades"][0] in dict.fromkeys(NOMES_CIDADE + NOMES_MAPA) else "") + "</nav>"
    autor = e(n.get("autor_nome")) or f"Redação {NOME} {SOBRE}"
    datas = f'<span class="datas"><time datetime="{n["data"]}">Publicado em {pub:%d/%m/%Y} às {pub:%H}h{pub:%M}</time>' + (f'<time datetime="{n["mudou"]}">Atualizado em {mud:%d/%m/%Y} às {mud:%H}h{mud:%M}</time>' if (mud - pub).total_seconds() > 600 else "") + "</span>"
    tipo = "Conteúdo de marca" if n.get("patrocinado") else "Notícia"
    selo = (f'<aside class="selo-ap" aria-label="Como esta notícia foi feita"><h2>Como esta notícia foi feita</h2><dl><dt>Tipo</dt><dd>{tipo}{" (pago por " + e(n["patrocinado"]) + ")" if n.get("patrocinado") else ""}</dd>'
            + (f'<dt>Fonte</dt><dd>{FONTE(n)}</dd>' if n["fonte"] else "") + f'<dt>Onde</dt><dd>{e(", ".join(n["cidades"][:3])) or "Minas Gerais"}</dd><dt>Quem fez</dt><dd>{autor}, em Coromandel (MG)</dd>'
            + ('<dt>Imagem</dt><dd>Ilustração feita por inteligência artificial</dd>' if n.get("ia") else "") + ('<dt>Texto</dt><dd>Produzido com apoio de inteligência artificial a partir da fonte citada</dd>' if n.get("auto") else "")
            + f'</dl><p><a href="{raiz}sobre/#principios">Nossos princípios editoriais</a><a href="{zap("Quero pedir uma correção na matéria: " + link)}" target="_blank" rel="noopener">Pedir correção</a></p></aside>')
    m = f'''<article class="materia caixa"><header>{trilha}<span class="meta">{chapeu(n)}</span><h1>{e(n["titulo"])}</h1><p class="linhafina">{e(n["linha"])}</p>
<div class="assina"><span class="autor">{AVE}<span><b>Por {autor}</b>{datas}</span></span><small class="leitura">{max(1, round(palavras / 200))} min de leitura</small>{f'<button id="ouvir">{IC["som"]}Ouvir</button>' if W("leitor") else ""}</div>{compartilhar(n, link, raiz)}</header>
{f'<p class="marca-pat">Conteúdo pago por {e(n["patrocinado"])}</p>' if n.get("patrocinado") else ""}<figure>{capa(n, raiz, True, True)}{"<figcaption>Imagem ilustrativa feita por IA</figcaption>" if n.get("ia") else f'<figcaption>{e(n["credito"])}</figcaption>' if n.get("credito") else ""}</figure><div class="grade"><div class="texto">{"".join(blocos)}
{selo}{compartilhar(n, link, raiz, True)}{CONVITE}<a class="cta" href="{zap("Sobre a matéria: " + n["titulo"])}" target="_blank" rel="noopener">{IC["zap" if TEM_ZAP else "ig"]}<span><b>Sabe mais sobre este assunto?</b>Fale com a redação: {CONTATO}</span></a>{comentarios(n)}</div>
<div class="lado">{vaga("lateral", "300 × 250", "Quadro lateral", serio=serio)}{MAIS_LIDAS(raiz, n["slug"])}<div class="cab"><h2>Leia também</h2></div><div class="lista curta">{"".join(card(x, raiz, "deitado") for x in par)}</div></div></div></article>'''
    pagina(f"noticia/{n['slug']}/index.html", n["titulo"], m, n["linha"], raiz, url_capa(n, raiz), ld(n), "serio" if serio else "")


def MAIS_LIDAS(raiz, fora=""):
    arq = AQUI / "dados" / "maislidas.json"
    S = {n["slug"]: n for n in N}
    P = [S[s] for s in (json.loads(arq.read_text("utf-8")) if arq.exists() else []) if s in S and s != fora][:5] if W("estatisticas") else []
    return f'<div class="cab"><h2>Mais lidas</h2></div><ol class="mlidas">{"".join(f"""<li><a href="{raiz}noticia/{n['slug']}/">{e(n['titulo'])}</a></li>""" for n in P)}</ol>' if len(P) > 2 else ""


def formulario(tipo, botao, slug=""):
    """Formulário do leitor: só vai com o aceite marcado e fica guardado até a redação ler."""
    cont = {"assinante": ("E-mail ou WhatsApp com DDD", " required"), "comentario": ("E-mail (não aparece)", " required")}.get(tipo, ("E-mail ou WhatsApp (se quiser resposta)", ""))
    cp = "" if tipo == "assinante" else '<label>Mensagem<textarea name="texto" rows="5" maxlength="2000" required></textarea></label>'
    return f'<form class="recado" data-tipo="{tipo}" data-mat="{slug}"><label>Nome<input name="nome" maxlength="80" required></label><label>{cont[0]}<input name="contato" maxlength="120"{cont[1]}></label>{cp}<input class="mel" name="site" tabindex="-1" autocomplete="off" aria-hidden="true"><label class="ace"><input type="checkbox" name="aceite" required><span>Aceito que a Sariema guarde estes dados para este fim. <a href="{"../../" if slug else "../"}privacidade/">Privacidade</a></span></label><button class="bt">{botao}</button><p role="status"></p></form>'


def comentarios(n):
    if not W("leitor_painel") or n.get("sem_coment"):
        return ""
    arq = AQUI / "dados" / "comentarios.json"
    L = json.loads(arq.read_text("utf-8")).get(n["slug"], []) if arq.exists() else []
    return '<section class="coment"><h2>Comentários</h2>' + "".join(f'<div><b>{e(c["nome"])}</b> <time>{br(c["data"])}</time><p>{e(c["texto"])}</p></div>' for c in L) + f'<details><summary>Comentar</summary><p class="regra">A redação lê antes de publicar.</p>{formulario("comentario", "Enviar comentário", n["slug"])}</details></section>'


def app():
    """App pelo navegador: botão de instalar, passo a passo e leitura sem internet do que já foi aberto."""
    shutil.rmtree(PUB / "app", ignore_errors=True)
    if not W("app"):
        (PUB / "sw.js").write_text("self.addEventListener('install',()=>self.skipWaiting());self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.map(c=>caches.delete(c)))).then(()=>self.registration.unregister())));", "utf-8")
        return
    shutil.copy(AQUI / "fonte" / "sw.js", PUB / "sw.js")
    pagina("app/index.html", "Baixe o app", f'''<section class="sec"><div class="caixa appp"><div><h1>A Sariema no seu celular</h1><p class="abre-guia">Instala em segundos, ocupa pouco espaço e abre direto na notícia. De graça e sem loja.</p><p><button type="button" class="bt" id="instala" hidden>Instalar o app</button></p><p id="insta" role="status"></p>
<h2>No Android</h2><ol><li>Abra esta página no Chrome.</li><li>Toque em <b>Instalar o app</b>. Se o botão não aparecer, toque nos três pontinhos e em <b>Instalar aplicativo</b>.</li><li>O ícone da sariema aparece na tela inicial.</li></ol>
<h2>No iPhone</h2><ol><li>Abra esta página no Safari.</li><li>Toque no botão de compartilhar, o quadrado com a seta.</li><li>Escolha <b>Adicionar à Tela de Início</b>.</li></ol>
<h2>No computador</h2><p>No Chrome ou no Edge, clique no ícone de instalar, na barra de endereço.</p><p class="regra">O app é o próprio portal: não pede acesso a contatos, fotos nem localização. O que você já abriu continua disponível sem internet neste aparelho. Para tirar, desinstale como qualquer aplicativo.</p></div><div class="fone" aria-hidden="true"><div>{AVE}<b>{NOME}</b></div></div></div></section>''', "Instale o app da Sariema Notícias no celular", "../")


def participe():
    shutil.rmtree(PUB / "participe", ignore_errors=True)
    if not W("leitor_painel"):
        return
    b = lambda t, p, f: f"<div><h2>{t}</h2><p>{p}</p>{f}</div>"
    pagina("participe/index.html", "Participe", f'<section class="sec"><div class="caixa"><div class="cab grande"><h1>Participe</h1></div><div class="tresf">{b("Sugerir pauta", "Conte o que acontece na sua cidade.", formulario("sugestao", "Enviar sugestão"))}{b("Apontar um erro", "Diga a matéria e o que está errado.", formulario("correcao", "Enviar correção"))}{b("Receber notícias", "Entre na lista e saia quando quiser.", formulario("assinante", "Entrar na lista"))}</div></div></section>', "Fale com a redação", "../")


def FONTE(n):
    o = str(n.get("origem") or "")
    return f'<a href="{e(o)}" target="_blank" rel="noopener nofollow">{e(n["fonte"])}</a>' if n.get("robo") and re.match(r"https?://[^\s\"<>]+$", o) else e(n["fonte"])


AVE_PINO = f'<g class="pz"><circle class="pulso" cx="0" cy="-33" r="20"/><ellipse cx="0" cy="0" rx="9" ry="3"/><path class="gota" d="M0 0C-5-13-25-22-25-42a25 25 0 1 1 50 0C25-22 5-13 0 0z"/><g class="avep" transform="translate(-17.500 -62) scale(.56)">{marcas.CAB.replace("M9 64C17 48 15 40", "M17 58C18 48 15 40").replace("-11 14-9.500 32.500z", "-9 12-9.500 26.500z")}{marcas.BICO}{marcas.OLHO}</g></g>'


def mapa_vivo():
    """Mapa da capa com a sariema em pino em cada cidade que teve notícia nas últimas 24 horas."""
    limite = (datetime.now() - timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M")
    novas = {}
    for n in N:
        if n["data"] >= limite:
            for c in n["cidades"][:2]:
                if c in PINOS:
                    novas.setdefault(c, []).append(n)
    ps = "".join(f'<a class="pnovo" data-c="{PINOS[c][2]}" href="noticia/{L[0]["slug"]}/" data-l="{e(json.dumps([[n["slug"], n["titulo"]] for n in L[:6]], ensure_ascii=False))}" data-n="{e(c)}" transform="translate({PINOS[c][0]} {PINOS[c][1]})" aria-label="Notícia nova em {e(c)}: {e(L[0]["titulo"])}"><title>{e(c)}: {e(L[0]["titulo"])}</title>{AVE_PINO}</a>' for c, L in sorted(list(novas.items())[:12], key=lambda x: PINOS[x[0]][1]))
    base = MAPA
    for c in list(novas)[:12]:  # o nome só aparece na cidade que tem notícia
        base = base.replace(f'data-c="{PINOS[c][2]}"', f'data-on="" data-c="{PINOS[c][2]}"', 1)
    sv = base[:base.rindex("</svg>")] + f'<g class="pnovos">{ps}</g></svg>'
    q = len(novas)
    rec = "".join(f'<li><a href="noticia/{L[0]["slug"]}/" data-c="{PINOS[c][2]}"><b>{e(c)}</b><time datetime="{L[0]["data"]}">{L[0]["data"][11:16].replace(":", "h")}</time></a></li>' for c, L in list(novas.items())[:3])
    painel = f'<div class="hmv"><div class="hmc"><svg class="ave" viewBox="0 0 66 64" aria-hidden="true">{marcas.CAB}{marcas.BICO}{marcas.OLHO}</svg><svg class="ondas" viewBox="0 0 40 50" fill="none" stroke="currentColor" stroke-width="3.4" stroke-linecap="round" aria-hidden="true"><path d="M6 18q6 7 0 14"/><path d="M15 12q11 13 0 26"/><path d="M24 6q16 19 0 38"/></svg></div><p class="hmn"><b>{q}</b><span>{"cidade cantou" if q == 1 else "cidades cantaram"} nas últimas 24 horas</span></p><ul>{rec}</ul><div class="mzb"><button type="button" data-z="1" aria-label="Aproximar o mapa">+</button><button type="button" data-z="-1" aria-label="Afastar o mapa" disabled>−</button></div></div>'
    return f'{painel}<div class="mz" tabindex="-1">{sv}</div><template id="pinot"><svg>{AVE_PINO}</svg></template>'


def redes():
    """Artes de feed e story das matérias mais novas, com a nossa identidade. O Auto Share usa estas imagens."""
    try:
        import artes
    except ImportError:
        return
    pasta = PUB / "img" / "redes"
    shutil.rmtree(pasta, ignore_errors=True)
    for n in N[:24]:
        rot = ", ".join(x for x in (EDIT[n["editoria"]], (n["cidades"] or [""])[0]) if x)
        for st, suf in ((False, "feed"), (True, "story")):
            try:
                artes.arte(n, rot, pasta / f"{n['slug']}-{suf}.jpg", st)
            except Exception as ex:
                print("arte", n["slug"][:40], type(ex).__name__)
    if pasta.exists():
        (pasta / "ordem.json").write_text(json.dumps([n["slug"] for n in N[:24]]), "utf-8")  # reels.py faz o vídeo das mais novas


def ld(n):
    """Dados que o Google lê para mostrar como notícia."""
    d = {"@context": "https://schema.org", "@type": "AdvertiserContentArticle" if n.get("patrocinado") else "NewsArticle", "headline": n["titulo"][:110], "description": n["linha"], "datePublished": n["data"] + ":00-03:00",
         "dateModified": n.get("mudou", n["data"]) + ":00-03:00", "articleSection": EDIT[n["editoria"]], "author": {"@type": "Organization", "name": f"Redação {NOME}", **({"url": URL + "/sobre/"} if URL else {})}, **({"publishingPrinciples": URL + "/sobre/#principios", "correctionsPolicy": URL + "/sobre/#correcoes"} if URL else {}),"publisher": {"@type": "NewsMediaOrganization", "name": f"{NOME} {SOBRE}", **({"url": URL + "/", "logo": {"@type": "ImageObject", "url": URL + "/icone-512.png"}} if URL else {})}, "inLanguage": "pt-BR", "isAccessibleForFree": True, **({"contentLocation": [{"@type": "City", "name": c} for c in n["cidades"]]} if n["cidades"] else {})}
    if URL:
        d["mainEntityOfPage"] = f"{URL}/noticia/{n['slug']}/"
        if n["capa"]:
            d["image"] = [url_capa(n, URL + "/")]
    return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False).replace("<", "\\u003c") + "</script>"


def alcance():
    """RSS, mapas do site, app na tela do celular e a caixinha para outros sites."""
    from xml.sax.saxutils import escape as x
    base = URL or CFG["origem"]
    it = "".join(f"<item><title>{x(n['titulo'])}</title><link>{base}/noticia/{n['slug']}/</link><guid>{base}/noticia/{n['slug']}/</guid><description>{x(n['linha'])}</description><pubDate>{datetime.fromisoformat(n['data']).strftime('%a, %d %b %Y %H:%M:00')} -0300</pubDate></item>" for n in N[:30])
    (PUB / "rss.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{NOME} {SOBRE}</title><link>{base}/</link><description>{x(CFG["descricao"])}</description><language>pt-br</language>{it}</channel></rss>', "utf-8")
    for k, v in EDIT.items():
        P = [n for n in N if n["editoria"] == k][:30]
        (PUB / "rss").mkdir(exist_ok=True)
        it2 = "".join(f"<item><title>{x(n['titulo'])}</title><link>{base}/noticia/{n['slug']}/</link><guid>{base}/noticia/{n['slug']}/</guid><description>{x(n['linha'])}</description></item>" for n in P)
        (PUB / "rss" / f"{k}.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{x(v)} | {NOME} {SOBRE}</title><link>{base}/editoria/{k}/</link><description>{x(v)}</description><language>pt-br</language>{it2}</channel></rss>', "utf-8")
    ads = PUB / "ads.txt"
    if re.fullmatch(r"pub-\d{10,20}", str(CFG.get("adsense_pub") or "")):
        ads.write_text(f"google.com, {CFG['adsense_pub']}, DIRECT, f08c47fec0942fa0\n", "utf-8")
    elif ads.exists():
        ads.unlink()
    if URL:
        us = "".join(f"<url><loc>{URL}/{p}</loc></url>" for p in [""] + [f"editoria/{k}/" for k in MENU] + [f"regiao/{slugar(r)}/" for r in REGIOES] + [f"cidade/{slugar(c)}/" for c in dict.fromkeys(NOMES_CIDADE + NOMES_MAPA)] + ["guia/", "classificados/", "anuncie/"]) + "".join(f"<url><loc>{URL}/noticia/{n['slug']}/</loc><lastmod>{n.get('mudou', n['data'])}:00-03:00</lastmod></url>" for n in N)
        (PUB / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{us}</urlset>', "utf-8")
        rec = [n for n in N if (datetime.now() - datetime.fromisoformat(n["data"])).total_seconds() < 172800 and not n.get("patrocinado")]
        ns = "".join(f"<url><loc>{URL}/noticia/{n['slug']}/</loc><news:news><news:publication><news:name>{NOME} {SOBRE}</news:name><news:language>pt</news:language></news:publication><news:publication_date>{n['data']}:00-03:00</news:publication_date><news:title>{x(n['titulo'])}</news:title></news:news></url>" for n in rec)
        (PUB / "sitemap-news.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">{ns}</urlset>', "utf-8")
        (PUB / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {URL}/sitemap.xml\nSitemap: {URL}/sitemap-news.xml\n", "utf-8")
    duro = re.compile(r"mort|morre|morto|óbito|vítima|ferid|tragédia|estupr|assassin|abus|criança|menin[oa]", re.I)
    (PUB / "dados").mkdir(exist_ok=True)
    (PUB / "dados" / "novas.json").write_text(json.dumps([dict(s=n["slug"], t=n["titulo"], c=[PINOS[c][2] for c in n["cidades"][:2] if c in PINOS], q=bool(duro.search(n["titulo"] + " " + n["linha"]) or n.get("patrocinado"))) for n in N[:12]], ensure_ascii=False), "utf-8")
    (PUB / "manifest.json").write_text(json.dumps(dict(name=f"{NOME} {SOBRE}", short_name=f"{NOME} {SOBRE}", id="./", scope="./", lang="pt-BR", start_url="./?app=1", display="standalone", orientation="portrait", categories=["news"], shortcuts=[dict(name="Estradas", url="./editoria/estradas/"), dict(name="Serviço", url="./editoria/servico/"), dict(name="Coromandel", url="./cidade/coromandel/")], background_color="#06231a", theme_color="#0b5233", icons=[dict(src="icone-512.png", sizes="512x512", type="image/png"), dict(src="icone-192.png", sizes="192x192", type="image/png"), dict(src="icone-masc.png", sizes="512x512", type="image/png", purpose="maskable")]), ensure_ascii=False), "utf-8")
    if W("alexa"):
        (PUB / "alexa.json").write_text(json.dumps([dict(uid=n["slug"], updateDate=n["data"] + ":00.0Z", titleText=n["titulo"], mainText=f"{n['titulo']}. {n['linha']}"[:4400], redirectionUrl=f"{base}/noticia/{n['slug']}/") for n in N[:5] if not n.get("patrocinado")], ensure_ascii=False), "utf-8")
    if OS_ID:
        (PUB / "OneSignalSDKWorker.js").write_text('importScripts("https://cdn.onesignal.com/sdks/web/v16/OneSignalSDK.sw.js");', "utf-8")
    li = "".join(f'<li><a href="{base}/noticia/{n["slug"]}/" target="_blank" rel="noopener"><small>{EDIT[n["editoria"]]}</small>{e(n["titulo"])}</a></li>' for n in N[:5])
    (PUB / "widget").mkdir(exist_ok=True)
    (PUB / "widget" / "index.html").write_text(f'<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="robots" content="noindex"><title>{NOME}</title><style>body{{margin:0;font:15px/1.35 Arial,sans-serif;color:#14211b;background:#fff}}h2{{margin:0;padding:12px 14px;background:#0b5233;color:#fff;font-size:17px}}ul{{list-style:none;margin:0;padding:0 14px}}a{{display:block;padding:11px 0;border-bottom:1px solid #d5dcd5;color:inherit;text-decoration:none;font-weight:700}}small{{display:block;color:#12804d}}</style><h2>{NOME}<sup>{CFG.get("simbolo", "")}</sup> {SOBRE}</h2><ul>{li}</ul></html>', "utf-8")
    cod = e(f'<iframe src="{base}/widget/" width="320" height="460" style="border:0" title="{NOME} {SOBRE}" loading="lazy"></iframe>')
    pagina("leve/index.html", "Leve nossas notícias para o seu site", f'<section class="sec"><div class="caixa"><div class="cab grande"><h1>Leve para o seu site</h1></div><p class="abre-guia">Rádio, associação, escola ou blog: cole este código e as últimas notícias da região aparecem no seu site, sempre atualizadas e de graça.</p><pre class="cod">{cod}</pre><p class="abre-guia">Prefere RSS? Use <b>{base}/rss.xml</b>.</p></div></section>', "", "../")


def lista(destino, tit, itens, sub=""):
    raiz = "../" * destino.count("/")
    if itens:
        corpo = f'<div class="mosaico um">{card(itens[0], raiz, "card alto", True, True, "h2")}</div><div class="caixinha">{vaga("faixa", "970 × 250", "Faixa do meio")}</div><div class="quatro larga">{"".join(card(n, raiz) for n in itens[1:])}</div>'
    else:
        corpo = "<p class='vazio'>Ainda não há notícia aqui. Mande a primeira pelo WhatsApp.</p>"
    pagina(destino, tit, f'<section class="sec"><div class="caixa"><div class="cab grande"><h1>{tit}</h1>{pia(tit)}{sub}</div>{corpo}</div></section>', f"{tit}: notícias", raiz)


def dados_ld(*ds):
    return '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": list(ds)}, ensure_ascii=False).replace("<", "\\u003c") + "</script>"


def cidade(c):
    """Página da cidade: título, texto, vizinhas e dados que o Google usa para quem busca o nome do município."""
    s, reg = slugar(c), REGIAO.get(c, "")
    itens = [n for n in N if c in n["cidades"]]
    px = [v for v, _ in sorted(((v, (PINOS[v][0] - PINOS[c][0]) ** 2 + (PINOS[v][1] - PINOS[c][1]) ** 2) for v in PINOS if v != c), key=lambda y: y[1])[:6]] if c in PINOS else []
    texto = f'Notícias de {c}{", no " + reg if reg else ""}, em Minas Gerais: estradas, serviços, saúde, prefeitura, vagas e agenda. A Sariema Notícias acompanha {c} e as cidades vizinhas todos os dias.'
    if itens:
        corpo = f'<div class="mosaico um">{card(itens[0], "../../", "card alto", True, True, "h2")}</div><div class="caixinha">{vaga("faixa", "970 × 250", "Faixa do meio")}</div><div class="quatro larga">{"".join(card(n, "../../") for n in itens[1:])}</div>'
    else:
        corpo = f'<p class="vazio">Ainda não publicamos notícia só de {c}. Aconteceu algo aí? Mande pelo WhatsApp.</p>'
    perto = [n for n in N if n not in itens and any(v in n["cidades"] for v in px)][:8] or [n for n in N if n not in itens and any(REGIAO.get(v) == reg for v in n["cidades"])][:8]
    if perto and len(itens) < 9:
        corpo += f'<div class="cab"><h2>Perto de {c}</h2></div><div class="quatro larga">{"".join(card(n, "../../") for n in perto)}</div>'
    viz = "".join(f'<a href="../{slugar(v)}/">Notícias de {v}</a>' for v in px)
    corpo += f'<div class="cab"><h2>Cidades vizinhas</h2></div><div class="muns">{viz}</div>' if viz else ""
    u = f"{URL}/cidade/{s}/"
    g = dados_ld({"@type": "CollectionPage", "name": f"Notícias de {c} (MG)", "url": u, "inLanguage": "pt-BR", "about": {"@type": "City", "name": c, "containedInPlace": {"@type": "State", "name": "Minas Gerais"}}, "mainEntity": {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f"{URL}/noticia/{n['slug']}/", "name": n["titulo"]} for i, n in enumerate(itens[:10])]}},
                 {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": a, "item": b} for i, (a, b) in enumerate([("Início", URL + "/")] + ([(reg, f"{URL}/regiao/{slugar(reg)}/")] if reg else []) + [(c, u)])]}) if URL else ""
    pagina(f"cidade/{s}/index.html", f"Notícias de {c} MG hoje", f'<section class="sec"><div class="caixa"><div class="cab grande"><h1>Notícias de {c}</h1>{pia(c)}</div><p class="abre-guia">{e(texto)}</p>{corpo}</div></section>', texto[:158].rsplit(" ", 1)[0] + "." if len(texto) > 158 else texto, "../../", extra=g)


FORMATOS = [
    ("topo", "Faixa de abertura", "970 × 250", "A primeira coisa que aparece na página inicial."),
    ("canto", "O canto de hoje", "nome + marca", "Sua marca assina o boletim em áudio do dia."),
    ("faixa", "Faixa do meio", "970 × 250", "Entre as seções da capa e em todas as editorias."),
    ("estradas", "Dono da editoria", "nome + marca", "Estradas, Tempo ou Campo com a sua assinatura."),
    ("lateral", "Quadro lateral", "300 × 250", "Na capa e ao lado de todas as matérias."),
    ("materia", "Dentro da matéria", "900 × 350", "No meio do texto, onde o leitor está lendo."),
    ("marca", "Conteúdo de marca", "matéria", "Uma reportagem sobre a sua empresa, marcada como paga."),
    ("legal", "Publicidade legal", "texto", "Editais, balanços e avisos, com data e página fixa."),
    ("tv", "TV do comércio", "tela cheia", "Seu anúncio nas televisões parceiras, entre as notícias."),
    ("rodape", "Rodapé do celular", "640 × 120", "Fixo embaixo da tela, com botão de fechar."),
]


def anuncie():
    fm = "".join(f'<li data-f="{k}"><button><b>{a}</b><span>{b}</span></button><p>{c}</p></li>' for k, a, b, c in FORMATOS)
    mini = '<div class="mini" aria-hidden="true"><i class="t"></i><u data-m="topo">Abertura</u><div><i class="g"></i><i class="p"></i></div><u class="fino" data-m="canto">O canto de hoje</u><div><i></i><i></i><i></i></div><u data-m="faixa">Faixa</u><div class="esc"><u class="selo" data-m="estradas">Editoria</u><i></i><i></i></div><div><i class="g b"></i><u class="q" data-m="lateral">Quadro</u></div><u class="meio" data-m="materia">Na matéria</u><u class="fino" data-m="rodape">Rodapé do celular</u></div>'
    m = f'''<section class="vende"><div class="caixa"><h1>{e(CFG.get("mk_titulo")) or "A Sariema cantou, o cliente chegou."}</h1><p>{e(CFG.get("mk_texto")) or "Uma campanha só, em quatro lugares: portal, Instagram, WhatsApp e guia comercial da região."}</p><a class="bt" href="{zap("Olá! Quero anunciar no portal. Pode me mandar os valores?")}" target="_blank" rel="noopener">{IC["zap"]}Pedir a tabela de valores</a>{AVE}</div></section>
{f'<section class="sec clara"><div class="caixa numeros">{"".join(f"<div><b>{e(CFG[k])}</b><span>{r}</span></div>" for k, r in (("acessos", "acessos por mês"), ("seguidores", "seguidores somados")) if CFG.get(k))}<small>Fonte: {e(CFG["fonte_audiencia"])}</small></div></section>' if CFG.get("fonte_audiencia") and (CFG.get("acessos") or CFG.get("seguidores")) else ""}<section class="sec"><div class="caixa formatos"><div><div class="cab"><h2>Onde a sua marca aparece</h2></div><ol class="fmts">{fm}</ol></div>{mini}</div></section>
<section class="sec clara"><div class="caixa"><div class="cab"><h2>Três jeitos de entrar</h2></div><div class="pacotes">
<div><h3>Presença</h3><p>Para quem quer ser achado.</p><ul><li>Cartão no guia comercial</li><li>Quadro lateral em rodízio</li><li>Um story por mês no @{CFG["instagram"]}</li></ul></div>
<div class="forte"><h3>Destaque</h3><p>Para quem quer ser lembrado.</p><ul><li>Faixa do meio em rodízio</li><li>Anúncio dentro das matérias</li><li>Dois stories e um reel por mês</li><li>Cartão em destaque no guia</li></ul></div>
<div><h3>Dono do assunto</h3><p>Para uma empresa só por editoria.</p><ul><li>Assinatura fixa da editoria ou do boletim</li><li>Faixa de abertura em rodízio</li><li>Uma matéria patrocinada por mês, identificada</li><li>Vídeo animado da sua empresa</li></ul></div></div>
<p class="regra">Todo anúncio aparece marcado como publicidade. Anunciar não compra nem muda notícia.</p></div></section>'''
    pagina("anuncie/index.html", "Anuncie", m, "Formatos e pacotes de publicidade.", "../")


def guia(pagos=()):
    """Guia comercial por cidade: empresas ativas do CNPJ (Receita Federal, dados abertos; sem MEI e sem empresário individual),
    os anunciantes pagos em destaque no topo e o cadastro grátis pelo WhatsApp. Os dados vêm do guia_cnpj.py (1 vez por mês)."""
    ix = AQUI / "dados" / "guia" / "indice.json"
    if not ix.exists():
        return guia_vazio()
    I = json.loads(ix.read_text("utf-8")); R = I["ramos"]; mes = I["mes"][5:7] + "/" + I["mes"][:4]
    ar = AQUI / "dados" / "guia_redes.json"  # fora de dados/guia/, que o guia_cnpj.py apaga todo mês
    REDES = {re.sub(r"\D", "", k): v for k, v in (json.loads(ar.read_text("utf-8-sig")) if ar.exists() else {}).items() if isinstance(v, dict)}
    ICO = {"Comer e beber": "prato", "Mercados e padarias": "carrinho", "Saúde": "remedio", "Campo e agro": "trigo", "Carro e moto": "carro", "Casa e construção": "casa", "Moda e beleza": "tesoura", "Lojas": "sacolas", "Educação": "formatura", "Hospedagem": "cama", "Lazer e cultura": "festa", "Transporte": "caminhao", "Imóveis": "chave", "Bancos e finanças": "banco", "Tecnologia": "notebook", "Atacado e distribuição": "pacote", "Indústria": "fabrica", "Serviços": "ferramentas", "Outros": "alfinete"}
    ic = lambda nome, raiz="../../": f'<img src="{raiz}icones3d/{ICO.get(nome, "alfinete")}.webp" alt="" width="40" height="40" loading="lazy">'
    cads = zap("Olá! Quero cadastrar ou atualizar minha empresa no Guia Comercial da Sariema.\n\nNome da empresa:\nCidade:\nRamo:\nEndereço:\nWhatsApp:\nInstagram:\nFacebook:\nSite:\nHorário:")
    fonte = f'<p class="regra">Empresas ativas no Cadastro Nacional da Pessoa Jurídica (Receita Federal, dados abertos de {mes}). Não listamos MEI nem empresário individual, para proteger o endereço e o nome das pessoas. Achou um erro ou é o dono? <a href="{cads}" target="_blank" rel="noopener">Atualize grátis falando com a gente</a>. Quer aparecer em destaque? <a href="../anuncie/">Anuncie</a>.</p>'
    ordem = sorted(I["cidades"].items(), key=lambda kv: (kv[0] != "Coromandel", -kv[1]["n"]))
    for cid, v in ordem:
        if not v["n"]:
            continue
        sl = slugar(cid); pasta = PUB / "guia" / sl; pasta.mkdir(parents=True, exist_ok=True)
        dados = json.loads((AQUI / "dados" / "guia" / f"{sl}.json").read_text("utf-8"))
        for x in dados:  # WhatsApp e redes cadastrados à mão (dados/guia_redes.json); quem não tem fica sem
            r = REDES.get(re.sub(r"\D", "", x.get("j", "")))
            if r:
                x.update({k: v for k, v in (("w", re.sub(r"\D", "", str(r.get("whatsapp", "")))), ("ig", str(r.get("instagram", "")).strip().lstrip("@")),
                                             ("fb", str(r.get("facebook", "")).strip()), ("tk", str(r.get("tiktok", "")).strip().lstrip("@")), ("s", str(r.get("site", "")).strip())) if v})
        (pasta / "dados.json").write_text(json.dumps(dados, ensure_ascii=False, separators=(",", ":")), "utf-8")
        chips = '<button type="button" class="on" data-r=""><i><img src="../../icones3d/lupa.webp" alt="" width="40" height="40"></i><span>Tudo</span><b>%d</b></button>' % v["n"] + "".join('<button type="button" data-r="%s"><i>%s</i><span>%s</span><b>%d</b></button>' % (k, ic(R[int(k)]), e(R[int(k)]), n) for k, n in sorted(v["ramos"].items(), key=lambda kv: -kv[1]))
        dest = [i for i in pagos if i.get("cidade") == cid]
        topo = f'<h2 class="ctipo">Em destaque</h2><div class="fichas">{"".join(ficha("guia", i, "../../") for i in dest)}</div>' if dest else ""
        pagina(f"guia/{sl}/index.html", f"Guia comercial de {cid}",
               f'<section class="sec guiac"><div class="caixa"><div class="cab grande"><h1>Guia comercial de {e(cid)}</h1>{pia("Guia comercial")}</div>'
               f'<p class="clinha">{format(v["n"], ",").replace(",", ".")} empresas de {e(cid)}: endereço, telefone e ramo. Busque pelo nome ou escolha o ramo.</p>' +
               f'<p><a class="bt cbt" href="{cads}" target="_blank" rel="noopener">Cadastre ou atualize sua empresa grátis</a> <a class="bt oco" href="../">Outras cidades</a></p>{topo}'
               f'<div id="guiaApp" data-src="dados.json" data-ramos="{e(json.dumps(R, ensure_ascii=False))}" data-icones="{e(json.dumps(ICO, ensure_ascii=False))}" data-cidade="{e(cid)}"><div class="gbusca"><input type="search" placeholder="O que você procura em {e(cid)}? Ex.: farmácia, pizza, oficina" aria-label="Procurar no guia"></div><nav class="gramos" aria-label="Ramos">{chips}</nav><p class="gconta" role="status"></p><ol class="glista"></ol><button type="button" class="bt oco gmais" hidden>Ver mais</button></div>{fonte}</div></section>',
               f"Guia comercial de {cid}: {v['n']} empresas com endereço, telefone e ramo. Restaurantes, farmácias, mercados, oficinas, lojas e serviços.", "../../")
    lista = "".join(f'<a class="cartao" href="{slugar(c)}/"><b>{e(c)}</b><span>{v["n"]:,} empresas</span><i>Abrir</i></a>'.replace(",", ".") for c, v in ordem if v["n"])
    opcoes = "".join(f'<option value="{slugar(c)}">{e(c)}</option>' for c, v in ordem if v["n"])
    lista = f'<form class="ghero"><h2>O que você procura?</h2><div><input name="q" type="search" placeholder="Farmácia, pizzaria, oficina, material de construção..." aria-label="O que você procura"><select name="c" aria-label="Cidade">{opcoes}</select><button class="bt" type="submit">Buscar</button></div></form><h2 class="ctipo">Escolha a cidade</h2><div class="quatro larga cartoes" id="guia">{lista}</div>'
    pagina("guia/index.html", "Guia comercial", f'<section class="sec"><div class="caixa"><div class="cab grande"><h1>Guia comercial</h1>{pia("Guia comercial")}</div><p class="abre-guia">As empresas das {sum(1 for _, v in ordem if v["n"])} cidades do Alto Paranaíba, Triângulo e Noroeste, com endereço, telefone e ramo. Escolha a sua cidade.</p><p><a class="bt cbt" href="{cads}" target="_blank" rel="noopener">Cadastre ou atualize sua empresa grátis</a></p>{lista}{fonte}</div></section>', "Guia comercial das cidades do Alto Paranaíba, Triângulo Mineiro e Noroeste de Minas: empresas com endereço, telefone e ramo.", "../")


def guia_vazio():
    cats = ["Comer e beber", "Saúde", "Casa e construção", "Carro e moto", "Campo", "Moda e beleza", "Serviços", "Lazer"]
    c = "".join(f'<a class="cartao" href="{zap(f"Olá! Quero colocar minha empresa no guia comercial, em {x}.")}" target="_blank" rel="noopener"><b>{x}</b><span>Vagas abertas</span><i>Cadastrar empresa</i></a>' for x in cats)
    pagina("guia/index.html", "Guia comercial", f'<section class="sec"><div class="caixa"><div class="cab grande"><h1>Guia comercial</h1>{pia("Guia comercial")}</div><p class="abre-guia">Telefone, WhatsApp, endereço e horário das empresas do Alto Paranaíba, Triângulo e Noroeste. As primeiras estão sendo cadastradas.</p><div class="quatro larga cartoes" id="guia">{c}</div></div></section>', "", "../")


def links():
    L = [("Últimas notícias", "../index.html"), (f"Instagram @{CFG['instagram']}", f"https://www.instagram.com/{CFG['instagram']}/"),
         *([("TikTok @" + CFG["tiktok"], "https://www.tiktok.com/@" + CFG["tiktok"])] if CFG.get("tiktok") else []), *([("YouTube", CFG["youtube"])] if CFG.get("youtube") else []), *([("Facebook", CFG["facebook"])] if CFG.get("facebook") else []), *([("Rádio ao vivo", CFG["radio"])] if CFG.get("radio") else []),
         ("Mandar notícia no WhatsApp" if TEM_ZAP else "Mandar notícia no direct do Instagram", zap("Olá! Tenho uma notícia para mandar.")), ("Radar BR-365", CFG["radar"]),
         ("Guia comercial", "../guia/"), ("Anuncie", "../anuncie/")]
    pagina("links/index.html", "Todos os canais", f'<section class="links"><div class="caixa"><h1>Tudo num lugar só</h1>{"".join(f"<a href={chr(34)}{u}{chr(34)}>{t}</a>" for t, u in L)}</div></section>', "", "../")


HOJE = datetime.now().strftime("%Y-%m-%d")
br = lambda x: f"{x[8:10]}/{x[5:7]}/{x[:4]}" if x else ""


def vivos(m):
    """Itens do módulo que ainda valem hoje."""
    arq = AQUI / "dados" / f"mod_{m}.json"
    L = json.loads(arq.read_text("utf-8")) if arq.exists() else []
    L = [i for i in L if not i.get("pendente") and not i.get("suspenso")]  # anúncio do site só vai ao ar aprovado; suspenso fica fora
    if m == "eventos":
        L = [i for i in L if (i.get("ate") or i["data"]) >= HOJE]
    elif m != "legal":
        L = [i for i in L if not i.get("ate") or i["ate"] >= HOJE]
    if m in ("eventos", "farmacias"):
        return sorted(L, key=lambda i: (i["data"], i.get("hora", "")))
    if m in ("vagas", "concursos", "licitacoes", "cupons"):
        return sorted(L, key=lambda i: i["ate"])
    if m == "guia":
        return sorted(L, key=lambda i: (not i.get("destaque"), i["nome"].lower()))
    return sorted(L, key=lambda i: i.get("data") or i.get("criado", ""), reverse=True)


def zlink(v, txt):
    n = re.sub(r"\D", "", v or "")
    return f"https://wa.me/{n if len(n) > 11 else '55' + n}?text={quote(txt)}"


def ficha(m, i, raiz):
    """Cartão de um item de módulo."""
    M = modulos.MODULOS[m]
    tit = e(i[M["titulo"]])
    sel = {"eventos": br(i.get("data")) + (f" até {br(i['ate'])}" if i.get("ate") else "") + (f", {i['hora'].replace(':', 'h')}" if i.get("hora") else ""), "vagas": f"Até {br(i.get('ate'))}", "concursos": f"Inscrição até {br(i.get('ate'))}", "licitacoes": f"Abertura {br(i.get('ate'))}", "futebol": ", ".join(x for x in (br(i.get("data")), i.get("hora", "").replace(":", "h"), i.get("situacao", "")) if x), "equipes": i.get("cidade", ""), "enquetes": f"Vote até {br(i.get('ate'))}",
           "cupons": f"Vale até {br(i.get('ate'))}", "farmacias": f"{br(i.get('data'))} a {br(i.get('ate'))}", "guia": i.get("ramo", ""), "classificados": i.get("tipo", ""), "notas": f"{i.get('tipo', '')}, {br(i.get('data'))}", "legal": f"{i.get('secao', '')} {br(i.get('data'))}".strip(), "colunas": i.get("autor", "")}.get(m, br(i.get("data", "")))
    linhas = "".join(f"<span>{e(str(i[k]))}</span>" for k in ("categoria", "empresa", "orgao", "programa", "cidade", "local", "endereco", "horario", "salario", "vagas", "preco", "numero", "valor") if i.get(k) and k != M["titulo"])
    tx = "".join(f"<p>{e(x)}</p>" for x in re.split(r"\n+", i.get("texto", "")) if x.strip()) if m != "colunas" else ""
    if i.get("regras"):
        tx += f"<p>{e(i['regras'])}</p>"
    cod = f'<code>{e(i["codigo"])}</code>' if i.get("codigo") else ""
    bts = ""
    if i.get("zap"):
        bts += f'<a class="bt zp" href="{zlink(i["zap"], "Olá! Vi no portal Sariema Notícias: " + i[M["titulo"]])}" target="_blank" rel="noopener nofollow">{IC["zap"]}WhatsApp</a>'
    if i.get("link"):
        bts += f'<a class="bt oco" href="{e(i["link"])}" target="_blank" rel="noopener nofollow">{dict(concursos="Edital", vagas="Inscrever-se", podcasts="Ouvir", cameras="Assistir", licitacoes="Ver no site oficial").get(m, "Saber mais")}</a>'
    if i.get("pdf"):
        bts += f'<a class="bt oco" href="{"" if i["pdf"].startswith("http") else raiz}{e(i["pdf"])}" target="_blank" rel="noopener">Abrir PDF</a>'
    if m == "colunas":
        bts += f'<a class="bt oco" href="{raiz}colunas/{i["id"]}/">Ler a coluna</a>'
    if m == "futebol":
        tx = f'<p class="placarj"><b>{e(i["mandante"])}</b><i>{e(i.get("gols_m") or "")} x {e(i.get("gols_v") or "")}</i><b>{e(i["visitante"])}</b></p>' + tx
    if m == "enquetes":
        tx += f'<div class="enq" data-enq="{i["id"]}">' + "".join(f'<button type="button" data-op="{k}"><span>{e(i[f"op{k}"])}</span><em></em></button>' for k in range(1, 6) if i.get(f"op{k}")) + "<small>Um voto por conexão. Guardamos um código que não identifica você, só para não contar em dobro.</small></div>"
    yt = re.search(r"(?:v=|youtu\.be/|shorts/|embed/)([\w-]{11})", i.get("youtube", ""))
    img = f'<div class="yt" data-yt="{yt[1]}"><button type="button">Ver o vídeo</button><small>Ao tocar, o YouTube recebe dados do seu acesso.</small></div>' if yt else f'<img src="{raiz}{e(i["foto"])}" alt="" loading="lazy">' if i.get("foto") else ""
    gal = "".join(f'<img src="{raiz}{e(i[k])}" alt="" loading="lazy">' for k in ("foto2", "foto3", "foto4", "foto5", "foto6") if i.get(k))
    cred = f'<small>Fotos: {e(i["credito"])}</small>' if i.get("credito") else ""
    return f'<article class="fch{" des" if i.get("destaque") else ""}" id="i{i["id"]}">{img}<div><em>{e(sel)}</em><h2>{tit}</h2><p class="inf">{linhas}</p>{tx}{cod}{gal}{cred}<p class="bts">{bts}</p></div></article>'


NOMES_PAG = {m: M["nome"] for m, M in modulos.MODULOS.items()}


def boletim_pdf(L, destino):
    """Boletim Sariema Classificados em PDF (A4): os anúncios aprovados nos últimos 7 dias, com a chamada para anunciar."""
    try:
        import artes
        from PIL import Image, ImageDraw
    except ImportError:
        return
    hoje = datetime.now(timezone(timedelta(hours=-3))).date(); ini = hoje - timedelta(days=6)
    S = [i for i in L if str(i.get("aprovado") or i.get("criado_em") or "")[:10] >= ini.isoformat()] or L[:20]
    W, H, M = 1240, 1754, 70
    cor = {"verde": "#0b5233", "cinza": "#3a4147", "azul": "#0d3f7f"}.get(SKIN, "#0b5233")
    f = lambda t, p=700: artes.letra(t, p, 92)
    paginas, im, d, y = [], None, None, 0
    def nova():
        nonlocal im, d, y
        im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im)
        d.rectangle((0, 0, W, 170), fill=cor); d.text((M, 42), "Sariema Classificados", font=f(58, 820), fill="white")
        d.text((M, 112), f"Boletim da semana: {ini:%d/%m} a {hoje:%d/%m/%Y}  ·  sariema.com.br/classificados", font=f(26, 500), fill="#e8f1ec")
        y = 210; paginas.append(im)
    nova()
    if not S:
        d.text((M, y), "Nenhum anúncio novo nesta semana.", font=f(34, 600), fill="#333"); y += 80
    for i in S:
        tx = artes.linhas(d, (i.get("texto") or "")[:260], f(24, 400), W - 2 * M - 40)[:3]
        alto = 150 + 32 * len(tx)
        if y + alto > H - 230:
            nova()
        d.rounded_rectangle((M, y, W - M, y + alto - 18), 18, outline="#d5dcd5", width=3)
        d.text((M + 22, y + 18), " · ".join(x for x in (i.get("negocio", ""), i.get("tipo", ""), i.get("cidade", "")) if x).upper(), font=f(20, 700), fill="#d93a20")
        d.text((M + 22, y + 48), (i.get("titulo") or "")[:60], font=f(32, 800), fill="#14211b")
        yy = y + 92
        for l in tx:
            d.text((M + 22, yy), l, font=f(24, 400), fill="#444"); yy += 32
        rod = "  ·  ".join(x for x in (i.get("preco", ""), ("WhatsApp (%s) %s-%s" % (i["zap"][:2], i["zap"][2:-4], i["zap"][-4:])) if i.get("zap") else "") if x)
        d.text((M + 22, yy + 4), rod, font=f(26, 800), fill=cor)
        y += alto
    for k, pg in enumerate(paginas):
        dd = ImageDraw.Draw(pg); dd.rectangle((0, H - 190, W, H), fill="#d93a20")
        dd.text((M, H - 165), "Anuncie você também: só R$ 5 por 15 dias", font=f(40, 820), fill="white")
        dd.text((M, H - 105), "No portal, na Rádio Sariema, no boletim e nas redes. sariema.com.br/classificados/anunciar", font=f(24, 600), fill="white")
        dd.text((W - M - 120, H - 50), f"{k + 1}/{len(paginas)}", font=f(20, 500), fill="#ffe")
    destino.parent.mkdir(parents=True, exist_ok=True)
    paginas[0].save(destino, "PDF", resolution=150, save_all=True, append_images=paginas[1:])


def classificados(L):
    """Sariema Classificados: busca, tipo e cidade sem recarregar; 3 passos para anunciar; cada anúncio sai do ar sozinho na data marcada."""
    tipos = [t for t in modulos.MODULOS["classificados"]["campos"][1][3].split("|")]
    ICO = {"Imóveis": "casa", "Veículos": "carro", "Motos": "moto", "Máquinas e campo": "trator", "Animais": "vaca", "Serviços": "ferramentas", "Empregos": "maleta", "Celulares e eletrônicos": "celular", "Eletrodomésticos": "tv", "Móveis": "sofa", "Material de construção": "tijolo", "Empresas à venda": "predio", "Outros": "pacote"}
    modelo = zap("Olá! Quero anunciar no Sariema Classificados.\n\nO que é:\nTipo (imóvel, veículo, máquina, animal, serviço ou outro):\nPreço:\nCidade:\nDescrição:\nWhatsApp para contato:\n(mande as fotos aqui na conversa)")
    L = sorted(L, key=lambda i: str(i.get("aprovado") or i.get("criado_em") or ""), reverse=True)
    pasta = PUB / "classificados"; pasta.mkdir(parents=True, exist_ok=True)
    try:
        boletim_pdf(L, pasta / "boletim.pdf")
    except Exception as ex:
        print("boletim pdf:", type(ex).__name__, ex)
    (pasta / "dados.json").write_text(json.dumps([{"id": i["id"], "t": i.get("titulo", ""), "tp": i.get("tipo", "Outros"), "p": i.get("preco", ""), "c": i.get("cidade", ""), "x": i.get("texto", ""), "f": ("../" + i["foto"]) if i.get("foto") else "",
        "z": zlink(i["zap"], "Olá! Vi seu anúncio no Sariema Classificados: " + i.get("titulo", "")) if i.get("zap") else "", "a": i.get("ate", ""), "n": i.get("negocio", ""),
        "d": br(str(i.get("aprovado") or i.get("criado_em") or "")[:10]) if (i.get("aprovado") or i.get("criado_em")) else "", "tel": ("(%s) %s-%s" % (i["zap"][:2], i["zap"][2:-4], i["zap"][-4:])) if i.get("zap") else ""} for i in L], ensure_ascii=False, separators=(",", ":")), "utf-8")
    tiles = '<button type="button" class="on" data-t=""><i><img src="../icones3d/lupa.webp" alt="" width="44" height="44"></i><span>Todos</span><b>%d</b></button>' % len(L) + "".join('<button type="button" data-t="%s"><i><img src="../icones3d/%s.webp" alt="" width="44" height="44" loading="lazy"></i><span>%s</span><b>%d</b></button>' % (e(t), ICO.get(t, "pacote"), e(t), sum(1 for i in L if i.get("tipo") == t)) for t in tipos)
    cids = sorted({i.get("cidade") for i in L if i.get("cidade")})
    sel = '<select aria-label="Cidade"><option value="">Todas as cidades</option>' + "".join(f'<option>{e(c)}</option>' for c in cids) + "</select>"
    fichas = "".join(ficha("classificados", i, "../") for i in L)
    passos = ('<ol class="cpassos"><li><b>1</b><span>Toque em <strong>Anunciar agora</strong> e preencha</span></li><li><b>2</b><span>Pague só <strong>R$ 5 por anúncio</strong> pelo Pix que a redação manda no WhatsApp</span></li>'
              '<li><b>3</b><span>Com o pagamento, seu anúncio fica <strong>15 dias no ar</strong> no portal, na rádio e nas redes</span></li></ol>')
    vazio = "" if L else '<p class="cvazio">Os primeiros anúncios estão chegando. Garanta o seu lugar: toque em Anunciar agora.</p>'
    miolo = (f'<section class="sec classif"><div class="caixa"><div class="cab grande"><h1>Sariema Classificados</h1>{pia("Classificados")}</div>'
             f'<div class="chero"><div><h2>Compre, venda e troque na região</h2><p>Imóveis, veículos, máquinas do campo, animais e serviços, direto com quem anuncia. <strong>Anuncie por só R$ 5: 15 dias no portal, na Rádio Sariema e nas redes.</strong></p>{passos}'
             f'<p><a class="bt cbt" href="anunciar/">Anunciar agora</a> <a class="bt oco" href="{modelo}" target="_blank" rel="noopener">Falar no WhatsApp</a></p></div></div>'
             f'<div id="classApp" data-src="dados.json" data-icones="{e(json.dumps(ICO, ensure_ascii=False))}"><div class="gbusca cbusca"><input type="search" placeholder="O que você procura? Ex.: casa, moto, novilha, trator" aria-label="Procurar nos classificados">{sel}</div>'
             f'<nav class="gramos ctipos" aria-label="Tipos">{tiles}</nav><p class="gconta" role="status"></p>{vazio}<div class="cgrade">{fichas}</div><button type="button" class="bt oco gmais" hidden>Ver mais</button></div>'
             f'<p class="regra">O anúncio é de responsabilidade de quem anuncia e sai do ar sozinho na data combinada. A Sariema Notícias não intermedeia negócios: confira o produto e nunca pague adiantado a quem você não conhece.</p></div></section>')
    ops = "".join(f'<option>{e(t)}</option>' for t in tipos); cids = "".join(f'<option{" selected" if c == "Coromandel" else ""}>{e(c)}</option>' for c in sorted(NOMES_MAPA))
    form = (f'<section class="sec classif"><div class="caixa"><div class="cab grande"><h1>Anunciar no Sariema Classificados</h1>{pia("Classificados")}</div>'
            f'<p class="clinha">Preencha e mande. O anúncio custa <strong>R$ 5</strong> e fica <strong>15 dias no ar</strong>: no portal, na Rádio Sariema e nas redes. A redação confere e te chama no WhatsApp com o Pix. Com o pagamento confirmado, ele entra no ar.</p>'
            f'<form id="anuncioForm" class="cform" data-api="{API}"><label>O que você está anunciando*<input name="titulo" maxlength="80" required placeholder="Ex.: Casa 3 quartos no Centro, Hilux 2015, novilhas nelore"></label>'
            f'<div class="duas"><label>Tipo*<select name="tipo" required>{ops}</select></label><label>Você quer*<select name="negocio" required><option>Vendo</option><option>Alugo</option><option>Compro</option><option>Troco</option><option>Precisa-se</option><option>Ofereço serviço</option></select></label></div><label>Cidade*<select name="cidade" required>{cids}</select></label>'
            f'<div class="duas"><label>Preço<input name="preco" maxlength="40" placeholder="Ex.: R$ 250 mil, a combinar"></label><label>Seu WhatsApp com DDD*<input name="zap" inputmode="tel" required placeholder="(34) 9 9999-9999"></label></div>'
            f'<label>Descrição*<textarea name="texto" rows="5" maxlength="800" required placeholder="Conte os detalhes: estado, tamanho, ano, o que acompanha..."></textarea></label>'
            f'<label>Foto (opcional)<input name="foto" type="file" accept="image/*"></label><img class="cprev" alt="" hidden>'
            f'<label>Seu nome*<input name="nome" maxlength="80" required></label><input name="site" class="so-leitor" tabindex="-1" autocomplete="off" aria-hidden="true">'
            f'<label class="chk"><input type="checkbox" name="aceite" required> Li e aceito: o anúncio custa R$ 5 por 15 dias e só vai ao ar depois do pagamento, é de minha responsabilidade, mostra meu WhatsApp para os interessados, pode ser lido na Rádio Sariema e pode ser recusado pela redação. <a href="../../privacidade/">Privacidade</a>.</label>'
            f'<label class="chk"><input type="checkbox" name="novidades"> Quero receber novidades e promoções da Sariema no meu WhatsApp (pode sair quando quiser).</label>'
            f'<button class="bt cbt" type="submit">Enviar anúncio</button><p class="cdiz" role="status"></p></form></div></section>')
    pagina("classificados/anunciar/index.html", "Anunciar no Sariema Classificados", form, "Anuncie no Sariema Classificados: imóveis, veículos, máquinas, animais e serviços em Coromandel e região.", "../../")
    pagina("classificados/index.html", "Sariema Classificados", miolo, "Sariema Classificados: compre, venda e troque em Coromandel e região. Imóveis, veículos, máquinas do campo, animais e serviços.", "../")


def paginas_modulos():
    ativos = []
    for m, M in modulos.MODULOS.items():
        shutil.rmtree(PUB / m, ignore_errors=True)
        if MODS.get(m) is False:
            continue
        L = vivos(m)
        if not L and m not in ("guia", "classificados"):
            continue
        ativos.append((m, len(L)))
        if m == "guia" and (not L or (AQUI / "dados" / "guia" / "indice.json").exists()):
            guia(L)
            continue
        if m == "classificados":
            classificados(L)
            continue
        pag = "Anúncio pago." if m in ("guia", "cupons") else "Publicação paga, de responsabilidade de quem assina." if m == "legal" else ""
        vende = f'<a class="bt" href="{zap("Olá! Quero colocar minha empresa no guia comercial.")}" target="_blank" rel="noopener">Cadastrar empresa</a>' if m in ("guia", "cupons", "classificados") else ""
        pagina(f"{m}/index.html", M["nome"], f'<section class="sec"><div class="caixa"><div class="cab grande"><h1>{M["nome"]}</h1>{pia(M["nome"])}</div>{vende}<div class="fichas">{"".join(ficha(m, i, "../") for i in L)}</div><p class="regra">{pag}</p></div></section>', f"{M['nome']} em Coromandel e região", "../")
        if m == "colunas":
            for i in L:
                pagina(f"colunas/{i['id']}/index.html", i["titulo"], f'<article class="materia caixa"><header><span class="meta"><span class="chapeu">Coluna</span><span class="lugar">{e(i["autor"])}</span></span><h1>{e(i["titulo"])}</h1><div class="assina"><time>{br(i["data"])}</time></div></header><div class="texto">{"".join(f"<p>{e(x)}</p>" for x in re.split(chr(10) + "+", i["texto"]) if x.strip())}<p class="fonte">O texto expressa a opinião de quem assina.</p></div></article>', "", "../../")
    li = "".join(f'<a class="cartao" href="../{m}/"><b>{NOMES_PAG[m]}</b><span>{n} {"itens" if n != 1 else "item"}</span><i>Abrir</i></a>' for m, n in ativos if n)
    pagina("servicos/index.html", "Utilidades", f'<section class="sec"><div class="caixa"><div class="cab grande"><h1>Utilidades</h1></div><div class="quatro larga cartoes">{li or "<p>Em breve.</p>"}</div></div></section>', "", "../")


def utilidades():
    """Bloco da capa: só aparece o que tem conteúdo."""
    col = []
    f = [i for i in vivos("farmacias") if i["data"] <= HOJE]
    for m, tit, L in (("farmacias", "Farmácia de plantão", f), ("eventos", "Agenda", vivos("eventos")), ("vagas", "Vagas de emprego", vivos("vagas")), ("concursos", "Concursos", vivos("concursos")), ("enquetes", "Enquetes", vivos("enquetes")), ("futebol", "Futebol", vivos("futebol")), ("cupons", "Cupons", vivos("cupons")), ("notas", "Notas", vivos("notas")), ("colunas", "Colunas", vivos("colunas")), ("classificados", "Classificados", vivos("classificados")), *([("licitacoes", "Licitações", vivos("licitacoes"))] if W("licitacoes") else [])):
        if L and MODS.get(m) is not False:
            M = modulos.MODULOS[m]
            col.append(f'<div><h3><a href="{m}/">{tit}</a></h3><ul>' + "".join(f'<li><a href="{m}/#i{i["id"]}"><time>{br(i["data"])[:5] if i.get("data") else "até " + br(i["ate"])[:5] if i.get("ate") else ""}</time><b>{e(i[M["titulo"]])}</b></a></li>' for i in L[:4]) + "</ul></div>")
    return f'<section class="sec util"><div class="caixa"><div class="cab"><h2>Utilidades</h2><a href="servicos/">Ver todas</a></div><div class="utc">{"".join(col[:4])}</div></div></section>' if col else ""


def tv():
    """Mídia indoor: página para deixar aberta na televisão do comércio. Roda notícias e anúncios."""
    L = [dict(t=n["titulo"], e=EDIT[n["editoria"]], l=(n["cidades"] or ["Minas"])[0], c=n["capa"]) for n in N[:14] if n["capa"] and not DURO.search(n["titulo"] + " " + n["linha"])]
    (PUB / "dados").mkdir(exist_ok=True)
    tl = AQUI / "dados" / "telas.json"
    (PUB / "dados" / "telas.json").write_text(tl.read_text("utf-8") if tl.exists() else "{}", "utf-8")
    (PUB / "dados" / "tv.json").write_text(json.dumps(L, ensure_ascii=False), "utf-8")
    (PUB / "tv").mkdir(exist_ok=True)
    shutil.copy(AQUI / "fonte" / "tv.js", PUB / "tv.js")
    (PUB / "tv" / "index.html").write_text(f'<!doctype html><html lang="pt-BR" data-raiz="../" data-api="{API}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><meta http-equiv="Content-Security-Policy" content="default-src \'self\'; connect-src \'self\' {API}; style-src \'self\' \'unsafe-inline\'; img-src \'self\' data:"><title>{NOME} na TV</title><link rel="stylesheet" href="../estilo.css?v={VERSAO}"></head><body class="tvb"><div id="tv"></div><footer><span class="logo claro">{AVE}<span><b>{NOME}{TM}</b><em>{SOBRE}</em></span></span><strong>{LEMA}</strong><time id="hora"></time></footer><script src="../tv.js?v={VERSAO}" defer></script></body></html>', "utf-8")


def radio():
    """Rádio Sariema: página do player. A programação e o jornal vêm de radio.py."""
    shutil.rmtree(PUB / "radio" / "musicas", ignore_errors=True)
    if not TEM_RADIO:
        return
    shutil.copytree(AQUI / "fonte" / "radio", PUB / "radio", dirs_exist_ok=True)
    shutil.copy(AQUI / "fonte" / "radio.js", PUB / "radio.js")
    meta = json.loads((AQUI / "fonte" / "radio" / "radio.json").read_text("utf-8"))
    miolo = f'''<section class="radiop"><div class="caixa"><div class="palco">
<p class="selo"><i class="aovivo" aria-hidden="true"></i>Ao vivo</p><h1>Rádio Sariema</h1><p class="sub">Música o dia todo e, a cada 25 minutos, o Jornal da Sariema com as notícias de Coromandel e região. Hora certa entre as músicas.</p>
<div class="controle"><button type="button" class="rp grande" data-radio-play aria-pressed="false" aria-label="Ouvir a Rádio Sariema ao vivo">{_PLAY}</button><div><small>Tocando agora</small><b data-radio-estado>Música e notícia o dia todo</b><span data-radio-proximo></span><label class="rvol" title="Volume da rádio"><span aria-hidden="true">🔊</span><input type="range" min="0" max="100" value="100" data-radio-vol aria-label="Volume da rádio"></label></div></div>
<button type="button" class="bt jornal" data-radio-jornal>Ouvir o último jornal agora</button></div>
<div class="rgrade"><h2>Ouvir quando quiser</h2><p class="gerado">Sempre a versão mais nova, atualizada de hora em hora.</p><div class="rouvir"><button type="button" data-radio-ouvir="a">📰 Último Jornal da Sariema</button><button type="button" data-radio-ouvir="b">🗞️ Giro de notícias</button><button type="button" data-radio-ouvir="e">⚽ Sariema Esportes</button><button type="button" data-radio-ouvir="r">🛣️ Radar BR-365</button><button type="button" data-radio-ouvir="g">🌾 Sariema Agro</button></div><div class="rarq" data-radio-arquivo></div><h2>A seguir</h2><ol class="rlista" data-radio-seguir></ol>
<h2>No último jornal</h2><p class="gerado" data-radio-gerado></p><ol data-radio-manchetes></ol>
<h2>Programação das próximas 3 horas</h2><ol class="rlista longa" data-radio-grade></ol>
<h2>Como funciona</h2><ul class="como"><li>A rádio segue o relógio: todo mundo ouve a mesma coisa ao mesmo tempo.</li><li>A cada 25 minutos, o Jornal da Sariema, com o tempo em Coromandel e as notícias do dia. Ele se atualiza sozinho a cada hora e quando sai matéria nova.</li><li>No meio da música: o Sariema Esportes (resultados e próximos jogos) e o Radar BR-365.</li><li>Entre as músicas, a hora certa e a assinatura da rádio. Nenhuma música repete antes de todas tocarem.</li><li>Dá para trocar de página do portal: a rádio continua de onde está. No celular, toca com a tela bloqueada.</li></ul>
<p class="cred">{e(meta.get("credito", ""))}</p>
<details class="cred"><summary>Músicas e artistas ({len(meta.get("musicas", []))})</summary><ul>{"".join(f'<li>{e(m["t"])}, de {e(m["a"])}' + (f' (<a href="{e(m["p"])}" rel="noopener">fonte</a>, <a href="{e(m["l"])}" rel="noopener">licença</a>)' if m.get("p") and m.get("l") else "") + "</li>" for m in meta.get("musicas", []))}</ul></details></div></div></section>'''
    pagina("radio/index.html", "Rádio Sariema ao vivo", miolo, "Ouça a Rádio Sariema: música o dia todo e o Jornal da Sariema na virada de cada hora.", "../", extra=f'<script src="../radio.js?v={VERSAO}" defer></script>')


def fixas():
    """Quem somos, privacidade e página de erro."""
    tx = lambda tit, corpo: f'<section class="sec"><div class="caixa"><div class="cab grande"><h1>{tit}</h1></div><div class="texto">{corpo}</div></div></section>'
    w, ms = zap("Olá! Falo sobre o portal."), CONTATO
    quem_s = f'{e(TITULAR)}{", " + e(CFG["documento"]) if CFG.get("documento") else ""}'
    pagina("sobre/index.html", "Quem somos", tx("Quem somos", f'''<p>{NOME} {SOBRE} cobre o Cerrado mineiro: Alto Paranaíba, Triângulo Mineiro e Noroeste de Minas, a partir de Coromandel. É feito em Coromandel.</p>
{"".join(f"<p>{e(x)}</p>" for x in CFG.get("texto_sobre", "").splitlines() if x.strip())}<nav class="ancoras" aria-label="Nesta página"><a href="#principios">Princípios editoriais</a><a href="#correcoes">Correções</a><a href="#expediente">Expediente</a><a href="#contato">Fale com a redação</a></nav>
<h2 id="principios">Princípios editoriais</h2><ul><li><b>Fonte sempre à vista.</b> Toda matéria diz de onde veio a informação e, quando há documento ou órgão oficial, aponta para ele.</li><li><b>Notícia separada de opinião e de anúncio.</b> Conteúdo pago leva o selo “Conteúdo de marca” e o nome de quem pagou. Anunciar não compra nem muda notícia.</li><li><b>Ouvir os dois lados.</b> Quem é citado pode responder, e a resposta entra na matéria.</li><li><b>Inteligência artificial com aviso.</b> Imagem feita por IA leva aviso na legenda; texto feito com apoio de IA leva aviso no fim.</li><li><b>Cuidado com quem sofre.</b> Em acidente e crime, preservamos vítimas e crianças, e a página não leva anúncio de brincadeira.</li><li><b>Data clara.</b> Toda matéria mostra quando foi publicada e quando foi atualizada.</li></ul>
<h2 id="correcoes">Política de correções</h2><p>Errou, corrige. Mande o link da matéria e o que está errado para o <a href="{w}">{ms}</a>. Conferimos e, quando a mudança altera a informação, avisamos no próprio texto o que foi corrigido e quando. Pedido de direito de resposta segue o mesmo caminho.</p>
<h2 id="expediente">Expediente</h2><ul>{"".join(f"<li>{e(x)}</li>" for x in CFG["expediente"].splitlines() if x.strip()) if CFG.get("expediente") else f"<li>Redação: {NOME} {SOBRE}, Coromandel (MG)</li><li>Área de cobertura: Alto Paranaíba, Triângulo Mineiro e Noroeste de Minas</li>"}{f"<li>Responsável: {quem_s}</li>" if CFG.get("titular") else ""}</ul>
<h2 id="contato">Fale com a redação</h2><p>Notícia, foto, vídeo, sugestão ou correção: <a href="{w}">{ms}</a>. Instagram: <a href="https://www.instagram.com/{CFG["instagram"]}/">@{CFG["instagram"]}</a>. Para anunciar, veja <a href="../anuncie/">Anuncie</a>.</p>'''), "Quem faz o portal, princípios editoriais, correções e expediente.", "../")
    lg = zap("Olá! Quero exercer um direito da LGPD sobre os meus dados. Meu pedido é: ")
    quem = f'{e(TITULAR)}{", " + e(CFG["documento"]) if CFG.get("documento") else ""}'
    cont = e(CFG.get("contato_lgpd")) or f"{ms}"
    pagina("privacidade/index.html", "Privacidade e LGPD", tx("Privacidade e LGPD", f"""<p>Você lê o portal sem cadastro. Esta página explica, conforme a Lei Geral de Proteção de Dados (Lei 13.709/2018), quais dados são usados, para quê e como você pede qualquer coisa sobre eles.</p>
<h2>Quem responde pelos dados</h2><p>{quem}, em Coromandel (MG). Canal para assuntos de dados pessoais: {cont}.</p>
<p><a class="bt" href="{lg}" target="_blank" rel="noopener">Fazer um pedido sobre os meus dados</a></p>
<h2>O que usamos, por que e com qual base</h2><div class="rolar"><table><thead><tr><th>Dado</th><th>Para quê</th><th>Base na LGPD</th></tr></thead><tbody>
<tr><td>Endereço IP e dados técnicos do acesso, registrados pela hospedagem (GitHub)</td><td>Entregar a página e proteger o site</td><td>Legítimo interesse (art. 7º, IX)</td></tr>
<tr><td>Endereço IP, recebido pela Open-Meteo</td><td>Mostrar o tempo em Coromandel; não pedimos a sua localização</td><td>Legítimo interesse (art. 7º, IX)</td></tr>
<tr><td>Escolha do grito de notícia nova, guardada só no seu aparelho</td><td>Lembrar a sua preferência</td><td>Seu pedido, ao ligar o botão</td></tr>
<tr><td>Dados do acesso ao YouTube, só se você tocar no vídeo</td><td>Exibir o vídeo</td><td>Consentimento (art. 7º, I)</td></tr>
<tr><td>Nome, telefone, relato, fotos e vídeos que você manda</td><td>Apurar e publicar notícia</td><td>Consentimento; uso jornalístico (art. 4º, II)</td></tr>
{LEITOR_LGPD}<tr><td>Nome, contato e dados de cobrança de anunciantes</td><td>Cumprir o contrato e emitir documentos</td><td>Contrato e obrigação legal (art. 7º, V e II)</td></tr></tbody></table></div>
<p>{"Contamos visitas por página e por dia, sem guardar endereço IP, aparelho ou histórico de quem lê." if W("estatisticas") else ""} Não usamos cookies próprios, propaganda que persegue o leitor nem vendemos dados.</p>
<p>A lembrança de que você já ouviu o grito da entrada, ou de que o desligou, também fica só no seu aparelho.</p><h2 id="envio">O que você manda para a redação</h2><p>Só publicamos seu nome ou imagem com a sua autorização ou quando houver interesse público. Relato e contato ficam com a redação enquanto a apuração e a responsabilidade pela matéria exigirem. Não mande dados de outra pessoa sem necessidade. Imagem que identifique criança ou adolescente recebe cuidado especial e, em regra, não é publicada.</p>
<h2>Com quem os dados passam</h2><p>GitHub e YouTube (Estados Unidos), Open-Meteo (Europa) e WhatsApp, cada um com a sua política. Por isso pode haver transferência para fora do país. Vídeos antigos são carregados do ZapCoró. Também atendemos ordem de autoridade.</p>
<h2>Seus direitos (art. 18)</h2><ul><li>Saber se usamos dados seus e ver quais são.</li><li>Corrigir o que estiver errado ou incompleto.</li><li>Pedir para anonimizar, bloquear ou apagar o que for excessivo ou irregular.</li><li>Levar os dados para outro serviço, quando couber.</li><li>Saber com quem foram compartilhados.</li><li>Retirar o consentimento e se opor ao uso.</li></ul><p>Peça pelo botão acima. Podemos confirmar a sua identidade antes de atender. Se não resolver, você pode reclamar à Autoridade Nacional de Proteção de Dados (ANPD).</p>
<h2>Notícia e proteção de dados</h2><p>A LGPD não se aplica ao uso de dados para fins exclusivamente jornalísticos (art. 4º, II, a). Mesmo assim, cuidamos para publicar só o necessário e analisamos pedidos de correção, resposta e retirada.</p>
<h2>Segurança</h2><p>O site é entregue com conexão protegida. O painel da redação exige senha e os dados de anunciantes ficam fora do site público. Se houver incidente com risco para você, avisaremos como manda a lei.</p>{"".join(f"<p>{e(x)}</p>" for x in CFG.get("texto_privacidade", "").splitlines() if x.strip())}<p class="fonte">Atualizada em {datetime.now():%d/%m/%Y}.</p>"""), "Quais dados o portal usa, por quê e como pedir.", "../")
    pagina("redacao/index.html", "Painel da redação", f'<section class="links"><div class="caixa"><h1>Painel da redação</h1><p class="abre-guia">Acesso só para a equipe, com senha, no computador ou no celular.</p><a href="https://sariema-painel.pages.dev/" rel="nofollow">Entrar no painel</a></div></section>', "", "../", extra='<meta name="robots" content="noindex,nofollow">')
    pagina("termos/index.html", "Termos de uso", tx("Termos de uso", f"""<h2>Direitos autorais</h2><p>Textos, artes, mapa e logo do portal pertencem a {quem}. Fotos, vídeos e textos de terceiros pertencem aos seus autores. O canto da sariema segue a licença indicada no rodapé.</p>
<h2>Pode</h2><ul><li>Compartilhar o link e as artes que publicamos nas redes.</li><li>Citar um trecho curto com o nome do portal e o link.</li><li>Usar o nosso quadro de notícias e o RSS no seu site.</li></ul>
<h2>Não pode</h2><ul><li>Copiar a matéria inteira, a foto ou a arte sem autorização.</li><li>Usar a marca como se fosse sua ou em nome do portal.</li></ul>
<h2>Publicidade</h2><p>Anúncios e conteúdos pagos são identificados. O anunciante responde pela oferta, pelo preço e pela entrega.</p>
{"".join(f"<p>{e(x)}</p>" for x in CFG.get("texto_termos", "").splitlines() if x.strip())}<h2>Direito de resposta e retirada</h2><p>Se a sua obra ou o seu nome foi usado de forma indevida, fale no <a href="{w}">{ms}</a>, com o link e a explicação.</p>"""), "Regras de uso do portal.", "../")
    raiz = (URL + "/") if URL else "./"
    pagina("404.html", "Página não encontrada", f'<section class="sec"><div class="caixa"><div class="cab grande"><h1>Essa a sariema não achou</h1></div><p class="abre-guia">A página mudou de lugar ou não existe.</p><a class="bt" href="{raiz}index.html">Ir para as notícias</a></div></section>', "", raiz, extra='<meta name="robots" content="noindex">')


def busca():
    pagina("busca/index.html", "Busca", '<section class="sec"><div class="caixa"><div class="cab grande"><h1>Busca</h1></div><p id="achou" class="abre-guia"></p><div class="quatro larga" id="res"></div></div></section>', "", "../")
    (PUB / "dados").mkdir(exist_ok=True)
    (PUB / "dados" / "busca.json").write_text(json.dumps([dict(s=n["slug"], t=n["titulo"], l=n["linha"], c=n["capa"], d=quando(n), e=EDIT[n["editoria"]], x=" ".join(n["cidades"] + n["tags"])) for n in N], ensure_ascii=False), "utf-8")


def main():
    for d in ("noticia", "editoria", "cidade", "regiao"):
        shutil.rmtree(PUB / d, ignore_errors=True)
    (PUB / "estilo.css").write_text((AQUI / "fonte" / "fontes.css").read_text("utf-8") + (AQUI / "fonte" / "estilo.css").read_text("utf-8") + (":root{" + "".join(f"--{k}:{v};" for k, v in CFG.get("cores", {}).items() if k in marcas.CORES and re.fullmatch(r"#[0-9a-f]{6}", v)) + "}" if CFG.get("cores") else "") + "".join(f".ed-{c['k']}{{color:{c['cor']}}}" for c in CATS if re.fullmatch(r"#[0-9a-fA-F]{6}", str(c.get("cor", "")))), "utf-8")
    for f in ("site.js", "som.js"):
        shutil.copy(AQUI / "fonte" / f, PUB / f)
    (PUB / "som").mkdir(exist_ok=True)
    for f in (AQUI / "fonte" / "som").glob("*.mp3"):
        shutil.copy(f, PUB / "som" / f.name)
    for f in (AQUI / "fonte" / "icones").glob("*.png"):  # ícone do celular
        shutil.copy(f, PUB / f.name)
    (PUB / "img" / "destaques").mkdir(parents=True, exist_ok=True)
    shutil.copytree(AQUI / "fonte" / "icones3d", PUB / "icones3d", dirs_exist_ok=True)  # ícones 3D (Fluent Emoji, Microsoft, licença MIT)
    for f in (AQUI / "fonte" / "destaques").glob("*.jpg"):
        shutil.copy(f, PUB / "img" / "destaques" / f.name)
    (PUB / "icone.svg").write_text(AVE.replace('class="ave"', 'xmlns="http://www.w3.org/2000/svg" color="#0b5233"').replace('class="bico"', 'fill="#e2432a"').replace('class="olhoazul"', 'fill="#2f9bd0"').replace("currentColor", "#0b5233").replace("var(--fundo-logo,#fff)", "#fff"), "utf-8")
    home()
    for n in N:
        materia(n)
    for k, v in {**MENU, **{k: v for k, v in EDIT.items() if k in COM}}.items():
        P = [n for n in N if n["editoria"] == k]
        subs = [s for c in CATS if c["k"] == k for s in c.get("subs") or [] if any(n.get("sub") == s for n in P)]
        ch = "".join(f'<a href="{{0}}{slugar(s)}/">{e(s)}</a>' for s in subs)
        lista(f"editoria/{k}/index.html", v, P, f'<span class="pat" data-patrocinio="{k}"></span>' + (f'<nav class="subs" aria-label="Subcategorias">{ch.replace("{0}", "")}</nav>' if ch else ""))
        for s in subs:
            lista(f"editoria/{k}/{slugar(s)}/index.html", f"{v}: {e(s)}", [n for n in P if n.get("sub") == s])
    for c in dict.fromkeys(NOMES_CIDADE + NOMES_MAPA):
        cidade(c)
    for r in REGIOES:
        li = "".join(f'<a href="../../cidade/{slugar(c)}/">{c}</a>' for c in sorted(NOMES_MAPA) if REGIAO[c] == r)
        lista(f"regiao/{slugar(r)}/index.html", r, [n for n in N if any(REGIAO.get(c) == r for c in n["cidades"])], "")
        pr = PUB / "regiao" / slugar(r) / "index.html"
        pr.write_text(pr.read_text("utf-8").replace("</main>", f'<section class="sec clara"><div class="caixa"><div class="cab"><h2>Municípios</h2></div><div class="muns">{li}</div></div></section></main>', 1), "utf-8")
    redes(); anuncie(); app(); participe(); paginas_modulos(); tv(); links(); busca(); fixas(); alcance(); radio()
    shutil.rmtree(PUB / "gestor", ignore_errors=True)
    if CFG.get("dominio"):
        (PUB / "CNAME").write_text(CFG["dominio"], "utf-8")
    (PUB / ".nojekyll").write_text("", "utf-8")
    an = AQUI / "dados" / "anuncios.json"
    A = json.loads(an.read_text("utf-8")) if an.exists() else []
    pub = [{k: a.get(k) for k in ("id", "empresa", "vaga", "arte", "link", "de", "ate")} for a in A if a.get("ate", "") >= datetime.now().strftime("%Y-%m-%d")]  # sem valor e pagamento
    (PUB / "dados" / "anuncios.json").write_text(json.dumps(pub, ensure_ascii=False), "utf-8")
    print("páginas:", len(list(PUB.rglob("index.html"))), "| matérias:", len(N))


main()
