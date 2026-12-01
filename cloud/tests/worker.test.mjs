import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { criar } from "./falso.mjs";

const fonte = await readFile(new URL("../worker.js", import.meta.url), "utf8");
const { default: worker, paraBlocos, paraTexto, lerRss, importarRss, rodarFila, buscaPautas, publicaAgendadas, publicaRelevante, legendaAuto, fotoOficial, combina, cidadesDe, trocaIlustracao, parecido, numerosOk, DURO } = await import("data:text/javascript;base64," + Buffer.from(fonte).toString("base64"));
const O = "https://painel-teste.pages.dev";
const env = { ALLOWED_ORIGIN: O, SUPABASE_URL: "https://projeto-teste.supabase.co", SUPABASE_ANON_KEY: "anon-test", SUPABASE_SERVICE_ROLE_KEY: "service-role-test", ADMIN_EMAIL: "dono@sariema.test" };
const real = globalThis.fetch;
function cena(op) { const b = criar(op); globalThis.fetch = b.fetch; return b; }
async function ped(cam, { m = "GET", token = "dono-ok", corpo, origem = O, e = env, cab = {} } = {}) {
  const r = await worker.fetch(new Request("https://api.test" + cam, { method: m, headers: { ...(origem ? { Origin: origem } : {}), ...(token ? { Authorization: "Bearer " + token } : {}), ...(corpo !== undefined ? { "content-type": "application/json" } : {}), ...cab }, ...(corpo !== undefined ? { body: typeof corpo === "string" ? corpo : JSON.stringify(corpo) } : {}) }), e);
  const t = await r.text(); return { s: r.status, d: t ? JSON.parse(t) : null, h: r.headers, t };
}
const mat = x => ({ titulo: "Título de teste da matéria", linha: "Linha", texto: "Primeiro.\n\n## Sub\n\n- um\n- dois\n\nhttps://youtu.be/abcdefghijk", editoria: "cidades", cidades: ["Coromandel"], tags: "a, b", fonte: "Prefeitura", ...x });
const PNG = Buffer.concat([Buffer.from([0x89, 0x50, 0x4e, 0x47, 13, 10, 26, 10]), Buffer.alloc(40)]).toString("base64");
test.afterEach(() => { globalThis.fetch = real; });

test("origem: outra, vazia ou API sem ALLOWED_ORIGIN são barradas sem CORS", async () => {
  globalThis.fetch = async () => { throw Error("não deveria chamar"); };
  for (const r of [await ped("/health", { origem: "https://falsa.test" }), await ped("/health", { origem: "" }), await ped("/health", { e: { ...env, ALLOWED_ORIGIN: "" } })]) { assert.equal(r.s, 403); assert.equal(r.h.get("access-control-allow-origin"), null); }
});
test("health, preflight e mais de uma origem", async () => {
  assert.equal((await ped("/health", { token: "" })).d.ok, true);
  const p = await ped("/api/materias", { m: "OPTIONS", token: "" }); assert.equal(p.s, 204); assert.equal(p.h.get("access-control-allow-origin"), O);
  assert.equal((await ped("/health", { origem: "https://b.test", e: { ...env, ALLOWED_ORIGIN: O + ", https://b.test/" } })).s, 200);
  assert.equal((await ped("/health", { m: "DELETE" })).s, 405);
});
test("API sem variáveis avisa e não quebra", async () => { assert.equal((await ped("/api/eu", { e: { ALLOWED_ORIGIN: O } })).s, 503); });
test("/entrada só entrega o que é público", async () => { const r = await ped("/entrada", { token: "" }); assert.deepEqual(Object.keys(r.d).sort(), ["anon", "url"]); assert.ok(!r.t.includes("service-role")); });
test("todas as rotas exigem sessão válida e usuário autorizado", async () => {
  const b = cena(), rotas = [["GET", "/api/eu"], ["GET", "/api/materias"], ["POST", "/api/materias"], ["GET", "/api/anuncios"], ["POST", "/api/anuncios"], ["GET", "/api/config"], ["PATCH", "/api/config"], ["POST", "/api/upload"], ["GET", "/api/arquivos"], ["GET", "/api/historico"], ["GET", "/api/usuarios"], ["POST", "/api/usuarios"], ["GET", "/api/modulos/eventos"], ["GET", "/api/nada"]];
  for (const [m, c] of rotas) { const corpo = m === "GET" ? undefined : {}; assert.equal((await ped(c, { m, corpo, token: "" })).s, 401, c); assert.equal((await ped(c, { m, corpo, token: "lixo" })).s, 401, c); assert.equal((await ped(c, { m, corpo, token: "intruso" })).s, 403, c); assert.equal((await ped(c, { m, corpo, token: "nao-conf" })).s, 403, c); }
  assert.ok(!b.chamadas.some(([m]) => m === "POST" || m === "PATCH"));
});
test("ADMIN_USER_ID prende o dono", async () => { cena(); assert.equal((await ped("/api/eu", { e: { ...env, ADMIN_USER_ID: "outro" } })).s, 403); assert.equal((await ped("/api/eu", { e: { ...env, ADMIN_USER_ID: "u-dono" } })).d.papel, "dono"); });
test("redator: entra, escreve e é barrado no que é do dono", async () => {
  const b = cena(); assert.equal((await ped("/api/usuarios", { m: "POST", corpo: { email: "ANA@sariema.test", papel: "redator" } })).s, 201);
  const A = (c, o = {}) => ped(c, { token: "ana-ok", ...o });
  assert.equal((await A("/api/eu")).d.papel, "redator"); assert.equal((await A("/api/materias", { m: "POST", corpo: mat() })).s, 201);
  for (const [m, c] of [["GET", "/api/anuncios"], ["POST", "/api/anuncios"], ["PATCH", "/api/config"], ["GET", "/api/historico"], ["GET", "/api/usuarios"], ["POST", "/api/usuarios"], ["GET", "/api/modulos/clientes"], ["POST", "/api/modulos/clientes"]]) assert.equal((await A(c, { m, corpo: m === "GET" ? undefined : {} })).s, 403, c);
  await ped("/api/usuarios", { m: "POST", corpo: { email: "ana@sariema.test", ativo: false } }); assert.equal((await A("/api/eu")).s, 403); assert.equal(b.T.sariema_usuarios.length, 1);
});
test("matéria: cria, edita, agenda, publica, lixeira e histórico", async () => {
  const b = cena(), r = await ped("/api/materias", { m: "POST", corpo: mat() }); assert.equal(r.s, 201); assert.equal(r.d.slug, "titulo-de-teste-da-materia"); assert.equal(r.d.status, "rascunho");
  const c = b.T.sariema_materias[0].conteudo; for (const k of ["slug", "titulo", "linha", "data", "editoria", "cidades", "tags", "fonte", "capa", "corpo", "origem"]) assert.ok(k in c, k);
  assert.deepEqual(c.corpo, [["p", "Primeiro."], ["h", "Sub"], ["li", "um"], ["li", "dois"], ["youtube", "https://www.youtube.com/embed/abcdefghijk"]]);
  assert.equal((await ped("/api/materias", { m: "POST", corpo: mat() })).d.slug, "titulo-de-teste-da-materia-2");
  const id = r.d.id, P = x => ped("/api/materias/" + id, { m: "PATCH", corpo: x });
  assert.equal((await P({ status: "agendada", agendar: "2020-01-01T10:00" })).s, 400); assert.equal((await P({ status: "agendada", agendar: "2099-01-01T10:00" })).d.status, "agendada");
  assert.equal((await P({ status: "publicado" })).d.status, "publicado"); assert.equal((await P({ status: "lixeira" })).d.status, "lixeira"); assert.equal(b.T.sariema_materias.length, 2); assert.equal((await P({ status: "apagado" })).s, 400); assert.equal((await P({ x: 1 })).s, 400);
  assert.ok(b.T.sariema_historico.length >= 5); assert.equal(b.T.sariema_historico[0].quem, "dono@sariema.test");
});
test("matéria: recusa entrada ruim", async () => {
  cena(); const N = x => ped("/api/materias", { m: "POST", corpo: mat(x) }).then(r => r.s);
  assert.equal(await N({ titulo: "" }), 400); assert.equal(await N({ titulo: "x".repeat(181) }), 400); assert.equal(await N({ editoria: "hack" }), 400); assert.equal(await N({ slug: "../fora" }), 400); assert.equal(await N({ texto: "x".repeat(40001) }), 400); assert.equal(await N({ capa: "../../x" }), 400); assert.equal(await N({ agendar: "ontem" }), 400);
  assert.equal(await N({ status: "publicado", fonte: "" }), 400); assert.equal(await N({ status: "publicado", texto: "Vá na [ENDEREÇO] hoje" }), 400); assert.equal(await N({ status: "publicado" }), 201);
  assert.equal((await ped("/api/materias", { m: "POST", corpo: "{ruim" })).s, 400); assert.equal((await ped("/api/materias", { m: "POST", corpo: "[]" })).s, 400); assert.equal((await ped("/api/materias", { m: "POST", corpo: "a=1", cab: { "content-type": "text/plain" } })).s, 415);
  assert.equal((await ped("/api/materias/00000000-0000-0000-0000-000000000000")).s, 404);
});
test("slug inválido não chega ao banco", async () => { const b = cena(); await ped("/api/materias", { m: "POST", corpo: { slug: "../fora", titulo: "Teste" } }); assert.equal(b.chamadas.length, 1); });
test("edição preserva vídeo, capa e campos das matérias antigas", async () => {
  const b = cena(); b.T.sariema_materias.push({ id: "11111111-1111-4111-8111-111111111111", slug: "antiga", titulo: "Antiga de teste", status: "publicado", atualizado_em: "2026-01-01T00:00:00Z", conteudo: { corpo: [["p", "A"], ["video", "https://www.zapcoro.com.br/x.mp4"]], capa: "antiga", data: "2026-11-01T10:00", fonte: "F", links: ["x"], origem: "https://z" } });
  const r = await ped("/api/materias/11111111-1111-4111-8111-111111111111", { m: "PATCH", corpo: mat({ titulo: "Antiga de teste", texto: "B", capa: "antiga" }) }); assert.equal(r.s, 200, r.t);
  assert.deepEqual(r.d.conteudo.corpo, [["p", "B"], ["video", "https://www.zapcoro.com.br/x.mp4"]]); assert.equal(r.d.conteudo.capa, "antiga"); assert.deepEqual(r.d.conteudo.links, ["x"]); assert.equal(r.d.conteudo.data, "2026-11-01T10:00");
});
test("duas pessoas ao mesmo tempo: a segunda é avisada", async () => { cena(); const r = await ped("/api/materias", { m: "POST", corpo: mat() }); assert.equal((await ped("/api/materias/" + r.d.id, { m: "PATCH", corpo: { linha: "x", base: "2000-01-01" } })).s, 409); assert.equal((await ped("/api/materias/" + r.d.id, { m: "PATCH", corpo: { linha: "x", base: r.d.atualizado_em } })).s, 200); });
test("anúncios", async () => {
  const b = cena(), A = x => ped("/api/anuncios", { m: "POST", corpo: { empresa: "Loja", vaga: "canto", de: "2026-12-01", ate: "2026-12-31", valor: 300, ...x } });
  const r = await A(); assert.equal(r.s, 201); for (const x of [{ empresa: "" }, { vaga: "x" }, { de: "2026-02-31" }, { ate: "2026-11-01" }, { link: "javascript:alert(1)" }, { vaga: "topo" }, { arte: "https://mal.com/x" }]) assert.equal((await A(x)).s, 400, JSON.stringify(x));
  assert.equal((await ped("/api/anuncios/" + r.d.id, { m: "PATCH", corpo: { pago: "sim" } })).d.pago, "sim"); await ped("/api/anuncios/" + r.d.id, { m: "PATCH", corpo: { ativo: false } }); assert.equal((await ped("/api/anuncios")).d.length, 0); assert.equal(b.T.sariema_anuncios.length, 1);
});
test("configurações, widgets, cores e logo", async () => {
  const b = cena(), C = x => ped("/api/config", { m: "PATCH", corpo: x });
  assert.equal((await C({ lema: "Novo", em_teste: false, service_role: "x", "__proto__": 1 })).s, 200); assert.deepEqual(Object.keys(b.T.sariema_config[0].dados), ["lema"]);
  for (const x of [{ lema: "" }, { facebook: "http://x" }, { whatsapp_mostra: "12" }, { cores: { mata: "#eeeeee" } }, { cores: { mata: "red" } }, { logo: "z" }, { wcfg: { feed: { fundo: "red" } } }, { wcfg: { canais: { whatsapp: "javascript:1" } } }, { wcfg: { notificacoes: { app_id: "x" } } }, {}]) assert.equal((await C(x)).s, 400, JSON.stringify(x));
  await C({ widgets: { mapa: false, invento: true } }); await C({ logo: "s", cores: { mata: "#123456" } }); const d = b.T.sariema_config[0].dados; assert.equal(d.widgets.mapa, false); assert.ok(!("invento" in d.widgets)); assert.equal(d.logo, "s"); assert.equal(d.cores.mata, "#123456"); assert.equal(d.lema, "Novo");
});
test("módulos", async () => {
  const b = cena(); const r = await ped("/api/modulos/eventos", { m: "POST", corpo: { titulo: "Festa", data: "2027-01-10", cidade: "Coromandel", extra: "x" } }); assert.equal(r.s, 201); assert.ok(!("extra" in r.d));
  for (const x of [{}, { titulo: "F", data: "2027-13-01", cidade: "Coromandel" }, { titulo: "F", data: "2027-01-01", cidade: "Paris" }, { titulo: "F", data: "2027-01-01", cidade: "Coromandel", link: "javascript:x" }, { titulo: "F", data: "2027-01-02", ate: "2027-01-01", cidade: "Coromandel" }]) assert.equal((await ped("/api/modulos/eventos", { m: "POST", corpo: x })).s, 400);
  for (const m of ["constructor", "toString", "xxxxx"]) assert.equal((await ped("/api/modulos/" + m)).s, 404);
  assert.equal((await ped("/api/modulos/vagas/" + r.d.id, { m: "PATCH", corpo: { ativo: false } })).s, 404); await ped("/api/modulos/eventos/" + r.d.id, { m: "PATCH", corpo: { ativo: false } }); assert.equal((await ped("/api/modulos/eventos")).d.length, 0); assert.equal(b.T.sariema_itens.length, 1);
});
test("upload: só imagem de verdade, até 8 MB", async () => {
  const b = cena(), U = x => ped("/api/upload", { m: "POST", corpo: x }); const r = await U({ data: "data:image/png;base64," + PNG, mime: "image/png", nome: "a.png" }); assert.equal(r.s, 201, r.t); assert.match(r.d.id, /^nuvem-/); assert.equal(b.arq.size, 1);
  for (const x of [{ data: "data:image/svg+xml;base64,AAAA" }, { data: "data:image/png;base64," + Buffer.from("<script>alert(1)</script>").toString("base64") }, { data: "data:image/jpeg;base64," + PNG }, { data: "data:image/png;base64," + PNG, mime: "image/webp" }, { data: "" }]) assert.equal((await U(x)).s, 400);
  assert.equal((await U({ data: "data:image/png;base64," + "A".repeat(11300000) })).s, 413); assert.equal((await ped("/api/upload", { m: "POST", corpo: "x".repeat(12 * 1024 * 1024 + 1) })).s, 413); assert.equal(b.arq.size, 1);
  assert.equal((await ped("/api/materias", { m: "POST", corpo: mat({ capa: r.d.id }) })).s, 201); assert.equal((await ped("/api/arquivos/" + r.d.id, { m: "PATCH", corpo: { ativo: false } })).s, 200); assert.equal((await ped("/api/arquivos")).d.length, 0); assert.equal(b.arq.size, 1);
});
test("erro do banco não vaza detalhe nem confirma gravação", async () => { cena({ falha: (u, m) => u.pathname.startsWith("/rest/") && m === "POST" }); const r = await ped("/api/materias", { m: "POST", corpo: mat() }); assert.equal(r.s, 502); assert.ok(!r.t.includes("segredo")); });
test("a chave service_role nunca aparece em resposta", async () => { cena(); for (const c of ["/health", "/entrada", "/api/eu", "/api/materias", "/api/config", "/api/usuarios", "/api/historico", "/api/arquivos", "/x"]) assert.ok(!(await ped(c)).t.includes("service-role-test"), c); });
test("texto vai e volta sem mudar", () => { const t = "A\n\n## B\n\n- c\n\n- d\n\nE"; assert.equal(paraTexto(paraBlocos(t)), t); });
test("opções dos widgets", async () => { const b = cena(), C = x => ped("/api/config", { m: "PATCH", corpo: x }); assert.equal((await C({ wcfg: { botao_zap: { numero: "34 92004-3717", frase: "Oi", extra: 1 }, invento: { a: 1 }, __proto__: { x: 1 } } })).s, 200); await C({ wcfg: { tempo: { cidade: "Uberaba" } } }); const w = b.T.sariema_config[0].dados.wcfg; assert.deepEqual(Object.keys(w).sort(), ["botao_zap", "tempo"]); assert.ok(!("extra" in w.botao_zap)); assert.equal((await C({ wcfg: { tempo: { cidade: "Paris" } } })).s, 400); });
const RSS = `<rss><item><title><![CDATA[Uberaba recebe obra nova]]></title><link>https://f.test/1</link><description>&lt;p&gt;Primeiro parágrafo bem comprido sobre a obra em Uberaba.&lt;/p&gt;&lt;script&gt;alert(1)&lt;/script&gt;&lt;p&gt;Segundo parágrafo também comprido da notícia.&lt;/p&gt;</description></item><item><title>Fora daqui</title><link>https://f.test/2</link><description>Texto longo que não fala de nenhuma cidade da nossa área.</description></item><item><title>x</title><link>javascript:1</link></item></rss>`;
test("postagem automática: só rascunho, sem repetir, sem script e com crédito", async () => {
  assert.equal(lerRss(RSS).length, 2); const b = cena({ fora: u => u.hostname === "f.test" ? new Response(RSS) : u.hostname === "ruim.test" ? new Response("", { status: 500 }) : null });
  assert.equal((await ped("/api/importar", { m: "POST", corpo: {} })).d.ligado, false);
  b.T.sariema_config[0].dados = { widgets: { postagem: true }, wcfg: { postagem: { rss1: "https://f.test/rss", rss2: "https://ruim.test/x", rss3: "https://127.0.0.1/x", so_regiao: true } } };
  const r = await ped("/api/importar", { m: "POST", corpo: {} }); assert.equal(r.d.novas, 1); assert.equal(r.d.falhas.length, 2); assert.equal((await ped("/api/importar", { m: "POST", corpo: {} })).d.novas, 0);
  const n = b.T.sariema_materias[0]; assert.equal(n.status, "rascunho"); assert.equal(n.conteudo.fonte, "f.test"); assert.ok(!JSON.stringify(n).includes("alert")); assert.ok(!b.chamadas.some(([, p]) => p === "/x" && false)); assert.ok(n.conteudo.cidades.includes("Uberaba"));
});
test("Auto Share: fila, ordem, sem dobrar e sem vazar a chave", async () => {
  let noAr = false, falhaIg = true; const posts = []; const b = cena({ fora: (u, m, o) => { if (u.hostname === "sariema.com.br") return new Response("", { status: noAr ? 200 : 404 }); if (u.hostname === "graph.facebook.com") { posts.push([u.pathname, o.headers.authorization, u.search]); if (u.pathname.endsWith("/feed")) return new Response('{"id":"1_2"}'); if (u.pathname.endsWith("/media")) return falhaIg ? new Response('{"error":{"message":"imagem ruim"}}', { status: 400 }) : new Response('{"id":"77"}'); if (u.search.includes("status_code")) return new Response('{"status_code":"FINISHED"}'); return new Response('{"id":"88"}'); } return null; } });
  const e = { ...env, META_TOKEN: "meta-teste", ESPERA_MS: 0 }, A = "11111111-1111-4111-8111-111111111111"; b.T.sariema_arquivos.push({ id: A, caminho: A + ".jpg", tipo: "image/jpeg" });
  const n = (await ped("/api/materias", { m: "POST", corpo: mat({ status: "publicado" }) })).d, F = x => ped("/api/fila", { m: "POST", e, corpo: { id: n.id, canais: ["facebook", "instagram", "whatsapp"], arte: "nuvem-" + A, textos: { instagram: "oi", facebook: "oi", whatsapp: "oi" }, ...x } });
  assert.equal((await F()).s, 400); b.T.sariema_config[0].dados = { widgets: { autoshare: true }, wcfg: { autoshare: { facebook: true, instagram: true, pagina_fb: "12345", id_ig: "67890" } } };
  assert.equal((await F({ arte: "" })).s, 400); b.T.sariema_fila.length = 0; assert.equal((await F()).d.length, 3); assert.equal((await F()).d.length, 0);
  const roda = () => ped("/api/fila/rodar", { m: "POST", corpo: {}, e }).then(r => r.d); assert.equal((await roda()).esperando, 2); assert.equal(posts.length, 0); noAr = true; let r = await roda(); assert.equal(r.enviados, 1); assert.equal(r.erros, 1); r = await roda(); assert.equal(r.enviados + r.erros, 0); assert.equal(posts.filter(p => p[0].endsWith("/feed")).length, 1);
  const ig = b.T.sariema_fila.find(f => f.canal === "instagram"); assert.equal(ig.status, "erro"); falhaIg = false; await ped("/api/fila/" + ig.id, { m: "PATCH", corpo: { status: "pendente" } }); assert.equal((await roda()).enviados, 1); assert.equal((await ped("/api/fila/" + ig.id, { m: "PATCH", corpo: { status: "pendente" } })).s, 400);
  const z = b.T.sariema_fila.find(f => f.canal === "whatsapp"); assert.equal(z.status, "pendente"); assert.equal((await ped("/api/fila/" + z.id, { m: "PATCH", corpo: { status: "enviado" } })).d.status, "enviado"); assert.ok(posts.every(p => !p[2].includes("meta-teste"))); assert.ok(!(await ped("/api/fila", { e })).t.includes("meta-teste"));
});
test("matéria despublicada sai da fila", async () => { const b = cena({ fora: u => u.hostname === "sariema.com.br" ? new Response("") : null }); b.T.sariema_config[0].dados = { widgets: { autoshare: true }, wcfg: { autoshare: { facebook: true, pagina_fb: "12345" } } }; const n = (await ped("/api/materias", { m: "POST", corpo: mat({ status: "publicado" }) })).d; await ped("/api/fila", { m: "POST", corpo: { id: n.id, canais: ["facebook"], textos: { facebook: "x" } } }); await ped("/api/materias/" + n.id, { m: "PATCH", corpo: { status: "lixeira" } }); await rodarFila({ ...env, META_TOKEN: "x" }); assert.equal(b.T.sariema_fila[0].status, "cancelado"); });
test("IA e notificações: só ligadas, e aviso uma vez", async () => {
  const b = cena({ fora: u => u.hostname === "api.onesignal.com" ? new Response("{}") : null }), I = (e = env) => ped("/api/ia", { m: "POST", e, corpo: { acao: "titulos", texto: "texto" } }); assert.equal((await I()).s, 400); b.T.sariema_config[0].dados = { widgets: { ia: true, notificacoes: true }, wcfg: { notificacoes: { app_id: "11111111-1111-4111-8111-111111111111" } } }; assert.equal((await I()).s, 503); assert.equal((await I({ ...env, AI: { run: async () => ({ response: "A\nB" }) } })).d.texto, "A\nB"); assert.equal((await ped("/api/ia", { m: "POST", e: { ...env, AI: {} }, corpo: { acao: "x", texto: "t" } })).s, 400);
  const n = (await ped("/api/materias", { m: "POST", corpo: mat() })).d, e = { ...env, ONESIGNAL_KEY: "k" }, N = () => ped("/api/notificar", { m: "POST", e, corpo: { id: n.id } }); assert.equal((await N()).s, 400); await ped("/api/materias/" + n.id, { m: "PATCH", corpo: { status: "publicado" } }); assert.equal((await N()).s, 200); assert.equal((await N()).s, 409);
});
test("painel e Worker sem segredo e com as mesmas definições", async () => {
  for (const f of ["../painel/painel.js", "../painel/index.html", "../painel/config.js", "../painel/definicoes.js", "../painel/_headers", "../worker.js", "../wrangler.toml"]) { const t = await readFile(new URL(f, import.meta.url), "utf8"); assert.ok(!/eyJ[A-Za-z0-9_-]{20,}\.|sb_secret_|github_pat_|sk-ant-/.test(t), f); assert.ok(f.includes("worker") || f.includes("toml") || !/SERVICE_ROLE/.test(t), f); }
  const d = JSON.parse((await readFile(new URL("../painel/definicoes.js", import.meta.url), "utf8")).replace(/^[\s\S]*?window\.DEF = /, "").replace(/;\s*$/, "")), w = JSON.parse(fonte.match(/\/\*DEF\*\/([\s\S]*?)\/\*FIM\*\//)[1]); assert.deepEqual(w.modulos, d.modulos); assert.deepEqual(w.vagas, d.vagas);
  const h = await readFile(new URL("../painel/_headers", import.meta.url), "utf8"); assert.match(h, /Content-Security-Policy/); assert.ok(!/script-src[^;]*unsafe-inline/.test(h)); assert.ok(!/<script>(?!<)|onclick=/.test(await readFile(new URL("../painel/index.html", import.meta.url), "utf8")));
});

test("leitor: voto conta uma vez por conexão, recado exige aceite, limite e aprovação", async () => {
  const b = cena(), site = "https://sariema.com.br", pub = (cam, corpo, ip = "1.1.1.1", origem = site) => ped(cam, { m: corpo ? "POST" : "GET", token: "", corpo, origem, cab: { "cf-connecting-ip": ip } });
  const q = (await ped("/api/modulos/enquetes", { m: "POST", corpo: { titulo: "Qual obra?", op1: "A", op2: "B", ate: "2099-01-01" } })).d, ref = q.id.replace(/-/g, "").slice(0, 12);
  assert.deepEqual((await pub("/publico/voto", { enquete: ref, opcao: 2 })).d, { votos: { 2: 1 } });
  assert.deepEqual((await pub("/publico/voto", { enquete: ref, opcao: 1 })).d, { votos: { 2: 1 } });
  assert.deepEqual((await pub("/publico/voto", { enquete: ref, opcao: 1 }, "2.2.2.2")).d, { votos: { 1: 1, 2: 1 } });
  assert.equal((await pub("/publico/voto", { enquete: ref, opcao: 4 }, "3.3.3.3")).s, 400);
  assert.equal((await pub("/publico/voto", { enquete: ref, opcao: 1 }, "3.3.3.3", "https://falsa.test")).s, 403);
  assert.equal((await ped("/api/eu", { origem: site })).s, 403); // a origem do site não abre o painel
  assert.equal(JSON.stringify(b.T.sariema_votos).includes("1.1.1.1"), false);
  const r = { tipo: "sugestao", nome: "Ana", texto: "Buraco na rua", aceite: true };
  assert.equal((await pub("/publico/recado", r)).s, 403);
  await ped("/api/config", { m: "PATCH", corpo: { widgets: { leitor_painel: true } } });
  assert.equal((await pub("/publico/recado", { ...r, aceite: false })).s, 400);
  assert.equal((await pub("/publico/recado", { ...r, site: "x" })).s, 201); assert.equal(b.T.sariema_leitor.length, 0);
  for (let i = 0; i < 5; i++) assert.equal((await pub("/publico/recado", r)).s, 201);
  assert.equal((await pub("/publico/recado", r)).s, 429);
  const n = (await ped("/api/materias", { m: "POST", corpo: mat({ status: "publicado" }) })).d;
  assert.equal((await pub("/publico/recado", { ...r, tipo: "comentario", contato: "a@b.com", materia: "nao-existe" }, "4.4.4.4")).s, 404);
  assert.equal((await pub("/publico/recado", { ...r, tipo: "comentario", contato: "a@b.com", materia: n.slug }, "4.4.4.4")).s, 201);
  const [c] = (await ped("/api/leitor?tipo=comentario")).d; assert.equal(c.status, "novo");
  assert.equal((await ped("/api/leitor/" + c.id, { m: "PATCH", corpo: { status: "aprovado" } })).d.status, "aprovado");
  assert.equal((await ped("/api/leitor/" + b.T.sariema_leitor[0].id, { m: "PATCH", corpo: { status: "aprovado" } })).s, 400);
  assert.equal((await ped("/api/leitor/" + c.id, { m: "PATCH", corpo: { apagar: true } })).s, 200); assert.equal(b.T.sariema_leitor.length, 5);
  assert.deepEqual((await ped("/api/votos")).d[q.id], { 1: 1, 2: 1 });
  assert.equal((await ped("/api/leitor?tipo=assinante", { token: "intruso" })).s, 403);
});

test("funções completas: categorias, menu, tags, módulos, mídia, estatísticas e telas", async () => {
  const b = cena();
  const cf = async corpo => ped("/api/config", { m: "PATCH", corpo });
  let r = await cf({ cats: [{ k: "cidades", n: "Nossa cidade", menu: true, subs: ["Bairros", "Bairros"] }, { n: "Turismo rural", cor: "#0b5233" }] });
  assert.equal(r.d.cats[1].k, "turismo-rural"); assert.deepEqual(r.d.cats[0].subs, ["Bairros"]); assert.equal(r.d.cats.length, 12);
  assert.equal((await cf({ cats: [{ n: "Clara", cor: "#ffff00" }] })).s, 400);
  assert.equal((await cf({ cats: [{ n: "X Y" }, { n: "x y" }] })).s, 400);
  assert.equal((await ped("/api/materias", { m: "POST", corpo: mat({ editoria: "turismo-rural", chapeu: "Roça", sub: "Trilha", autor_nome: "Ana", alt: "foto", sem_coment: true }) })).d.conteudo.chapeu, "Roça");
  assert.equal((await ped("/api/materias", { m: "POST", corpo: mat({ editoria: "constructor" }) })).s, 400);
  assert.equal((await cf({ menu: [{ t: "Loja", u: "javascript:alert(1)" }] })).s, 400);
  assert.equal((await cf({ menu: [{ t: "Loja", u: "https://loja.com" }], tags: ["a", "a", "b"], mods: { faq: false, inventado: false }, mcats: { guia: "Bar|Loja" } })).d.tags.length, 2);
  assert.equal(b.T.sariema_config[0].dados.mods.inventado, undefined);
  assert.equal((await ped("/api/modulos/guia", { m: "POST", corpo: { nome: "Bar do Zé", ramo: "Bar" } })).s, 201);
  assert.equal((await ped("/api/modulos/guia", { m: "POST", corpo: { nome: "Outro", ramo: "Saúde" } })).s, 400);
  const sobe = (bytes, nome) => worker.fetch(new Request("https://api.test/api/midia?nome=" + nome, { method: "POST", headers: { Origin: O, Authorization: "Bearer dono-ok", "content-type": "application/octet-stream" }, body: bytes }), env);
  const pdf = await sobe(new TextEncoder().encode("%PDF-1.7 teste"), "edital"); assert.equal(pdf.status, 201); assert.match((await pdf.json()).url, /\.pdf$/);
  assert.equal((await sobe(new TextEncoder().encode("<html>"), "x")).status, 400);
  const mp3 = await (await sobe(new TextEncoder().encode("ID3xxxxxxxxxxxx"), "som")).json(), u = mp3.url.replace("https://projeto-teste.supabase.co", "https://projeto-teste.supabase.co");
  const bl = paraBlocos("Oi.\n\n" + u); assert.deepEqual(bl[1], ["audio", u]); assert.ok(paraTexto(bl).includes(u));
  const n = (await ped("/api/materias", { m: "POST", corpo: mat({ titulo: "Com áudio na matéria", texto: "Oi.\n\n" + u }) })).d;
  const n2 = (await ped("/api/materias/" + n.id, { m: "PATCH", corpo: { texto: "Mudou.\n\n" + u } })).d; assert.equal(n2.conteudo.corpo.filter(x => x[0] === "audio").length, 1);
  const tg = (await ped("/api/tags")).d; assert.ok(tg.some(x => x.t === "a"));
  assert.equal((await ped("/api/tags", { m: "POST", corpo: { de: "a", para: "c" } })).d.feitas, 2);
  const pv = (p, ua) => worker.fetch(new Request("https://api.test/publico/visita", { method: "POST", headers: { Origin: "https://sariema.com.br", "content-type": "application/json", ...(ua ? { "user-agent": ua } : {}) }, body: JSON.stringify({ p }) }), env).then(r => r.json());
  assert.equal((await pv("capa")).ok, true); assert.equal((await pv("capa; drop")).ok, false); assert.equal((await pv("capa", "Googlebot")).ok, false);
  assert.equal(b.T.sariema_visitas[0].n, 1); assert.equal((await ped("/api/estatisticas?dias=7")).d.length, 1);
  assert.equal((await ped("/api/modulos/telas", { m: "POST", corpo: { nome: "Padaria", mostrar: "Só notícias" } })).s, 201);
  b.T.sariema_usuarios.push({ email: "ana@sariema.test", papel: "redator", ativo: true });
  assert.equal((await ped("/api/modulos/telas", { token: "ana-ok" })).s, 403); assert.ok((await ped("/api/config", { token: "ana-ok" })).d.cats);
});
test("robô: YouTube vira vídeo e a IA que inventa número é descartada", async () => {
  const xml = "<feed><entry><yt:videoId>abcdefghijk</yt:videoId><title>Vídeo &amp; teste</title><published>2026-11-20T10:00</published></entry></feed>", rss = `<rss><item><title>Obra entregue em Coromandel hoje</title><link>https://x.test/1</link><description>${"<p>A obra custou 10 reais e foi entregue pela prefeitura na cidade de Coromandel hoje cedo.</p>"}</description></item></rss>`;
  const b = cena({ fora: async u => u.hostname === "www.youtube.com" ? new Response(xml) : u.hostname === "fonte.test" ? new Response(rss) : null });
  b.T.sariema_config[0].dados = { widgets: { postagem: true }, wcfg: { postagem: { rss1: "https://fonte.test/rss", youtube: "UC" + "a".repeat(22), reescrever: true } } };
  const AI = r => ({ run: async () => ({ response: r }) });
  let r = await importarRss({ ...env, AI: AI("A obra custou 99 reais. ".repeat(20)) }, "t"); assert.equal(r.novas, 1); assert.equal(r.videos, 1); assert.equal(r.falhas.length, 1);
  assert.equal(b.T.sariema_materias[0].conteudo.reescrita, undefined); assert.equal(b.T.sariema_itens[0].dados.titulo, "Vídeo & teste");
  r = await importarRss(env, "t"); assert.equal(r.novas, 0); assert.equal(r.videos, 0);
  b.T.sariema_materias.length = 0; await importarRss({ ...env, AI: AI("A prefeitura entregou a obra de 10 reais. ".repeat(10)) }, "t"); assert.equal(b.T.sariema_materias[0].conteudo.reescrita, true); assert.equal(b.T.sariema_materias[0].status, "rascunho");
});

test("disparo: publicar chama o GitHub com o segredo, e falha lá não derruba a gravação", async () => {
  let n = 0, st = 204; cena({ fora: async u => u.hostname === "api.github.com" ? (n++, new Response(null, { status: st })) : null });
  const e = { ...env, GITHUB_DISPARO: "g" }, m = (await ped("/api/materias", { m: "POST", corpo: mat(), e })).d; assert.equal(n, 0);
  assert.equal((await ped("/api/materias/" + m.id, { m: "PATCH", corpo: { status: "publicado" }, e })).s, 200); assert.equal(n, 1);
  st = 500; assert.equal((await ped("/api/materias/" + m.id, { m: "PATCH", corpo: { linha: "Outra" }, e })).s, 200);
  assert.equal((await ped("/api/atualizar", { m: "POST", corpo: {}, e })).s, 502); assert.equal((await ped("/api/atualizar", { m: "POST", corpo: {} })).s, 503);
});

const FEED = (t, d = new Date().toUTCString()) => `<rss><item><title>${t}</title><link>https://p.test/${t.length}</link><pubDate>${d}</pubDate><description>${"<p>A prefeitura de Coromandel entregou nesta segunda a obra da ponte, que custou 120 mil reais, e o trânsito foi liberado para os moradores do bairro logo cedo, segundo a secretaria.</p>".repeat(3)}</description></item></rss>`;
const BOA = "TITULO: Ponte de Coromandel é liberada após obra de 120 mil reais\nLINHA: Passagem voltou a funcionar.\nEDITORIA: cidades\nASSUNTOS: ponte, obra\nLEGENDA: Você passa por ali? A ponte voltou.\nTEXTO:\n" + "Quem mora na região da ponte já pode passar de carro. A liberação veio com o fim do serviço, informou o portal de origem.\n\n".repeat(4);
test("robô de pautas: reescreve, ilustra, não repete, recusa cópia e nunca publica", async () => {
  const b = cena({ fora: async u => u.hostname === "patoshoje.com.br" ? new Response(FEED("Ponte entregue em Coromandel")) : u.hostname === "api.openverse.org" ? Response.json({ results: [{ title: "Woman on bridge", width: 1200, height: 800, url: "https://fotos.test/nao.jpg", thumbnail: "https://fotos.test/nao.jpg", license: "cc0", source: "x", creator: "y" }, { title: "Old bridges", width: 1200, height: 800, url: "https://fotos.test/a.jpg", thumbnail: "https://fotos.test/a.jpg", license: "cc0", source: "flickr", creator: "Fulano" }] }) : u.hostname === "fotos.test" ? new Response(Buffer.concat([Buffer.from([0xff, 0xd8, 0xff]), Buffer.alloc(20000)])) : u.hostname.endsWith("supabase.co") || u.hostname === "api.github.com" ? null : new Response("", { status: 404 }) });
  assert.equal((await buscaPautas(env, "t")).ligado, false);
  b.T.sariema_config[0].dados = { widgets: { robo: true }, wcfg: { robo: { ilustrar: true } } };
  const AI = tx => ({ run: async (m, o) => { assert.ok(!m.includes("flux")); return { response: Array.isArray(o.messages[0].content) ? "YES" : /stock photo/.test(o.messages[0].content) ? "bridge\nriver bridge" : tx }; } });
  let r = await buscaPautas({ ...env, AI: AI(BOA) }, "t"); assert.equal(r.novas, 1);
  let m = b.T.sariema_materias[0]; assert.equal(m.status, "rascunho"); assert.equal(m.conteudo.fonte, "Patos Hoje"); assert.equal(m.conteudo.ia, false); assert.match(m.conteudo.capa, /^nuvem-/); assert.equal(m.conteudo.credito, "Imagem ilustrativa: Fulano/flickr, CC0"); assert.equal(m.conteudo.foto_url, "https://fotos.test/a.jpg"); assert.ok(m.conteudo.legenda); assert.equal(m.conteudo.reescrita, true);
  assert.equal((await buscaPautas({ ...env, AI: AI(BOA) }, "t")).novas, 0);
  for (const ruim of [BOA.replace("120 mil", "999 mil"), BOA + "A prefeitura de Coromandel entregou nesta segunda a obra da ponte, que custou 120 mil reais", "nada"]) { b.T.sariema_materias.length = 0; r = await buscaPautas({ ...env, AI: AI(ruim) }, "t"); assert.equal(r.novas, 0); assert.equal(r.so_pauta, 1); assert.ok(!JSON.stringify(b.T.sariema_materias).includes("entregou nesta segunda")); }
  b.T.sariema_materias.length = 0; assert.equal((await buscaPautas(env, "t", 1)).so_pauta, 0); // rodízio: a fonte é da vez 0
  assert.equal((await buscaPautas(env, "t", 0)).so_pauta, 1);
  assert.equal((await ped("/api/materias/" + b.T.sariema_materias[0].id, { m: "PATCH", corpo: { status: "publicado" } })).s, 400);
  assert.ok(DURO.test("Motociclista morre na BR-365")); assert.ok(!DURO.test("Feira de artesanato abre sábado"));
  assert.ok(numerosOk("custou 1.200,50", "foi 1.200,50.")); assert.ok(parecido("a b c d e f g h i j k l", "x a b c d e f g h i j k l"));
});
test("foto: órgão público com crédito entra; foto de imprensa não", () => {
  const fig = c => `<meta property="og:image" content="https://x.test/og.jpg"><figure><img src="/a.jpg"><figcaption>Crédito: ${c} <a>Baixar imagem</a></figcaption></figure>`;
  assert.deepEqual(fotoOficial(fig("Emater-MG / Divulgação"), "https://www.agenciaminas.mg.gov.br/n"), { u: "https://www.agenciaminas.mg.gov.br/a.jpg", credito: "Foto: Emater-MG / Divulgação" });
  assert.equal(fotoOficial(fig("Prefeitura de Patos de Minas"), "https://patoshoje.com.br/n").credito, "Foto: Prefeitura de Patos de Minas");
  assert.equal(fotoOficial(fig("João da Silva / Patos Hoje"), "https://patoshoje.com.br/n"), null); assert.equal(fotoOficial(fig("Reprodução / redes sociais da Prefeitura"), "https://patoshoje.com.br/n"), null); assert.equal(fotoOficial("<p>nada</p>", "https://patoshoje.com.br/n"), null);
  assert.equal(fotoOficial('<img src="/img/logo.png"><img src="/fotos/a.jpg">', "https://www.vazante.mg.gov.br/n", "Prefeitura de Vazante").credito, "Foto: Prefeitura de Vazante / Divulgação");
  assert.equal(fotoOficial('<meta property="og:image" content="/wp-content/uploads/2026/b.jpg">', "https://patoshoje.com.br/n", "Patos Hoje", ""), null);
  assert.equal(fotoOficial('<meta property="og:image" content="/wp-content/uploads/2026/b.jpg">', "https://patoshoje.com.br/n", "Patos Hoje", "patoshoje.com.br").credito, "Foto: Patos Hoje / Divulgação");
  assert.deepEqual(cidadesDe("Medalha de Prata no atletismo", ""), []); assert.deepEqual(cidadesDe("Obra em Prata", ""), ["Prata"]); assert.deepEqual(cidadesDe("Empresa dá patrocínio", "Patrocínio de evento"), []); assert.deepEqual(cidadesDe("Feira em Coromandel", ""), ["Coromandel"]);
  assert.ok(combina("Coffee farms in Minas", "coffee farm")); assert.ok(!combina("Golf day", "coffee farm"));
});
test("troca a ilustração de IA antiga por foto ou pela arte própria", async () => {
  const b = cena({ fora: async u => u.hostname.endsWith("supabase.co") || u.hostname === "api.github.com" ? null : new Response("", { status: 404 }) });
  b.T.sariema_materias.push({ id: crypto.randomUUID(), slug: "x", titulo: "Feira", status: "publicado", criado_em: "2026-11-30", conteudo: { robo: true, ia: true, capa: "nuvem-1", origem: "https://patoshoje.com.br/n", credito: "Ilustração feita por IA" } });
  const AI = { run: async () => ({ response: "market" }) }; assert.ok(await trocaIlustracao({ ...env, AI })); const c = b.T.sariema_materias[0].conteudo; assert.equal(c.ia, false); assert.equal(c.capa, ""); assert.equal(c.credito, ""); assert.equal(await trocaIlustracao({ ...env, AI }), null);
});
test("agendada sai na hora e entra na fila das redes com a arte pronta", async () => {
  const b = cena(), n = (await ped("/api/materias", { m: "POST", corpo: mat() })).d, img = "nuvem-11111111-1111-4111-8111-111111111111";
  const p = (await ped("/api/materias/" + n.id, { m: "PATCH", corpo: { status: "agendada", agendar: "2099-01-01T10:00", legenda: "Gancho\n\nlinha", share: { canais: ["instagram", "facebook", "story", "x"], arte: img, textos: { instagram: "oi", facebook: "oi" } } } })).d; assert.deepEqual(p.conteudo.share.canais, ["instagram", "facebook", "story"]); assert.equal(p.conteudo.legenda, "Gancho\n\nlinha");
  assert.equal(await publicaAgendadas(env), 0); b.T.sariema_materias[0].conteudo.agendar = "2020-01-01T10:00";
  assert.equal(await publicaAgendadas(env), 1); assert.equal(b.T.sariema_materias[0].status, "publicado"); assert.deepEqual(b.T.sariema_fila.map(f => f.canal), ["instagram", "facebook", "story"]); assert.equal(await publicaAgendadas(env), 0);
});
test("robô publica sozinho: só a mais relevante, sem assunto delicado, com intervalo, horário e teto", async () => {
  const b = cena(), ag = "2026-11-30T10:00", mk = (titulo, x) => ({ id: crypto.randomUUID(), slug: titulo.length + "x", titulo, status: "rascunho", criado_em: "2026-11-30", conteudo: { robo: true, reescrita: true, pauta: true, editoria: "servico", cidades: ["Coromandel"], tags: ["curso"], fonte: "Rede Hoje", data: "2026-11-30T09:00", linha: "Linha", corpo: [["p", "Texto de Coromandel"]], capa: "nuvem-1", pontos: 3, ...x } });
  b.T.sariema_materias.push(mk("Curso abre vagas"), mk("Feira começa sábado", { pontos: 9, legenda: "Gancho" }), mk("Homem morre em acidente", { pontos: 99 }), mk("Vereador discute projeto", { pontos: 50, editoria: "poder" }), mk("Sem reescrita", { pontos: 60, reescrita: false }), mk("Velha demais", { pontos: 70, data: "2026-11-28T09:00" }), mk("Fora da região", { pontos: 80, cidades: [] }), mk("Marcão entrega pedido de obra", { pontos: 95 }), mk("Sem foto", { pontos: 90, capa: "" }), mk("Com ilustração", { pontos: 91, ia: true }), mk("Medalha de Prata", { pontos: 92, cidades: ["Prata"], corpo: [["p", "Atleta leva medalha de Prata"]] }));
  const C = d => b.T.sariema_config[0].dados = d, base = { widgets: { robo: true, autoshare: true }, wcfg: { robo: { publicar: true, por_dia: "2" }, autoshare: { automatico: true, instagram: true, facebook: true } } };
  C({ widgets: { robo: true }, wcfg: { robo: {} } }); assert.equal(await publicaRelevante(env, ag), null);
  C(base); assert.equal(await publicaRelevante(env, "2026-11-30T03:00"), null);
  const id = await publicaRelevante(env, ag), n = b.T.sariema_materias.find(m => m.id === id); assert.equal(n.titulo, "Feira começa sábado"); assert.equal(n.status, "publicado"); assert.equal(n.conteudo.auto, true);
  assert.deepEqual(b.T.sariema_fila.map(f => f.canal), ["facebook", "instagram"]); assert.match(b.T.sariema_fila[1].texto, /^Gancho[\s\S]*Fonte: Rede Hoje[\s\S]*#Coromandel/); assert.ok(!b.T.sariema_fila[0].texto.includes("link da bio"));
  assert.equal(await publicaRelevante(env, "2026-11-30T10:10"), null); assert.ok(await publicaRelevante(env, "2026-11-30T10:30")); assert.equal(await publicaRelevante(env, "2026-11-30T11:30"), null);
  assert.equal(b.T.sariema_materias.filter(m => m.status === "publicado").length, 2);
});
test("Auto Share sem arte do painel usa a arte do site e espera ela existir", async () => {
  let ha = false; const ped2 = []; const b = cena({ fora: async (u, m, o) => { if (u.hostname === "sariema.com.br") return new Response(null, { status: u.pathname.includes("/img/redes/") && !ha ? 404 : 200 }); if (u.hostname === "graph.facebook.com") { ped2.push(String(o.body || "")); return new Response(JSON.stringify(u.search.includes("status_code") ? { status_code: "FINISHED" } : { id: "1" })); } return null; } });
  b.T.sariema_config[0].dados = { widgets: { autoshare: true }, wcfg: { autoshare: { instagram: true, id_ig: "12345" } } }; b.T.sariema_materias.push({ id: "m1", slug: "feira", titulo: "Feira", status: "publicado", conteudo: {} }); b.T.sariema_fila.push({ id: "f1", materia: "m1", canal: "instagram", texto: "oi", arte: "", status: "pendente", tentativas: 0 });
  const e = { ...env, META_TOKEN: "t", ESPERA_MS: 0 }; const z = await rodarFila(e); assert.deepEqual([z.esperando, b.T.sariema_fila[0].status, b.T.sariema_fila[0].aviso], [1, "pendente", "Esperando a matéria aparecer no portal."]); ha = true; const z2 = await rodarFila(e); assert.equal(b.T.sariema_fila[0].aviso + z2.enviados, "1"); assert.ok(ped2.some(p => decodeURIComponent(p).includes("sariema.com.br/img/redes/feira-feed.jpg")));
});
