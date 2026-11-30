// Ensaio no navegador, sem nuvem:  node cloud/tests/servidor_local.mjs   e abra http://localhost:8790
import http from "node:http";
import { readFile, writeFile, mkdir } from "node:fs/promises";
import { criar } from "./falso.mjs";
const B = criar(), W = "http://localhost:8790", base = new URL("../", import.meta.url);
const { default: worker } = await import("data:text/javascript;base64," + Buffer.from(await readFile(new URL("worker.js", base))).toString("base64"));
const env = { ALLOWED_ORIGIN: W, SUPABASE_URL: W + "/sb", SUPABASE_ANON_KEY: "anon", SUPABASE_SERVICE_ROLE_KEY: "s", ADMIN_EMAIL: "dono@sariema.test", AI: { run: async () => ({ response: "Título sugerido um\nTítulo sugerido dois" }) } };
const tira = u => String(u).replace(W + "/sb", "https://x");
globalThis.fetch = (u, o) => B.fetch(tira(u), o);
try { for (const n of JSON.parse(await readFile(new URL("../dados/noticias.json", base), "utf8"))) B.T.sariema_materias.push({ id: crypto.randomUUID(), slug: n.slug, titulo: n.titulo, status: n.status || "publicado", conteudo: n, criado_em: n.data, atualizado_em: new Date().toISOString() }); } catch {}
const TP = { html: "text/html; charset=utf-8", js: "text/javascript", css: "text/css", woff2: "font/woff2", svg: "image/svg+xml" };
const csp = (await readFile(new URL("painel/_headers", base), "utf8")).match(/Content-Security-Policy: (.*)/)[1].replaceAll("https://sariema-noticias-api.portalsariema.workers.dev", W).replaceAll("https://fxhweyshnyzozubbtglu.supabase.co", W);
http.createServer(async (q, s) => {
  const pd = []; for await (const c of q) pd.push(c); const corpo = Buffer.concat(pd), H = { ...q.headers };
  const manda = async r => { const h = Object.fromEntries(r.headers); s.writeHead(r.status, h); s.end(Buffer.from(await r.arrayBuffer())); };
  if (q.url.startsWith("/sb/")) return manda(await B.fetch("https://x" + q.url.slice(3), { method: q.method, headers: H, body: corpo.length ? corpo.toString() : undefined }));
  if (/^\/(api\/|health|entrada)/.test(q.url)) { if (!H.origin) H.origin = W; return manda(await worker.fetch(new Request(W + q.url, { method: q.method, headers: H, body: corpo.length ? corpo : undefined }), env)); }
  if (q.url === "/estado-de-teste") { s.writeHead(200, { "content-type": "application/json" }); return s.end(JSON.stringify(Object.fromEntries(Object.entries(B.T).map(([k, v]) => [k, v.length])))); }
  let f = q.url.split("?")[0]; f = f === "/" ? "index.html" : f.slice(1);
  try { if (f.includes("..")) throw 0; let c = await readFile(new URL("painel/" + f, base)); if (f === "config.js") c = `window.API="${W}";window.PORTAL="https://portalsariema.github.io/sariema-noticias";`; s.writeHead(200, { "content-type": TP[f.split(".").pop()] || "application/octet-stream", "content-security-policy": csp, "cache-control": "no-store" }); s.end(c); } catch { s.writeHead(404); s.end(); }
}).listen(8790, "127.0.0.1", () => console.log("ensaio em " + W + "  (dono@sariema.test / senha-de-teste)"));
