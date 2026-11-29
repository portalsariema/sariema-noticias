import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const source = await readFile(new URL("../worker.js", import.meta.url), "utf8");
const moduleUrl = "data:text/javascript;base64," + Buffer.from(source).toString("base64");
const { default: worker } = await import(moduleUrl);

const env = {
  ALLOWED_ORIGIN: "https://painel-teste.pages.dev",
  SUPABASE_URL: "https://projeto-teste.supabase.co",
  SUPABASE_ANON_KEY: "anon-test",
  SUPABASE_SERVICE_ROLE_KEY: "service-role-test",
  ADMIN_EMAIL: "admin@sariema.test"
};

test("bloqueia origem diferente", async () => {
  const old = globalThis.fetch;
  globalThis.fetch = async () => { throw new Error("não deveria chamar fetch"); };
  try {
    const res = await worker.fetch(new Request("https://api.test/health", {
      headers: { Origin: "https://origem-falsa.test" }
    }), env);
    assert.equal(res.status, 403);
  } finally { globalThis.fetch = old; }
});

test("health responde sem autenticação na origem permitida", async () => {
  const res = await worker.fetch(new Request("https://api.test/health", {
    headers: { Origin: env.ALLOWED_ORIGIN }
  }), env);
  assert.equal(res.status, 200);
  assert.equal((await res.json()).ok, true);
});

test("exige sessão", async () => {
  const res = await worker.fetch(new Request("https://api.test/api/materias", {
    headers: { Origin: env.ALLOWED_ORIGIN }
  }), env);
  assert.equal(res.status, 401);
});

test("bloqueia usuário autenticado que não é administrador", async () => {
  const old = globalThis.fetch;
  globalThis.fetch = async () => new Response(JSON.stringify({ id: "u1", email: "outra@sariema.test" }), { status: 200 });
  try {
    const res = await worker.fetch(new Request("https://api.test/api/materias", {
      headers: { Origin: env.ALLOWED_ORIGIN, Authorization: "Bearer token-teste" }
    }), env);
    assert.equal(res.status, 403);
  } finally { globalThis.fetch = old; }
});

test("permite listar somente após validar o administrador", async () => {
  const old = globalThis.fetch;
  let calls = 0;
  globalThis.fetch = async url => {
    calls++;
    if (String(url).includes("/auth/v1/user"))
      return new Response(JSON.stringify({ id: "admin-id", email: "ADMIN@sariema.test" }), { status: 200 });
    return new Response(JSON.stringify([{ id: "1", slug: "teste", titulo: "Teste" }]), { status: 200 });
  };
  try {
    const res = await worker.fetch(new Request("https://api.test/api/materias", {
      headers: { Origin: env.ALLOWED_ORIGIN, Authorization: "Bearer token-teste" }
    }), env);
    assert.equal(res.status, 200);
    assert.equal(calls, 2);
    assert.equal((await res.json()).length, 1);
  } finally { globalThis.fetch = old; }
});

test("recusa slug inválido antes de gravar", async () => {
  const old = globalThis.fetch;
  let calls = 0;
  globalThis.fetch = async () => {
    calls++;
    return new Response(JSON.stringify({ id: "admin-id", email: env.ADMIN_EMAIL }), { status: 200 });
  };
  try {
    const res = await worker.fetch(new Request("https://api.test/api/materias", {
      method: "POST",
      headers: { Origin: env.ALLOWED_ORIGIN, Authorization: "Bearer token-teste", "content-type": "application/json" },
      body: JSON.stringify({ slug: "../fora", titulo: "Teste" })
    }), env);
    assert.equal(res.status, 400);
    assert.equal(calls, 1);
  } finally { globalThis.fetch = old; }
});
