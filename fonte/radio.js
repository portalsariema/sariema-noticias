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
      const p = e.target.closest("[data-radio-play]"), j = e.target.closest("[data-radio-jornal],[data-radio-ouvir],[data-radio-arq]"), a = e.target.closest("a[href]");
      if (p) { e.preventDefault(); R.alternar(); }
      else if (j) { e.preventDefault(); R.ligar(j.dataset.radioArq ? JSON.parse(j.dataset.radioArq) : j.dataset.radioOuvir || true); }
      else if (a && a.origin !== location.origin && !a.target) a.target = "_blank"; // site de fora abre em outra aba
    });
    D.addEventListener("input", e => { if (e.target.matches("[data-radio-vol]")) R.volume(e.target.value / 100); });
    const sync = () => R.pagina(window);
    D.readyState === "loading" ? D.addEventListener("DOMContentLoaded", sync) : sync();
    return;
  }

  const BASE = (H.dataset.raiz || "") + "radio/";
  const $$ = s => [...D.querySelectorAll(s)];
  const CICLO = 1500, CRUZA = 5; // CRUZA: segundos de passagem de uma faixa para a outra
  let META = null, JORNAL = null, ligado = false, sobDemanda = null, atual = null, timer = 0, moldura = null;
  const el = [new Audio(), new Audio()];
  el.forEach(a => { a.preload = "auto"; a.crossOrigin = "anonymous"; }); // anonymous: deixa o estúdio do painel medir o volume (VU)
  let ativo = 0, mestre = 1;
  try { mestre = Math.max(0, Math.min(1, Number(localStorage.getItem("radio-vol") ?? 1))); } catch (e) {}
  function volume(v) { // controle de volume do player (fica guardado no aparelho)
    mestre = Math.max(0, Math.min(1, v)); try { localStorage.setItem("radio-vol", mestre); } catch (e) {}
    el.forEach(a => { a.volume = (a._rel ?? 0) * mestre; });
    todos("[data-radio-vol]").forEach(x => { if (Number(x.value) !== Math.round(mestre * 100)) x.value = Math.round(mestre * 100); });
  }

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
    const H = META.humor || [], J = JORNAL || {}, v = "?v=" + encodeURIComponent(J.gerado || ""), G = META.grade || { h: true, e: true, r: true };
    const riso = () => G.h && H.length ? { k: "humor", ...H[(ini.getDate() * 5 + c) % H.length] } : null;
    if (n === 1) return c % 2 === 0 || !J.e || !G.e ? riso() : { k: "esporte", f: J.e.f + v, d: J.e.d, t: "Sariema Esportes", a: "Resultados e próximos jogos" };
    if (n === 3 && c % 3 === 1 && J.r && G.r) return { k: "radar", f: J.r.f + v, d: J.r.d, t: "Radar BR-365", a: "O balanço da rodovia" };
    return null;
  }

  let cache = null, FQ = { L: [], D: null, i: 0 }, naFila = new Set();
  function filaVe(T) { // próxima música da fila programada do painel (sem tirar), para o espaço de música que começa em T (segundos)
    if (!FQ.D || T < FQ.D || FQ.i >= FQ.L.length) return null;
    return { ...FQ.L[FQ.i], qi: FQ.i };
  }
  function programa(dia) { // a programação do dia inteiro, montada uma vez: nenhuma música é cortada, o bloco termina quando a música acaba
    const chave = dia.getTime() + "|" + (JORNAL && JORNAL.gerado) + "|" + META.musicas.length + "|" + (AOVIVO && AOVIVO.versao);
    if (cache && cache.chave === chave) return cache.L;
    const D = AOVIVO && AOVIVO.desde ? Date.parse(AOVIVO.desde) / 1000 : null, meia = dia.getTime() / 1000;
    let qi0 = 0;
    if (D && D < meia) qi0 = D >= meia - 86400 ? programa(new Date(dia.getTime() - 86400000)).filter(x => x.fila).length : 1e9;
    FQ = { L: (AOVIVO && AOVIVO.fila) || [], D, i: qi0 };
    naFila = new Set(FQ.L.map(x => x.f)); // escolhida no estúdio: não repete no automático
    const ordem = ordemDoDia(dia), L = [];
    let cursor = 0;
    for (let h = 0; h < 24; h++) { // a grade é por hora cheia (pedido de 01/12): 15 min de notícia/comercial/vinheta + 45 min de música
      const b = bloco(h, dia, ordem, cursor); cursor = b.cursor;
      for (const x of b.L) L.push({ ...x, s: h * 3600 + x.ini, id: dia.getTime() + ":" + h + ":" + x.ini });
    }
    cache = { chave, L };
    return L;
  }

  function linha(ate) { // o que toca de agora até 'ate' segundos à frente
    const d = new Date(Date.now() + aj()), dia = meiaNoite(d), seg = (d - dia) / 1000;
    let L = programa(dia).filter(x => x.s + x.d > seg && x.s < seg + ate).map(x => ({ ...x, pos: 0, fim: x.d, quando: new Date(dia.getTime() + x.s * 1000) }));
    const RI = roteiroItens(); // com roteiro editado: no lugar dele, mostra a ordem escolhida
    if (RI) { const a = RI[0].ini, b = RI[RI.length - 1].ini + RI[RI.length - 1].d * 1000, agoraMs = d.getTime(); L = [...L.filter(x => x.quando.getTime() < a), ...RI.filter(x => x.ini + x.d * 1000 > agoraMs && x.ini < agoraMs + ate * 1000).map(x => ({ ...x, pos: 0, fim: x.d, quando: new Date(x.ini), s: (x.ini - dia.getTime()) / 1000, id: "rot-" + AOVIVO.versao + "-" + x.i, rot: 1 })), ...L.filter(x => x.quando.getTime() >= b)].sort((p, q) => p.quando - q.quando); }
    return L;
  }

  const NOMES = { jornal: "📰", humor: "😂", esporte: "⚽", radar: "🛣️", musica: "🎵", fe: "🙏", oferecimento: "⭐", agro: "🌾", classificados: "🏷️", pausa: "⏸" };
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

  function vinhetaDa(ini, n) { // Natal (até 6/1) e slogan se revezam
    // 07/12/2026 (pedido dela): Natal até 30/12; na véspera de Ano Novo (31/12) até 6/1, Réveillon (se ainda não tiver, segue o Natal)
    const reveillon = ((ini.getMonth() === 11 && ini.getDate() === 31) || (ini.getMonth() === 0 && ini.getDate() <= 6)) && (META.reveillon || []).length;
    const natal = (ini.getMonth() === 11 || (ini.getMonth() === 0 && ini.getDate() <= 6)) && (reveillon ? META.reveillon : META.natal || []).length, S = META.slogan || [];
    const RP = META.rapidas || [], usaNatal = natal && n % 3 === 1, L = n % 3 === 0 && RP.length ? RP : usaNatal ? (reveillon ? META.reveillon : META.natal) : S.length ? S : RP.length ? RP : [META.vinhetas.assinatura]; // rápidas, Natal e slogan se revezam
    const x = L[(ini.getDate() * 3 + ini.getHours() * 5 + n) % L.length];
    return { k: "vinheta", f: x.f, d: x.d, t: "Rádio Sariema", a: usaNatal ? "Boas festas!" : "A Sariema cantou, a notícia chegou!" };
  }

  function bloco(h, dia, ordem, cursor) { // UMA HORA: ~15 min (oferecimento, hora certa, jornal, comerciais, esporte/radar, vinhetas) + ~45 min de música
    const ini = new Date(dia.getTime() + h * 3600000), L = [], FIM = 3600;
    let t = 0, nv = 0;
    const por = x => { if (x) { L.push({ ...x, ini: t }); t += x.d - (x.k === "musica" && x.d > 30 ? CRUZA : 0); } }; // a música cruza 5 s com o próximo áudio
    const J = JORNAL || {}, v = "?v=" + encodeURIComponent(J.gerado || ""), G = META.grade || {};
    // hora cheia: oferecimento + sinal + hora certa
    const OF = META.oferecimento || [];
    if (OF.length) { const x = OF[(ini.getDate() + h) % OF.length]; por({ k: "oferecimento", f: x.f, d: x.d, t: "Oferecimento", a: x.a }); }
    por({ k: "sinal", f: META.bipes.f, d: META.bipes.d, t: "Rádio Sariema", a: "Hora certa" });
    const VZ = META.vazei || {}, vz = x => x && { k: "vinheta", f: x.f, d: x.d, t: "Hora certa", a: "Oferecimento: Vazei" }; // hora certa com oferecimento do app Vazei (07/12)
    por(vz(VZ.cheia));
    const hc = hora(new Date(ini.getTime() + t * 1000)); if (hc) por({ ...hc, cheia: 1 });
    // Programa de Fé: 6h, 12h e 18h
    const FE = META.fe; if (FE) { const x = h === 6 ? FE.manha && FE.manha[(ini.getDay() + 6) % 7] : h === 12 ? FE.angelus : h === 18 ? FE.ave : null; if (x) por({ k: "fe", f: x.f, d: x.d, t: x.t, a: x.a }); }
    // ~5 min de notícias
    // edições principais (7h, 12h e 18h): jornal com as vozes do Gemini, se foi gravado para este dia e hora
    const P = J.p, dd = ini.getFullYear() + "-" + String(ini.getMonth() + 1).padStart(2, "0") + "-" + String(ini.getDate()).padStart(2, "0");
    // 07/12/2026 (decisão dela): a última edição com as vozes novas repete em toda hora até a próxima (7h, 12h, 18h; de madrugada, a das 18h de ontem)
    const ont = new Date(ini.getTime() - 864e5), dOnt = ont.getFullYear() + "-" + String(ont.getMonth() + 1).padStart(2, "0") + "-" + String(ont.getDate()).padStart(2, "0");
    const valeP = P && (P.dia === dd || (P.dia === dOnt && h < 7));   // a edição é gravada 1 h antes: na hora da gravação ela já entra (é a mais nova)
    const j = (valeP ? P : null) || J[h % 2 ? "b" : "a"] || J.a; if (j) por({ k: "jornal", f: j.f + v, d: j.d, t: "Jornal da Sariema", a: "Notícias de Coromandel e região" });
    por(vinhetaDa(ini, nv++));
    // ~5 min de comerciais (os do painel primeiro, depois as chamadas da casa)
    // intervalo comercial: UM comercial por hora até termos anunciantes (pedido de 01/12): campanha da casa ativa, ou os do painel, ou uma chamada da casa, sempre diferente da hora anterior
    const casa = (META.comerciais_casa || []).filter(x => !x.ate || ini <= new Date(x.ate + "T23:59:59")).map(x => ({ k: "comercial", f: x.f, d: x.d, t: x.t, a: "Comercial" }));
    const CO = casa.length ? casa : (META.comerciais || []).length ? META.comerciais.map(x => ({ k: "comercial", f: x.f, d: x.d, t: x.t, a: "Comercial" })) : (META.chamadas || []).map(x => ({ k: "chamada", f: x.f, d: x.d, t: "Sariema Notícias", a: x.a }));
    if (CO.length) por(CO[(ini.getDate() * 24 + h) % CO.length]);
    por(vinhetaDa(ini, nv++));
    // ~5 min: esporte (horas pares) ou Radar BR-365 (ímpares), com vinhetas
    if (h % 2 === 0 && J.e && G.e !== false) por({ k: "esporte", f: J.e.f + v, d: J.e.d, t: "Sariema Esportes", a: "Resultados e próximos jogos" });
    else if (J.r && G.r !== false) por({ k: "radar", f: J.r.f + v, d: J.r.d, t: "Radar BR-365", a: "O trecho com pedágio" });
    if (J.g && h >= 5 && h <= 20 && h % 3 === 0) por({ k: "agro", f: J.g.f + v, d: J.g.d, t: "Sariema Agro", a: "Campo, estradas rurais e mercado" }); // 6h, 9h, 12h, 15h e 18h
    if (J.c && [10, 14, 17].includes(h)) por({ k: "classificados", f: J.c.f + v, d: J.c.d, t: "Classificados Sariema", a: "Compre, venda e troque na região" }); // 10h, 14h e 17h
    const H2 = META.humor || []; if (H2.length && G.h !== false) por({ k: "humor", ...H2[(ini.getDate() * 5 + h) % H2.length] });
    por(vinhetaDa(ini, nv++));
    // ~45 min de música, até a próxima hora cheia, sem cortar nenhuma: escolhe as que cabem
    let n = 0;
    while (FIM - t > 25) {
      const resta = FIM - t, T = dia.getTime() / 1000 + h * 3600 + t;
      let m = null, fq = filaVe(T);
      if (fq && fq.d <= resta) { m = { ...fq, fila: 1 }; FQ.i++; }
      else {
        for (let k = 0; k < Math.min(60, ordem.length); k++) { const x = ordem[(cursor + k) % ordem.length]; if (x.d <= resta && !naFila.has(x.f)) { if (k) { const a = cursor % ordem.length, b = (cursor + k) % ordem.length; [ordem[a], ordem[b]] = [ordem[b], ordem[a]]; } m = ordem[cursor % ordem.length]; cursor++; break; } }
      }
      if (!m) { // nenhuma música cabe: completa com vinhetas curtas até a hora cheia
        const vt = vinhetaDa(ini, nv++); if (vt.d <= resta) { por(vt); continue; } break;
      }
      por({ k: "musica", f: m.f, d: m.d, t: m.t, a: m.a, ...(m.fila ? { fila: 1, qi: m.qi } : {}) });
      n++;
      if (n % 3 === 0 && FIM - t > 240) { por(vz(VZ.curta)); por(hora(new Date(ini.getTime() + t * 1000))); por(vz(VZ.fim)); por(vinhetaDa(ini, nv++)); } // a cada 3 músicas: hora certa + vinheta
    }
    return { L, cursor, ini, T: FIM };
  }

  // fila ao vivo do painel: o que a redação mandou tocar agora, para todo mundo; quando acaba, volta ao automático
  let AOVIVO = null, pulou = false, cruzando = false;
  async function buscaAoVivo() {
    const pega = u => fetch(u, { cache: "no-store" }).then(r => r.ok ? r.json() : null).catch(() => null);
    const j = await pega("https://fxhweyshnyzozubbtglu.supabase.co/storage/v1/object/public/sariema-media/radio/ao-vivo.json?t=" + Math.floor(Date.now() / 5000)) || (H.dataset.api ? await pega(H.dataset.api + "/publico/radio") : null);
    if (j && (!AOVIVO || j.versao !== AOVIVO.versao)) { pulou = !!(AOVIVO && j.ajuste && (!AOVIVO.ajuste || j.ajuste.seg !== AOVIVO.ajuste.seg)); AOVIVO = j; }
  }
  function doPainel(seg) { // item da fila ao vivo neste instante (seg = agora em ms)
    const x = AOVIVO && AOVIVO.agora; if (!x || !x.inicio) return null;
    const t = (seg - Date.parse(x.inicio)) / 1000;
    return t >= 0 && t < x.d ? { k: "musica", f: x.f, d: x.d, t: x.t, a: x.a || "Rádio Sariema", pos: t, fim: x.d, id: "ao-vivo-" + AOVIVO.versao, s: 0 } : null;
  }

  const aj = () => { const a = AOVIVO && AOVIVO.ajuste; return a && a.dia === meiaNoite(new Date()).getTime() ? a.seg * 1000 : 0; }; // botão Pular do estúdio
  function espera(ms, desde) { // vinheta de espera + música instrumental, em repetição, a partir de "desde" (ms)
    const V = META.fora_do_ar, E = META.espera || []; if (!V) return null;
    const seq = []; (E.length ? E : [null]).forEach(e => { seq.push({ k: "vinheta", ...V }); if (e) seq.push({ k: "musica", ...e }); });
    const tot = seq.reduce((s, x) => s + x.d, 0), dec = Math.max(0, (ms - desde) / 1000), volta = Math.floor(dec / tot); let t = dec % tot;
    for (const [i, x] of seq.entries()) { if (t < x.d) return { ...x, pos: t, fim: x.d, id: "espera-" + desde + "-" + volta + "-" + i, s: 0 }; t -= x.d; }
    return null;
  }
  function foraDoAr(ms) { // transmissão pausada no estúdio: vinheta de manutenção + música instrumental de espera, em repetição
    const V = META.fora_do_ar, E = META.espera || []; if (!V) return null;
    const seq = []; (E.length ? E : [null]).forEach(e => { seq.push({ k: "vinheta", ...V }); if (e) seq.push({ k: "musica", ...e }); });
    const tot = seq.reduce((s, x) => s + x.d, 0), dec = Math.max(0, (ms - (AOVIVO.versao || ms)) / 1000), volta = Math.floor(dec / tot); let t = dec % tot;
    for (const [i, x] of seq.entries()) { if (t < x.d) return { ...x, pos: t, fim: x.d, id: "off-" + AOVIVO.versao + "-" + volta + "-" + i, s: 0 }; t -= x.d; }
    return null;
  }
  function roteiroItens() { // programação editada no estúdio (ordem escolhida à mão): lista com o início de cada item, em ms
    const R = AOVIVO && AOVIVO.roteiro; if (!R || !R.inicio || !(R.itens || []).length) return null;
    let t = Date.parse(R.inicio); return R.itens.map((x, i) => { const it = { ...x, ini: t, i }; t += x.d * 1000; return it; });
  }
  function doRoteiro(ms) {
    const L = roteiroItens(); if (!L) return null;
    for (const x of L) {
      if (x.k === "pausa") { if (ms >= x.ini) { const e = espera(ms, x.ini); return e && { ...e, pausa: 1 }; } continue; } // pausa: a rádio espera o operador (vinheta + música de espera)
      if (ms >= x.ini && ms < x.ini + x.d * 1000) return { ...x, pos: (ms - x.ini) / 1000, fim: x.d, id: "rot-" + AOVIVO.versao + "-" + x.i, s: 0, rot: 1 };
    }
    return null;
  }
  function agora() {
    if (sobDemanda) return sobDemanda;
    if (AOVIVO && AOVIVO.off && META.fora_do_ar) return foraDoAr(Date.now());
    const ro = doRoteiro(Date.now() - atraso * 1000 + aj()); if (ro) return ro;
    const mp = doPainel(Date.now() - atraso * 1000); if (mp) return mp;
    const d = new Date(Date.now() - atraso * 1000 + aj()), dia = meiaNoite(d), seg = (d - dia) / 1000;
    let achou = null; for (const x of programa(dia)) { if (x.s > seg) break; if (seg < x.s + x.d) achou = x; }
    return achou ? { ...achou, pos: seg - achou.s, fim: achou.d } : null;
  }
  let atraso = 0; // internet lenta: cada ouvinte pode ficar uns segundos atrás do relógio, mas nada é cortado

  function fade(a, de, para, ms, depois) {
    const t0 = performance.now();
    // volume relativo (0 a 1) vezes o volume escolhido pela pessoa; com timer, e não requestAnimationFrame, para funcionar com o app minimizado
    clearInterval(a._fade);
    const poe = v => { a._rel = Math.max(0, Math.min(1, v)); a.volume = a._rel * mestre; };
    if (document.hidden || ms <= 0) { poe(para); depois && depois(); return; }
    a._fade = setInterval(() => { const p = Math.min(1, (performance.now() - t0) / ms); poe(de + (para - de) * p); if (p >= 1) { clearInterval(a._fade); depois && depois(); } }, 40);
  }

  let ultimaHora = 0;
  function tocar(item) {
    const cruz = cruzando; cruzando = false;
    if (item.k === "hora") ultimaHora = Date.now();
    if (item.k === "hora" && !item.fixo) { const h = hora(new Date()); if (h) item = { ...item, f: h.f, seek: h.seek, d: h.d, fim: h.d, pos: 0, fixo: 1 }; } // usa também a duração da fala certa (senão corta ou vaza a do minuto seguinte) // hora certa = a hora de agora, nunca atrasada
    // celular com tela bloqueada ou app em segundo plano: o navegador só deixa continuar no MESMO player que a pessoa ligou.
    // Então, escondido (ou no iPhone), troca a faixa no mesmo player, sem transição; com a tela aberta, faz a transição suave com os dois.
    const unico = document.hidden || /iPhone|iPad|iPod/.test(navigator.userAgent);
    const velho = el[ativo], novo = unico ? velho : el[ativo = 1 - ativo];
    atual = item; tentativas = 0;
    const src = /^https?:/.test(item.f) ? item.f : new URL(BASE + item.f, location.href).href;
    if (novo.src !== src) novo.src = src;
    novo.volume = 0; novo._rel = 0;
    const comeca = () => {
      try { novo.currentTime = (item.seek || 0) + Math.max(0, item.pos || 0); } catch (e) {}
      novo.play().then(() => fade(novo, 0, 1, unico ? 0 : cruz ? 1500 : item.k === "musica" ? 500 : 120)).catch(falhou);
    };
    novo.readyState >= 1 ? comeca() : novo.addEventListener("loadedmetadata", comeca, { once: true });
    if (!unico && !velho.paused) fade(velho, velho._rel ?? 1, 0, cruz ? CRUZA * 1000 : item.k === "musica" ? 900 : 250, () => velho.pause());
    mostrar();
    if ("mediaSession" in navigator) navigator.mediaSession.metadata = new MediaMetadata({ title: item.t, artist: item.a || "Rádio Sariema", album: "Rádio Sariema · ao vivo", artwork: [{ src: (H.dataset.raiz || "") + "icone-512.png", sizes: "512x512", type: "image/png" }] });
  }

  function vigiar() {
    if (!ligado) return;
    const a = el[ativo];
    if (sobDemanda && atual && atual.id === sobDemanda.id && (a.ended || a.currentTime >= (sobDemanda.seek || 0) + sobDemanda.d - 0.2)) { sobDemanda = null; atual = null; } // acabou o áudio escolhido: volta ao ao vivo
    let q = agora();
    if (!q) return;
    for (let k = 0; k < 5 && q && ruins.has(q.f) && !sobDemanda; k++) { atraso -= q.d - q.pos + 0.1; q = agora(); } // pula o que não carrega
    if (q && q.k === "hora" && !q.cheia && !sobDemanda && (!atual || q.id !== atual.id) && Date.now() - ultimaHora < 240000) { atraso -= q.d - q.pos + 0.1; q = agora(); } // nunca repete a hora certa em menos de 4 minutos
    if (!q) return;
    if (atual && !sobDemanda && q.id === atual.id && a.ended && q.d - q.pos > 0.3) { atraso -= q.d - q.pos; q = agora(); } // acabou antes: emenda já a próxima, sem buraco
    if (!q) return;
    if (!atual || q.id !== atual.id) {
      const restaV = atual ? (atual.seek || 0) + atual.d - a.currentTime : 0, passagem = atual && atual.k === "musica" && restaV <= CRUZA + 0.5 && !(document.hidden || /iPhone|iPad|iPod/.test(navigator.userAgent));
      if (passagem) cruzando = true;
      if (atual && !sobDemanda && atual.s !== undefined && !String(q.id).startsWith("ao-vivo") && !pulou && !passagem) { // ordem do painel entra na hora, com transição suave
        const resta = (atual.seek || 0) + atual.d - a.currentTime;
        if (!a.paused && !a.ended && resta > 0.35 && q.pos < 30) return; // a faixa ainda está tocando (internet lenta): espera ela terminar, nunca corta
        if (q.pos > 0 && q.pos < 30) { atraso += q.pos; q = { ...q, pos: 0 }; } // e a próxima começa do começo
      }
      if ((q.pos >= 30 || atraso > 60) && atraso) { atraso = 0; q = agora(); if (!q) return; } // ficou atrás demais (ficou sem internet): volta para o ao vivo
      pulou = false; return tocar(q);
    }
    if (q.k === "hora" && atual.k === "hora" && a.currentTime > (atual.seek || 0) + atual.d - 0.25 && a._rel > 0) { clearInterval(a._fade); a._rel = 0; a.volume = 0; } // não deixa vazar a próxima fala do relógio
    preCarregar();
  }

  async function carregar() {
    if (META) return true;
    try {
      const [m, j] = await Promise.all([fetch(BASE + "radio.json").then(r => r.json()), fetch(BASE + "boletim.json?" + Date.now()).then(r => r.ok ? r.json() : null).catch(() => null)]);
      if (j && !j.a && j.d) j.a = { f: "boletim.mp3", d: j.d, manchetes: j.manchetes };
      // o que foi enviado no painel da rádio: músicas por pasta, comerciais e a programação
      const nv = await fetch(BASE + "nuvem.json?h=" + Math.floor(Date.now() / 6e5)).then(r => r.ok ? r.json() : null).catch(() => null), g = (nv && nv.grade) || {};
      const off = String(g.off || "").split(",").filter(Boolean), minhas = ((nv && nv.musicas) || []).filter(x => !off.includes(x.p));
      const todas = (g.b === "0" ? [] : m.musicas).concat(minhas);
      if (todas.length) m.musicas = todas;
      m.comerciais = (nv && nv.comerciais) || [];
      m.grade = { c: g.c === undefined ? 2 : Number(g.c) || 0, h: g.h !== "0", e: g.e !== "0", r: g.r !== "0" };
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
    ligado = true; atraso = 0;
    conta();
    // celular (iPhone): destrava os dois players no toque, senão a troca de faixa com a tela bloqueada fica muda
    [el[ativo]].forEach(a => { if (a.paused) { if (!a.src) a.src = new URL(BASE + META.bipes.f, location.href).href; a.muted = true; a.play().then(() => { a.pause(); a.muted = false; }).catch(() => { a.muted = false; }); } });
    try { sessionStorage.setItem("radio", "1"); } catch (e) {}
    if (jornal && typeof jornal === "object") sobDemanda = { k: "jornal", a: "Rádio Sariema", pos: 0, fim: jornal.d, ...jornal, id: "sob-" + Date.now() }; // um áudio escolhido na lista
    else if (jornal) { // ouvir quando quiser: jornal completo (a), giro (b), esporte (e), radar (r) ou um causo da Hora do Riso (h)
      const k = jornal === true ? "a" : jornal, NOME = { a: ["Jornal da Sariema", "Últimas notícias"], b: ["Giro de notícias", "Jornal da Sariema"], e: ["Sariema Esportes", "Resultados e próximos jogos"], r: ["Radar BR-365", "O balanço da rodovia"], g: ["Sariema Agro", "Campo e mercado"], c: ["Classificados Sariema", "Compre, venda e troque"], h: ["As Presepadas do Doutor Pequi", "Humor da Rádio Sariema"] }[k];
      const H = META.humor || [], j = k === "h" ? H[Math.floor(Math.random() * H.length)] : JORNAL && ((k === "a" && JORNAL.p) || JORNAL[k]);  // "Últimas notícias" = a edição nova, se houver
      if (j && NOME) sobDemanda = { k: k === "h" ? "humor" : "jornal", f: j.f + (k === "h" ? "" : "?v=" + encodeURIComponent(JORNAL.gerado)), d: j.d, t: NOME[0], a: NOME[1], pos: 0, fim: j.d, id: "sob-" + k + "-" + Date.now() };
    }
    atual = null;
    vigiar();
    clearInterval(timer); timer = setInterval(vigiar, 250);
    clearInterval(ligar.lista); ligar.lista = setInterval(async () => { if (!ligado) return; const velho = META; META = null; if (!(await carregar())) META = velho; ruins.clear(); }, 1800000); // lista sempre atualizada
    buscaAoVivo(); clearInterval(ligar.av); ligar.av = setInterval(() => { if (ligado) buscaAoVivo(); }, 10000);
    abrirMoldura();
  }

  // relatório do painel: quantas pessoas ligaram a rádio, quanto tempo ouviram e em que hora (sem dado pessoal)
  const API = H.dataset.api || "";
  const visita = p => { if (API && location.protocol === "https:" && navigator.doNotTrack !== "1" && !/bot|crawl|spider|headless/i.test(navigator.userAgent)) fetch(API + "/publico/visita", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ p: "pagina:radio/" + p }), keepalive: true }).catch(() => {}); };
  const horas = new Set(); let relogioOuv = 0;
  function conta() {
    try { if (!sessionStorage.getItem("rv")) { sessionStorage.setItem("rv", "1"); visita("ouvinte"); } } catch (e) {}
    const hora = () => { const h = "h" + dois(new Date().getHours()); if (!horas.has(h)) { horas.add(h); visita(h); } };
    hora(); clearInterval(relogioOuv);
    relogioOuv = setInterval(() => { if (ligado && !el[ativo].paused) { visita("min"); hora(); } }, 300000);
  }

  function desligar() {
    ligado = false; sobDemanda = null; atual = null;
    try { sessionStorage.removeItem("radio"); } catch (e) {}
    clearInterval(timer);
    el.forEach(a => fade(a, a._rel ?? 1, 0, 300, () => a.pause()));
    mostrar();
  }

  // se o celular recusar ou a internet falhar, tenta de novo sozinho antes de pedir toque
  let tentativas = 0, ultimoTempo = Date.now();
  const ruins = new Set(); // áudios que não carregaram (ex.: saíram da lista): são pulados
  function falhou(e) {
    if (!ligado) return;
    if (e && e.name === "NotAllowedError") { if (tentativas++ >= 2) return pedeToque(); return setTimeout(() => { if (ligado) { atual = null; vigiar(); } }, 1500); }
    if (atual && atual.f) ruins.add(atual.f);
    tentativas++;
    setTimeout(async () => { if (!ligado) return; if (tentativas > 2) { META = null; await carregar(); } atual = null; vigiar(); }, Math.min(8000, 1000 * tentativas)); // nunca desiste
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
      const pj = linha(3600).find(x => x.k === "jornal" && x.quando > new Date()), falta = pj ? (pj.quando - new Date()) / 1000 : 0;
      todos("[data-radio-proximo]").forEach(x => x.textContent = pj ? "Próximo jornal em " + (falta < 60 ? "menos de 1 min" : Math.round(falta / 60) + " min") : "");
    }
    listaJornal();
    listaArquivo();
    listaGrade();
    todos("[data-radio-vol]").forEach(x => { if (document.activeElement !== x) x.value = Math.round(mestre * 100); });
  }

  let preId = null;
  function preCarregar() { // deixa a próxima faixa baixando no outro player, para não travar na troca
    if (!ligado || sobDemanda || !atual || preId === atual.id) return;
    const a = el[ativo];
    if (a.currentTime - (atual.seek || 0) < 4) return;
    preId = atual.id;
    const prox = linha(900).find(x => x.quando > new Date() && x.id !== atual.id);
    const outro = el[1 - ativo];
    if (prox && outro.paused) { const src = /^https?:/.test(prox.f) ? prox.f : new URL(BASE + prox.f, location.href).href; if (outro.src !== src) { outro.src = src; outro.load(); } }
  }

  function listaArquivo() { // ouvir depois: todas as piadas e os programetes das últimas 48 horas, por dia
    for (const box of todos("[data-radio-arquivo]")) {
      if (!META || box.dataset.ok === (JORNAL && JORNAL.gerado || "x")) continue;
      box.dataset.ok = JORNAL && JORNAL.gerado || "x"; box.textContent = "";
      const doc = box.ownerDocument, mk = (t, o = {}, ...f) => { const x = Object.assign(doc.createElement(t), o); x.append(...f); return x; };
      const bt = (rot, item) => { const b = mk("button", { type: "button", textContent: "▶ " + rot }); b.dataset.radioArq = JSON.stringify(item); return b; };
      const dia = g => { const d = new Date(g), h = new Date(); const dd = Math.round((new Date(h.toDateString()) - new Date(d.toDateString())) / 864e5); return dd === 0 ? "Hoje" : dd === 1 ? "Ontem" : d.toLocaleDateString("pt-BR"); };
      const hh = g => new Date(g).toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });
      const NOME = { e: ["⚽ Sariema Esportes", "Sariema Esportes"], r: ["🛣️ Radar BR-365", "Radar BR-365"], a: ["📰 Jornal da Sariema", "Jornal da Sariema"], g: ["🌾 Sariema Agro", "Sariema Agro"], c: ["🏷️ Classificados Sariema", "Classificados Sariema"] };
      for (const k of ["c", "g", "e", "r", "a"]) {
        const L = ((JORNAL && JORNAL.hist) || []).filter(h => h.k === k); if (!L.length) continue;
        const sec = mk("details", {}, mk("summary", { textContent: NOME[k][0] + " · últimos 2 dias" }));
        let ult = "";
        for (const h of L) { const d = dia(h.g); if (d !== ult) { sec.append(mk("h3", { textContent: d })); ult = d; } sec.append(bt(hh(h.g), { f: h.f, d: h.d, t: NOME[k][1], a: d + ", " + hh(h.g) })); }
        box.append(sec);
      }
      const H = META.humor || [];
      if (H.length) { const sec = mk("details", {}, mk("summary", { textContent: "😂 Doutor Pequi · todas as " + H.length + " esquetes" })); H.forEach((x, i) => sec.append(bt((i + 1) + ". " + (x.a || "Esquete"), { f: x.f, d: x.d, t: "As Presepadas do Doutor Pequi", a: x.a }))); box.append(sec); }
    }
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
    ligar, desligar, volume, alternar: () => (ligado ? desligar() : ligar(false)),
    // para o estúdio do painel: a mesma grade que os ouvintes escutam
    carregar, linha, programa, aoVivo: () => AOVIVO, setAoVivo: j => { if (AOVIVO && j.ajuste && (!AOVIVO.ajuste || j.ajuste.seg !== AOVIVO.ajuste.seg)) pulou = true; AOVIVO = j; }, buscaAoVivo, item: () => (META ? agora() : null), tocando: () => (ligado ? atual : null), audio: () => el[ativo], meta: () => ({ META, JORNAL }),
    pagina(w) { // a página de dentro mudou: atualiza o endereço e o título de fora
      try { history.replaceState(null, "", w.location.href); D.title = w.document.title; } catch (e) {}
      mostrar();
    },
  };
  D.addEventListener("click", e => {
    const p = e.target.closest("[data-radio-play]"), j = e.target.closest("[data-radio-jornal],[data-radio-ouvir],[data-radio-arq]");
    if (p) { e.preventDefault(); ligado ? desligar() : ligar(false); }
    if (j) { e.preventDefault(); ligar(j.dataset.radioArq ? JSON.parse(j.dataset.radioArq) : j.dataset.radioOuvir || true); }
  });
  D.addEventListener("input", e => { if (e.target.matches("[data-radio-vol]")) volume(e.target.value / 100); });
  el.forEach(a => a.addEventListener("ended", () => vigiar())); // na hora, sem esperar o relógio (tela bloqueada)
  document.addEventListener("visibilitychange", () => { if (!document.hidden && ligado && el[ativo].paused) { atual = null; vigiar(); } }); // voltou para a tela: garante que está tocando
  el.forEach(a => { a.addEventListener("error", () => falhou()); a.addEventListener("timeupdate", () => { ultimoTempo = Date.now(); }); });
  setInterval(() => { const a = el[ativo]; if (ligado && !a.paused && Date.now() - ultimoTempo > 15000) { ultimoTempo = Date.now(); atual = null; vigiar(); } }, 5000); // travou (internet fraca): retoma sozinho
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
