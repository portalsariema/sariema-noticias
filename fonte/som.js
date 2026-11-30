// Cantos da sariema: um por seção, sempre no toque; e o grito de notícia nova (só para quem ligar).
// Gravação real: Zyoute, Wikimedia Commons, CC BY-SA 4.0 (som/*.mp3 são trechos editados). Se o arquivo falhar, usa o canto recriado em código.
(() => {
  const raiz = document.documentElement.dataset.raiz || "", AC = window.AudioContext || window.webkitAudioContext; if (!AC) { document.querySelectorAll(".pia,#grito").forEach(b => b.hidden = true); return; }
  const guarda = { ler: k => { try { return localStorage.getItem(k); } catch { return null; } }, por: (k, v) => { try { localStorage.setItem(k, v); } catch {} } };
  // [começo, tom, duração, força, lado]
  const acelera = (n, t0, p0, f, lado = 0) => { let t = t0, p = p0; return Array.from({ length: n }, (_, i) => { const x = [t, f * (1 + .16 * Math.sin(i / n * Math.PI)), Math.max(.1, p * .62), .55 + .45 * Math.sin((i + 1) / (n + 1) * Math.PI), lado]; t += p; p *= .925; return x; }); };
  const CANTOS = {
    canto: { n: acelera(13, 0, .36, 980), eco: .22 },                                                   // o canto longo da manhã
    dueto: { n: [...acelera(9, 0, .36, 980, -.55), ...acelera(8, .17, .36, 1180, .55)], eco: .2 },      // casal cantando
    chamado: { n: [[0, 1050, .2, .8, 0], [.3, 1120, .2, .9, 0], [.62, 980, .3, .8, 0]], eco: .15 },    // três chamados curtos
    chuva: { n: [[.5, 940, .24, .5, -.3], [1.0, 980, .24, .55, .3], [1.7, 900, .34, .5, 0]], eco: .4, chuva: 3 },
    longe: { n: acelera(8, 0, .42, 900, .3), eco: 1.6, longe: 1 },                                      // do outro lado do vale
    filhote: { n: [[0, 1650, .1, .5, 0], [.16, 1800, .1, .55, 0], [.32, 1700, .1, .5, 0], [.6, 1900, .14, .6, 0]], eco: .08 },
    grito: { n: [[0, 1060, .22, 1, 0], [.27, 1180, .24, 1, 0], [.55, 1240, .24, 1, 0], [.83, 1120, .36, .9, 0]], eco: .18 }
  };
  let ctx, saida, parar = null, pedido = 0; const gravado = {};
  const trecho = n => gravado[n] = gravado[n] || fetch(raiz + "som/" + n + ".mp3").then(r => r.ok ? r.arrayBuffer() : Promise.reject()).then(b => ctx.decodeAudioData(b)).catch(() => null);
  function ligar() {
    if (!ctx) { ctx = new AC(); const l = ctx.createDynamicsCompressor(); l.threshold.value = -10; l.ratio.value = 12; l.attack.value = .003; saida = ctx.createGain(); saida.gain.value = .85; saida.connect(l).connect(ctx.destination); }
    return ctx.state !== "running" ? ctx.resume() : Promise.resolve();
  }
  function pio(c, destino, t, f, d, v, lado) {
    const g = c.createGain(), pan = c.createStereoPanner(), bq = c.createBiquadFilter(); pan.pan.value = lado; bq.type = "bandpass"; bq.frequency.setValueAtTime(f * 1.3, t); bq.frequency.linearRampToValueAtTime(f * 2, t + d * .35); bq.frequency.linearRampToValueAtTime(f * 1.2, t + d); bq.Q.value = .8;
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + .018); g.gain.setValueAtTime(v * .9, t + d * .55); g.gain.exponentialRampToValueAtTime(.0008, t + d);
    [1, 2, 3, 4, 5].forEach((h, i) => { const o = c.createOscillator(), og = c.createGain(); o.type = "sine"; const s = f * h; o.frequency.setValueAtTime(s * .78, t); o.frequency.exponentialRampToValueAtTime(s * 1.17, t + d * .32); o.frequency.exponentialRampToValueAtTime(s * .82, t + d); og.gain.value = [.5, .42, .26, .12, .07][i]; o.connect(og).connect(g); o.start(t); o.stop(t + d + .02); });
    const am = c.createOscillator(), ag = c.createGain(), base = c.createGain(); am.frequency.value = 74; ag.gain.value = .3; base.gain.value = .72; am.connect(ag).connect(base.gain); am.start(t); am.stop(t + d + .02); // rouquidão
    g.connect(base).connect(bq).connect(pan).connect(destino);
  }
  const ruido = (c, s) => { const b = c.createBuffer(1, c.sampleRate * s, c.sampleRate), a = b.getChannelData(0); for (let i = 0; i < a.length; i++) a[i] = Math.random() * 2 - 1; return b; };
  function compor(c, destino, nome) {
    const K = CANTOS[nome] || CANTOS.chamado, t0 = c.currentTime + .05, fim = Math.max(...K.n.map(x => x[0] + x[2]), K.chuva || 0), bus = c.createGain(), seco = c.createGain(), conv = c.createConvolver(), ec = c.createGain(), lp = c.createBiquadFilter();
    const ir = c.createBuffer(2, c.sampleRate * 1.6, c.sampleRate); for (let k = 0; k < 2; k++) { const a = ir.getChannelData(k); for (let i = 0; i < a.length; i++) a[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / a.length, 3.2) * .5; } conv.buffer = ir; ec.gain.value = K.eco; lp.frequency.value = K.longe ? 1900 : 9000; seco.gain.value = K.longe ? 1.3 : 1;
    bus.connect(lp); lp.connect(seco).connect(destino); lp.connect(conv).connect(ec).connect(destino);
    K.n.forEach(([t, f, d, v, l]) => pio(c, bus, t0 + t, f, d, v * .8, l));
    if (K.chuva) { const s = c.createBufferSource(), f = c.createBiquadFilter(), g = c.createGain(); s.buffer = ruido(c, K.chuva); f.type = "highpass"; f.frequency.value = 1800; g.gain.setValueAtTime(0, t0); g.gain.linearRampToValueAtTime(.07, t0 + .5); g.gain.setValueAtTime(.07, t0 + K.chuva - .8); g.gain.linearRampToValueAtTime(0, t0 + K.chuva); s.connect(f).connect(g).connect(destino); s.start(t0); }
    return fim + .5;
  }
  async function cantar(nome, toque) {
    if (parar) parar(); const meu = ++pedido;
    if (toque) try { // no botão, toca como música: sai mesmo com o iPhone no silencioso
      const a = new Audio(raiz + "som/" + nome + ".mp3"); a.volume = .9; await a.play(); if (meu !== pedido) return a.pause();
      return new Promise(ok => { const fim = () => { a.pause(); parar = null; ok(); }; a.onended = a.onerror = fim; parar = fim; });
    } catch {} await ligar(); const real = await Promise.race([trecho(nome), new Promise(r => setTimeout(r, 2500, null))]); if (meu !== pedido) return;
    const g = ctx.createGain(); g.connect(saida); let seg; if (real) { const f = ctx.createBufferSource(); f.buffer = real; f.connect(g); f.start(); seg = real.duration; } else seg = compor(ctx, g, nome);
    return new Promise(ok => { const tm = setTimeout(fim, seg * 1000); function fim() { clearTimeout(tm); g.gain.cancelScheduledValues(ctx.currentTime); g.gain.setTargetAtTime(0, ctx.currentTime, .04); setTimeout(() => g.disconnect(), 400); parar = null; ok(); } parar = fim; });
  }
  window.sariema = { cantar, CANTOS, compor };

  // botões das seções
  document.querySelectorAll(".pia").forEach(b => b.addEventListener("click", async () => {
    if (b.classList.contains("on")) { pedido++; b.classList.remove("on"); return parar && parar(); }
    document.querySelectorAll(".pia.on").forEach(x => x.classList.remove("on")); b.classList.add("on"); try { await cantar(b.dataset.som, true); } catch {} b.classList.remove("on");
  }));
  addEventListener("pagehide", () => parar && parar());

  // boas-vindas: um grito por visita. Se o navegador segurar o som, sai no primeiro toque. Nunca ao lado de tragédia.
  const ouvi = () => { try { return sessionStorage.getItem("oi"); } catch { return "1"; } }, marca = () => { try { sessionStorage.setItem("oi", "1"); } catch {} };
  if (document.body.dataset.oi === "1" && !ouvi() && guarda.ler("mudo") !== "1" && !document.body.classList.contains("serio")) {
    const oi = async () => { if (ouvi()) return; try { await Promise.race([ligar(), new Promise((_, n) => setTimeout(n, 400))]); } catch {} if (ctx && ctx.state === "running" && !ouvi()) { marca(); solta(); const t0 = Date.now(); addEventListener("pagehide", () => { if (Date.now() - t0 < 900) try { sessionStorage.removeItem("oi"); } catch {} }, { once: true }); cantar("grito").catch(() => {}); } };
    const toque = e => { if (e.target.closest && e.target.closest(".pia,#toca,#ouvir,#grito,#mudo,video")) { marca(); return solta(); } oi(); };
    const solta = () => ["pointerup", "touchend", "click", "keydown"].forEach(k => removeEventListener(k, toque, true));
    ["pointerup", "touchend", "click", "keydown"].forEach(k => addEventListener(k, toque, true)); oi();
  }
  const mu = document.querySelector("#mudo"); if (mu) { const pm = () => { const m = guarda.ler("mudo") === "1"; mu.textContent = m ? "Ligar o grito da entrada" : "Tirar o grito da entrada"; }; pm(); mu.onclick = () => { guarda.por("mudo", guarda.ler("mudo") === "1" ? "0" : "1"); if (parar) parar(); pm(); }; }

  // grito de notícia nova
  const bt = document.querySelector("#grito"), av = document.querySelector("#nova"); if (!bt || !av) return;
  let ligado = guarda.ler("grito") === "1", conhece = null; const titulo = document.title;
  const pinta = () => { bt.setAttribute("aria-pressed", ligado); bt.lastChild.textContent = ligado ? "Grito ligado" : "Gritar notícia nova"; };
  pinta();
  bt.addEventListener("click", () => { ligado = !ligado; guarda.por("grito", ligado ? "1" : "0"); pinta(); if (ligado) cantar("grito", true).catch(() => {}); else parar && parar(); });
  if (ligado) ["pointerdown", "keydown"].forEach(t => addEventListener(t, () => ligar().catch(() => {}), { once: true })); // o navegador só libera som depois do 1º toque
  function mostra(n) {
    av.replaceChildren(); const a = document.createElement("a"), s = document.createElement("small"), t = document.createElement("b"), x = document.createElement("button");
    a.href = `${raiz}noticia/${encodeURIComponent(n.s)}/`; s.textContent = "Notícia nova"; t.textContent = n.t; a.append(s, t); x.textContent = "×"; x.ariaLabel = "Fechar aviso"; x.onclick = () => { av.hidden = true; document.title = titulo; };
    av.append(a, x); av.hidden = false; document.title = "Notícia nova | " + titulo;
    if (ligado && !n.q && ctx && ctx.state === "running") cantar("grito").catch(() => {});
  }
  async function olhar() {
    try { const L = await (await fetch(raiz + "dados/novas.json?" + Date.now(), { cache: "no-store" })).json(); if (conhece) { const nv = L.filter(x => !conhece.has(x.s)); if (nv[0]) mostra(nv[0]); nv.forEach(x => (x.c || []).forEach(c => document.dispatchEvent(new CustomEvent('sariema-pino', { detail: { c, s: x.s, t: x.t } })))); } conhece = new Set([...(conhece || []), ...L.map(x => x.s)]); } catch {}
  }
  olhar(); setInterval(olhar, 90000); window.sariema.olhar = olhar;
})();
