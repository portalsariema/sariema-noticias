// Sariema Notícias — API privada inicial.
// Segredos obrigatórios no Cloudflare Worker: SUPABASE_URL, SUPABASE_ANON_KEY,
// SUPABASE_SERVICE_ROLE_KEY e ALLOWED_ORIGIN. Nunca colocar service role no navegador.
const json = (data, status = 200, origin = "") => new Response(JSON.stringify(data), {
  status,
  headers: {
    "content-type": "application/json; charset=utf-8",
    "cache-control": "no-store",
    "x-content-type-options": "nosniff",
    "access-control-allow-origin": origin,
    "access-control-allow-headers": "authorization, content-type",
    "access-control-allow-methods": "GET, POST, PATCH, DELETE, OPTIONS",
    "vary": "Origin"
  }
});

export default {
  async fetch(request, env) {
    const origin = request.headers.get("Origin") || "";
    if (origin !== env.ALLOWED_ORIGIN) return json({ error: "Origem não autorizada." }, 403);
    if (request.method === "OPTIONS") return new Response(null, {
      headers: {
        "access-control-allow-origin": origin,
        "access-control-allow-headers": "authorization, content-type",
        "access-control-allow-methods": "GET, POST, PATCH, DELETE, OPTIONS",
        "access-control-max-age": "86400",
        "vary": "Origin"
      }
    });

    const url = new URL(request.url);
    if (url.pathname === "/health" && request.method === "GET")
      return json({ ok: true, service: "sariema-api" }, 200, origin);

    const token = (request.headers.get("Authorization") || "").replace(/^Bearer\s+/i, "");
    if (!token) return json({ error: "Entre no painel." }, 401, origin);

    // Validar o JWT com o próprio serviço Auth do Supabase.
    const auth = await fetch(env.SUPABASE_URL + "/auth/v1/user", {
      headers: { apikey: env.SUPABASE_ANON_KEY, authorization: "Bearer " + token }
    });
    if (!auth.ok) return json({ error: "Sessão inválida ou expirada." }, 401, origin);
    const user = await auth.json();
    if (!user?.id || !user?.email) return json({ error: "Usuário inválido." }, 401, origin);

    const base = env.SUPABASE_URL + "/rest/v1/sariema_materias";
    const headers = {
      apikey: env.SUPABASE_SERVICE_ROLE_KEY,
      authorization: "Bearer " + env.SUPABASE_SERVICE_ROLE_KEY,
      "content-type": "application/json",
      prefer: "return=representation"
    };

    try {
      if (url.pathname === "/api/materias" && request.method === "GET") {
        const r = await fetch(base + "?select=id,slug,titulo,status,conteudo,criado_em,atualizado_em&order=atualizado_em.desc", { headers });
        return json(await r.json(), r.status, origin);
      }
      if (url.pathname === "/api/materias" && request.method === "POST") {
        const body = await request.json();
        if (!body?.slug || !body?.titulo || typeof body.slug !== "string" || typeof body.titulo !== "string")
          return json({ error: "Informe título e slug." }, 400, origin);
        const status = ["rascunho","publicado","agendada"].includes(body.status) ? body.status : "rascunho";
        const r = await fetch(base, {
          method: "POST", headers,
          body: JSON.stringify({ slug: body.slug, titulo: body.titulo, status, conteudo: body.conteudo || {} })
        });
        return json(await r.json(), r.status, origin);
      }
      const match = url.pathname.match(/^\/api\/materias\/([0-9a-f-]{36})$/i);
      if (match && ["PATCH","DELETE"].includes(request.method)) {
        const id = match[1];
        const r = await fetch(base + "?id=eq." + id, {
          method: request.method,
          headers,
          ...(request.method === "PATCH" ? { body: JSON.stringify({ ...(await request.json()), atualizado_em: new Date().toISOString() }) } : {})
        });
        if (request.method === "DELETE" && r.ok) return json({ ok: true }, 200, origin);
        return json(await r.json(), r.status, origin);
      }
      return json({ error: "Rota não encontrada." }, 404, origin);
    } catch {
      return json({ error: "Falha ao acessar o armazenamento. Nenhuma confirmação foi emitida." }, 502, origin);
    }
  }
};
