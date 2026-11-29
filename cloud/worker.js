// Sariema Notícias — API privada.
// Segredos obrigatórios: SUPABASE_URL, SUPABASE_ANON_KEY,
// SUPABASE_SERVICE_ROLE_KEY, ALLOWED_ORIGIN e ADMIN_EMAIL.
// A chave service_role nunca pode ir para o navegador.
const json = (data, status = 200, origin = "") => new Response(JSON.stringify(data), {
  status,
  headers: {
    "content-type": "application/json; charset=utf-8",
    "cache-control": "no-store",
    "x-content-type-options": "nosniff",
    "access-control-allow-origin": origin,
    "access-control-allow-headers": "authorization, content-type",
    "access-control-allow-methods": "GET, POST, PATCH, OPTIONS",
    "vary": "Origin"
  }
});

export default {
  async fetch(request, env) {
    const origin = request.headers.get("Origin") || "";
    if (!env.ALLOWED_ORIGIN || origin !== env.ALLOWED_ORIGIN)
      return json({ error: "Origem não autorizada." }, 403);

    if (request.method === "OPTIONS") return new Response(null, {
      status: 204,
      headers: {
        "access-control-allow-origin": origin,
        "access-control-allow-headers": "authorization, content-type",
        "access-control-allow-methods": "GET, POST, PATCH, OPTIONS",
        "access-control-max-age": "86400",
        "vary": "Origin"
      }
    });

    if (!["GET", "POST", "PATCH"].includes(request.method))
      return json({ error: "Método não permitido." }, 405, origin);

    const url = new URL(request.url);
    if (url.pathname === "/health" && request.method === "GET")
      return json({ ok: true, service: "sariema-api" }, 200, origin);

    if (!env.SUPABASE_URL || !env.SUPABASE_ANON_KEY ||
        !env.SUPABASE_SERVICE_ROLE_KEY || !env.ADMIN_EMAIL)
      return json({ error: "API ainda não configurada pelo administrador." }, 503, origin);

    const token = (request.headers.get("Authorization") || "").replace(/^Bearer\s+/i, "");
    if (!token) return json({ error: "Entre no painel." }, 401, origin);

    try {
      const auth = await fetch(env.SUPABASE_URL.replace(/\/$/, "") + "/auth/v1/user", {
        headers: { apikey: env.SUPABASE_ANON_KEY, authorization: "Bearer " + token }
      });
      if (!auth.ok) return json({ error: "Sessão inválida ou expirada." }, 401, origin);
      const user = await auth.json();
      const email = String(user?.email || "").trim().toLowerCase();
      if (!user?.id || !email || email !== String(env.ADMIN_EMAIL).trim().toLowerCase())
        return json({ error: "Este usuário não está autorizado a administrar o portal." }, 403, origin);

      const base = env.SUPABASE_URL.replace(/\/$/, "") + "/rest/v1/sariema_materias";
      const key = env.SUPABASE_SERVICE_ROLE_KEY;
      const headers = {
        apikey: key,
        authorization: "Bearer " + key,
        "content-type": "application/json",
        prefer: "return=representation"
      };

      if (url.pathname === "/api/materias" && request.method === "GET") {
        const r = await fetch(base + "?select=id,slug,titulo,status,conteudo,criado_em,atualizado_em&order=atualizado_em.desc&limit=200", { headers });
        const data = await r.json();
        return json(data, r.status, origin);
      }

      if (url.pathname === "/api/materias" && request.method === "POST") {
        const body = await request.json();
        const slug = String(body?.slug || "").trim().toLowerCase();
        const titulo = String(body?.titulo || "").trim();
        if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug) || slug.length > 180)
          return json({ error: "Endereço curto inválido. Use letras sem acento, números e hífens." }, 400, origin);
        if (!titulo || titulo.length > 180)
          return json({ error: "O título deve ter entre 1 e 180 caracteres." }, 400, origin);
        const status = ["rascunho", "publicado", "agendada"].includes(body.status) ? body.status : "rascunho";
        const conteudo = body.conteudo && typeof body.conteudo === "object" && !Array.isArray(body.conteudo) ? body.conteudo : {};
        const r = await fetch(base, {
          method: "POST", headers,
          body: JSON.stringify({ slug, titulo, status, conteudo })
        });
        const data = await r.json();
        return json(data, r.status, origin);
      }

      const match = url.pathname.match(/^\/api\/materias\/([0-9a-f-]{36})$/i);
      if (match && request.method === "PATCH") {
        const body = await request.json();
        const update = {};
        if (typeof body.titulo === "string" && body.titulo.trim() && body.titulo.length <= 180)
          update.titulo = body.titulo.trim();
        if (typeof body.conteudo === "object" && body.conteudo && !Array.isArray(body.conteudo))
          update.conteudo = body.conteudo;
        if (["rascunho", "publicado", "agendada", "lixeira"].includes(body.status))
          update.status = body.status;
        if (!Object.keys(update).length)
          return json({ error: "Nenhum campo válido para atualizar." }, 400, origin);
        update.atualizado_em = new Date().toISOString();
        const r = await fetch(base + "?id=eq." + match[1], {
          method: "PATCH", headers, body: JSON.stringify(update)
        });
        const data = await r.json();
        return json(data, r.status, origin);
      }

      return json({ error: "Rota não encontrada." }, 404, origin);
    } catch {
      return json({ error: "Falha ao acessar o armazenamento. Nenhuma confirmação foi emitida." }, 502, origin);
    }
  }
};
