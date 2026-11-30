// App da Sariema: rede primeiro; sem internet, mostra o que já foi aberto. Nada é enviado a ninguém.
const C = "sariema-1", MAX = 80;
self.addEventListener("install", e => e.waitUntil(caches.open(C).then(c => c.addAll(["./", "estilo.css", "site.js", "icone.svg"]).catch(() => {})).then(() => self.skipWaiting())));
self.addEventListener("activate", e => e.waitUntil(caches.keys().then(k => Promise.all(k.filter(x => x.startsWith("sariema-") && x !== C).map(x => caches.delete(x)))).then(() => self.clients.claim())));
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin || /\/tv\/|\.mp[34]$|versao\.txt$/.test(u.pathname) || e.request.headers.has("range")) return;
  e.respondWith((async () => {
    try { const r = await fetch(e.request); if (r.ok && r.type === "basic") { const c = await caches.open(C), copia = r.clone(); e.waitUntil(c.put(e.request, copia).then(async () => { const k = await c.keys(); for (const x of k.slice(0, Math.max(0, k.length - MAX))) await c.delete(x); }).catch(() => {})); } return r; }
    catch (x) { const r = await caches.match(e.request, { ignoreSearch: true }) || (e.request.mode === "navigate" && await caches.match("./")); if (r) return r; throw x; }
  })());
});
