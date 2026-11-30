// Supabase de mentira, em memória, para testar a API e o painel sem tocar em nada de verdade.
import { randomUUID } from "node:crypto";
export function criar({ falha, fora } = {}) {
  const T = { sariema_materias: [], sariema_anuncios: [], sariema_config: [{ id: 1, dados: {} }], sariema_itens: [], sariema_arquivos: [], sariema_usuarios: [], sariema_historico: [], sariema_fila: [], sariema_leitor: [], sariema_votos: [], sariema_visitas: [] }, arq = new Map(), chamadas = [];
  const U = { "dono-ok": { id: "u-dono", email: "Dono@Sariema.test", email_confirmed_at: "2026-01-01" }, "ana-ok": { id: "u-ana", email: "ana@sariema.test", email_confirmed_at: "2026-01-01" }, "nao-conf": { id: "u-x", email: "dono@sariema.test" }, intruso: { id: "u-i", email: "intruso@x.test", email_confirmed_at: "2026-01-01" } };
  const J = (d, s = 200) => new Response(JSON.stringify(d), { status: s });
  const rest = (u, m, corpo, prefer) => {
    if (u.pathname.endsWith("/rpc/sariema_visita")) { const d = new Date().toISOString().slice(0, 10), x = T.sariema_visitas.find(v => v.dia === d && v.pagina === corpo.p); if (x) x.n++; else T.sariema_visitas.push({ dia: d, pagina: corpo.p, n: 1, ultimo: new Date().toISOString() }); return J({}); }
    const t = u.pathname.split("/").pop(), L = T[t]; if (!L) return J({ code: "PGRST205" }, 404);
    const q = [...u.searchParams], filtro = x => q.every(([k, v]) => ["select", "order", "limit", "offset", "on_conflict"].includes(k) || (v.startsWith("eq.") ? String(x[k]) === v.slice(3) : v.startsWith("neq.") ? String(x[k]) !== v.slice(4) : v === "is.true" ? x[k] !== false : v.startsWith("in.(") ? v.slice(4, -1).split(",").includes(x[k]) : true));
    if (m === "GET") { let r = L.filter(filtro); const o = Number(u.searchParams.get("offset")) || 0, l = Number(u.searchParams.get("limit")) || 1000; const ord = (u.searchParams.get("order") || "").split("."); if (ord[0]) r = [...r].sort((a, b) => String(a[ord[0]]).localeCompare(String(b[ord[0]])) * (ord[1] === "desc" ? -1 : 1)); r = r.slice(o, o + l).map(x => { const y = { ...x }; for (const s of (u.searchParams.get("select") || "").split(",")) { const z = s.match(/^(\w+):conteudo->>?(\w+)$/); if (z) y[z[1]] = x.conteudo?.[z[2]] ?? null; } return y; }); return J(r); }
    if (m === "POST") { const out = []; for (const c of Array.isArray(corpo) ? corpo : [corpo]) { const uni = { sariema_materias: ["slug"], sariema_usuarios: ["email"], sariema_config: ["id"], sariema_fila: ["materia", "canal"], sariema_votos: ["enquete", "quem"] }[t], ja = uni && L.find(x => uni.every(q => x[q] === c[q])); if (ja) { if (/merge/.test(prefer)) { Object.assign(ja, c); out.push(ja); continue; } if (/ignore/.test(prefer)) continue; return J({ code: "23505" }, 409); } const n = { id: c.id ?? randomUUID(), ativo: true, ...(t === "sariema_leitor" ? { status: "novo" } : {}), ...(t === "sariema_fila" ? { status: "pendente", tentativas: 0, aviso: "" } : {}), criado_em: new Date().toISOString(), atualizado_em: new Date().toISOString(), quando: new Date().toISOString(), ...c }; L.push(n); out.push(n); } return J(out, 201); }
    if (m === "PATCH") { const r = L.filter(filtro); r.forEach(x => Object.assign(x, corpo)); return J(r); }
    if (m === "DELETE") { const r = L.filter(filtro); T[t] = L.filter(x => !r.includes(x)); return J(r); }
    return J({}, 405);
  };
  const fetchFalso = async (url, o = {}) => {
    const u = new URL(url), m = o.method || "GET", h = o.headers || {}; chamadas.push([m, u.pathname, h]);
    if (falha && falha(u, m)) return J({ message: "segredo interno do banco" }, 500);
    if (fora) { const r = await fora(u, m, o); if (r) return r; }
    if (u.pathname === "/auth/v1/user" && m === "GET") { const x = U[(h.authorization || "").replace("Bearer ", "")]; return x ? J(x) : J({}, 401); }
    if (u.pathname.startsWith("/auth/v1/")) { const b = JSON.parse(o.body || "{}"); if (u.pathname.endsWith("/token")) { if (u.searchParams.get("grant_type") === "refresh_token" || (b.email === "dono@sariema.test" && b.password === "senha-de-teste")) return J({ access_token: "dono-ok", refresh_token: "r", expires_in: 3600 }); return J({ msg: "x" }, 400); } return J({}); }
    if (u.pathname.startsWith("/rest/v1/")) return rest(u, m, o.body ? JSON.parse(o.body) : undefined, h.prefer || "");
    if (u.pathname.startsWith("/storage/v1/object/public/")) { const a = arq.get(u.pathname.split("/").pop()); return a ? new Response(a) : J({}, 404); }
    if (u.pathname.startsWith("/storage/v1/object/") && m === "POST") { arq.set(u.pathname.split("/").pop(), o.body); return J({}); }
    return J({}, 404);
  };
  return { T, arq, chamadas, fetch: fetchFalso };
}
