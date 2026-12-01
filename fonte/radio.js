// Rádio Sariema. A grade segue o relógio, então todo mundo ouve a mesma coisa ao mesmo tempo:
// blocos de 25 min desde a meia-noite = sinal + hora certa + Jornal da Sariema (uns 5 min) + uns 20 min de música.
// Entre as músicas: hora certa do minuto e assinatura da rádio (ou uma chamada da casa).
// As músicas tocam em ordem aleatória, diferente para cada ouvinte e a cada dia: nenhuma repete antes de todas tocarem.
// Ao tocar, o site passa a abrir dentro de uma moldura, e o som continua ao trocar de página.
(() => {
  const D = document, H = D.documentElement;
  const dentro = window.top !== window && (() => { try { return !!window.top.SariemaRadio; } catch (e) { return false; } })();
  if (dentro) { // página aberta dentro da moldura: os botões mandam na rádio de fora
    const R = window.top.SariemaRadio;
    H.classList.add("na-moldura");
    D.addEventListener("click", e => {
      const p = e.target.closest("[data-radio-play]"), j = e.target.closest("[data-radio-jornal]"), a = e.target.closest("a[href]");
      if (p) { e.preventDefault(); R.alternar(); }
      else if (j) { e.preventDefault(); R.ligar(true); }
      else if (a && a.origin !== location.origin && !a.target) a.target = "_blank"; // site de fora abre em outra aba
    });
    const sync = () => R.pagina(window);
    D.readyState === "loading" ? D.addEventListener("DOMContentLoaded", sync) : sync();
    return;
  }

  const BASE = (H.dataset.raiz || "") + "radio/";
  const $$ = s => [...D.querySelectorAll(s)];
  const CICLO = 1500;
  let META = null, JORNAL = null, LOCAL = null, ligado = false, sobDemanda = null, fila = [], atual = null, timer = 0, moldura = null;
  const el = [new Audio(), new Audio()];
  el.forEach(a => { a.preload = "auto"; });
  let ativo = 0;

  const sorte = n => () => ((n = (n * 1664525 + 1013904223) >>> 0) / 4294967296);
  const meiaNoite = d => { const m = new Date(d); m.setHours(0, 0, 0, 0); return m; };
  const dois = n => String(n).padStart(2, "0");

  function semente() { // cada aparelho tem a sua ordem aleatória de músicas (muda todo dia; nenhuma repete antes de todas tocarem)
    let s; try { s = Number(localStorage.getItem("sariema-sorteio")); } catch (e) {}
    if (!s) { s = 1 + Math.floor(Math.random() * 2147483646); try { localStorage.setItem("sariema-sorteio", String(s)); } catch (e) {} }
    return s;
  }

  function ordemDoDia(dia) {
    const rnd = sorte((dia.getFullYear() * 10000 + (dia.getMonth() + 1) * 100 + dia.getDate()) ^ semente()), M = META.musicas.slice();
    for (let i = M.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [M[i], M[j]] = [M[j], M[i]]; }
    return M;
  }

  // ---- informação local: temperatura da cidade de quem está ouvindo (escolhida pela localização, ou Coromandel) ----
  const CID = "sariema-cidade";
  function minhaCidade() {
    const L = LOCAL && LOCAL.cidades;
    if (!L) return null;
    let s; try { s = localStorage.getItem(CID); } catch (e) {}
    return L[s] || L.coromandel || null;
  }
  function local() {
    const c = minhaCidade();
    return c && { k: "local", f: c.f + "?v=" + encodeURIComponent(LOCAL.gerado), d: c.d, t: "Tempo agora", a: c.c };
  }
  function descobrirCidade() { // pergunta a localização uma vez; a cidade mais próxima do mapa (até uns 60 km)
    let ja; try { ja = localStorage.getItem(CID); } catch (e) {}
    if (ja || !LOCAL || !navigator.geolocation) return;
    navigator.geolocation.getCurrentPosition(p => {
      const { latitude: a, longitude: o } = p.coords;
      let melhor = null, dist = 1e9;
      for (const [k, c] of Object.entries(LOCAL.cidades)) { const d = Math.hypot(c.la - a, (c.lo - o) * Math.cos(a * Math.PI / 180)); if (d < dist) { dist = d; melhor = k; } }
      try { localStorage.setItem(CID, dist < 0.55 ? melhor : "coromandel"); } catch (e) {}
    }, () => { try { localStorage.setItem(CID, "coromandel"); } catch (e) {} }, { timeout: 15000, maximumAge: 864e5 });
  }

  function hora(quando) { // trecho da hora certa daquele minuto
    const h = dois(quando.getHours()), m = quando.getMinutes(), s = (META.relogio[h] || [])[m];
    return s && { k: "hora", f: "relogio/" + h + ".mp3", seek: s[0], d: s[1] + 0.25, t: "Hora certa", a: "Rádio Sariema" };
  }

  function bloco(c, dia, ordem, cursor) { // um bloco de 25 minutos; devolve itens e o novo cursor das músicas
    const ini = new Date(dia.getTime() + c * CICLO * 1000), L = [];
    let t = 0;
    const por = x => { if (x) { L.push({ ...x, ini: t }); t += x.d; } };
    por({ k: "sinal", f: META.bipes.f, d: META.bipes.d, t: "Rádio Sariema", a: "Hora certa" });
    por(hora(new Date(ini.getTime() + t * 1000))); por(local());
    const kj = JORNAL && (c % 2 && JORNAL.b ? "b" : "a"), j = JORNAL && JORNAL[kj];
    if (j) por({ k: "jornal", jid: JORNAL.gerado + ":" + kj, f: j.f + "?v=" + encodeURIComponent(JORNAL.gerado), d: j.d, t: "Jornal da Sariema", a: "Notícias de Coromandel e região" });
    if (ini.getMonth() === 11 && c % 6 === 0 && META.vinhetas.natal) por({ k: "vinheta", ...META.vinhetas.natal, t: "Sariema Notícias", a: "Vinheta de Natal" });
    let n = 0;
    while (t < CICLO) {
      const m = ordem[cursor % ordem.length]; cursor++;
      por({ k: "musica", f: m.f, d: m.d, t: m.t, a: m.a });
      if (t > CICLO - 30) break;
      por(hora(new Date(ini.getTime() + t * 1000))); por(local());
      const ch = META.chamadas || [], v = META.vinhetas;
      const co = META.comerciais || [], coro = co.find(x => x.a === "Coromandel"), outros = co.filter(x => x !== coro);
      const pg = META.propagandas || [];
      if (n % 4 === 3 && pg.length && ((c + n) % 4 !== 1 || !co.length)) { // propaganda dos anunciantes (3 de cada 4 intervalos comerciais)
        const x = pg[(c * 5 + n) % pg.length];
        por({ k: "chamada", f: x.f, d: x.d, t: "Publicidade", a: x.a });
      } else if (n % 4 === 3 && co.length) { // comercial "Anuncie na Sariema": Coromandel um sim, um não; nos outros, as cidades da região
        const x = (c + n) % 2 === 0 && coro ? coro : outros.length ? outros[(c * 2 + n) % outros.length] : coro;
        por({ k: "chamada", f: x.f, d: x.d, t: "Anuncie na Sariema", a: x.a });
      } else if (n % 2 && ch.length) { const x = ch[(c * 3 + n) % ch.length]; por({ k: "chamada", f: x.f, d: x.d, t: "Sariema Notícias", a: x.a }); }
      else { // vinheta: as da casa e as vinhetas próprias subidas no Painel da Rádio
        const V = [v.assinatura, v["assinatura-2"] || v.assinatura, ...(META.extras || [])].filter(Boolean), x = V[(c + n) % V.length];
        por({ k: "vinheta", f: x.f, d: x.d, t: "Rádio Sariema", a: x.a || "Cantou na Sariema, virou notícia" });
      }
      n++;
    }
    return { L, cursor, ini };
  }

  function agora() {
    if (sobDemanda) return sobDemanda;
    const d = new Date(), dia = meiaNoite(d), seg = (d - dia) / 1000, c = Math.floor(seg / CICLO), ordem = ordemDoDia(dia);
    let cursor = 0, b;
    for (let i = 0; i <= c; i++) { b = bloco(i, dia, ordem, cursor); cursor = b.cursor; }
    const t = seg - c * CICLO;
    for (const x of b.L) if (t < x.ini + x.d && x.ini < CICLO) {
      if (x.k === "jornal" && ouviu(x.jid)) return troca(x, t - x.ini, ordem, b.cursor + 5, dia.getTime() + ":" + c + ":" + x.ini);
      const fim = Math.min(x.d, CICLO - x.ini);
      return { ...x, pos: t - x.ini, fim, id: dia.getTime() + ":" + c + ":" + x.ini };
    }
    return null;
  }

  // ---- cada ouvinte não ouve o mesmo jornal duas vezes (fica guardado só neste aparelho) ----
  const OUV = "sariema-jornais-ouvidos";
  const ouvidos = () => { try { return JSON.parse(localStorage.getItem(OUV) || "[]"); } catch (e) { return []; } };
  const ouviu = jid => !!jid && ouvidos().includes(jid);
  function marcar(jid) {
    if (!jid || ouviu(jid)) return;
    try { localStorage.setItem(OUV, JSON.stringify(ouvidos().concat(jid).slice(-20))); } catch (e) {}
  }
  function troca(x, pos, ordem, cursor, base) { // no lugar do jornal já ouvido: o outro jornal, se for novidade, e música
    const L = [];
    let t = 0;
    const outro = JORNAL && ["a", "b"].map(k => JORNAL[k] && { k: "jornal", jid: JORNAL.gerado + ":" + k, f: JORNAL[k].f + "?v=" + encodeURIComponent(JORNAL.gerado), d: JORNAL[k].d, t: "Jornal da Sariema", a: "Notícias de Coromandel e região" }).find(j => j && !ouviu(j.jid));
    if (outro && outro.d <= x.d + 60) { L.push({ ...outro, ini: 0 }); t = outro.d; }
    while (t < x.d) { const m = ordem[cursor++ % ordem.length]; L.push({ k: "musica", f: m.f, d: m.d, t: m.t, a: m.a, ini: t }); t += m.d; }
    for (const y of L) if (pos < y.ini + y.d) return { ...y, pos: pos - y.ini, fim: Math.min(y.d, x.d - y.ini), id: base + ":t" + y.ini };
    return null;
  }

  function fade(a, de, para, ms, depois) {
    const t0 = performance.now();
    const passo = () => { const p = Math.min(1, (performance.now() - t0) / ms); a.volume = Math.max(0, Math.min(1, de + (para - de) * p)); p < 1 ? requestAnimationFrame(passo) : depois && depois(); };
    passo();
  }

  function tocar(item) {
    const velho = el[ativo], novo = el[ativo = 1 - ativo];
    atual = item;
    const src = new URL(BASE + item.f, location.href).href;
    if (novo.src !== src) novo.src = src;
    novo.volume = 0;
    const comeca = () => {
      try { novo.currentTime = (item.seek || 0) + Math.max(0, item.pos || 0); } catch (e) {}
      novo.play().then(() => fade(novo, 0, 1, item.k === "musica" ? 500 : 120)).catch(pedeToque);
    };
    novo.readyState >= 1 ? comeca() : novo.addEventListener("loadedmetadata", comeca, { once: true });
    if (!velho.paused) fade(velho, velho.volume, 0, item.k === "musica" ? 900 : 250, () => velho.pause());
    mostrar();
    if ("mediaSession" in navigator) navigator.mediaSession.metadata = new MediaMetadata({ title: item.t, artist: item.a || "Rádio Sariema", album: "Rádio Sariema · ao vivo", artwork: [{ src: (H.dataset.raiz || "") + "icone-512.png", sizes: "512x512", type: "image/png" }] });
  }

  function vigiar() {
    if (!ligado) return;
    const a = el[ativo];
    if (atual && atual.k === "jornal" && !a.paused && a.currentTime - (atual.seek || 0) > atual.d * 0.6) marcar(atual.jid);
    if (sobDemanda && (a.ended || a.currentTime >= (sobDemanda.seek || 0) + sobDemanda.d - 0.2)) { if (sobDemanda.k === "jornal") marcar(sobDemanda.jid); sobDemanda = fila.shift() || null; atual = null; }
    const q = agora();
    if (!q) return;
    if (!atual || q.id !== atual.id) return tocar(q);
    if (!sobDemanda && q.pos >= q.fim - 0.8 && q.fim < q.d && a.volume > 0.5) fade(a, a.volume, 0, 700); // corta a música no fim do bloco
    const alvo = (q.seek || 0) + q.pos;
    if (!sobDemanda && !a.paused && q.k === "musica" && Math.abs(a.currentTime - alvo) > 6) try { a.currentTime = alvo; } catch (e) {} // internet lenta: volta ao ponto certo
    if (q.k === "hora" && q.pos > q.d - 0.25 && a.volume > 0) a.volume = 0; // não deixa vazar a próxima fala do relógio
  }

  async function carregar() {
    if (META) return true;
    try {
      const [m, j] = await Promise.all([fetch(BASE + "radio.json").then(r => r.json()), fetch(BASE + "boletim.json?" + Date.now()).then(r => r.ok ? r.json() : null).catch(() => null)]);
      if (j && !j.a && j.d) j.a = { f: "boletim.mp3", d: j.d, manchetes: j.manchetes };
      META = m; JORNAL = j;
      LOCAL = await fetch(BASE + "local/local.json?" + Math.floor(Date.now() / 6e5)).then(r => r.ok ? r.json() : null).catch(() => null);
      return true;
    } catch (e) { return false; }
  }

  function abrirMoldura() { // o site passa a abrir dentro da moldura: o som não para ao trocar de página
    if (moldura || H.dataset.semMoldura !== undefined) return;
    moldura = D.createElement("iframe");
    moldura.className = "moldura";
    moldura.title = D.title;
    moldura.src = location.href;
    D.body.append(moldura);
    H.classList.add("com-moldura");
  }

  async function ligar(jornal) {
    if (!(await carregar())) return;
    ligado = true;
    descobrirCidade();
    try { sessionStorage.setItem("radio", "1"); } catch (e) {}
    const id = "abre-" + Date.now(), v = META.vinhetas || {};
    fila = [{ k: "sinal", f: META.bipes.f, d: META.bipes.d, t: "Rádio Sariema", a: "Hora certa" }, hora(new Date(Date.now() + META.bipes.d * 1000)), local(),
      v.abertura && { k: "vinheta", f: v.abertura.f, d: v.abertura.d, t: "Rádio Sariema", a: "Cantou na Sariema, virou notícia" }].filter(Boolean)
      .map((x, i) => ({ ...x, pos: 0, fim: x.d, id: id + ":" + i }));
    if (jornal && JORNAL) { // "Últimas notícias": o jornal que este ouvinte ainda não ouviu
      const k = ["a", "b"].find(k => JORNAL[k] && !ouviu(JORNAL.gerado + ":" + k)) || "a", j = JORNAL[k];
      fila = [{ k: "jornal", jid: JORNAL.gerado + ":" + k, f: j.f + "?v=" + encodeURIComponent(JORNAL.gerado), d: j.d, t: "Jornal da Sariema", a: "Últimas notícias", pos: 0, fim: j.d, id: "jornal-" + Date.now() }];
    }
    sobDemanda = fila.shift() || null;
    atual = null;
    vigiar();
    clearInterval(timer); timer = setInterval(vigiar, 250);
    abrirMoldura();
  }

  function desligar() {
    ligado = false; sobDemanda = null; fila = []; atual = null;
    try { sessionStorage.removeItem("radio"); } catch (e) {}
    clearInterval(timer);
    el.forEach(a => fade(a, a.volume, 0, 300, () => a.pause()));
    mostrar();
  }

  function pedeToque() {
    ligado = false; clearInterval(timer);
    todos("[data-radio-estado]").forEach(x => x.textContent = "Toque para continuar ouvindo");
    todos("[data-radio-play]").forEach(b => b.classList.add("pulsa"));
  }

  function todos(s) { // nesta página e na página dentro da moldura
    let L = $$(s);
    try { if (moldura && moldura.contentDocument) L = L.concat([...moldura.contentDocument.querySelectorAll(s)]); } catch (e) {}
    return L;
  }

  function mostrar() {
    const tocando = ligado && atual;
    todos("[data-radio-play]").forEach(b => { b.setAttribute("aria-pressed", tocando ? "true" : "false"); b.setAttribute("aria-label", tocando ? "Parar a rádio" : "Ouvir a Rádio Sariema ao vivo"); b.classList.remove("pulsa"); });
    todos("[data-radio-estado]").forEach(x => x.textContent = tocando ? (atual.k === "musica" ? atual.t + " · " + atual.a : atual.t) : "Música e notícia o dia todo");
    [H, moldura && moldura.contentDocument && moldura.contentDocument.documentElement].forEach(x => x && x.classList.toggle("radio-on", !!tocando));
    if (META) {
      const d = new Date(), falta = CICLO - ((d - meiaNoite(d)) / 1000) % CICLO;
      todos("[data-radio-proximo]").forEach(x => x.textContent = JORNAL ? "Próximo jornal em " + (falta < 60 ? "menos de 1 min" : Math.round(falta / 60) + " min") : "");
    }
    listaJornal();
  }

  function listaJornal() {
    for (const ul of todos("[data-radio-manchetes]")) {
      if (!JORNAL || ul.dataset.ok) continue;
      ul.dataset.ok = 1;
      const doc = ul.ownerDocument;
      for (const m of JORNAL.a.manchetes || []) { const li = doc.createElement("li"), a = doc.createElement("a"); a.href = m.u; a.textContent = m.t; li.append(a); ul.append(li); }
      const g = doc.querySelector("[data-radio-gerado]");
      if (g && JORNAL.gerado) g.textContent = "Atualizado em " + new Date(JORNAL.gerado).toLocaleString("pt-BR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
    }
  }

  async function proximos(qtd = 8) { // para o Painel da Rádio: o que toca agora e a seguir (na ordem deste aparelho)
    if (!(await carregar())) return [];
    const L = [], d = new Date(), dia = meiaNoite(d), ordem = ordemDoDia(dia), c0 = Math.floor(((d - dia) / 1000) / CICLO);
    let cursor = 0, b;
    for (let i = 0; i <= c0 + 1 && L.length < qtd + 40; i++) {
      b = bloco(i, dia, ordem, cursor); cursor = b.cursor;
      if (i >= c0) for (const x of b.L) if (x.ini < CICLO) L.push({ ...x, quando: new Date(b.ini.getTime() + x.ini * 1000) });
    }
    return L.filter(x => x.quando.getTime() + x.d * 1000 > Date.now()).slice(0, qtd);
  }

  window.SariemaRadio = {
    proximos,
    ligar, desligar, alternar: () => (ligado ? desligar() : ligar(false)),
    pagina(w) { // a página de dentro mudou: atualiza o endereço e o título de fora
      try { history.replaceState(null, "", w.location.href); D.title = w.document.title; } catch (e) {}
      mostrar();
    },
  };
  D.addEventListener("click", e => {
    const p = e.target.closest("[data-radio-play]"), j = e.target.closest("[data-radio-jornal]");
    if (p) { e.preventDefault(); ligado ? desligar() : ligar(false); }
    if (j) { e.preventDefault(); ligar(true); }
  });
  el.forEach(a => a.addEventListener("ended", () => setTimeout(vigiar, 30)));
  if ("mediaSession" in navigator) {
    navigator.mediaSession.setActionHandler("play", () => ligar(false));
    navigator.mediaSession.setActionHandler("pause", desligar);
    navigator.mediaSession.setActionHandler("stop", desligar);
  }
  carregar().then(ok => {
    if (!ok) { $$(".radiof,.rtopo").forEach(x => x.hidden = true); return; }
    mostrar(); setInterval(mostrar, 20000);
    try { if (sessionStorage.getItem("radio")) ligar(false); } catch (e) {}
  });
})();
