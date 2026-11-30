"""Testa a exportação com um Supabase de mentira. Não usa a internet.  python cloud/tests/test_exportar.py"""
import importlib.util, io, json, os, shutil, sys, tempfile, unittest, urllib.parse
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]


def carregar(nome):
    s = importlib.util.spec_from_file_location(nome, RAIZ / "cloud" / f"{nome}.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


class Exportar(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        for f in RAIZ.glob("*.py"):
            shutil.copy(f, self.d)
        for p in ("dados", "fonte"):
            shutil.copytree(RAIZ / p, self.d / p)
        shutil.copytree(RAIZ / "publico" / "img", self.d / "publico" / "img")
        shutil.copy(RAIZ / "config.json", self.d)
        self.e = carregar("exportar_nuvem")
        self.e.ROOT, self.e.DATA, self.e.PUB = self.d, self.d / "dados", self.d / "publico"
        os.environ.update(SUPABASE_URL="https://x.test", SUPABASE_SERVICE_ROLE_KEY="k")
        sys.argv = ["x"]
        antigas = json.loads((self.d / "dados" / "noticias.json").read_text("utf-8"))
        self.n = len(antigas)
        ident = "11111111-1111-4111-8111-111111111111"
        from PIL import Image
        b = io.BytesIO()
        Image.new("RGB", (1600, 900), "#357").save(b, "PNG")
        self.T = dict(sariema_materias=[dict(slug=n["slug"], titulo=n["titulo"], status="publicado", conteudo=n) for n in antigas],
                      sariema_anuncios=[dict(id="a1", empresa="Loja", vaga="topo", arte="nuvem-" + ident, link="", de="2026-01-01", ate="2099-01-01", valor=999, pago="nao")],
                      sariema_itens=[dict(id=ident, modulo="eventos", dados=dict(titulo="Festa", data="2099-01-01", cidade="Coromandel", foto="nuvem-" + ident), criado_em="2026-11-29T10:00:00Z"), dict(id=ident, modulo="clientes", dados=dict(nome="Segredo SA"), criado_em="2026-11-29T10:00:00Z")],
                      sariema_arquivos=[dict(id=ident, caminho=ident + ".png")], sariema_config=[dict(dados=dict(lema="Lema novo", em_teste=False, dominio="x.com", widgets=dict(alta=False, licitacoes=True, tradutor=True, adblock=True, eleicoes=True, radio=True, notificacoes=True), wcfg=dict(tempo=dict(cidade="Uberaba"), botao_zap=dict(numero="34 99999-0000", frase="Oi"), canais=dict(telegram="https://t.me/x"), eleicoes=dict(link="https://resultados.tse.jus.br/"), radio=dict(audio="https://radio.test/a.mp3", titulo="Minha rádio"), notificacoes=dict(app_id="11111111-1111-4111-8111-111111111111"))))])
        c = dict(linha="l", data="2026-11-30T10:00", editoria="cidades", cidades=["Coromandel"], tags=[], chapeu="Meu chapéu", sub="Bairros", autor_nome="Ana Autora", fonte="f", capa="nuvem-" + ident, corpo=[["p", "oi"]], origem="", destaque=True)
        self.T["sariema_leitor"] = [dict(dados=dict(materia=antigas[0]["slug"], nome="Ana", contato="ana@segredo.com", texto="Muito bom"), criado_em="2026-11-29T10:00:00Z")]
        self.T["sariema_visitas"] = [dict(pagina="noticia:" + n["slug"], n=9 - i) for i, n in enumerate(antigas[:6])]
        self.T["sariema_itens"].append(dict(id="22222222-2222-4222-8222-222222222222", modulo="telas", dados=dict(nome="Padaria", mostrar="Só notícias", segundos="7"), criado_em="2026-11-29T10:00:00Z"))
        self.T["sariema_itens"].append(dict(id="33333333-3333-4333-8333-333333333333", modulo="jornal", dados=dict(titulo="Edição 1", data="2026-11-29", pdf="https://x.test/a.pdf"), criado_em="2026-11-29T10:00:00Z"))
        self.T["sariema_config"][0]["dados"].update(cats=[dict(k="cidades", n="Nossa cidade", cor="#0b5233", menu=True, subs=["Bairros"]), dict(k="turismo", n="Turismo", cor="", menu=True, subs=[])], menu=[dict(t="Loja", u="https://loja.test")], mods=dict(faq=False), texto_sobre="Texto extra", google_verificacao="abc123", adsense_pub="pub-1234567890123456", mk_titulo="Venda aqui")
        M = self.T["sariema_materias"]
        M += [dict(slug="nova", titulo="Nova", status="publicado", conteudo=c), dict(slug="sem-capa", titulo="Sem capa", status="publicado", conteudo={**c, "capa": "", "destaque": True, "data": "2026-11-29T10:00"}), dict(slug="chegou", titulo="Chegou", status="agendada", conteudo={**c, "agendar": "2026-01-01T10:00", "capa": ""}), dict(slug="futura", titulo="Futura", status="agendada", conteudo={**c, "agendar": "2099-01-01T10:00"}), dict(slug="ruim", titulo="Ruim", status="publicado", conteudo=dict(data="x"))]

        def abrir(url, key):
            u = urllib.parse.urlparse(url)
            if "/storage/" in u.path:
                return b.getvalue()
            q = dict(urllib.parse.parse_qsl(u.query))
            L = self.T[u.path.split("/")[-1]]
            if q.get("status", "").startswith("in."):
                L = [x for x in L if x["status"] in q["status"][4:-1].split(",")]
            campos = q["select"].split(",")
            L = [{k: v for k, v in x.items() if k in campos} for x in L]
            return json.dumps(L[int(q.get("offset", 0)):][:int(q.get("limit", 1000))]).encode()
        self.e.abrir = abrir

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)
        for m in ("modulos", "capas", "marcas"):
            sys.modules.pop(m, None)
        sys.path[:] = [p for p in sys.path if p != str(self.d)]

    def test_exporta(self):
        self.e.pncp = lambda c, h: [dict(id="p1", titulo="Compra teste", orgao="Prefeitura", numero="1", valor="", cidade="Coromandel", link="https://pncp.gov.br/app/editais/1/2026/1", ate="2099-01-01", criado="")]
        self.e.main()
        L = json.loads((self.d / "dados" / "noticias.json").read_text("utf-8"))
        S = {n["slug"]: n for n in L}
        self.assertEqual(len(L), self.n + 3)
        self.assertTrue({"nova", "sem-capa", "chegou"} <= set(S))
        self.assertFalse({"futura", "ruim"} & set(S))
        for n in L:
            for k in self.e.EXIGIDOS:
                self.assertIn(k, n)
        self.assertEqual(sum(bool(n.get("destaque")) for n in L), 1)
        for s in ("nova", "sem-capa"):
            self.assertTrue((self.d / "publico" / "img" / "noticias" / (S[s]["capa"] + ".webp")).exists(), s)
            self.assertTrue((self.d / "publico" / "img" / "noticias" / (S[s]["capa"] + "-p.webp")).exists(), s)
        a = json.loads((self.d / "dados" / "anuncios.json").read_text("utf-8"))[0]
        self.assertNotIn("valor", a)
        self.assertNotIn("pago", a)
        self.assertTrue((self.d / "publico" / a["arte"]).exists())
        ev = json.loads((self.d / "dados" / "mod_eventos.json").read_text("utf-8"))
        self.assertTrue((self.d / "publico" / ev[0]["foto"]).exists())
        self.assertFalse((self.d / "dados" / "mod_clientes.json").exists())
        c = json.loads((self.d / "config.json").read_text("utf-8"))
        self.assertEqual((c["lema"], c["dominio"], c["em_teste"]), ("Lema novo", "", True))
        import subprocess
        r = subprocess.run([sys.executable, str(self.d / "gerar.py")], capture_output=True, text=True, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        h = (self.d / "publico" / "index.html").read_text("utf-8")
        for x in ('data-c="Uberaba"', "wa.me/5534999990000", 'id="bloq"', "data-tr", "resultados.tse.jus.br", "Minha rádio", "radio.test", 'id="push"', "cdn.onesignal.com"):
            self.assertIn(x, h, x)
        for x in ("Nossa cidade", "loja.test", 'content="abc123"', 'data-v="capa"'):
            self.assertIn(x, h, x)
        nv = (self.d / "publico" / "noticia" / "nova" / "index.html").read_text("utf-8")
        for x in ("Meu chapéu", "Ana Autora", "Mais lidas", 'data-v="noticia:nova"'):
            self.assertIn(x, nv, x)
        self.assertTrue((self.d / "publico" / "editoria" / "cidades" / "bairros" / "index.html").exists())
        self.assertIn('href="https://x.test/a.pdf"', (self.d / "publico" / "jornal" / "index.html").read_text("utf-8"))
        self.assertIn("Texto extra", (self.d / "publico" / "sobre" / "index.html").read_text("utf-8"))
        self.assertIn("Venda aqui", (self.d / "publico" / "anuncie" / "index.html").read_text("utf-8"))
        self.assertIn("pub-1234567890123456", (self.d / "publico" / "ads.txt").read_text("utf-8"))
        self.assertEqual(json.loads((self.d / "publico" / "dados" / "telas.json").read_text("utf-8"))["222222222222"]["s"], 7)
        self.assertTrue((self.d / "publico" / "rss" / "cidades.xml").exists())
        self.assertIn("t.me/x", (self.d / "publico" / "noticia" / "nova" / "index.html").read_text("utf-8"))
        self.assertIn("Compra teste", (self.d / "publico" / "licitacoes" / "index.html").read_text("utf-8"))
        self.assertEqual(len(json.loads((self.d / "publico" / "alexa.json").read_text("utf-8"))), 5)
        self.assertTrue((self.d / "publico" / "noticia" / "nova" / "index.html").exists())
        self.assertFalse((self.d / "publico" / "noticia" / "futura").exists())
        self.assertFalse(any("Segredo SA" in f.read_text("utf-8") for f in (self.d / "publico").rglob("*.html")))

    def test_nuvem_vazia_nao_apaga_o_portal(self):
        antes = (self.d / "dados" / "noticias.json").read_bytes()
        self.T["sariema_materias"] = self.T["sariema_materias"][:2]
        with self.assertRaises(SystemExit):
            self.e.main()
        self.assertEqual((self.d / "dados" / "noticias.json").read_bytes(), antes)


if __name__ == "__main__":
    unittest.main()
