// Rádio Sariema. A grade segue o relógio, então todo mundo ouve a mesma coisa ao mesmo tempo:
// blocos de 25 min desde a meia-noite = sinal + hora certa + Jornal da Sariema (uns 5 min) + uns 20 min de música.
// Entre as músicas: hora certa do minuto e assinatura da rádio (ou uma chamada da casa).
// As músicas seguem uma ordem embaralhada do dia: nenhuma repete antes de todas tocarem.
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
  let META = null, JORNAL = null, ligado = false, sobDemanda = null, atual = null, timer = 0, moldura = null;
  const el = [new Audio(), new Audio()];
  el.forEach(a => { a.preload = "auto"; });
  let ativo = 0;

  const sorte = n => () => ((n = (n * 1664525 + 1013904223) >>> 0) / 4294967296);
  const meiaNoite = d => { const m = new Date(d); m.setHours(0, 0, 0, 0); return m; };
  const dois = n => String(n).padStart(2, "0");

  function ordemDoDia(dia) {
    const rnd = sorte(dia.getFullYear() * 10000 + (dia.getMonth() + 1) * 100 + dia.getDate()), M = META.musicas.slice();
    for (let i = M.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [M[i], M[j]] = [M[j], M[i]]; }
    return M;
  }

  function hora(quando) { // trecho da hora certa daquele minuto
    const h = dois(quando.getHours()), m = quando.getMinutes(), s = (META.relogio[h] || [])[m];
    return s && { k: "hora", f: "relogio/" + h + ".mp3", seek: s[0], d: s[1] + 0.25, t: "Hora certa", a: "Rádio Sariema" };
  }

  function especial(c, n, ini) { // programetes: Hora do Riso, Sariema Esportes, Radar BR-365
    const H = META.humor || [], J = JORNAL || {}, v = "?v=" + encodeURIComponent(J.gerado || "");
    const riso = () => H.length ? { k: "humor", ...H[(ini.getDate() * 5 + c) % H.length], t: "Hora do Riso da Sariema" } : null;
    if (n === 1) return c % 2 === 0 || !J.e ? riso() : { k: "esporte", f: J.e.f + v, d: J.e.d, t: "Sariema Esportes", a: "Resultados e próximos jogos" };
    if (n === 3 && c % 3 === 1 && J.r) return { k: "radar", f: J.r.f + v, d: J.r.d, t: "Radar BR-365", a: "O balanço da rodovia" };
    return null;
  }

  function linha(ate) { // o que toca de agora até 'ate' segundos à frente
    const d = new Date(), dia = meiaNoite(d), seg = (d - dia) / 1000, ordem = ordemDoDia(dia), out = [];
    let cursor = 0;
    const cmax = Math.min(Math.floor(86400 / CICLO), Math.floor((seg + ate) / CICLO));
    for (let i = 0; i <= cmax; i++) {
      const b = bloco(i, dia, ordem, cursor); cursor = b.cursor;
      for (const x of b.L) {
        const t0 = i * CICLO + x.ini;
        if (x.ini < CICLO && t0 + x.d > seg && t0 < seg + ate) out.push({ ...x, pos: 0, fim: Math.min(x.d, CICLO - x.ini), quando: new Date(dia.getTime() + t0 * 1000), id: dia.getTime() + ":" + i + ":" + x.ini });
      }
    }
    return out;
  }

  const NOMES = { jornal: "📰", humor: "😂", esporte: "⚽", radar: "🛣️", musica: "🎵" };
  const rotulo = x => x.k === "musica" ? x.t + " · " + x.a : x.t;
  const hm = d => dois(d.getHours()) + ":" + dois(d.getMinutes());

  function listaGrade() {
    if (!META) return;
    const L = linha(3 * 3600).filter(x => NOMES[x.k]), agoraId = atual && atual.id;
    const seguir = L.filter(x => x.id !== agoraId && x.quando > new Date()).slice(0, 5);
    todos("[data-radio-seguinte]").forEach(x => x.textContent = seguir[0] ? "A seguir: " + rotulo(seguir[0]) : "");
    const encher = (sel, itens) => todos(sel).forEach(ol => {
      const doc = ol.ownerDocument, chave = itens.map(x => x.id).join();
      if (ol.dataset.chave === chave) return;
      ol.dataset.chave = chave; ol.textContent = "";
      for (const x of itens) {
        const li = doc.createElement("li"), h = doc.createElement("time"), s = doc.createElement("span");
        li.className = "k-" + x.k; h.textContent = hm(x.quando); s.textContent = NOMES[x.k] + " " + rotulo(x);
        li.append(h, s); ol.append(li);
      }
    });
    encher("[data-radio-seguir]", seguir);
    encher("[data-radio-grade]", L.filter(x => x.k !== "musica" || x.quando > new Date()).filter((x, i, a) => x.k !== "musica" || a.slice(0, i).filter(y => y.k === "musica").length < 60));
  }

  function bloco(c, dia, ordem, cursor) { // um bloco de 25 minutos; devolve itens e o novo cursor das músicas
    const ini = new Date(dia.getTime() + c * CICLO * 1000), L = [];
    let t = 0;
    const por = x => { if (x) { L.push({ ...x, ini: t }); t += x.d; } };
    por({ k: "sinal", f: META.bipes.f, d: META.bipes.d, t: "Rádio Sariema", a: "Hora certa" });
    por(hora(new Date(ini.getTime() + t * 1000)));
    const j = JORNAL && (JORNAL[c % 2 ? "b" : "a"] || JORNAL.a);
    if (j) por({ k: "jornal", f: j.f + "?v=" + encodeURIComponent(JORNAL.gerado), d: j.d, t: "Jornal da Sariema", a: "Notícias de Coromandel e região" });
    if (ini.getMonth() === 11 && c % 6 === 0 && META.vinhetas.natal) por({ k: "vinheta", ...META.vinhetas.natal, t: "Sariema Notícias", a: "Vinheta de Natal" });
    let n = 0;
    while (t < CICLO) {
      const m = ordem[cursor % ordem.length]; cursor++;
      por({ k: "musica", f: m.f, d: m.d, t: m.t, a: m.a });
      if (t > CICLO - 30) break;
      por(hora(new Date(ini.getTime() + t * 1000)));
      const ch = META.chamadas || [], v = META.vinhetas, esp = especial(c, n, ini);
      if (esp) por(esp);
      else if (n % 2 && ch.length) { const x = ch[(c * 3 + n) % ch.length]; por({ k: "chamada", f: x.f, d: x.d, t: "Sariema Notícias", a: x.a }); }
      else por({ k: "vinheta", f: (n % 4 ? v["assinatura-2"] || v.assinatura : v.assinatura).f, d: (n % 4 ? v["assinatura-2"] || v.assinatura : v.assinatura).d, t: "Rádio Sariema", a: "Cantou na Sariema, virou notícia" });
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
      const fim = Math.min(x.d, CICLO - x.ini);
      return { ...x, pos: t - x.ini, fim, id: dia.getTime() + ":" + c + ":" + x.ini };
    }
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
    if (sobDemanda && (a.ended || a.currentTime >= sobDemanda.d - 0.2)) { sobDemanda = null; atual = null; }
    const q = agora();
    if (!q) return;
    if (!atual || q.id !== atual.id) return tocar(q);
    if (!sobDemanda && q.pos >= q.fim - 0.8 && q.fim < q.d && a.volume > 0.5) fade(a, a.volume, 0, 700); // corta a música no fim do bloco
    const alvo = (q.seek || 0) + q.pos;
    if (!sobDemanda && !a.paused && q.k === "musica" && Math.abs(a.currentTime - alvo) > 6) try { a.currentTime = alvo; } catch (e) {} // internet lenta: volta ao ponto certo
    if (q.k === "hora" && q.pos > q.d - 0.25 && a.volume > 0) a.volume = 0; // não deixa vazar a próxima fala do relógio
    preCarregar();
  }

  async function carregar() {
    if (META) return true;
    try {
      const [m, j] = await Promise.all([fetch(BASE + "radio.json").then(r => r.json()), fetch(BASE + "boletim.json?" + Date.now()).then(r => r.ok ? r.json() : null).catch(() => null)]);
      if (j && !j.a && j.d) j.a = { f: "boletim.mp3", d: j.d, manchetes: j.manchetes };
      META = m; JORNAL = j; return true;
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
    try { sessionStorage.setItem("radio", "1"); } catch (e) {}
    if (jornal && JORNAL) { const j = JORNAL.a; sobDemanda = { k: "jornal", f: j.f + "?v=" + encodeURIComponent(JORNAL.gerado), d: j.d, t: "Jornal da Sariema", a: "Últimas notícias", pos: 0, fim: j.d, id: "jornal-" + Date.now() }; }
    atual = null;
    vigiar();
    clearInterval(timer); timer = setInterval(vigiar, 250);
    abrirMoldura();
  }

  function desligar() {
    ligado = false; sobDemanda = null; atual = null;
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
    listaGrade();
  }

  let preId = null;
  function preCarregar() { // deixa a próxima faixa baixando no outro player, para não travar na troca
    if (!ligado || sobDemanda || !atual || preId === atual.id) return;
    const a = el[ativo];
    if (a.currentTime - (atual.seek || 0) < 4) return;
    preId = atual.id;
    const prox = linha(900).find(x => x.quando > new Date() && x.id !== atual.id);
    const outro = el[1 - ativo];
    if (prox && outro.paused) { const src = new URL(BASE + prox.f, location.href).href; if (outro.src !== src) { outro.src = src; outro.load(); } }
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

  window.SariemaRadio = {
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
