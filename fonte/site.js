(() => {
  const $ = (s, p = document) => p.querySelector(s), $$ = (s, p = document) => [...p.querySelectorAll(s)];
  const raiz = document.documentElement.dataset.raiz || "", ZAP = "5534920043717";
  const el = (t, o = {}, ...f) => { const x = Object.assign(document.createElement(t), o); x.append(...f); return x; };
  const hoje = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; };
  const ligacao = v => { v = (v || "").trim(); if (!v) return ""; if (/^https?:\/\//i.test(v)) return v; const n = v.replace(/\D/g, ""); if (/^[\d\s()+.-]+$/.test(v) && n.length >= 10) return "https://wa.me/" + (n.length <= 11 ? "55" + n : n); return /^[\w.-]+\.[a-z]{2,}/i.test(v) ? "https://" + v : ""; };
  const imagem = a => /^img\/anuncios\/[\w.-]+$/.test(a || "") ? raiz + a : "";

  // data, menu e tempo
  const dt = $("#data"); if (dt) { const s = new Date().toLocaleDateString("pt-BR", { weekday: "long", day: "numeric", month: "long" }); dt.textContent = s[0].toUpperCase() + s.slice(1); }
  // horário vivo, como nos grandes portais: "há 12 min", "há 3 h"; a notícia da última hora ganha o ponto vermelho
  const relogio = () => $$("main time[datetime]").forEach(t => {
    if (t.closest(".datas,.hmv")) return; const d = new Date(t.getAttribute("datetime") + (t.getAttribute("datetime").length <= 16 ? ":00-03:00" : "")), m = (Date.now() - d) / 6e4;
    if (!t.dataset.orig) t.dataset.orig = t.textContent; if (!(m >= 0)) return;
    t.textContent = m < 1 ? "agora" : m < 60 ? `há ${Math.floor(m)} min` : m < 1440 ? `há ${Math.floor(m / 60)} h` : t.dataset.orig; t.title = t.dataset.orig; t.classList.toggle("agora", m < 60);
  });
  relogio(); setInterval(relogio, 60000);
  const ab = $(".abre"); ab && ab.addEventListener("click", () => ab.setAttribute("aria-expanded", $(".topo").classList.toggle("aberto")));
  // compartilhar a matéria
  $$(".compart").forEach(c => {
    const st = $("[role=status]", c), link = c.dataset.link, titulo = c.dataset.titulo, diz = t => { st.textContent = t; setTimeout(() => st.textContent = "", 4000); };
    c.addEventListener("click", e => { const b = e.target.closest("a,button"), k = b && (b.className.match(/\br-(wa|fb|ig|lk|x|tg|mais)\b/) || [])[1]; if (k) visita("pagina:partilha/" + { wa: "whatsapp", fb: "facebook", ig: "instagram", lk: "link", x: "x", tg: "telegram", mais: "mais" }[k]); }); // conta compartilhamentos
    const mais = $(".r-mais", c); if (navigator.share) { mais.hidden = false; mais.onclick = () => navigator.share({ title: titulo, text: titulo, url: link }).catch(() => {}); }
    $(".r-lk", c).onclick = async () => { try { await navigator.clipboard.writeText(link); } catch { const i = el("input", { value: link }); c.append(i); i.select(); try { document.execCommand("copy"); } catch {} i.remove(); } diz("Link copiado. É só colar."); };
    const ig = $(".r-ig", c); if (ig) ig.onclick = async () => {
      try { await navigator.clipboard.writeText(link); } catch {}
      try { const b = await (await fetch(c.dataset.arte)).blob(), f = new File([b], "sariema-noticias.jpg", { type: "image/jpeg" }); if (navigator.canShare && navigator.canShare({ files: [f] })) { diz("Escolha o Instagram. O link já foi copiado para colar no story."); return await navigator.share({ files: [f], title: titulo }); } } catch (e) { if (e && e.name === "AbortError") return; }
      open(c.dataset.arte, "_blank", "noopener"); diz("Salve a arte e poste no Instagram. O link já foi copiado.");
    };
  });
  const lida = location.pathname.match(/\/noticia\/([^/]+)\//); if (lida) try { const v = JSON.parse(localStorage.getItem("vistas") || "[]"); localStorage.setItem("vistas", JSON.stringify([lida[1], ...v.filter(x => x !== lida[1])].slice(0, 300))); } catch {}
  // mapa: aproximar, arrastar e pino da sariema em notícia nova
  const mz = $(".mz"); if (mz) {
    const sv = $("svg", mz), bs = $$(".mzb button"), MAX = 5; let z = 1;
    // leva o mapa para o zoom pedido, mantendo no lugar o ponto da tela (cx, cy)
    const aplica = (nz, cx, cy) => {
      nz = Math.max(1, Math.min(MAX, nz)); if (nz < 1.06) nz = 1; if (nz === z) return; const r = mz.getBoundingClientRect(), px = cx === undefined ? mz.clientWidth / 2 : cx - r.left, py = cy === undefined ? mz.clientHeight / 2 : cy - r.top, s = sv.getBoundingClientRect(), fx = (r.left + px - s.left) / s.width, fy = (r.top + py - s.top) / s.height;
      if (z === 1) mz.style.height = mz.offsetHeight + "px"; z = nz; mz.classList.toggle("z", z > 1); $(".hmapa").classList.toggle("perto", z > 1); mz.style.setProperty("--z", z); if (z === 1) mz.style.height = ""; bs[0].disabled = z >= MAX; bs[1].disabled = z === 1;
      if (z > 1) { const n = sv.getBoundingClientRect(); mz.scrollLeft += n.left + fx * n.width - (r.left + px); mz.scrollTop += n.top + fy * n.height - (r.top + py); }
    };
    bs.forEach(b => b.onclick = () => { const p = z === 1 ? $(".pnovo", sv) || $('.mu.sede', sv) : null, q = p && p.getBoundingClientRect(); aplica(b.dataset.z > 0 ? z * 1.7 : z / 1.7, q ? q.left + q.width / 2 : undefined, q ? q.top + q.height / 2 : undefined); });
    // pinça com dois dedos
    let pin = null; const dois = e => { const [a, b] = e.touches; return [Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY), (a.clientX + b.clientX) / 2, (a.clientY + b.clientY) / 2]; };
    mz.addEventListener("touchstart", e => { if (e.touches.length === 2) { pin = [dois(e)[0], z]; e.preventDefault(); } }, { passive: false });
    mz.addEventListener("touchmove", e => { if (pin && e.touches.length === 2) { e.preventDefault(); const [d, cx, cy] = dois(e); aplica(pin[1] * d / pin[0], cx, cy); } }, { passive: false });
    ["touchend", "touchcancel"].forEach(t => mz.addEventListener(t, e => { if (e.touches.length < 2) pin = null; }));
    ["gesturestart", "gesturechange"].forEach(t => mz.addEventListener(t, e => e.preventDefault())); // iPhone
    mz.addEventListener("wheel", e => { if (e.ctrlKey) { e.preventDefault(); aplica(z * (e.deltaY < 0 ? 1.15 : .87), e.clientX, e.clientY); } }, { passive: false });
    let ini = null, andou = false;
    mz.addEventListener("pointerdown", e => { if (e.pointerType === "mouse" && z > 1) { ini = [e.clientX, e.clientY, mz.scrollLeft, mz.scrollTop]; andou = false; } });
    addEventListener("pointermove", e => { if (!ini) return; const dx = e.clientX - ini[0], dy = e.clientY - ini[1]; if (Math.abs(dx) + Math.abs(dy) > 5) andou = true; mz.scrollLeft = ini[2] - dx; mz.scrollTop = ini[3] - dy; });
    addEventListener("pointerup", () => ini = null); mz.addEventListener("dragstart", e => e.preventDefault());
    mz.addEventListener("click", e => { if (andou) { e.preventDefault(); andou = false; } }, true);
    // pino some para quem já abriu a notícia (fica só neste aparelho)
    const vistas = () => { try { return new Set(JSON.parse(localStorage.getItem("vistas") || "[]")); } catch { return new Set(); } };
    const limpa = () => {
      const v = vistas(); $$(".pnovo", sv).forEach(a => { let L = []; try { L = JSON.parse(a.dataset.l || "[]"); } catch {} const n = L.find(x => !v.has(x[0])); if (!n) return a.remove(); a.setAttribute("href", `${raiz}noticia/${n[0]}/`); a.setAttribute("aria-label", `Notícia nova em ${a.dataset.n || "sua região"}: ${n[1]}`); const t = $("title", a); if (t) t.textContent = `${a.dataset.n || ""}: ${n[1]}`; });
      const q = $$(".pnovo", sv).length, hn = $(".hmn"); if (hn) { $("b", hn).textContent = q; $("b", hn).hidden = !q; $("span", hn).textContent = q ? (q === 1 ? "cidade com notícia que você ainda não viu" : "cidades com notícia que você ainda não viu") : "Você está em dia. Quando uma cidade cantar, a sariema aparece aqui."; }
      $$(".hmv li a").forEach(x => x.closest("li").hidden = !$(`.pnovo[data-c="${CSS.escape(x.dataset.c)}"]`, sv));
      $$(".hmv li a").forEach(x => { const p = $(`.pnovo[data-c="${CSS.escape(x.dataset.c)}"]`, sv); if (p) x.href = p.getAttribute("href"); });
    };
    limpa(); addEventListener("pageshow", limpa);
    document.addEventListener("sariema-pino", ev => {
      const { c, s, t } = ev.detail, g = $(`.nm [data-c="${CSS.escape(c)}"]`, sv), tp = $("#pinot"); if (!g || !tp) return; g.setAttribute("data-on", "");
      $(`.pnovo[data-c="${CSS.escape(c)}"]`, sv)?.remove(); const bb = $("text", g).getBBox(), a = document.createElementNS("http://www.w3.org/2000/svg", "a");
      a.setAttribute("class", "pnovo chega"); a.setAttribute("data-c", c); a.setAttribute("href", `${raiz}noticia/${encodeURIComponent(s)}/`); a.setAttribute("aria-label", "Notícia nova: " + t); a.setAttribute("transform", `translate(${bb.x + bb.width / 2} ${bb.y - 1})`);
      a.dataset.l = JSON.stringify([[s, t]]); a.dataset.n = $("text", g).textContent; a.append(tp.content.querySelector(".pz").cloneNode(true)); $(".pnovos", sv).append(a); limpa();
    });
  }
  const cl = $("#clima");
  if (cl) fetch("https://api.open-meteo.com/v1/forecast?latitude=" + cl.dataset.la + "&longitude=" + cl.dataset.lo + "&current=temperature_2m&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max&timezone=America%2FSao_Paulo&forecast_days=1")
    .then(r => r.json()).then(j => { cl.textContent = `${cl.dataset.c} ${Math.round(j.current.temperature_2m)}°, chuva ${j.daily.precipitation_probability_max[0]}%`; }).catch(() => {});

  // voz: boletim do dia e matéria
  const voz = () => speechSynthesis.getVoices().find(v => /pt[-_]BR/i.test(v.lang));
  function falar(lista, passo, fim) {
    speechSynthesis.cancel(); let vivo = true, i = 0;
    const prox = () => { if (!vivo) return; if (i >= lista.length) return fim(); passo && passo(i); const u = new SpeechSynthesisUtterance(lista[i++]); u.lang = "pt-BR"; const v = voz(); if (v) u.voice = v; u.onend = prox; u.onerror = () => { if (vivo) { vivo = false; fim(); } }; speechSynthesis.speak(u); };
    prox(); return () => { vivo = false; speechSynthesis.cancel(); fim(); };
  }
  if ("speechSynthesis" in window) {
    addEventListener("pagehide", () => speechSynthesis.cancel());
    const t = $("#toca");
    if (t) { const L = JSON.parse($("#falas").textContent), d = $("#cantodiz"), orig = d.textContent, c = $(".canto"); let para;
      t.addEventListener("click", async () => { if (para) return para(); c.classList.add("tocando"); let vivo = true; para = () => { vivo = false; para = null; c.classList.remove("tocando"); }; if (window.sariema) { d.textContent = "A sariema chama..."; await Promise.race([window.sariema.cantar("chamado").catch(() => {}), new Promise(r => setTimeout(r, 2500))]); } if (!vivo) { d.textContent = orig; return; } para = falar(L, i => d.textContent = L[i], () => { c.classList.remove("tocando"); d.textContent = orig; para = null; }); }); }
    const o = $("#ouvir");
    if (o) { let para; const r = o.lastChild; o.addEventListener("click", () => { if (para) return para(); r.textContent = "Parar"; para = falar([$("h1").textContent, ...$$(".texto>p:not(.fonte),.texto>h2,.texto li").map(p => p.textContent)], null, () => { r.textContent = "Ouvir"; para = null; }); }); }
  } else $$("#toca,#ouvir").forEach(b => b.hidden = true);

  // anúncios: arquivo publicado + teste deste navegador
  async function anuncios() { let p = []; try { p = await (await fetch(raiz + "dados/anuncios.json", { cache: "no-store" })).json(); } catch {} return p; }
  function elo(a, filho) { const u = ligacao(a.link), x = el(u ? "a" : "span", { className: "pago" }); if (a.id) x.dataset.ad = a.id; if (u) Object.assign(x, { href: u, target: "_blank", rel: "noopener sponsored" }); x.append(filho); return x; }
  async function pintar() {
    const A = (await anuncios()).filter(a => a.de <= hoje() && a.ate >= hoje()), conta = {};
    $$("[data-vaga]").forEach(v => {
      const t = v.dataset.vaga, c = A.filter(a => a.vaga === t && imagem(a.arte));
      conta[t] = conta[t] ?? Math.floor(Math.random() * 1000);
      if (t === "rodape") {
        if (sessionStorage.getItem("rodape") === "x") return;
        v.hidden = false;
        if (!c.length) { const l = el("a", { className: "livre c-bico", target: "_blank", rel: "noopener", href: `https://wa.me/${ZAP}?text=${encodeURIComponent("Olá! Quero anunciar no rodapé do celular.")}` }); l.append(el("b", { textContent: "A Sariema cantou, o cliente chegou." }), el("i", { textContent: "Anunciar" })); v.replaceChildren(el("small", { textContent: "Publicidade" }), l); }
      }
      if (c.length) { const a = c[conta[t]++ % c.length]; v.replaceChildren(el("small", { textContent: "Publicidade" }), elo(a, el("img", { src: imagem(a.arte), alt: a.empresa }))); }
      if (t === "rodape") { const f = el("button", { className: "fecha", textContent: "×", ariaLabel: "Fechar anúncio" }); f.onclick = () => { sessionStorage.setItem("rodape", "x"); v.hidden = true; }; v.append(f); }
    });
    $$("[data-patrocinio]").forEach(s => {
      const t = s.dataset.patrocinio, a = A.find(x => x.vaga === t);
      if (a) s.replaceChildren("Oferecimento ", elo(a, a.empresa));
      else if (["canto", "estradas"].includes(t)) { s.classList.add("vago"); s.replaceChildren(el("a", { href: raiz + "anuncie/", textContent: "Assine este espaço" })); }
    });
    const g = $("#guia"); if (g) A.filter(a => a.vaga === "guia").forEach(a => { const u = ligacao(a.link), x = el(u ? "a" : "div", { className: "cartao" }); if (u) Object.assign(x, { href: u, target: "_blank", rel: "noopener sponsored" }); if (imagem(a.arte)) x.append(el("img", { src: imagem(a.arte), alt: "" })); x.append(el("b", { textContent: a.empresa }), el("span", { textContent: "Anunciante" })); g.prepend(x); });
  }
  pintar();

  // vídeo do YouTube só carrega com o toque da pessoa (LGPD)
  $$(".yt").forEach(d => $("button", d).addEventListener("click", () => { if (!/^[\w-]{11}$/.test(d.dataset.yt)) return; d.replaceWith(el("iframe", { src: `https://www.youtube-nocookie.com/embed/${d.dataset.yt}?autoplay=1`, title: "Vídeo", allow: "autoplay; fullscreen", allowFullscreen: true })); }));

  // tradutor, aviso de bloqueador e notificações
  $$("[data-tr]").forEach(a => a.href = `https://translate.google.com/translate?sl=pt&tl=${a.dataset.tr}&u=${encodeURIComponent(location.href)}`);
  const bq = $("#bloq"), isca = $(".adsbox"); if (bq && isca) setTimeout(() => { let v; try { v = sessionStorage.getItem("bq"); } catch {} if (!v && (!isca.offsetHeight || getComputedStyle(isca).display === "none")) { const f = el("button", { textContent: "Entendi" }); f.onclick = () => { bq.hidden = true; try { sessionStorage.setItem("bq", "1"); } catch {} }; bq.replaceChildren(bq.dataset.m, f); bq.hidden = false; } }, 900);
  const ps = $("#push"); if (ps) ps.onclick = () => { ps.disabled = true; window.OneSignalDeferred = window.OneSignalDeferred || []; window.OneSignalDeferred.push(async O => { try { const p = new URL(raiz || "./", location.href).pathname; await O.init({ appId: ps.dataset.app, serviceWorkerPath: (p + "OneSignalSDKWorker.js").slice(1), serviceWorkerParam: { scope: p } }); await O.Notifications.requestPermission(); ps.textContent = O.Notifications.permission ? "Avisos ligados" : "Avisos não liberados"; } catch { ps.textContent = "Não deu para ligar os avisos"; } }); document.head.append(el("script", { src: "https://cdn.onesignal.com/sdks/web/v16/OneSignalSDK.page.js", defer: true, onerror: () => ps.textContent = "Não deu para ligar os avisos" })); };

  // leitor: enquetes e formulários
  const api = document.documentElement.dataset.api || "", manda = async (c, d) => { const r = await fetch(api + c, d ? { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(d) } : {}), j = await r.json().catch(() => ({})); if (!r.ok) throw Error(j.error || "Não foi agora. Tente de novo."); return j; };
  $$("[data-enq]").forEach(q => { const bs = $$("button", q), k = "enq-" + q.dataset.enq, mostra = r => { const t = Object.values(r.votos).reduce((s, n) => s + n, 0); bs.forEach(b => { const n = r.votos[b.dataset.op] || 0, p = t ? Math.round(n * 100 / t) : 0; b.disabled = true; b.style.setProperty("--p", p + "%"); $("em", b).textContent = p + "%"; }); $("small", q).textContent = t + (t === 1 ? " voto" : " votos") + ". Enquete não é pesquisa: só mostra a opinião de quem votou aqui."; };
    bs.forEach(b => b.onclick = async () => { bs.forEach(x => x.disabled = true); try { const r = await manda("/publico/voto", { enquete: q.dataset.enq, opcao: Number(b.dataset.op) }); try { localStorage.setItem(k, "1"); } catch {} mostra(r); } catch (x) { bs.forEach(y => y.disabled = false); $("small", q).textContent = x.message; } });
    let ja; try { ja = localStorage.getItem(k); } catch {} if (ja) manda("/publico/voto?enquete=" + q.dataset.enq).then(mostra).catch(() => {}); });
  $$("form.recado").forEach(f => f.onsubmit = async e => { e.preventDefault(); const b = $("button", f), p = $("[role=status]", f); b.disabled = true; try { await manda("/publico/recado", { tipo: f.dataset.tipo, materia: f.dataset.mat, nome: f.nome.value, contato: f.contato.value, texto: f.texto ? f.texto.value : "", site: f.site.value, aceite: f.aceite.checked }); f.reset(); p.textContent = "Recebido. A redação vai ler."; } catch (x) { p.textContent = x.message; } b.disabled = false; });

  // Sariema Classificados: busca, tipo e cidade sem recarregar; cartões com foto, preço, WhatsApp e compartilhar
  const cA = $("#classApp"); if (cA) (async () => {
    const ICO = JSON.parse(cA.dataset.icones || "{}"), grade = $(".cgrade", cA), mais = $(".gmais", cA), bus = $("input", cA), cid = $("select", cA), conta = $(".gconta", cA);
    let L = []; try { L = await (await fetch(cA.dataset.src)).json(); } catch (e) { return; } if (!L.length) return;
    const H = new URLSearchParams(location.hash.slice(1)); let tipo = H.get("t") || "", q = H.get("q") || "", ate = 24; bus.value = q; if (H.get("c")) cid.value = H.get("c");
    const sem = t => (t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase(); L.forEach(x => x.q = sem([x.t, x.tp, x.p, x.c, x.x].join(" ")));
    const ZAP = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 2a10 10 0 0 0-8.6 15L2 22l5.2-1.4A10 10 0 1 0 12 2zm4.7 12.1c-.3-.1-1.5-.8-1.8-.8-.2-.1-.4-.1-.6.1l-.8 1c-.2.2-.3.2-.6.1a6.7 6.7 0 0 1-3.3-2.9c-.3-.4.3-.4.7-1.3.1-.2 0-.3 0-.5l-.8-1.9c-.2-.5-.4-.4-.6-.4h-.5c-.2 0-.5.1-.7.3-.9.9-1.1 2.2-.3 3.6 1.5 2.6 3.3 4.3 5.9 5.2 1.7.6 2.6.2 3.2-.2.5-.4.9-1 1-1.6 0-.3 0-.5-.2-.6z"/></svg>';
    const zapBt = (x, cls, txt) => { const b = el("a", { className: cls, href: x.z, target: "_blank", rel: "noopener nofollow", ariaLabel: "Chamar no WhatsApp" }); b.innerHTML = ZAP; if (txt) b.append(el("span", { textContent: txt })); return b; };
    const dlg = el("dialog", { className: "cdlg" }); document.body.append(dlg); dlg.onclick = e => { if (e.target === dlg) dlg.close(); };
    const linha = (k, v, cls) => el("div", { className: "cdl" }, el("span", { textContent: k }), el("b", { className: cls || "", textContent: v }));
    const abre = x => { const fechar = el("button", { type: "button", className: "cfecha", ariaLabel: "Fechar", textContent: "×" }); fechar.onclick = () => dlg.close();
      const corpo = el("div", { className: "cdcorpo" }, el("h3", { textContent: x.t }));
      if (x.f) corpo.append(el("img", { src: x.f, alt: x.t }));
      corpo.append(el("h4", { textContent: "Detalhes" }), linha("Preço", x.p || "A combinar", "cpreco"), ...(x.n ? [linha("Negócio", x.n, "cetq")] : []), linha("Tipo", x.tp), linha("Cidade", "📍 " + (x.c || "Região") + ", MG"), ...(x.d ? [linha("Publicado em", x.d)] : []), ...(x.tel ? [linha("Contato", x.tel)] : []));
      if (x.x) corpo.append(el("h4", { textContent: "Descrição" }), el("p", { textContent: x.x }));
      if (x.z) corpo.append(zapBt(x, "cgrande", "Chamar no WhatsApp")); corpo.append(el("p", { className: "regra", textContent: "Confira o produto antes de pagar. A Sariema não intermedeia negócios." }));
      dlg.replaceChildren(fechar, corpo); dlg.showModal(); };
    const card = x => { const a = el("article", { className: "ccard" + (x.f ? " comfoto" : "") }), top = el("div", { className: "ctop" }, el("span", { className: "cetq", textContent: x.tp }));
      if (x.n) top.append(el("span", { className: "cetq oco", textContent: x.n })); if (x.z) top.append(zapBt(x, "czap"));
      if (x.f) a.append(el("img", { src: x.f, alt: x.t, loading: "lazy" }));
      const meta = el("div", { className: "cmeta" }, el("span", { textContent: "📍 " + (x.c || "Região") + ", MG" }), el("span", { textContent: x.d ? "🗓 " + x.d : "" }));
      const ver = el("button", { type: "button", className: "bt", textContent: "Ver detalhes" }); ver.onclick = () => abre(x);
      a.append(top, meta, el("h3", { textContent: x.t }), ...(x.x ? [el("p", { className: "ctexto", textContent: x.x })] : []), el("div", { className: "cpe" }, el("b", { className: "cpreco", textContent: x.p || "A combinar" }), ver)); return a; };
    const mostra = () => { const ws = sem(q).split(/\s+/).filter(Boolean), F = L.filter(x => (!tipo || x.tp === tipo) && (!cid.value || x.c === cid.value) && ws.every(w => x.q.includes(w)));
      conta.textContent = F.length + (F.length === 1 ? " anúncio" : " anúncios") + (tipo ? " em " + tipo : "") + (cid.value ? " em " + cid.value : "");
      grade.replaceChildren(...(F.length ? F.slice(0, ate).map(card) : [el("p", { className: "cvazio", textContent: "Nenhum anúncio assim agora. Que tal anunciar o seu?" })])); mais.hidden = F.length <= ate;
      $$(".ctipos button", cA).forEach(b => b.classList.toggle("on", b.dataset.t === tipo));
      history.replaceState(null, "", "#" + new URLSearchParams(Object.entries({ q, t: tipo, c: cid.value }).filter(([, v]) => v)).toString()); };
    let tm; bus.oninput = () => { clearTimeout(tm); tm = setTimeout(() => { q = bus.value.trim(); ate = 24; mostra(); }, 150); }; cid.onchange = () => { ate = 24; mostra(); };
    $$(".ctipos button", cA).forEach(b => b.onclick = () => { tipo = b.dataset.t; ate = 24; mostra(); }); mais.onclick = () => { ate += 24; mostra(); }; mostra();
  })();
  // Sariema Classificados: anúncio grátis pelo site (foto reduzida no aparelho; vai para aprovação da redação)
  const cf = $("#anuncioForm"); if (cf) {
    const diz = $(".cdiz", cf), prev = $(".cprev", cf); let foto = "";
    const reduz = f => new Promise((ok, no) => { const r = new FileReader(); r.onload = () => { const im = new Image(); im.onload = () => { const k = Math.min(1, 1600 / Math.max(im.width, im.height)), c = el("canvas"); c.width = Math.round(im.width * k); c.height = Math.round(im.height * k); c.getContext("2d").drawImage(im, 0, 0, c.width, c.height); ok(c.toDataURL("image/jpeg", .82)); }; im.onerror = no; im.src = r.result; }; r.onerror = no; r.readAsDataURL(f); });
    cf.foto.onchange = async () => { const f = cf.foto.files[0]; foto = ""; prev.hidden = true; if (!f) return; try { foto = await reduz(f); prev.src = foto; prev.hidden = false; } catch (e) { diz.textContent = "Essa foto não abriu. Tente outra."; } };
    cf.onsubmit = async ev => { ev.preventDefault(); const bt = $("button[type=submit]", cf); bt.disabled = true; diz.textContent = "Enviando..."; const txid = "CL" + Date.now().toString(36).toUpperCase().slice(-8) + Math.random().toString(36).slice(2, 5).toUpperCase();
      const d = Object.fromEntries(["titulo", "tipo", "negocio", "cidade", "preco", "zap", "texto", "nome", "site"].map(k => [k, cf[k].value.trim()]));
      try { const r = await fetch(cf.dataset.api + "/publico/classificado", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ ...d, foto, txid, aceite: cf.aceite.checked, novidades: cf.novidades.checked }) }), j = await r.json().catch(() => ({}));
        if (!r.ok) throw new Error(j.error || "Não deu certo. Tente de novo.");
        const PIX = "06763034636"; // chave Pix da Sariema para os classificados (pedido de 02/12/2026)
        // Pix Copia e Cola (BR Code estático do Banco Central): chave, valor R$ 5,00 e um código do anúncio
        const campo = (id, v) => id + String(v.length).padStart(2, "0") + v, crc = t => { let c = 0xFFFF; for (const ch of t) { c ^= ch.charCodeAt(0) << 8; for (let i = 0; i < 8; i++) c = c & 0x8000 ? (c << 1) ^ 0x1021 : c << 1; c &= 0xFFFF; } return c.toString(16).toUpperCase().padStart(4, "0"); };
        const corpo = campo("00", "01") + campo("26", campo("00", "br.gov.bcb.pix") + campo("01", PIX)) + campo("52", "0000") + campo("53", "986") + campo("54", "5.00") + campo("58", "BR") + campo("59", "SARIEMA NOTICIAS") + campo("60", "COROMANDEL") + campo("62", campo("05", txid)) + "6304", copiaCola = corpo + crc(corpo);
        const cp = el("button", { type: "button", className: "bt", textContent: "📋 Copiar código Pix (R$ 5,00)" }); cp.onclick = async () => { try { await navigator.clipboard.writeText(copiaCola); cp.textContent = "Código copiado! Cole no app do banco"; } catch (e) { cc.select(); } };
        const cc = el("textarea", { className: "cpixcod", readOnly: true, rows: 3, value: copiaCola, ariaLabel: "Pix Copia e Cola" });
        cf.replaceChildren(el("p", { className: "cok", textContent: "Pronto! Seu anúncio chegou na redação." }),
          el("div", { className: "cpix" }, el("b", { textContent: "Para publicar, pague R$ 5,00 no Pix" }), el("small", { textContent: "1) Toque em Copiar código Pix. 2) No app do seu banco, escolha Pix Copia e Cola e cole. O valor já vem preenchido." }), el("img", { src: "../../icones3d/pix-classificados.svg", alt: "QR Code Pix de R$ 5,00", className: "cqr" }), el("small", { textContent: "Pelo computador? Aponte a câmera do celular para o QR Code." }), cp, cc, el("span", { textContent: "Ou use a chave Pix (CPF): 067.630.346-36" }), el("small", { textContent: "Código do seu anúncio: " + txid + ". Depois de pagar, mande o comprovante no WhatsApp da Sariema. Com o pagamento confirmado, o anúncio entra no ar por 15 dias." })),
          el("a", { className: "bt oco", href: "https://wa.me/5534920043717?text=" + encodeURIComponent("Olá! Paguei o anúncio no Sariema Classificados (código " + txid + "): " + d.titulo), target: "_blank", rel: "noopener", textContent: "Mandar o comprovante no WhatsApp" }), el("a", { className: "bt oco", href: "../", textContent: "Ver os classificados" }));
      } catch (e) { diz.textContent = e.message; bt.disabled = false; } };
  }
  // destaque rotativo da capa: as 5 últimas; quem ainda não leu vê primeiro (lista "vistas" do próprio aparelho)
  const roda = $(".hroda"); if (roda) {
    const S = $$(".hslide", roda), P = $$(".hpontos button", roda); let vistas = []; try { vistas = JSON.parse(localStorage.getItem("vistas") || "[]"); } catch (e) {}
    const ordem = [...S.keys()].sort((a, b) => vistas.includes(S[a].dataset.slug) - vistas.includes(S[b].dataset.slug) || a - b); let k = 0, tm;
    const vai = i => { k = (i + ordem.length) % ordem.length; const at = ordem[k]; S.forEach((x, j) => { const on = j === at; x.classList.toggle("on", on); x.setAttribute("aria-hidden", on ? "false" : "true"); x.tabIndex = on ? 0 : -1; const im = $("img", x); if (on && im && im.loading === "lazy") im.loading = "eager"; }); P.forEach((b, j) => b.classList.toggle("on", j === k)); };
    const anda = () => { clearInterval(tm); if (!matchMedia("(prefers-reduced-motion: reduce)").matches) tm = setInterval(() => vai(k + 1), 7000); };
    P.forEach((b, j) => b.onclick = e => { e.preventDefault(); vai(j); anda(); });
    roda.onmouseenter = () => clearInterval(tm); roda.onmouseleave = anda;
    let x0 = null; roda.addEventListener("touchstart", e => x0 = e.touches[0].clientX, { passive: true }); roda.addEventListener("touchend", e => { if (x0 === null) return; const d = e.changedTouches[0].clientX - x0; if (Math.abs(d) > 40) { vai(k + (d < 0 ? 1 : -1)); anda(); } x0 = null; });
    vai(0); anda();
  }
  // guia comercial: busca grande da página inicial do guia
  const gh = $(".ghero"); if (gh) gh.onsubmit = ev => { ev.preventDefault(); location.href = gh.c.value + "/#q=" + encodeURIComponent(gh.q.value.trim()); };
  // guia comercial por cidade: busca enquanto digita, ramos com ícone, cartões e link que guarda a busca (#q=...&r=...)
  const gA = $("#guiaApp"); if (gA) (async () => {
    const R = JSON.parse(gA.dataset.ramos || "[]"), ICO = JSON.parse(gA.dataset.icones || "{}"), cid = gA.dataset.cidade || "", lst = $(".glista", gA), mais = $(".gmais", gA), bus = $("input", gA), conta = $(".gconta", gA);
    const H = new URLSearchParams(location.hash.slice(1)); let L = [], ramo = H.get("r") || "", q = H.get("q") || "", ate = 40;
    bus.value = q; lst.replaceChildren(el("li", { className: "gitem", textContent: "Carregando as empresas de " + cid + "..." }));
    try { L = await (await fetch(gA.dataset.src)).json(); } catch (e) { lst.replaceChildren(el("li", { textContent: "Não carregou agora. Tente de novo." })); return; }
    const sem = t => (t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase(), CORES = ["#0b5233", "#d93a20", "#1b7fb3", "#9a6b00", "#6e40c9", "#2e7d32", "#c2185b", "#455a64"];
    L.forEach(x => x.q = sem([x.n, x.a, x.e, x.b, R[x.r]].join(" ")));
    const marca = () => $$(".gramos button", gA).forEach(b => b.classList.toggle("on", b.dataset.r === ramo));
    const grava = () => history.replaceState(null, "", "#" + new URLSearchParams(Object.entries({ q, r: ramo }).filter(([, v]) => v)).toString());
    const cartao = x => { const li = el("li", { className: "gitem" }), ini = (x.n.match(/[A-Za-zÀ-ú0-9]/) || ["?"])[0].toUpperCase(), av = el("span", { className: "gav", textContent: ini, title: R[x.r] }), mapa = "https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent([x.n, x.e, x.b, cid, "MG"].filter(Boolean).join(", "));
      av.style.background = CORES[x.r % CORES.length]; const tx = el("div", { className: "gtx" }, el("b", { textContent: x.n }), el("small", { textContent: [R[x.r], x.a].filter(Boolean).join(" · ") }), el("span", { textContent: [x.e, x.b].filter(Boolean).join(" · ") }));
      const ac = el("div", { className: "gac" }), fora = (h, c, t) => ac.append(el("a", { className: "gbt " + c, href: h, target: "_blank", rel: "noopener nofollow", textContent: t }));
      const fones = [x.t, x.t2].filter(Boolean).map(t => t.replace(/\D/g, "")), cel = fones.find(d => /^\d{2}9\d{8}$/.test(d)); let w = (x.w || "").replace(/\D/g, "") || cel || "";
      if (w && w.length <= 11) w = "55" + w;
      if (fones[0]) ac.append(el("a", { className: "gbt", href: "tel:" + fones[0], textContent: "☎ Ligar" }));
      if (w.length >= 12) fora("https://wa.me/" + w + "?text=" + encodeURIComponent("Olá! Achei vocês no Guia Comercial da Sariema."), "zap", "WhatsApp (" + w.slice(2, 4) + ") " + w.slice(4, -4) + "-" + w.slice(-4));
      if (x.ig) fora("https://www.instagram.com/" + x.ig.replace(/^https?:\/\/(www\.)?instagram\.com\//i, "").replace(/\/.*$/, "") + "/", "rede ig", "Instagram");
      if (x.fb) fora(/^https?:\/\//i.test(x.fb) ? x.fb : "https://www.facebook.com/" + x.fb, "rede fb", "Facebook");
      if (x.tk) fora("https://www.tiktok.com/@" + x.tk, "rede tk", "TikTok");
      if (x.s) fora(/^https?:\/\//i.test(x.s) ? x.s : "https://" + x.s, "rede", "Site");
      fora(mapa, "oco", "📍 Ver no mapa");
      li.append(av, tx, ac); return li; };
    const mostra = () => { const ws = sem(q).split(/\s+/).filter(Boolean), F = L.filter(x => (ramo === "" || String(x.r) === ramo) && ws.every(w => x.q.includes(w)));
      conta.textContent = F.length ? `${F.length.toLocaleString("pt-BR")} ${F.length === 1 ? "empresa" : "empresas"}${ramo ? " em " + R[+ramo] : ""}${q ? ` com "${q}"` : ""}` : "";
      lst.replaceChildren(...(F.length ? F.slice(0, ate).map(cartao) : [el("li", { className: "gitem", textContent: "Nada encontrado. Tente outra palavra ou escolha outro ramo." })])); mais.hidden = F.length <= ate; marca(); grava(); };
    let tm; bus.oninput = () => { clearTimeout(tm); tm = setTimeout(() => { q = bus.value.trim(); ate = 40; mostra(); }, 150); };
    $$(".gramos button", gA).forEach(b => b.onclick = () => { ramo = b.dataset.r; ate = 40; mostra(); bus.focus({ preventScroll: true }); });
    mais.onclick = () => { ate += 40; mostra(); }; mostra();
  })();

  // contagem de visitas: só o nome da página, sem cookie e sem identificar o leitor
  const origem = () => { const u = (new URLSearchParams(location.search).get("utm_source") || "").toLowerCase(); let r = ""; try { r = document.referrer ? new URL(document.referrer).hostname.toLowerCase() : ""; } catch (e) {} const t = u + " " + r;
    if (/instagram|^ig\b/.test(t)) return "instagram"; if (/facebook|fb\.|\bfb\b/.test(t)) return "facebook"; if (/whatsapp|wa\.me/.test(t)) return "whatsapp"; if (/google|bing|yahoo|duckduckgo/.test(t)) return "google"; if (/tiktok/.test(t)) return "tiktok"; if (/youtube|youtu\.be/.test(t)) return "youtube";
    return !r || r === location.hostname ? "direto" : "outro"; }; // de onde a pessoa veio (só a categoria)
  const visita = p => { if (p && api && !/bot|crawl|spider|lighthouse|headless/i.test(navigator.userAgent) && navigator.doNotTrack !== "1" && location.protocol === "https:") fetch(api + "/publico/visita", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ p }), keepalive: true }).catch(() => {}); };
  visita(document.body.dataset.v);
  // capa sempre do dia: se a página ficou aberta e o site mudou, recarrega sozinha (a rádio, que fica fora da página, continua tocando)
  if (document.body.dataset.v === "capa") {
    const raiz = document.documentElement.dataset.raiz || "", ver = () => fetch(raiz + "dados/versao.txt", { cache: "no-store" }).then(r => r.ok ? r.text() : "").catch(() => "");
    let v0 = null, mexeu = 0;
    ver().then(v => v0 = v.trim());
    addEventListener("scroll", () => mexeu = Date.now(), { passive: true });
    const confere = async () => { const v = (await ver()).trim(); if (v0 && v && v !== v0 && (document.hidden || Date.now() - mexeu > 60000)) location.reload(); };
    setInterval(confere, 300000);
    document.addEventListener("visibilitychange", () => { if (!document.hidden) confere(); });
  }
  // audiência para o painel: pessoas por dia (cada aparelho conta 1 vez no dia) e visitas (cada vez que alguém entra); sem dado pessoal
  try { const d = new Date().toLocaleDateString("sv-SE"); if (localStorage.getItem("vd") !== d) { localStorage.setItem("vd", d); visita("pagina:pessoa"); } if (!sessionStorage.getItem("vs")) { sessionStorage.setItem("vs", "1"); visita("pagina:sessao"); visita("pagina:veio/" + origem()); } } catch (e) {}
  addEventListener("click", ev => { const x = ev.target.closest && ev.target.closest("[data-ad]"); if (x && document.body.dataset.v) visita("anuncio:" + x.dataset.ad); });

  // app pelo navegador
  if ("serviceWorker" in navigator && "sw" in document.documentElement.dataset && location.protocol === "https:") navigator.serviceWorker.register((raiz || "./") + "sw.js").catch(() => {});
  let pedido; const bi = $("#instala"), st = $("#insta"), dentro = matchMedia("(display-mode: standalone)").matches || navigator.standalone;
  addEventListener("beforeinstallprompt", ev => { ev.preventDefault(); pedido = ev; if (bi) bi.hidden = false; }); addEventListener("appinstalled", () => { if (bi) bi.hidden = true; if (st) st.textContent = "App instalado. Procure a sariema na tela inicial."; });
  if (bi) bi.onclick = async () => { if (!pedido) return; pedido.prompt(); await pedido.userChoice; pedido = null; bi.hidden = true; };
  if (st && dentro) st.textContent = "Você já está no app.";

  // mídia kit
  const fm = $$(".fmts li"); const liga = li => { fm.forEach(x => x.classList.toggle("on", x === li)); $$(".mini [data-m]").forEach(m => m.classList.toggle("on", m.dataset.m === li.dataset.f)); };
  fm.forEach(li => { li.addEventListener("mouseenter", () => liga(li)); $("button", li).addEventListener("click", () => liga(li)); $("button", li).addEventListener("focus", () => liga(li)); }); fm[0] && liga(fm[0]);

  // busca
  const res = $("#res");
  if (res) { const q = new URLSearchParams(location.search).get("q") || "", nz = s => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase(); $("#q").value = q;
    fetch(raiz + "dados/busca.json").then(r => r.json()).then(L => { const ps = nz(q).split(/\s+/).filter(Boolean), A = ps.length ? L.filter(n => ps.every(p => nz(`${n.t} ${n.l} ${n.x} ${n.e}`).includes(p))) : [];
      $("#achou").textContent = !q ? "Escreva no campo de busca, no topo da página." : A.length ? `${A.length} ${A.length > 1 ? "resultados" : "resultado"} para “${q}”` : `Nada encontrado para “${q}”. Tente outra palavra.`;
      A.forEach(n => { const a = el("a", { href: `${raiz}noticia/${n.s}/` }), f = el("span", { className: "foto" }), t = el("span", { className: "txt" }); if (n.c) f.append(el("img", { src: `${raiz}img/noticias/${n.c}-p.webp`, alt: "", loading: "lazy" })); t.append(el("span", { className: "meta chapeu", textContent: n.e }), el("h3", { textContent: n.t }), el("time", { textContent: n.d })); a.append(f, t); res.append(el("article", { className: "card" }, a)); }); }); }

})();

// Faixa de cotações (dólar, euro e agro do Cepea/Esalq-USP), rolando abaixo do menu, como nos grandes portais. Dados em dados/cotacoes.json (o robô atualiza).
(() => {
  const menu = document.querySelector(".menu"); if (!menu) return;
  const raiz = document.documentElement.dataset.raiz || "";
  fetch(raiz + "dados/cotacoes.json", { cache: "no-cache" }).then(r => r.ok ? r.json() : null).then(j => {
    if (!j || !j.itens || !j.itens.length) return;
    const br = (v, c) => v.toLocaleString("pt-BR", { minimumFractionDigits: c, maximumFractionDigits: c });
    const item = i => { const s = document.createElement("span"), up = i.var > 0, dn = i.var < 0; s.className = "ct"; s.innerHTML = `<b></b> R$ ${br(i.v, 2)}${i.un ? "<small>/" + i.un + "</small>" : ""} <i class="${up ? "sobe" : dn ? "desce" : ""}">${up ? "▲" : dn ? "▼" : "•"} ${br(Math.abs(i.var), 2)}%</i>`; s.querySelector("b").textContent = i.n; return s; };
    const faixa = document.createElement("div"), trilho = document.createElement("div");
    faixa.className = "cotacoes"; faixa.setAttribute("aria-label", "Cotações do dia"); trilho.className = "trilho";
    for (let k = 0; k < 2; k++) j.itens.forEach(i => trilho.append(item(i))); // duas vezes: rolagem sem emenda
    const fonte = document.createElement("span"); fonte.className = "ctf"; fonte.textContent = "Fontes: Cepea/Esalq-USP e AwesomeAPI";
    faixa.append(trilho, fonte);
    menu.after(faixa);
  }).catch(() => {});
})();