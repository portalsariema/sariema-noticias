// Rádio Sariema: a programação segue o relógio, então todo mundo ouve a mesma coisa na mesma hora.
// Na virada de cada hora: hora certa + Jornal da Sariema. No resto da hora: música, com vinheta a cada 3 músicas.
(() => {
  const R = (document.documentElement.dataset.raiz || "") + "radio/";
  const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
  let META = null, JORNAL = null, ligado = false, sobDemanda = null, atual = null, timer = 0;
  const el = [new Audio(), new Audio()];
  el.forEach(a => { a.preload = "auto"; a.crossOrigin = "anonymous"; });
  let ativo = 0;

  const fmtMin = s => s < 60 ? "menos de 1 min" : Math.round(s / 60) + " min";
  // embaralhamento que dá o mesmo resultado para todo mundo na mesma hora
  const sorte = n => () => ((n = (n * 1664525 + 1013904223) >>> 0) / 4294967296);
  const chave = d => d.getFullYear() * 1e6 + (d.getMonth() + 1) * 1e4 + d.getDate() * 100 + d.getHours();

  function grade(inicio) {
    const hh = String(inicio.getHours()).padStart(2, "0"), L = [];
    if (JORNAL && JORNAL.d) {
      L.push({ k: "hora", f: "horas/" + hh + ".mp3", d: META.horas[hh], t: "Hora certa", a: "Rádio Sariema" });
      L.push({ k: "jornal", f: "boletim.mp3?v=" + encodeURIComponent(JORNAL.gerado), d: JORNAL.d, t: "Jornal da Sariema", a: "Notícias de Coromandel e região" });
    }
    const rnd = sorte(chave(inicio)), M = META.musicas.slice();
    for (let i = M.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [M[i], M[j]] = [M[j], M[i]]; }
    const v = META.vinhetas, vin = [v.assinatura, v["assinatura-2"]].filter(Boolean);
    if (inicio.getMonth() === 11 && v.natal) L.push({ k: "vinheta", f: v.natal.f, d: v.natal.d, t: "Sariema Notícias", a: "Vinheta de Natal" });
    let soma = L.reduce((s, x) => s + x.d, 0), n = 0;
    for (let i = 0; soma < 3600; i++) {
      const m = M[i % M.length];
      L.push({ k: "musica", f: m.f, d: m.d, t: m.t, a: m.a }); soma += m.d; n++;
      if (n % 3 === 0 && soma < 3590 && vin.length) { const x = vin[(n / 3) % vin.length]; L.push({ k: "vinheta", f: x.f, d: x.d, t: "Sariema Notícias", a: "Cantou na Sariema, virou notícia" }); soma += x.d; }
    }
    let t = 0;
    for (const x of L) { x.ini = t; t += x.d; }
    return L;
  }

  // o que deve estar tocando agora (item, segundo dentro dele, quando termina a hora)
  function agora() {
    if (sobDemanda) return sobDemanda;
    const d = new Date(), h = new Date(d); h.setMinutes(0, 0, 0);
    const t = (d - h) / 1000, L = grade(h);
    for (const x of L) if (t < x.ini + x.d && x.ini < 3600) return { ...x, pos: t - x.ini, fim: Math.min(x.d, 3600 - x.ini), id: h.getTime() + ":" + x.ini };
    return null;
  }

  function fade(a, de, para, ms, depois) {
    const t0 = performance.now();
    const passo = () => { const p = Math.min(1, (performance.now() - t0) / ms); a.volume = de + (para - de) * p; p < 1 ? requestAnimationFrame(passo) : depois && depois(); };
    passo();
  }

  function tocar(item) {
    const velho = el[ativo], novo = el[ativo = 1 - ativo];
    atual = item;
    novo.src = R + item.f;
    novo.volume = 0;
    const comeca = () => { try { novo.currentTime = Math.max(0, item.pos || 0); } catch (e) {} novo.play().then(() => fade(novo, 0, 1, 400)).catch(() => pedeToque()); };
    novo.readyState >= 1 ? comeca() : novo.addEventListener("loadedmetadata", comeca, { once: true });
    if (!velho.paused) fade(velho, velho.volume, 0, 900, () => velho.pause());
    mostrar();
    if ("mediaSession" in navigator) {
      navigator.mediaSession.metadata = new MediaMetadata({ title: item.t, artist: item.a, album: "Rádio Sariema · ao vivo", artwork: [{ src: (document.documentElement.dataset.raiz || "") + "icone-512.png", sizes: "512x512", type: "image/png" }] });
    }
  }

  function vigiar() {
    if (!ligado) return;
    const q = agora();
    if (!q) return;
    const a = el[ativo];
    if (!atual || q.id !== atual.id) return tocar(q);
    if (sobDemanda && a.ended) { sobDemanda = null; return vigiar(); }
    // corta a última música no fim da hora, para o jornal entrar na hora certa
    if (!sobDemanda && q.pos >= q.fim - 0.8 && q.fim < q.d && a.volume > 0.5) fade(a, a.volume, 0, 700);
    // se travou (internet lenta), volta para o ponto certo
    if (!sobDemanda && !a.paused && Math.abs(a.currentTime - q.pos) > 6) try { a.currentTime = q.pos; } catch (e) {}
    mostrar();
  }

  async function carregar() {
    if (META) return true;
    try {
      const [m, j] = await Promise.all([fetch(R + "radio.json").then(r => r.json()), fetch(R + "boletim.json?" + Date.now()).then(r => r.ok ? r.json() : null).catch(() => null)]);
      META = m; JORNAL = j; return true;
    } catch (e) { return false; }
  }

  async function ligar(jornal) {
    if (!(await carregar())) return;
    ligado = true;
    sessionStorage.setItem("radio", "1");
    if (jornal && JORNAL) sobDemanda = { k: "jornal", f: "boletim.mp3?v=" + encodeURIComponent(JORNAL.gerado), d: JORNAL.d, t: "Jornal da Sariema", a: "Último jornal", pos: 0, fim: JORNAL.d, id: "jornal-" + Date.now() };
    atual = null;
    vigiar();
    clearInterval(timer); timer = setInterval(vigiar, 500);
  }

  function desligar() {
    ligado = false; sobDemanda = null; atual = null;
    sessionStorage.removeItem("radio");
    clearInterval(timer);
    el.forEach(a => fade(a, a.volume, 0, 300, () => a.pause()));
    mostrar();
  }

  function pedeToque() {
    $$("[data-radio-estado]").forEach(x => x.textContent = "Toque para continuar ouvindo");
    $$("[data-radio-play]").forEach(b => b.classList.add("pulsa"));
    ligado = false; clearInterval(timer);
  }

  function mostrar() {
    const tocando = ligado && atual;
    $$("[data-radio-play]").forEach(b => { b.setAttribute("aria-pressed", tocando ? "true" : "false"); b.setAttribute("aria-label", tocando ? "Parar a rádio" : "Ouvir a Rádio Sariema ao vivo"); b.classList.remove("pulsa"); });
    $$("[data-radio-estado]").forEach(x => x.textContent = tocando ? (atual.k === "musica" ? atual.t + " · " + atual.a : atual.t) : "Música e notícia o dia todo");
    document.documentElement.classList.toggle("radio-on", !!tocando);
    if (META) {
      const d = new Date(), falta = 3600 - (d.getMinutes() * 60 + d.getSeconds());
      $$("[data-radio-proximo]").forEach(x => x.textContent = JORNAL ? "Próximo jornal em " + fmtMin(falta) : "");
    }
  }

  function listaJornal() {
    const ul = $("[data-radio-manchetes]");
    if (!ul || !JORNAL) return;
    ul.innerHTML = "";
    for (const m of JORNAL.manchetes || []) {
      const li = document.createElement("li"), a = document.createElement("a");
      a.href = m.u; a.textContent = m.t; li.append(a); ul.append(li);
    }
    const g = $("[data-radio-gerado]");
    if (g && JORNAL.gerado) g.textContent = "Atualizado em " + new Date(JORNAL.gerado).toLocaleString("pt-BR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
  }

  document.addEventListener("click", e => {
    const p = e.target.closest("[data-radio-play]"), j = e.target.closest("[data-radio-jornal]");
    if (p) { e.preventDefault(); ligado ? desligar() : ligar(false); }
    if (j) { e.preventDefault(); ligar(true); }
  });
  el.forEach(a => a.addEventListener("ended", () => setTimeout(vigiar, 50)));
  if ("mediaSession" in navigator) {
    navigator.mediaSession.setActionHandler("play", () => ligar(false));
    navigator.mediaSession.setActionHandler("pause", desligar);
    navigator.mediaSession.setActionHandler("stop", desligar);
  }
  carregar().then(ok => {
    if (!ok) { $$(".radiof").forEach(x => x.hidden = true); return; }
    listaJornal(); mostrar(); setInterval(mostrar, 30000);
    if (sessionStorage.getItem("radio")) ligar(false); // continua ao trocar de página
  });
})();
