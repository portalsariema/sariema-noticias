(async () => {
  const c = document.querySelector("#tv"), h = document.querySelector("#hora"), j = async u => { try { return await (await fetch("../dados/" + u + "?" + Date.now(), { cache: "no-store" })).json(); } catch { return []; } };
  const rel = () => h.textContent = new Date().toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" }); rel(); setInterval(rel, 10000);
  let N = await j("tv.json"), A = [], i = 0, k = 0, v = 0, w = 0;
  const hoje = () => new Date(Date.now() - new Date().getTimezoneOffset() * 6e4).toISOString().slice(0, 10);
  const pega = async () => { const n = await j("tv.json"); if (n.length) N = n; A = (await j("anuncios.json")).filter(a => a.vaga === "tv" && a.de <= hoje() && a.ate >= hoje() && /^img\/anuncios\/[\w.-]+$/.test(a.arte || "")); };
  const id = (new URLSearchParams(location.search).get("tela") || "").toLowerCase(), api = document.documentElement.dataset.api || "";
  let T = {}; const tela = async () => { const t = await j("telas.json"); T = (t && t[id]) || {}; if (/^[0-9a-f]{12}$/.test(id) && api) fetch(api + "/publico/visita", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ p: "tv:" + id }) }).catch(() => {}); };
  await pega(); await tela(); setInterval(pega, 300000); setInterval(tela, 600000);
  const el = (t, o, ...f) => { const x = Object.assign(document.createElement(t), o); x.append(...f); return x; };
  function passo() {
    const so = T.m || "", ads = A.length && so !== "Só notícias", nt = N.length && so !== "Só anúncios";
    if (T.a && ++w % 6 === 0) { c.className = ""; c.replaceChildren(el("div", { className: "q" }, el("span", { textContent: T.n || "Aviso" }), el("b", { textContent: T.a }))); }
    else if (ads && (++v % 3 === 0 || !nt)) { const a = A[k++ % A.length]; c.className = "an"; c.replaceChildren(el("img", { src: "../" + a.arte, alt: a.empresa }), el("i", { textContent: "Publicidade" })); }
    else if (nt) { const n = N[i++ % N.length]; c.className = ""; c.replaceChildren(el("img", { src: `../img/noticias/${n.c}.webp`, alt: "" }), el("div", { className: "q" }, el("span", { textContent: `${n.e}, ${n.l}` }), el("b", { textContent: n.t }))); }
    setTimeout(passo, (T.s || 11) * 1000);
  }
  passo();
})();
// tela cheia como apresentação: botão grande ao abrir pelo painel (?cheia=1), tecla F ou dois cliques; o navegador só permite depois de um toque
(() => {
  const d = document, cheia = () => d.fullscreenElement || d.webkitFullscreenElement, entra = () => { const e = d.documentElement; (e.requestFullscreen || e.webkitRequestFullscreen || (() => {})).call(e); };
  const b = Object.assign(d.createElement("button"), { type: "button", className: "tvcheia", textContent: "⛶ Tela cheia" }); b.setAttribute("aria-label", "Abrir a TV em tela cheia");
  b.onclick = () => { entra(); b.hidden = true; }; d.body.append(b);
  if (new URLSearchParams(location.search).get("cheia") === "1") b.classList.add("grande");
  const ve = () => { b.hidden = !!cheia(); }; d.addEventListener("fullscreenchange", ve); d.addEventListener("webkitfullscreenchange", ve);
  d.addEventListener("dblclick", () => cheia() ? (d.exitFullscreen || d.webkitExitFullscreen).call(d) : entra());
  d.addEventListener("keydown", e => { if (e.key === "f" || e.key === "F") cheia() ? (d.exitFullscreen || d.webkitExitFullscreen).call(d) : entra(); });
  let t; d.addEventListener("mousemove", () => { if (cheia()) return; b.classList.add("ve"); clearTimeout(t); t = setTimeout(() => b.classList.remove("ve"), 4000); });
})();
