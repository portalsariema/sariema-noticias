import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { criar } from "./falso.mjs";

const fonte = await readFile(new URL("../worker.js", import.meta.url), "utf8");
const { default: worker, paraBlocos, paraTexto } = await import("data:text/javascript;base64," + Buffer.from(fonte).toString("base64"));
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
  for (const x of [{ lema: "" }, { facebook: "http://x" }, { whatsapp_mostra: "12" }, { cores: { mata: "#eeeeee" } }, { cores: { mata: "red" } }, { logo: "z" }, { widgets: { radio: true } }, {}]) assert.equal((await C(x)).s, 400, JSON.stringify(x));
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
test("painel e Worker sem segredo e com as mesmas definições", async () => {
  for (const f of ["../painel/painel.js", "../painel/index.html", "../painel/config.js", "../painel/definicoes.js", "../painel/_headers", "../worker.js", "../wrangler.toml"]) { const t = await readFile(new URL(f, import.meta.url), "utf8"); assert.ok(!/eyJ[A-Za-z0-9_-]{20,}\.|sb_secret_|github_pat_|sk-ant-/.test(t), f); assert.ok(f.includes("worker") || f.includes("toml") || !/SERVICE_ROLE/.test(t), f); }
  const d = JSON.parse((await readFile(new URL("../painel/definicoes.js", import.meta.url), "utf8")).replace(/^[\s\S]*?window\.DEF = /, "").replace(/;\s*$/, "")), w = JSON.parse(fonte.match(/\/\*DEF\*\/([\s\S]*?)\/\*FIM\*\//)[1]); assert.deepEqual(w.modulos, d.modulos); assert.deepEqual(w.vagas, d.vagas);
  const h = await readFile(new URL("../painel/_headers", import.meta.url), "utf8"); assert.match(h, /Content-Security-Policy/); assert.ok(!/script-src[^;]*unsafe-inline/.test(h)); assert.ok(!/<script>(?!<)|onclick=/.test(await readFile(new URL("../painel/index.html", import.meta.url), "utf8")));
});
