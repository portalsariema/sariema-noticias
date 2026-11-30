"""Copia as definições do portal (módulos, widgets, cores, logos, cidades) para o Worker e para o painel.
Rode depois de mudar modulos.py, marcas.py ou dados/mapa.json:  python cloud/montar.py"""
import json, sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
import marcas, modulos

ED = dict(cidades="Cidades", estradas="Estradas", servico="Serviço", seguranca="Segurança", poder="Poder", saude="Saúde", campo="Campo", tempo="Tempo", esporte="Esporte", lazer="Cultura e lazer", negocios="Negócios")
VAGAS = dict(topo="Faixa de abertura", faixa="Faixa do meio", lateral="Quadro lateral", materia="Dentro da matéria", rodape="Rodapé do celular", tv="TV do comércio", canto="O canto de hoje (nome)", estradas="Dono de Estradas (nome)", clima="Dono do tempo (nome)", guia="Guia comercial (nome)")
CONFIG = "nome sobrenome lema descricao whatsapp_mostra instagram facebook youtube tiktok radio radar endereco titular documento contato_lgpd expediente acessos seguidores fonte_audiencia simbolo mk_titulo mk_texto google_verificacao bing_verificacao adsense_pub texto_sobre texto_termos texto_privacidade".split()
D = dict(mcat=modulos.MCAT, editorias=ED, vagas=VAGAS, config=CONFIG, cidades=json.loads((RAIZ / "dados" / "mapa.json").read_text("utf-8")),
         modulos={k: dict(nome=m["nome"], grupo=m["grupo"], titulo=m["titulo"], campos=[list(c) for c in m["campos"]]) for k, m in modulos.TODOS.items()},
         widgets=[dict(k=k, n=n, d=d, on=p, campos=[list(c) for c in marcas.WCAMPOS.get(k, [])], ajuda=marcas.AJUDA.get(k, "")) for k, n, d, p in marcas.WIDGETS], cores=[dict(k=k, n=n, p=p) for k, (n, p) in marcas.CORES.items()])
w = RAIZ / "cloud" / "worker.js"
s = w.read_text("utf-8")
so = json.dumps({**D, "logos": [dict(k=k, n=n) for k, (n, _) in marcas.LOGOS.items()]}, ensure_ascii=False, separators=(",", ":"))
a, b = s.index("/*DEF*/"), s.index("/*FIM*/")
s2 = s[:a] + "/*DEF*/" + so + s[b:]
w.write_text(s2, "utf-8", newline="\n")
tela = json.dumps({**D, "logos": [dict(k=k, n=n, svg=v) for k, (n, v) in marcas.LOGOS.items()]}, ensure_ascii=False)
(RAIZ / "cloud" / "painel" / "definicoes.js").write_text("// Gerado por cloud/montar.py\nwindow.DEF = " + tela + ";\n", "utf-8", newline="\n")
print("ok", len(so) // 1024, "KB")
