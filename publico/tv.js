(async () => {
  const c = document.querySelector("#tv"), h = document.querySelector("#hora"), j = async u => { try { return await (await fetch("../dados/" + u + "?" + Date.now(), { cache: "no-store" })).json(); } catch { return []; } };
  const rel = () => h.textContent = new Date().toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" }); rel(); setInterval(rel, 10000);
  let N = await j("tv.json"), A = [], i = 0, k = 0, v = 0;
  const hoje = () => new Date(Date.now() - new Date().getTimezoneOffset() * 6e4).toISOString().slice(0, 10);
  const pega = async () => { const n = await j("tv.json"); if (n.length) N = n; A = (await j("anuncios.json")).filter(a => a.vaga === "tv" && a.de <= hoje() && a.ate >= hoje() && /^img\/anuncios\/[\w.-]+$/.test(a.arte || "")); };
  await pega(); setInterval(pega, 300000);
  const el = (t, o, ...f) => { const x = Object.assign(document.createElement(t), o); x.append(...f); return x; };
  function passo() {
    if (A.length && ++v % 3 === 0) { const a = A[k++ % A.length]; c.className = "an"; c.replaceChildren(el("img", { src: "../" + a.arte, alt: a.empresa }), el("i", { textContent: "Publicidade" })); }
    else if (N.length) { const n = N[i++ % N.length]; c.className = ""; c.replaceChildren(el("img", { src: `../img/noticias/${n.c}.webp`, alt: "" }), el("div", { className: "q" }, el("span", { textContent: `${n.e}, ${n.l}` }), el("b", { textContent: n.t }))); }
    setTimeout(passo, 11000);
  }
  passo();
})();
