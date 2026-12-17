"""Painel de controle do portal. Abre só neste computador (127.0.0.1) e pede senha.
Uso: python painel.py  (ou clique em ABRIR-PAINEL.bat). Esqueceu a senha: apague dados/acesso.json e crie outra."""
import base64, hashlib, hmac, io, json, os, re, secrets, shutil, subprocess, sys, threading, time, unicodedata, webbrowser
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit
from PIL import Image, ImageOps

import artes, canais, modulos

AQUI = Path(__file__).parent
DADOS, PUB, TELA = AQUI / "dados", AQUI / "publico", AQUI / "fonte" / "painel"
DADOS = Path(os.environ.get("PORTAL_TESTE_DADOS", DADOS))
NOT, ANU, ACE, POST = DADOS / "noticias.json", DADOS / "anuncios.json", DADOS / "acesso.json", DADOS / "postagens.json"
PORTA = int(os.environ.get("PORTAL_PORTA", 8770))
TRAVA = threading.RLock()
SESSOES, ERROS, TAREFAS = {}, [], {}
Image.MAX_IMAGE_PIXELS = 60_000_000
EDIT = ["cidades", "estradas", "servico", "seguranca", "poder", "saude", "campo", "tempo", "esporte", "lazer", "negocios"]
ROT = dict(zip(EDIT, "Cidades|Estradas|Serviço|Segurança|Poder|Saúde|Campo|Tempo|Esporte|Cultura e lazer|Negócios".split("|")))
USU, HIS = DADOS / "usuarios.json", DADOS / "historico.json"
SO_DONO = {"anuncio", "anuncio-tirar", "anuncio-pago", "canais", "chaves", "config", "config-salvar", "usuarios", "usuario-salvar", "usuario-tirar", "robo-modo", "fontes", "fontes-salvar", "historico"}
VAGAS = {"tv", "topo", "canto", "faixa", "estradas", "lateral", "materia", "rodape", "clima", "guia"}


class Aviso(Exception):
    pass


def ler(p, d):
    return json.loads(p.read_text("utf-8")) if p.exists() else d


def gravar(p, v):
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists() and p in (NOT, ANU):
        b = DADOS / "backup"
        b.mkdir(exist_ok=True)
        shutil.copy(p, b / f"{p.stem}-{datetime.now():%Y%m%d-%H%M%S}.json")
        for velho in sorted(b.glob(p.stem + "-*.json"))[:-30]:
            velho.unlink()
    t = p.with_suffix(".novo")
    t.write_text(json.dumps(v, ensure_ascii=False, indent=1), "utf-8")
    os.replace(t, p)


agora = lambda: datetime.now().strftime("%Y-%m-%dT%H:%M")
cfg = lambda: json.loads((AQUI / "config.json").read_text("utf-8"))


def slugar(t):
    t = unicodedata.normalize("NFD", t.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:80].strip("-")


def texto(v, n, obrig=""):
    v = re.sub(r"[\x00-\x08\x0b-\x1f]", "", str(v or "")).strip()[:n]
    if obrig and not v:
        raise Aviso(obrig)
    return v


def anotar(quem, oque):
    with TRAVA:
        H = ler(HIS, [])
        H.insert(0, dict(quando=agora(), quem=quem, oque=oque[:200]))
        gravar(HIS, H[:800])


def arquivo_pdf(dataurl):
    m = re.match(r"data:application/pdf;base64,(.+)$", dataurl or "", re.S)
    b = base64.b64decode(m[1]) if m else b""
    if not b.startswith(b"%PDF-") or len(b) > 15_000_000:
        raise Aviso("Use um PDF de até 15 MB.")
    nome = f"arquivos/{hashlib.sha1(b).hexdigest()[:14]}.pdf"
    (PUB / "arquivos").mkdir(exist_ok=True)
    (PUB / nome).write_bytes(b)
    return nome


def mod_arq(m):
    if m not in modulos.TODOS:
        raise Aviso("Módulo não existe.")
    return DADOS / f"mod_{m}.json"


def mod_salvar(m, d):
    M, arq = modulos.TODOS[m], mod_arq(m)
    with TRAVA:
        L = ler(arq, [])
        x = next((i for i in L if i["id"] == d.get("id")), None)
        novo = x is None
        n = dict(x or dict(id=secrets.token_hex(5), criado=agora()))
        for c in M["campos"]:
            k, rot, tp = c[0], c[1], c[2]
            ob = rot.endswith("*")
            v = d.get(k)
            if tp in ("foto", "pdf"):
                if v:
                    if tp == "pdf":
                        n[k] = arquivo_pdf(v)
                    else:
                        nome = f"{m}-{n['id']}-{secrets.token_hex(2)}"
                        foto(v, PUB / "img" / "modulos" / nome, ((1200, ""),))
                        n[k] = f"img/modulos/{nome}.webp"
                elif ob and not n.get(k):
                    raise Aviso(f"Falta: {rot[:-1]}.")
                continue
            if tp == "sim":
                n[k] = bool(v)
                continue
            v = texto(v, 12000 if tp == "longo" else 220, f"Falta: {rot[:-1]}." if ob else "")
            if v and tp == "data" and not re.fullmatch(r"\d{4}-\d\d-\d\d", v):
                raise Aviso(f"Confira a data: {rot.rstrip('*')}.")
            if v and tp == "hora" and not re.fullmatch(r"\d\d:\d\d", v):
                raise Aviso("Confira a hora.")
            if v and tp == "link" and not re.match(r"https?://[^\s\"<>]+$", v):
                raise Aviso(f"{rot.rstrip('*')}: o link começa com https://")
            if v and tp == "zap" and not 10 <= len(re.sub(r"\D", "", v)) <= 13:
                raise Aviso("Confira o número com DDD.")
            if v and tp == "escolha" and v not in c[3].split("|"):
                raise Aviso(f"Escolha: {rot.rstrip('*')}.")
            if v and tp == "numero" and not re.fullmatch(r"\d{1,9}([.,]\d{1,2})?", v):
                raise Aviso(f"{rot.rstrip('*')}: só números.")
            n[k] = v
        if n.get("ate") and n.get("data") and n["ate"] < n["data"]:
            raise Aviso("A data final está antes do começo.")
        L = [n] + L if novo else [n if i["id"] == n["id"] else i for i in L]
        gravar(arq, L)
    return n


# ---------- senha
def cifra(senha, sal):
    return hashlib.scrypt(senha.encode(), salt=sal, n=2 ** 15, r=8, p=1, maxmem=80_000_000, dklen=32)


def criar_senha(s):
    if ACE.exists():
        raise Aviso("A senha já foi criada.")
    if len(s) < 10:
        raise Aviso("Use pelo menos 10 letras ou números.")
    sal = secrets.token_bytes(16)
    gravar(ACE, dict(sal=sal.hex(), chave=cifra(s, sal).hex()))


def confere(s, nome=""):
    t = time.time()
    ERROS[:] = [x for x in ERROS if t - x < 900]
    if len(ERROS) >= 6:
        raise Aviso("Muitas tentativas. Espere 15 minutos.")
    nome = texto(nome, 40)
    u = next((x for x in ler(USU, []) if x["nome"].lower() == nome.lower()), None) if nome else None
    a = u or (ler(ACE, None) if not nome or nome.lower() == "dono" else None)
    if not a or not hmac.compare_digest(cifra(s, bytes.fromhex(a["sal"])), bytes.fromhex(a["chave"])):
        ERROS.append(t)
        raise Aviso("Usuário ou senha errados.")
    ERROS.clear()
    return (u["nome"], u["papel"]) if u else ("Dono", "dono")


# ---------- matéria
def para_blocos(t):
    out = []
    for p in re.split(r"\n\s*\n|\n(?=[-•#])|(?<=\n)(?=https?://)", t.replace("\r", "")):
        p = p.strip()
        if not p:
            continue
        y = re.match(r"https?://(?:www\.|m\.)?(?:youtube\.com/(?:watch\?v=|shorts/|embed/)|youtu\.be/)([\w-]{11})\S*$", p)
        if y:
            out.append(["youtube", f"https://www.youtube.com/embed/{y[1]}"])
        elif p.startswith("#"):
            out.append(["h", p.lstrip("# ")])
        elif re.match(r"[-•] ?", p):
            out.append(["li", re.sub(r"^[-•] ?", "", p)])
        else:
            out.append(["p", re.sub(r"\s*\n\s*", " ", p)])
    return out


def para_texto(blocos):
    out = []
    for k, v in blocos:
        out.append({"h": "## " + v, "li": "- " + v.lstrip("• "), "youtube": v.replace("/embed/", "/watch?v=").split("?rel")[0]}.get(k, v) if k != "video" else "")
    return "\n\n".join(x for x in out if x)


def foto(dataurl, destino, tam):
    m = re.match(r"data:image/(png|jpeg|webp);base64,(.+)$", dataurl or "", re.S)
    if not m:
        raise Aviso("Use foto JPG, PNG ou WebP.")
    try:
        im = Image.open(io.BytesIO(base64.b64decode(m[2], validate=True)))
        im = ImageOps.exif_transpose(im).convert("RGB")  # regravar tira dados escondidos e localização
    except Exception:
        raise Aviso("Não consegui abrir essa foto.")
    for larg, suf in tam:
        c = im.copy()
        c.thumbnail((larg, larg * 2))
        destino.parent.mkdir(parents=True, exist_ok=True)
        c.save(destino.with_name(destino.name + suf + ".webp"), quality=82)
    return im.size


def salvar_noticia(d):
    with TRAVA:
        L = ler(NOT, [])
        slug = d.get("slug") or ""
        n = next((x for x in L if x["slug"] == slug), None) if slug else None
        if slug and not n:
            raise Aviso("Matéria não encontrada.")
        tit = texto(d.get("titulo"), 180, "Escreva o título.")
        corpo = texto(d.get("texto"), 40000, "Escreva o texto da matéria.")
        ed = d.get("editoria")
        if ed not in EDIT:
            raise Aviso("Escolha a editoria.")
        novo = n is None
        if novo:
            slug = base = slugar(tit)
            i = 2
            while any(x["slug"] == slug for x in L):
                slug, i = f"{base}-{i}", i + 1
            n = dict(slug=slug, data=agora(), status="rascunho", capa="", origem="", corpo=[])
            L.insert(0, n)
        if para_texto(n["corpo"]) != corpo:   # texto igual não mexe: preserva vídeos da matéria importada
            vid = [b for b in n["corpo"] if b[0] == "video"]
            n["corpo"] = para_blocos(corpo) + vid
        n.update(titulo=tit, linha=texto(d.get("linha"), 400), editoria=ed, fonte=texto(d.get("fonte"), 300), credito=texto(d.get("credito"), 120),
                 cidades=[texto(c, 60) for c in d.get("cidades", [])][:8], tags=[t for t in (texto(x, 40) for x in str(d.get("tags", "")).split(",")) if t][:12],
                 ia=bool(d.get("ia")), urgente=bool(d.get("urgente")), destaque=bool(d.get("destaque")), patrocinado=texto(d.get("patrocinado"), 60))
        for ch in ("urgente", "destaque"):
            if n[ch]:
                for x in L:
                    if x is not n:
                        x.pop(ch, None)
        if d.get("capa_pronta") and re.fullmatch(r"[\w-]{3,120}", str(d["capa_pronta"])) and (PUB / "img" / "noticias" / f"{d['capa_pronta']}.webp").exists():
            n["capa"] = d["capa_pronta"]
        if d.get("foto"):
            nome = f"{n['slug']}-{secrets.token_hex(2)}"
            w, _ = foto(d["foto"], PUB / "img" / "noticias" / nome, ((1280, ""), (560, "-p")))
            n["capa"] = nome
        ag = texto(d.get("agendar"), 16)
        if ag and not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d", ag):
            raise Aviso("Confira a data do agendamento.")
        if ag and n.get("status") == "rascunho" and ag <= agora():
            raise Aviso("O agendamento precisa ser no futuro.")
        if n.get("status") == "rascunho":
            n["agendar"] = ag
        if not novo:
            n["mudou"] = agora()
        gravar(NOT, L)
        return n


def montar():
    r = subprocess.run([sys.executable, str(AQUI / "gerar.py")], capture_output=True, text=True, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"}, timeout=180)
    if r.returncode:
        raise Aviso("O site não montou: " + (r.stderr.strip().splitlines() or ["erro"])[-1][:200])


def endereco(slug, de=""):
    c = cfg()
    b = c.get("endereco", "").rstrip("/") or c["origem"]
    return f"{b}/noticia/{slug}/" + (f"?de={de}" if de else "")


def legendas(n):
    c = cfg()
    tg = " ".join("#" + re.sub(r"[^\wÀ-ú]", "", t.title()) for t in (n.get("cidades", [])[:2] + n.get("tags", []))[:5] if t)
    tem = bool(c.get("endereco") or n.get("origem"))   # matéria nova sem site no ar não tem link para mandar
    pago = "Publicidade. " if n.get("patrocinado") else ""
    tik = f"{pago}{n['titulo']} {tg}".strip()
    return dict(tiktok=tik, instagram=f"{pago}{n['titulo']}\n\n{n['linha']}\n\nMatéria completa no link da bio.\n\n{tg}".strip(),
                facebook=f"{pago}{n['titulo']}\n\n{n['linha']}".strip(),
                telegram=f"{pago}{n['titulo']}\n\n{n['linha']}" + (f"\n\n{endereco(n['slug'], 'telegram')}" if tem else ""),
                whatsapp=f"{pago}*{n['titulo']}*\n\n{n['linha']}" + (f"\n\nLeia: {endereco(n['slug'], 'whatsapp')}" if tem else "") + f"\n\n{c['nome']} {c['sobrenome']}".strip())


def publicar(tid, slug, quais, leg):
    T = TAREFAS[tid]
    passo = lambda c, s, t="": T["passos"].__setitem__(c, dict(estado=s, texto=t))
    try:
        with TRAVA:
            L = ler(NOT, [])
            n = next(x for x in L if x["slug"] == slug)
            if n.get("status", "publicado") != "publicado":
                n["status"], n["data"], n["agendar"] = "publicado", agora(), ""
                gravar(NOT, L)
            passo("montar", "fazendo", "montando as páginas e as artes")
            montar()
            for t in ("feed", "story"):
                artes.arte(n, ROT[n["editoria"]] + (f", {n['cidades'][0]}" if n["cidades"] else ""), PUB / "artes" / f"{slug}-{t}.jpg", t == "story")
            passo("montar", "ok", "site e artes prontos neste computador")
        lig, pos = canais.ligados(), ler(POST, {})
        feito = pos.get(slug, {})

        def anota(c, v):
            with TRAVA:
                p = ler(POST, {})
                p.setdefault(slug, {})[c] = dict(quando=agora(), link=v)
                gravar(POST, p)
        no_ar = False
        if lig["site"]:
            passo("site", "fazendo", "enviando")
            try:
                q = canais.subir_site(PUB, lambda t: passo("site", "fazendo", t))
                end = cfg().get("endereco", "").rstrip("/")
                passo("site", "fazendo", "esperando entrar no ar")
                no_ar = bool(end) and canais.esperar_no_ar(f"{end}/artes/{slug}-feed.jpg")
                if no_ar:
                    anota("site", endereco(slug)); passo("site", "ok", "no ar")
                else:
                    passo("site", "erro", "enviado, mas ainda não apareceu no ar" if end else "enviado; falta o endereço do site nos canais")
            except (canais.Erro, OSError, KeyError) as ex:
                passo("site", "erro", str(ex))
        else:
            passo("site", "falta", "GitHub ainda não ligado")
        for c in ("facebook", "instagram", "telegram"):
            if c not in quais:
                continue
            if c in feito:
                passo(c, "ok", "já tinha sido postado"); continue
            if not lig[c]:
                passo(c, "falta", "canal ainda não ligado"); continue
            if not no_ar:
                passo(c, "erro", "não postei: a matéria ainda não está no ar"); continue
            passo(c, "fazendo", "postando")
            try:
                b = cfg()["endereco"].rstrip("/") + "/artes/" + slug
                v = canais.facebook(leg["facebook"], endereco(slug, "facebook")) if c == "facebook" else canais.instagram(leg["instagram"], b + "-feed.jpg", b + "-story.jpg") if c == "instagram" else canais.telegram(leg["telegram"])
                anota(c, v); passo(c, "ok", v)
            except (canais.Erro, OSError, KeyError) as ex:
                passo(c, "erro", str(ex))
    except Exception as ex:
        passo("montar", "erro", str(ex) if isinstance(ex, Aviso) else f"parou: {type(ex).__name__}")
    T["fim"] = True


def estado(quem="", papel="dono"):
    L, pos = ler(NOT, []), ler(POST, {})
    return dict(noticias=[dict(slug=n["slug"], titulo=n["titulo"], data=n["data"], editoria=n["editoria"], agendar=n.get("agendar", ""), robo=n.get("robo", False), fonte=bool(n.get("fonte")), status=n.get("status", "publicado"), capa=n.get("capa", ""), postado=list(pos.get(n["slug"], {})), destaque=n.get("destaque", False), urgente=n.get("urgente", False)) for n in L],
                anuncios=ler(ANU, []) if papel == "dono" else [], modulos={k: dict(nome=m["nome"], grupo=m["grupo"], titulo=m["titulo"], campos=m["campos"]) for k, m in modulos.TODOS.items() if papel == "dono" or k != "clientes"}, papel=papel, quem=quem, ligados=canais.ligados(), canais=canais.conf(), editorias=ROT, cidades=json.loads((AQUI / "dados" / "mapa.json").read_text("utf-8")),
                site={k: cfg()[k] for k in ("nome", "sobrenome", "endereco", "em_teste", "simbolo")}, tem_senha=True)


def inicio():
    L, pos, A, h = ler(NOT, []), ler(POST, {}), ler(ANU, []), agora()[:10]
    no = [n for n in L if n.get("status", "publicado") == "publicado"]
    dias = [(datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(13, -1, -1)]
    at = [a for a in A if a["de"] <= h <= a["ate"]]
    u = ler(DADOS / "robo-ultima.json", {})
    lig = canais.ligados()
    al = [f"{n['titulo'][:70]}: sem fonte" for n in no if not n.get("fonte")][:4]
    al += [f"Anúncio de {a['empresa']} vence em {a['ate'][8:]}/{a['ate'][5:7]}" for a in at if a["ate"] <= (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d")]
    al += [f"Voltar a falar com {c['nome']}" for c in ler(DADOS / "mod_clientes.json", []) if c.get("retorno") and c["retorno"] <= h and c.get("situacao") != "Não agora"]
    al += [f"{v}: falta ligar" for k, v in (("site", "GitHub"), ("instagram", "Instagram"), ("facebook", "Facebook")) if not lig[k]]
    if not cfg().get("titular"):
        al.append("Configurações: falta o responsável pelo portal (direitos e LGPD)")
    al += [f"Fonte do robô não respondeu: {f}" for f in u.get("falhas", [])]
    import redator
    return dict(publicadas=len(no), hoje=sum(n["data"][:10] == h for n in no), rascunhos=sum(n.get("status") == "rascunho" for n in L), agendadas=sorted([dict(slug=n["slug"], titulo=n["titulo"], quando=n["agendar"]) for n in L if n.get("status") == "rascunho" and n.get("agendar")], key=lambda x: x["quando"])[:8],
                robo=sum(bool(n.get("robo")) and n.get("status") == "rascunho" for n in L), mes=sum(a.get("valor", 0) for a in at), receber=sum(a.get("valor", 0) for a in at if a["pago"] != "sim"), anuncios=len(at), producao=[[d[8:] + "/" + d[5:7], sum(n["data"][:10] == d for n in no)] for d in dias],
                editorias=sorted([[ROT[e], sum(n["editoria"] == e for n in no)] for e in EDIT], key=lambda x: -x[1])[:7], alertas=al[:10], postado=sum(len(v) for v in pos.values()), ultima=u, ia=redator.ligado(),
                modulos={m: len(ler(DADOS / f"mod_{m}.json", [])) for m in modulos.TODOS})


CAMPOS_CFG = [("lema", "Slogan", 80), ("descricao", "Descrição para o Google", 200), ("whatsapp_mostra", "WhatsApp da redação", 24), ("instagram", "Instagram (sem @)", 40), ("facebook", "Facebook (link)", 120), ("youtube", "YouTube (link)", 120), ("tiktok", "TikTok (sem @)", 40), ("radio", "Rádio ao vivo (link do áudio)", 160),
              ("titular", "Responsável pelo portal (nome ou empresa)", 100), ("documento", "CNPJ ou CPF a mostrar", 30), ("contato_lgpd", "Contato para assuntos de dados (LGPD)", 100), ("expediente", "Expediente (um por linha)", 900), ("acessos", "Mídia kit: acessos por mês", 30), ("seguidores", "Mídia kit: seguidores somados", 30), ("fonte_audiencia", "Mídia kit: de onde vem o número", 120), ("simbolo", "Símbolo da marca", 1)]


def acao(nome, d, quem="", papel="dono"):
    if papel != "dono" and (nome in SO_DONO or d.get("modulo") == "clientes"):
        raise Aviso("Seu usuário não tem acesso a esta parte.")
    if nome == "inicio":
        return inicio()
    if nome == "mod-lista":
        return dict(itens=ler(mod_arq(d.get("modulo")), []))
    if nome == "mod-salvar":
        mod_arq(d.get("modulo"))
        n = mod_salvar(d["modulo"], d.get("item") or {})
        anotar(quem, f"salvou em {modulos.TODOS[d['modulo']]['nome']}: {n[modulos.TODOS[d['modulo']]['titulo']]}")
        if d["modulo"] != "clientes":
            montar()
        return n
    if nome == "mod-tirar":
        arq = mod_arq(d.get("modulo"))
        with TRAVA:
            L = ler(arq, [])
            fora = [i for i in L if i["id"] == d.get("id")]
            gravar(arq, [i for i in L if i["id"] != d.get("id")])
            gravar(DADOS / "backup" / f"tirados-{d['modulo']}.json", (ler(DADOS / "backup" / f"tirados-{d['modulo']}.json", []) + fora)[-200:])
        if d["modulo"] != "clientes":
            montar()
        anotar(quem, f"tirou de {modulos.TODOS[d['modulo']]['nome']}")
        return {}
    if nome == "usuarios":
        return dict(itens=[dict(nome=u["nome"], papel=u["papel"]) for u in ler(USU, [])])
    if nome == "usuario-salvar":
        n, sen = texto(d.get("nome"), 40, "Escreva o nome."), str(d.get("senha") or "")
        if n.lower() == "dono":
            raise Aviso("Escolha outro nome.")
        if len(sen) < 10:
            raise Aviso("A senha precisa de 10 letras ou mais.")
        sal = secrets.token_bytes(16)
        with TRAVA:
            U = [u for u in ler(USU, []) if u["nome"].lower() != n.lower()]
            gravar(USU, U + [dict(nome=n, papel="dono" if d.get("papel") == "dono" else "redator", sal=sal.hex(), chave=cifra(sen, sal).hex())])
        for k in [k for k, v in SESSOES.items() if v["nome"].lower() == n.lower()]:
            SESSOES.pop(k)
        anotar(quem, f"salvou o usuário {n}")
        return {}
    if nome == "usuario-tirar":
        n = texto(d.get("nome"), 40)
        with TRAVA:
            gravar(USU, [u for u in ler(USU, []) if u["nome"] != n])
        for k in [k for k, v in SESSOES.items() if v["nome"] == n]:
            SESSOES.pop(k)
        anotar(quem, f"tirou o usuário {n}")
        return {}
    if nome == "historico":
        return dict(itens=ler(HIS, [])[:200])
    if nome == "config":
        c = cfg()
        return dict(campos=[dict(k=k, r=r, v=str(c.get(k, ""))) for k, r, _ in CAMPOS_CFG])
    if nome == "config-salvar":
        c = cfg()
        for k, r, t in CAMPOS_CFG:
            v = texto(d.get(k), t)
            if k in ("facebook", "youtube", "radio") and v and not re.match(r"https://[^\s\"<>]+$", v):
                raise Aviso(f"{r}: o link começa com https://")
            if k in ("instagram", "tiktok"):
                v = re.sub(r"[^\w.]", "", v)
            c[k] = v
        z = re.sub(r"\D", "", c["whatsapp_mostra"])
        if not 10 <= len(z) <= 13:
            raise Aviso("Confira o WhatsApp com DDD.")
        c["whatsapp"] = z if len(z) > 11 else "55" + z
        if not c["lema"]:
            raise Aviso("Escreva o slogan.")
        gravar(AQUI / "config.json", c)
        montar()
        anotar(quem, "mudou as configurações")
        return {}
    if nome == "fontes":
        import robo
        return dict(itens=robo.conf()["fontes"])
    if nome == "fontes-salvar":
        import robo
        F = []
        for f in (d.get("itens") or [])[:60]:
            n, u, ci, tp = (texto(x, 200) for x in (list(f) + ["", "", "", ""])[:4])
            if not n and not u:
                continue
            if not n or not re.match(r"https?://[\w.-]+\.[a-z]{2,}(/\S*)?$", u):
                raise Aviso(f"Confira a fonte: {n or u}")
            F.append([n, u, ci if ci in robo.CIDADES else "", "oficial" if tp == "oficial" else "imprensa"])
        c = ler(robo.CONF, {})
        c["fontes"] = F
        gravar(robo.CONF, c)
        anotar(quem, "mudou as fontes do robô")
        return {}
    if nome == "capa":
        import capas
        ed = d.get("editoria") if d.get("editoria") in EDIT else "cidades"
        n = f"arte-{secrets.token_hex(5)}"
        capas.capa(n, ed, [texto(c, 60) for c in d.get("cidades", [])][:3], PUB / "img" / "noticias" / n)
        return dict(capa=n)
    if nome == "imagens":
        usados = {}
        for n in ler(NOT, []):
            usados.setdefault(n.get("capa"), n["titulo"])
        F = sorted((PUB / "img" / "noticias").glob("*-p.webp"), key=lambda f: f.stat().st_mtime, reverse=True)
        q = slugar(texto(d.get("q"), 60))
        return dict(itens=[dict(n=f.stem[:-2], t=usados.get(f.stem[:-2], "")) for f in F if not q or q in slugar(f.stem + " " + usados.get(f.stem[:-2], ""))][:90])
    if nome == "escrever-pauta":
        import redator, robo
        if not redator.ligado():
            raise Aviso("Falta a chave da IA. Veja em Robô como ligar.")
        p = next((x for x in robo.ler(robo.PAU, []) if x["id"] == d.get("id")), None)
        if not p:
            raise Aviso("Pauta não encontrada.")
        m = redator.escrever(p)
        if "titulo" not in m:
            raise Aviso("Não escrevi: " + m["motivo"])
        r = robo.criar(m, rascunho=True)
        if not r["ok"]:
            raise Aviso("Não guardei: " + r["motivo"])
        anotar(quem, f"robô escreveu: {m['titulo']}")
        return dict(slug=r["slug"])
    if nome == "lote":
        ss = set(d.get("slugs", [])[:100])
        para = {"lixeira": "lixeira", "rascunho": "rascunho"}.get(d.get("para"))
        if not para:
            raise Aviso("Escolha o que fazer.")
        with TRAVA:
            L = ler(NOT, [])
            for n in L:
                if n["slug"] in ss:
                    n["status"] = para
            gravar(NOT, L)
        montar()
        anotar(quem, f"{len(ss)} matéria(s) para {para}")
        return {}
    if nome in ("salvar", "publicar", "apagar", "restaurar", "anuncio", "anuncio-tirar", "canais", "robo-modo"):
        anotar(quem, {"salvar": "salvou: ", "publicar": "publicou: ", "apagar": "lixeira: ", "restaurar": "tirou da lixeira: ", "anuncio": "novo anúncio: ", "anuncio-tirar": "tirou anúncio", "canais": "mudou os canais", "robo-modo": "ajustou o robô"}[nome] + texto(d.get("titulo") or d.get("slug") or d.get("empresa"), 90))
    if nome == "estado":
        return estado(quem, papel)
    if nome == "noticia":
        n = next((x for x in ler(NOT, []) if x["slug"] == d.get("slug")), None)
        if not n:
            raise Aviso("Matéria não encontrada.")
        return {**n, "texto": para_texto(n["corpo"]), "legendas": legendas(n), "tags": ", ".join(n.get("tags", [])), "postado": ler(POST, {}).get(n["slug"], {}), "link": endereco(n["slug"])}
    if nome == "salvar":
        n = salvar_noticia(d)
        if n.get("status", "publicado") == "publicado":
            montar()
        return dict(slug=n["slug"], legendas=legendas(n), status=n.get("status", "publicado"))
    if nome == "publicar":
        slug = d.get("slug")
        if any(not t["fim"] for t in TAREFAS.values()):
            raise Aviso("Já há uma publicação em andamento. Espere terminar.")
        n = next((x for x in ler(NOT, []) if x["slug"] == slug), None)
        if not n:
            raise Aviso("Salve a matéria antes de publicar.")
        leg = {**legendas(n), **{k: texto(v, 2200) for k, v in (d.get("legendas") or {}).items() if k in ("instagram", "facebook", "telegram")}}
        tid = secrets.token_hex(6)
        TAREFAS.clear()
        TAREFAS[tid] = dict(passos={}, fim=False)
        threading.Thread(target=publicar, args=(tid, slug, set(d.get("canais", [])), leg), daemon=True).start()
        return dict(tarefa=tid)
    if nome == "tarefa":
        return TAREFAS.get(d.get("id"), dict(passos={}, fim=True))
    if nome in ("apagar", "restaurar"):
        with TRAVA:
            L = ler(NOT, [])
            for n in L:
                if n["slug"] == d.get("slug"):
                    n["status"] = "lixeira" if nome == "apagar" else "rascunho"
            gravar(NOT, L)
        montar()
        return {}
    if nome == "grupo-enviado":
        with TRAVA:
            p = ler(POST, {})
            p.setdefault(texto(d.get("slug"), 100), {})["whatsapp"] = dict(quando=agora(), link="")
            gravar(POST, p)
        return {}
    if nome == "anuncio":
        v = d.get("vaga")
        if v not in VAGAS:
            raise Aviso("Escolha o espaço.")
        for c in ("de", "ate"):
            if not re.fullmatch(r"\d{4}-\d\d-\d\d", str(d.get(c))):
                raise Aviso("Confira as datas.")
        if d["ate"] < d["de"]:
            raise Aviso("A data final está antes do começo.")
        link = texto(d.get("link"), 200)
        if link and not re.match(r"https?://\S+$", link) and len(re.sub(r"\D", "", link)) < 10:
            raise Aviso("Confira o link ou o número do WhatsApp.")
        a = dict(id=secrets.token_hex(4), empresa=texto(d.get("empresa"), 60, "Escreva o nome da empresa."), vaga=v, arte="", link=link, de=d["de"], ate=d["ate"], valor=max(0, int(float(d.get("valor") or 0))), pago="sim" if d.get("pago") == "sim" else "nao")
        if d.get("foto"):
            foto(d["foto"], PUB / "img" / "anuncios" / a["id"], ((1200, ""),))
            a["arte"] = f"img/anuncios/{a['id']}.webp"
        elif v not in ("canto", "estradas", "clima", "guia"):
            raise Aviso("Este espaço precisa da arte do anúncio.")
        with TRAVA:
            gravar(ANU, ler(ANU, []) + [a])
        montar()
        return {}
    if nome in ("anuncio-tirar", "anuncio-pago"):
        with TRAVA:
            A = ler(ANU, [])
            if nome == "anuncio-tirar":
                A = [a for a in A if a["id"] != d.get("id")]
            for a in A:
                if a["id"] == d.get("id"):
                    a["pago"] = "nao" if a["pago"] == "sim" else "sim"
            gravar(ANU, A)
        montar()
        return {}
    if nome == "canais":
        c = canais.conf()
        repo = texto(d.get("repo"), 100)
        if repo and not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
            raise Aviso("O repositório é assim: conta/nome")
        end = texto(d.get("endereco"), 120).rstrip("/")
        if end and not re.fullmatch(r"https://[\w.-]+(/[\w.-]+)*", end):
            raise Aviso("O endereço do site começa com https://")
        for k in ("comunidade", "canal_zap"):
            v = texto(d.get(k), 160)
            if v and not re.match(r"https://(chat\.whatsapp\.com|(www\.)?whatsapp\.com|wa\.me)/", v):
                raise Aviso("O link do WhatsApp começa com https://chat.whatsapp.com ou https://whatsapp.com")
            c[k] = v
        c.update(repo=repo, pagina_fb=re.sub(r"\D", "", str(d.get("pagina_fb") or "")), id_ig=re.sub(r"\D", "", str(d.get("id_ig") or "")), story_ig=bool(d.get("story_ig")), chat_telegram=texto(d.get("chat_telegram"), 80),
                 grupos=[g for g in (texto(x, 60) for x in str(d.get("grupos") or "").split("\n")) if g][:60])
        gravar(canais.ARQ, c)
        k = cfg()
        k["endereco"] = end
        gravar(AQUI / "config.json", k)
        montar()
        return {}
    if nome == "pautas":
        import robo
        return dict(itens=robo.pendentes(60), ultima=ler(DADOS / "robo-ultima.json", {}), modo=robo.conf()["modo"], por_dia=robo.conf()["por_dia"])
    if nome == "coletar":
        import robo
        with TRAVA:
            return robo.coletar()
    if nome == "pauta-tirar":
        import robo
        with TRAVA:
            P = ler(robo.PAU, [])
            for p in P:
                if p["id"] == d.get("id"):
                    p["estado"] = "descartada"
            gravar(robo.PAU, P)
        return {}
    if nome == "robo-modo":
        import robo
        c = ler(robo.CONF, {})
        c.update(modo="automatico" if d.get("modo") == "automatico" else "rascunho", por_dia=min(20, max(1, int(d.get("por_dia") or 5))))
        gravar(robo.CONF, c)
        return {}
    if nome == "chaves":
        os.startfile(str(canais.ENV))
        return {}
    if nome == "importar":
        with TRAVA:
            r = subprocess.run([sys.executable, str(AQUI / "importar.py"), "20"], capture_output=True, text=True, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"}, timeout=300)
            if r.returncode:
                raise Aviso("Não consegui buscar no ZapCoró agora.")
        montar()
        return dict(novas=r.stdout.count("\nok ") + r.stdout.startswith("ok "))
    raise Aviso("Ação desconhecida.")


class Tela(BaseHTTPRequestHandler):
    server_version, sys_version = "painel", ""

    def log_message(self, *a):
        pass

    def sessao(self):
        m = re.search(r"(?:^|; )painel=([\w-]{20,})", self.headers.get("Cookie", ""))
        s = SESSOES.get(m[1]) if m else None
        if s and s["ate"] > time.time():
            return m[1], s
        return None, None

    def mandar(self, cod, corpo, tipo="application/json; charset=utf-8", extra=()):
        b = corpo if isinstance(corpo, bytes) else json.dumps(corpo, ensure_ascii=False).encode()
        self.send_response(cod)
        for k, v in (("Content-Type", tipo), ("Content-Length", str(len(b))), ("X-Content-Type-Options", "nosniff"), ("Referrer-Policy", "no-referrer"), ("Cache-Control", "no-store"), ("X-Frame-Options", "SAMEORIGIN"),
                     ("Content-Security-Policy", "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; media-src 'self' https://www.zapcoro.com.br; frame-src 'self' https://www.youtube.com; connect-src 'self' https://api.open-meteo.com; frame-ancestors 'self'; base-uri 'self'; form-action 'self'"), *extra):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(b)

    def de_casa(self):
        """Restringe o Host aos endereços locais ou ao host público explicitamente configurado."""
        host = (self.headers.get("Host") or "").lower().strip()
        if os.environ.get("PORTAL_CLOUD") == "1":
            permitidos = {x.strip().lower() for x in os.environ.get("PORTAL_ALLOWED_HOSTS", "").split(",") if x.strip()}
            return bool(permitidos) and host in permitidos
        return host in (f"127.0.0.1:{PORTA}", f"localhost:{PORTA}")

    def do_GET(self):
        if not self.de_casa():
            return self.mandar(403, {"erro": "negado"})
        cam = unquote(urlsplit(self.path).path)
        if cam in ("/", "/painel.js", "/painel.css"):
            f = TELA / {"/": "painel.html"}.get(cam, cam[1:])
            return self.mandar(200, f.read_bytes(), {"html": "text/html", "js": "text/javascript", "css": "text/css"}[f.suffix[1:]] + "; charset=utf-8")
        if cam.startswith("/fontes/"):
            base, cam = PUB, cam[1:]
        elif cam.startswith("/site/"):
            if not self.sessao()[1]:
                return self.mandar(401, {"erro": "entre no painel"})
            base, cam = PUB, cam[6:]
        else:
            return self.mandar(404, {"erro": "não existe"})
        f = (base / (cam or "index.html")).resolve()
        if f.is_dir():
            if not self.path.split("?")[0].endswith("/"):
                return self.mandar(302, b"", "text/plain", [("Location", quote(unquote(urlsplit(self.path).path)) + "/")])
            f = f / "index.html"
        if not f.is_relative_to(PUB.resolve()) or not f.is_file():
            return self.mandar(404, {"erro": "não existe"})
        tipos = dict(html="text/html; charset=utf-8", css="text/css; charset=utf-8", js="text/javascript; charset=utf-8", json="application/json", svg="image/svg+xml", webp="image/webp", png="image/png", mp3="audio/mpeg", pdf="application/pdf", jpg="image/jpeg", woff2="font/woff2", xml="application/xml")
        self.mandar(200, f.read_bytes(), tipos.get(f.suffix[1:], "application/octet-stream"))

    def do_POST(self):
        org = self.headers.get("Origin") or ""
        if os.environ.get("PORTAL_CLOUD") == "1":
            permitidas = {x.strip().rstrip("/") for x in os.environ.get("PORTAL_ALLOWED_ORIGINS", "").split(",") if x.strip()}
            origem_ok = org.rstrip("/") in permitidas
        else:
            origem_ok = org in (f"http://127.0.0.1:{PORTA}", f"http://localhost:{PORTA}")
        if not self.de_casa() or not origem_ok or not self.headers.get("Content-Type", "").startswith("application/json"):
            return self.mandar(403, {"erro": "negado"})
        tam = int(self.headers.get("Content-Length") or 0)
        if tam > 22_000_000:
            return self.mandar(413, {"erro": "A foto é grande demais (até 15 MB)."})
        try:
            d = json.loads(self.rfile.read(tam) or b"{}")
            nome = urlsplit(self.path).path.removeprefix("/api/")
            sid, s = self.sessao()
            if nome == "quem":
                return self.mandar(200, dict(entrou=bool(s), tem_senha=ACE.exists(), ficha=s["ficha"] if s else ""))
            if nome in ("criar", "entrar"):
                senha = str(d.get("senha", ""))
                un, up = (criar_senha(senha), ("Dono", "dono"))[1] if nome == "criar" else confere(senha, d.get("usuario", ""))
                sid = secrets.token_urlsafe(32)
                SESSOES[sid] = dict(ficha=secrets.token_urlsafe(24), ate=time.time() + 12 * 3600, nome=un, papel=up)
                anotar(un, "entrou no painel")
                seguro = "; Secure" if os.environ.get("PORTAL_CLOUD") == "1" else ""
                return self.mandar(200, dict(ficha=SESSOES[sid]["ficha"]), extra=[("Set-Cookie", f"painel={sid}; HttpOnly; SameSite=Strict; Path=/; Max-Age=43200{seguro}")])
            if not s:
                return self.mandar(401, {"erro": "Entre de novo no painel."})
            if not hmac.compare_digest(self.headers.get("X-Ficha", ""), s["ficha"]):
                return self.mandar(403, {"erro": "negado"})
            if nome == "sair":
                SESSOES.pop(sid, None)
                return self.mandar(200, {})
            return self.mandar(200, acao(nome, d, s["nome"], s["papel"]))
        except Aviso as ex:
            return self.mandar(400, {"erro": str(ex)})
        except Exception as ex:
            return self.mandar(500, {"erro": f"Algo deu errado ({type(ex).__name__}). Nada foi postado nesta ação."})


if __name__ == "__main__":
    try:
        endereco = "0.0.0.0" if os.environ.get("PORTAL_CLOUD") == "1" else "127.0.0.1"
        srv = ThreadingHTTPServer((endereco, PORTA), Tela)
    except OSError:
        print("O painel já está aberto."); webbrowser.open(f"http://localhost:{PORTA}/"); sys.exit()
    def rotina():
        import robo
        while True:
            u = ler(DADOS / "robo-ultima.json", {}).get("quando", "")
            if u < (datetime.now() - timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M"):
                try:
                    with TRAVA:
                        robo.coletar()
                except Exception:
                    pass
            time.sleep(900)
    def agenda():
        while True:
            try:
                for n in ler(NOT, []):
                    if n.get("status") == "rascunho" and n.get("agendar") and n["agendar"] <= agora() and not any(not x["fim"] for x in TAREFAS.values()):
                        TAREFAS.clear()
                        TAREFAS["agenda"] = dict(passos={}, fim=False)
                        anotar("agenda", "publicou: " + n["titulo"])
                        publicar("agenda", n["slug"], {"facebook", "instagram", "telegram"}, legendas(n))
            except Exception:
                pass
            time.sleep(20)
    threading.Thread(target=agenda, daemon=True).start()
    if "PORTAL_TESTE_GH" not in os.environ:
        threading.Thread(target=rotina, daemon=True).start()
    print(f"Painel aberto em http://localhost:{PORTA}/  (feche esta janela para desligar)")
    if "--abrir" in sys.argv:
        webbrowser.open(f"http://localhost:{PORTA}/")
    srv.serve_forever()
