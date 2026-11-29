"""Canais do portal: GitHub (site), Facebook, Instagram e Telegram. As chaves ficam só em config/.env e nunca são mostradas."""
import base64, hashlib, json, os, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

AQUI = Path(__file__).parent
ENV = AQUI.parent / "config" / ".env"
ARQ = AQUI / "dados" / "canais.json"
PADRAO = dict(repo="", ramo="main", pagina_fb="", id_ig="", story_ig=False, chat_telegram="", versao_meta="v24.0", comunidade="", canal_zap="", grupos=[])
GH = os.environ.get("PORTAL_TESTE_GH", "https://api.github.com")
FB = os.environ.get("PORTAL_TESTE_FB", "https://graph.facebook.com")
TG = os.environ.get("PORTAL_TESTE_TG", "https://api.telegram.org")


class Erro(Exception):
    pass


def conf():
    return {**PADRAO, **(json.loads(ARQ.read_text("utf-8")) if ARQ.exists() else {})}


def chave(nome):
    if os.environ.get("PORTAL_TESTE_GH"):
        return "chave-de-teste"
    if os.environ.get(nome):
        return os.environ[nome]
    if ENV.exists():
        for l in ENV.read_text("utf-8", "replace").splitlines():
            if l.strip().startswith(nome + "="):
                return l.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def ligados():
    c = conf()
    return dict(site=bool(c["repo"] and chave("GITHUB_TOKEN_PORTAL")), facebook=bool(c["pagina_fb"] and chave("META_TOKEN_PORTAL")),
                instagram=bool(c["id_ig"] and chave("META_TOKEN_PORTAL")), telegram=bool(c["chat_telegram"] and chave("TELEGRAM_TOKEN_PORTAL")), whatsapp=True)


def pedir(url, dados=None, cab=None, metodo=None, forma=False):
    cab = {"User-Agent": "portal-noticias", **(cab or {})}
    corpo = None
    if dados is not None:
        corpo = urllib.parse.urlencode(dados).encode() if forma else json.dumps(dados).encode()
        cab["Content-Type"] = "application/x-www-form-urlencoded" if forma else "application/json"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, corpo, cab, method=metodo), timeout=60) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as ex:
        try:
            j = json.loads(ex.read())
            er = j.get("error") if isinstance(j.get("error"), dict) else {}
            msg = er.get("error_user_msg") or er.get("message") or j.get("message") or j.get("description") or ""
        except Exception:
            msg = ""
        raise Erro(f"{ex.code}: {msg[:220]}") from None
    except (urllib.error.URLError, TimeoutError) as ex:
        raise Erro("sem resposta do serviço; confira a internet") from None


# ---------- site no GitHub: manda só o que mudou, num envio único
def subir_site(pub, aviso=lambda t: None):
    c = conf()
    if not ligados()["site"]:
        raise Erro("falta ligar o GitHub")
    base, cab = f"{GH}/repos/{c['repo']}", {"Authorization": "Bearer " + chave("GITHUB_TOKEN_PORTAL"), "Accept": "application/vnd.github+json"}
    try:
        ref = pedir(f"{base}/git/ref/heads/{c['ramo']}", cab=cab)["object"]["sha"]
    except Erro as ex:
        if str(ex)[:3] not in ("404", "409"):
            raise
        pedir(f"{base}/contents/LEIA.md", dict(message="Começo do portal", content=base64.b64encode("Portal de notícias.\n".encode()).decode(), branch=c["ramo"]), cab, "PUT")
        ref = pedir(f"{base}/git/ref/heads/{c['ramo']}", cab=cab)["object"]["sha"]
    arv = pedir(f"{base}/git/commits/{ref}", cab=cab)["tree"]["sha"]
    la = pedir(f"{base}/git/trees/{arv}?recursive=1", cab=cab)
    if la.get("truncated"):
        raise Erro("o repositório ficou grande demais para comparar")
    fora = {x["path"]: x["sha"] for x in la["tree"] if x["type"] == "blob"}
    aqui, novos = {}, []
    for f in sorted(p for p in Path(pub).rglob("*") if p.is_file()):
        b = f.read_bytes()
        nome = f.relative_to(pub).as_posix()
        aqui[nome] = hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()
        if fora.get(nome) != aqui[nome]:
            novos.append((nome, b))
    itens = []
    for i, (nome, b) in enumerate(novos):
        sha = pedir(f"{base}/git/blobs", dict(content=base64.b64encode(b).decode(), encoding="base64"), cab)["sha"]
        itens.append(dict(path=nome, mode="100644", type="blob", sha=sha))
        aviso(f"enviando {i + 1} de {len(novos)}")
    itens += [dict(path=n, mode="100644", type="blob", sha=None) for n in fora if n not in aqui and n not in ("LEIA.md", "README.md") and not n.startswith(".github/")]
    if not itens:
        return 0
    t = pedir(f"{base}/git/trees", dict(base_tree=arv, tree=itens), cab)["sha"]
    k = pedir(f"{base}/git/commits", dict(message="Atualiza o portal", tree=t, parents=[ref]), cab)["sha"]
    pedir(f"{base}/git/refs/heads/{c['ramo']}", dict(sha=k), cab, "PATCH")
    return len(itens)


def esperar_no_ar(url, seg=240):
    fim = time.time() + seg
    while time.time() < fim:
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "portal-noticias", "Cache-Control": "no-cache"}), timeout=20) as r:
                if r.status == 200:
                    return True
        except Exception:
            pass
        time.sleep(6)
    return False


def _meta(cam, dados=None):
    c = conf()
    return pedir(f"{FB}/{c['versao_meta']}/{cam}", dados, {"Authorization": "Bearer " + chave("META_TOKEN_PORTAL")}, forma=True)


def facebook(texto, link):
    r = _meta(f"{conf()['pagina_fb']}/feed", dict(message=texto, link=link))
    return "https://www.facebook.com/" + r["id"]


def instagram(texto, img, story=""):
    c = conf()
    feitos = ""
    for dados in [dict(image_url=img, caption=texto)] + ([dict(image_url=story, media_type="STORIES")] if story and c["story_ig"] else []):
        cont = _meta(f"{c['id_ig']}/media", dados)["id"]
        for _ in range(30):
            st = _meta(f"{cont}?fields=status_code").get("status_code")
            if st == "FINISHED":
                break
            if st in ("ERROR", "EXPIRED"):
                raise Erro("o Instagram não aceitou a imagem")
            time.sleep(3)
        else:
            raise Erro("o Instagram demorou para preparar a imagem")
        pid = _meta(f"{c['id_ig']}/media_publish", dict(creation_id=cont))["id"]
        if not feitos:
            feitos = _meta(f"{pid}?fields=permalink").get("permalink", "publicado")
    return feitos


def telegram(texto):
    c = conf()
    r = pedir(f"{TG}/bot{chave('TELEGRAM_TOKEN_PORTAL')}/sendMessage", dict(chat_id=c["chat_telegram"], text=texto))
    return f"mensagem {r['result']['message_id']}"
