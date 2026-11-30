// Sariema Notícias: API privada do painel (Cloudflare Worker, plano gratuito).
// Variáveis: SUPABASE_URL, SUPABASE_ANON_KEY, ADMIN_EMAIL, ALLOWED_ORIGIN (aceita mais de uma, com vírgula).
// Segredo: SUPABASE_SERVICE_ROLE_KEY. Opcional: ADMIN_USER_ID (prende o dono ao id do usuário).
// As definições abaixo são geradas por cloud/montar.py; não edite à mão.
const DEF = /*DEF*/{"editorias":{"cidades":"Cidades","estradas":"Estradas","servico":"Serviço","seguranca":"Segurança","poder":"Poder","saude":"Saúde","campo":"Campo","tempo":"Tempo","esporte":"Esporte","lazer":"Cultura e lazer","negocios":"Negócios"},"vagas":{"topo":"Faixa de abertura","faixa":"Faixa do meio","lateral":"Quadro lateral","materia":"Dentro da matéria","rodape":"Rodapé do celular","tv":"TV do comércio","canto":"O canto de hoje (nome)","estradas":"Dono de Estradas (nome)","clima":"Dono do tempo (nome)","guia":"Guia comercial (nome)"},"config":["nome","sobrenome","lema","descricao","whatsapp_mostra","instagram","facebook","youtube","tiktok","radio","radar","endereco","titular","documento","contato_lgpd","expediente","acessos","seguidores","fonte_audiencia","simbolo"],"cidades":["Coromandel","Água Comprida","Veríssimo","Vazante","Varjão de Minas","Uruana de Minas","União de Minas","Unaí","Uberlândia","Uberaba","Tupaciguara","Tiros","Tapira","São Gotardo","São Gonçalo do Abaeté","São Francisco de Sales","Serra do Salitre","Santa Vitória","Santa Rosa da Serra","Santa Juliana","Sacramento","Romaria","Rio Paranaíba","Presidente Olegário","Pratinha","Prata","Planura","Pirajuba","Perdizes","Pedrinópolis","Patrocínio","Patos de Minas","Paracatu","Nova Ponte","Natalândia","Monte Carmelo","Monte Alegre de Minas","Matutina","Limeira do Oeste","Lagoa Grande","Lagoa Formosa","Lagamar","João Pinheiro","Iturama","Ituiutaba","Itapagipe","Iraí de Minas","Ipiaçu","Indianópolis","Ibiá","Gurinhatã","Guimarânia","Guarda-Mor","Grupiara","Frutal","Fronteira","Formoso","Estrela do Sul","Douradoquara","Dom Bosco","Delta","Cruzeiro da Fortaleza","Conquista","Conceição das Alagoas","Comendador Gomes","Centralina","Cascalho Rico","Carneirinho","Carmo do Paranaíba","Capinópolis","Canápolis","Campos Altos","Campo Florido","Campina Verde","Cachoeira Dourada","Cabeceira Grande","Buritis","Brasilândia de Minas","Bonfinópolis de Minas","Arinos","Araxá","Arapuá","Araporã","Araguari","Abadia dos Dourados"],"modulos":{"guia":{"nome":"Guia comercial","grupo":"Negócios","titulo":"nome","campos":[["nome","Empresa*","texto"],["ramo","Ramo*","escolha","Comer e beber|Saúde|Casa e construção|Carro e moto|Campo|Moda e beleza|Serviços|Lazer|Onde ficar|Onde estudar"],["cidade","Cidade","cidade"],["endereco","Endereço","texto"],["zap","WhatsApp","zap"],["horario","Horário","texto"],["texto","Descrição","longo"],["link","Site ou Instagram","link"],["foto","Foto ou logo","foto"],["destaque","Destaque (pago)","sim"],["ate","Contrato até","data"]]},"cupons":{"nome":"Cupons de desconto","grupo":"Negócios","titulo":"titulo","campos":[["titulo","Desconto*","texto"],["empresa","Empresa*","texto"],["codigo","Código","texto"],["regras","Regras","longo"],["zap","WhatsApp da empresa","zap"],["link","Link","link"],["foto","Imagem","foto"],["ate","Vale até*","data"]]},"classificados":{"nome":"Classificados","grupo":"Negócios","titulo":"titulo","campos":[["titulo","O que é*","texto"],["tipo","Tipo*","escolha","Imóveis|Veículos|Máquinas e campo|Animais|Serviços|Outros"],["preco","Preço","texto"],["cidade","Cidade","cidade"],["texto","Descrição","longo"],["zap","WhatsApp*","zap"],["foto","Foto","foto"],["ate","Sai do ar em*","data"]]},"legal":{"nome":"Publicidade legal","grupo":"Negócios","titulo":"titulo","campos":[["titulo","Título*","texto"],["orgao","Quem publica*","texto"],["secao","Seção","escolha","Edital|Balanço|Licença ambiental|Convocação|Leilão|Outros"],["data","Data*","data"],["texto","Texto completo","longo"],["pdf","Arquivo PDF","pdf"]]},"eventos":{"nome":"Agenda de eventos","grupo":"Comunidade","titulo":"titulo","campos":[["titulo","Evento*","texto"],["data","Data*","data"],["hora","Hora","hora"],["ate","Termina em","data"],["cidade","Cidade*","cidade"],["local","Local","texto"],["preco","Entrada","texto"],["texto","Detalhes","longo"],["link","Ingressos ou site","link"],["foto","Cartaz","foto"]]},"vagas":{"nome":"Vagas de emprego","grupo":"Comunidade","titulo":"titulo","campos":[["titulo","Vaga*","texto"],["empresa","Empresa","texto"],["cidade","Cidade*","cidade"],["salario","Salário","texto"],["texto","Requisitos","longo"],["zap","WhatsApp","zap"],["link","Link para se inscrever","link"],["ate","Inscrição até*","data"]]},"concursos":{"nome":"Concursos","grupo":"Comunidade","titulo":"titulo","campos":[["titulo","Concurso*","texto"],["orgao","Órgão*","texto"],["vagas","Vagas","texto"],["salario","Salário","texto"],["cidade","Cidade","cidade"],["texto","Resumo","longo"],["link","Edital*","link"],["ate","Inscrição até*","data"]]},"licitacoes":{"nome":"Licitações","grupo":"Comunidade","titulo":"titulo","campos":[["titulo","Objeto*","texto"],["orgao","Órgão*","texto"],["numero","Número","texto"],["valor","Valor estimado","texto"],["cidade","Cidade","cidade"],["link","Link oficial*","link"],["ate","Abertura em*","data"]]},"farmacias":{"nome":"Farmácias de plantão","grupo":"Comunidade","titulo":"nome","campos":[["nome","Farmácia*","texto"],["cidade","Cidade*","cidade"],["data","Plantão de*","data"],["ate","Plantão até*","data"],["endereco","Endereço","texto"],["zap","Telefone ou WhatsApp","zap"],["horario","Horário","texto"]]},"notas":{"nome":"Notas e obituário","grupo":"Comunidade","titulo":"titulo","campos":[["titulo","Título*","texto"],["tipo","Tipo*","escolha","Obituário|Aviso|Utilidade pública|Achados e perdidos"],["data","Data*","data"],["cidade","Cidade","cidade"],["texto","Texto*","longo"],["foto","Foto (com autorização da família)","foto"]]},"colunas":{"nome":"Colunas","grupo":"Conteúdo","titulo":"titulo","campos":[["titulo","Título*","texto"],["autor","Colunista*","texto"],["data","Data*","data"],["texto","Texto*","longo"],["foto","Foto do colunista","foto"]]},"videos":{"nome":"Vídeos","grupo":"Conteúdo","titulo":"titulo","campos":[["titulo","Título*","texto"],["youtube","Link do YouTube*","link"],["data","Data*","data"],["texto","Descrição","longo"]]},"podcasts":{"nome":"Podcasts","grupo":"Conteúdo","titulo":"titulo","campos":[["titulo","Episódio*","texto"],["programa","Programa","texto"],["data","Data*","data"],["link","Link para ouvir*","link"],["texto","Sobre","longo"],["foto","Capa","foto"]]},"albuns":{"nome":"Álbuns de fotos","grupo":"Conteúdo","titulo":"titulo","campos":[["titulo","Álbum*","texto"],["data","Data*","data"],["cidade","Cidade","cidade"],["texto","Legenda","longo"],["credito","Crédito*","texto"],["foto","Foto 1*","foto"],["foto2","Foto 2","foto"],["foto3","Foto 3","foto"],["foto4","Foto 4","foto"],["foto5","Foto 5","foto"],["foto6","Foto 6","foto"]]},"edicoes":{"nome":"Edições em PDF","grupo":"Conteúdo","titulo":"titulo","campos":[["titulo","Edição*","texto"],["data","Data*","data"],["pdf","Arquivo PDF*","pdf"],["foto","Capa","foto"]]},"cameras":{"nome":"Câmeras ao vivo","grupo":"Conteúdo","titulo":"titulo","campos":[["titulo","Câmera*","texto"],["cidade","Cidade","cidade"],["link","Link da transmissão*","link"],["texto","Sobre","longo"]]},"faq":{"nome":"Perguntas frequentes","grupo":"Conteúdo","titulo":"titulo","campos":[["titulo","Pergunta*","texto"],["texto","Resposta*","longo"]]},"clientes":{"nome":"Clientes e propostas","grupo":"Publicidade","titulo":"nome","campos":[["nome","Empresa*","texto"],["contato","Falar com","texto"],["zap","WhatsApp*","zap"],["cidade","Cidade","cidade"],["situacao","Situação*","escolha","Para visitar|Proposta enviada|Fechado|Não agora"],["valor","Valor combinado por mês (R$)","numero"],["retorno","Voltar a falar em","data"],["texto","Anotações","longo"]]}},"widgets":[{"k":"mapa","n":"Mapa interativo","d":"Mapa das três regiões na capa.","on":true},{"k":"alta","n":"Em alta","d":"Assuntos mais repetidos da semana.","on":true},{"k":"canto","n":"O canto de hoje","d":"Boletim com as manchetes lidas em voz alta.","on":true},{"k":"leitor","n":"Leitor de voz","d":"Botão Ouvir dentro das matérias.","on":true},{"k":"tempo","n":"Previsão do tempo","d":"Temperatura e chuva no topo do site.","on":true},{"k":"grito_entrada","n":"Grito na entrada","d":"Um grito da sariema por visita.","on":true},{"k":"grito_novo","n":"Aviso de notícia nova","d":"Aviso na tela e grito, com a página aberta.","on":true},{"k":"aves","n":"Cantos por seção","d":"Ave ao lado do título de cada seção.","on":true},{"k":"botao_zap","n":"Botão do WhatsApp","d":"Botão flutuante para falar com a redação.","on":true},{"k":"canais","n":"Canais de mensagem","d":"Convite para o canal e a comunidade, no fim da matéria.","on":true},{"k":"radio","n":"Rádio ao vivo","d":"Tocador no rodapé, com o link da rádio das Configurações.","on":false},{"k":"utilidades","n":"Utilidades na capa","d":"Farmácia, agenda, vagas, cupons e outros.","on":true},{"k":"licitacoes","n":"Licitações na capa","d":"Próximas licitações, no bloco de utilidades.","on":false},{"k":"rodape_anuncio","n":"Anúncio no rodapé do celular","d":"Faixa fixa, com botão de fechar.","on":true},{"k":"marca_dagua","n":"Marca d'água nas fotos","d":"Logo no canto das fotos enviadas pelo painel.","on":false},{"k":"postagem_auto","n":"Postagem automática","d":"Deixa as redes ligadas já marcadas ao publicar.","on":true},{"k":"app","n":"Aplicativo na tela do celular","d":"Deixa instalar o site como aplicativo.","on":true}],"cores":[{"k":"mata","n":"Cor principal (menu e botões verdes)","p":"#0b5233"},{"k":"bico","n":"Cor de destaque (botões e avisos)","p":"#d93a20"},{"k":"folha","n":"Cor das editorias e detalhes","p":"#0f7346"},{"k":"heroi","n":"Fundo da capa com o mapa","p":"#072a1d"},{"k":"sol","n":"Cor de chamada (amarelo)","p":"#f6c915"}],"logos":[{"k":"ave","n":"A ave"},{"k":"s","n":"O S que é sariema"},{"k":"canto","n":"O canto"},{"k":"pino","n":"O pino"}]}/*FIM*/;

const LIM_IMG = 8 * 1024 * 1024, LIM_CORPO = 12 * 1024 * 1024;
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const STATUS = ["rascunho", "publicado", "agendada", "lixeira"];
const SEM_ARTE = ["canto", "estradas", "clima", "guia"];

class Aviso extends Error { constructor(msg, status = 400) { super(msg); this.status = status; } }
const limpo = (v, n = 200) => String(v ?? "").replace(/[\u0000-\u0008\u000b-\u001f]/g, "").trim().slice(0, n);
const exige = (v, n, msg) => { const t = limpo(v, n + 1); if (!t) throw new Aviso(msg); if (t.length > n) throw new Aviso(msg); return t; };
const dataOk = v => /^\d{4}-\d{2}-\d{2}$/.test(v) && !Number.isNaN(Date.parse(v + "T00:00:00Z")) && new Date(v + "T00:00:00Z").toISOString().slice(0, 10) === v;
const linkOk = v => /^https?:\/\/[^\s"<>]+$/i.test(v);
const agoraSP = () => new Intl.DateTimeFormat("sv-SE", { timeZone: "America/Sao_Paulo", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit" }).format(new Date()).replace(" ", "T");
const slugar = t => t.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 80).replace(/-+$/, "");

// ---------- texto da matéria <-> blocos que o gerar.py consome
export function paraBlocos(t) {
  return String(t).replace(/\r/g, "").split(/\n\s*\n|\n(?=[-•#])/).flatMap(p => {
    p = p.trim(); if (!p) return [];
    const y = p.match(/^https?:\/\/(?:www\.|m\.)?(?:youtube\.com\/(?:watch\?v=|shorts\/|embed\/)|youtu\.be\/)([\w-]{11})\S*$/);
    if (y) return [["youtube", "https://www.youtube.com/embed/" + y[1]]];
    if (p.startsWith("#")) return [["h", p.replace(/^[# ]+/, "")]];
    if (/^[-•] ?/.test(p)) return [["li", p.replace(/^[-•] ?/, "")]];
    return [["p", p.replace(/\s*\n\s*/g, " ")]];
  });
}
export function paraTexto(blocos) {
  return (Array.isArray(blocos) ? blocos : []).filter(b => Array.isArray(b) && b[0] !== "video" && b[0] !== "audio")
    .map(([k, v]) => k === "h" ? "## " + v : k === "li" ? "- " + String(v).replace(/^[• ]+/, "") : k === "youtube" ? String(v).replace("/embed/", "/watch?v=").split("?rel")[0] : String(v)).filter(Boolean).join("\n\n");
}
const CAMPOS_MATERIA = ["titulo", "linha", "texto", "editoria", "cidades", "tags", "fonte", "credito", "patrocinado", "ia", "destaque", "urgente", "capa", "agendar"];
function conteudoDe(b, antes = {}) {
  const c = { ...antes }, tem = k => Object.prototype.hasOwnProperty.call(b, k);
  if (tem("linha")) c.linha = limpo(b.linha, 400);
  if (tem("editoria")) { if (!DEF.editorias[b.editoria]) throw new Aviso("Escolha a editoria."); c.editoria = b.editoria; }
  if (tem("cidades")) c.cidades = [...new Set((Array.isArray(b.cidades) ? b.cidades : []).filter(x => DEF.cidades.includes(x)))].slice(0, 8);
  if (tem("tags")) c.tags = (Array.isArray(b.tags) ? b.tags : String(b.tags || "").split(",")).map(x => limpo(x, 40)).filter(Boolean).slice(0, 12);
  for (const [k, n] of [["fonte", 300], ["credito", 120], ["patrocinado", 60]]) if (tem(k)) c[k] = limpo(b[k], n);
  for (const k of ["ia", "destaque", "urgente"]) if (tem(k)) c[k] = !!b[k];
  if (tem("agendar")) { const a = limpo(b.agendar, 16); if (a && !(/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(a) && dataOk(a.slice(0, 10)))) throw new Aviso("Confira a data do agendamento."); c.agendar = a; }
  if (tem("capa")) { const p = limpo(b.capa, 160); if (p && !/^nuvem-[0-9a-f-]{36}$/.test(p) && p !== antes.capa) throw new Aviso("Escolha a capa pelo banco de imagens."); c.capa = p; }
  if (tem("texto")) {
    const t = limpo(String(b.texto ?? ""), 60000);
    if (String(b.texto ?? "").length > 40000) throw new Aviso("O texto passa de 40 mil letras.");
    if (t !== paraTexto(c.corpo)) c.corpo = [...paraBlocos(t), ...(c.corpo || []).filter(x => x[0] === "video" || x[0] === "audio")]; // não perde vídeo das matérias antigas
  }
  return { linha: "", editoria: "cidades", cidades: [], tags: [], fonte: "", credito: "", patrocinado: "", capa: "", corpo: [], origem: "", agendar: "", ...c };
}
function prontaParaSair(titulo, c) {
  if (!titulo || titulo.length < 8) throw new Aviso("Escreva o título antes de publicar.");
  if (!c.corpo.length) throw new Aviso("Escreva o texto antes de publicar.");
  if (!c.fonte) throw new Aviso("Informe a fonte antes de publicar.");
  if (c.corpo.some(([, v]) => /\[[A-ZÀ-Ú ]{4,}\]|PENDENTE/.test(String(v)))) throw new Aviso("O texto ainda tem trecho por preencher.");
}

// ---------- módulos
function itemModulo(m, d, antes = {}) {
  const M = DEF.modulos[m], n = { ...antes };
  for (const [k, rot, tp, op] of M.campos) {
    const ob = rot.endsWith("*"), nome = rot.replace(/\*$/, "");
    if (tp === "sim") { n[k] = !!d[k]; continue; }
    if (tp === "foto") { if (d[k]) { if (!/^nuvem-[0-9a-f-]{36}$/.test(d[k])) throw new Aviso(`${nome}: envie a imagem pelo painel.`); n[k] = d[k]; } else if (ob && !n[k]) throw new Aviso(`Falta: ${nome}.`); continue; }
    let v = limpo(d[k], tp === "longo" ? 12000 : 220);
    if (ob && !v) throw new Aviso(`Falta: ${nome}.`);
    if (v && (tp === "data") && !dataOk(v)) throw new Aviso(`Confira a data: ${nome}.`);
    if (v && tp === "hora" && !/^([01]\d|2[0-3]):[0-5]\d$/.test(v)) throw new Aviso("Confira a hora.");
    if (v && (tp === "link" || tp === "pdf") && !linkOk(v)) throw new Aviso(`${nome}: o link começa com https://`);
    if (v && tp === "zap") { const z = v.replace(/\D/g, ""); if (z.length < 10 || z.length > 13) throw new Aviso("Confira o número com DDD."); }
    if (v && tp === "escolha" && !op.split("|").includes(v)) throw new Aviso(`Escolha: ${nome}.`);
    if (v && tp === "cidade" && !DEF.cidades.includes(v)) throw new Aviso("Escolha a cidade.");
    if (v && tp === "numero" && !/^\d{1,9}([.,]\d{1,2})?$/.test(v)) throw new Aviso(`${nome}: só números.`);
    n[k] = v;
  }
  if (n.ate && n.data && n.ate < n.data) throw new Aviso("A data final está antes do começo.");
  return n;
}

// ---------- imagens: confere o conteúdo, não só o nome
function tipoImagem(b) {
  if (b[0] === 0xff && b[1] === 0xd8 && b[2] === 0xff) return ["image/jpeg", "jpg"];
  if (b[0] === 0x89 && b[1] === 0x50 && b[2] === 0x4e && b[3] === 0x47) return ["image/png", "png"];
  if (b[0] === 0x52 && b[1] === 0x49 && b[2] === 0x46 && b[3] === 0x46 && b[8] === 0x57 && b[9] === 0x45 && b[10] === 0x42 && b[11] === 0x50) return ["image/webp", "webp"];
  return null;
}
const contraste = (a, b) => { const l = c => { const v = [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16) / 255).map(x => x <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4); return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]; }; const [x, y] = [l(a), l(b)].sort((m, n) => n - m); return (x + .05) / (y + .05); };

function anuncioDe(b, antes) {
  const a = { ...antes }, tem = k => !antes.id || Object.prototype.hasOwnProperty.call(b, k);
  if (tem("empresa")) a.empresa = exige(b.empresa, 60, "Informe a empresa (até 60 letras).");
  if (tem("vaga")) { if (!DEF.vagas[b.vaga]) throw new Aviso("Espaço publicitário inválido."); a.vaga = b.vaga; }
  if (tem("de")) a.de = limpo(b.de, 10);
  if (tem("ate")) a.ate = limpo(b.ate, 10);
  if (!dataOk(a.de) || !dataOk(a.ate) || a.ate < a.de) throw new Aviso("Confira as datas do anúncio.");
  if (tem("link")) { const l = limpo(b.link, 200); if (l && !linkOk(l) && !/^\+?[0-9 ()-]{10,20}$/.test(l)) throw new Aviso("Informe um link https:// ou telefone com DDD."); a.link = l; }
  if (tem("valor")) a.valor = Math.max(0, Math.min(2147483647, Math.round(Number(b.valor) || 0)));
  if (tem("pago")) a.pago = b.pago === "sim" ? "sim" : "nao";
  if (tem("arte")) { const p = limpo(b.arte, 160); if (p && !/^nuvem-[0-9a-f-]{36}$/.test(p) && p !== antes.arte) throw new Aviso("Envie a arte pelo painel."); a.arte = p; }
  if (!a.arte && !SEM_ARTE.includes(a.vaga)) throw new Aviso("Este espaço exige uma arte enviada.");
  return a;
}

export default {
  async fetch(request, env) {
    const origem = request.headers.get("Origin") || "", aceitas = String(env.ALLOWED_ORIGIN || "").split(",").map(x => x.trim().replace(/\/$/, "")).filter(Boolean);
    const cab = o => ({ "content-type": "application/json; charset=utf-8", "cache-control": "no-store", "x-content-type-options": "nosniff", "referrer-policy": "no-referrer", "content-security-policy": "default-src 'none'; frame-ancestors 'none'", vary: "Origin", ...(o ? { "access-control-allow-origin": o, "access-control-allow-headers": "authorization, content-type", "access-control-allow-methods": "GET, POST, PATCH, OPTIONS" } : {}) });
    const json = (d, s = 200, o = origem) => new Response(JSON.stringify(d), { status: s, headers: cab(o) });
    if (!aceitas.length) return json({ error: "Falta configurar ALLOWED_ORIGIN na API." }, 403, "");
    if (!aceitas.includes(origem)) return json({ error: "Origem não autorizada." }, 403, "");
    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: { ...cab(origem), "access-control-max-age": "86400" } });
    if (!["GET", "POST", "PATCH"].includes(request.method)) return json({ error: "Método não permitido." }, 405);
    const url = new URL(request.url), R = request.method, P = url.pathname.replace(/\/+$/, "") || "/";
    if (P === "/health" && R === "GET") return json({ ok: true, service: "sariema-api", versao: 2 });
    if (!env.SUPABASE_URL || !env.SUPABASE_ANON_KEY || !env.SUPABASE_SERVICE_ROLE_KEY || !env.ADMIN_EMAIL) return json({ error: "API ainda não configurada pelo administrador." }, 503);
    const raiz = env.SUPABASE_URL.replace(/\/$/, "");
    if (P === "/entrada" && R === "GET") return json({ url: raiz, anon: env.SUPABASE_ANON_KEY }); // dados públicos para a tela de login
    const token = (request.headers.get("Authorization") || "").replace(/^Bearer\s+/i, "");
    if (!token) return json({ error: "Entre no painel." }, 401);

    try {
      const au = await fetch(raiz + "/auth/v1/user", { headers: { apikey: env.SUPABASE_ANON_KEY, authorization: "Bearer " + token } });
      if (!au.ok) return json({ error: "Sessão inválida ou expirada." }, 401);
      const user = await au.json(), email = limpo(user?.email, 200).toLowerCase(), chave = env.SUPABASE_SERVICE_ROLE_KEY;
      if (!user?.id || !email || !(user.email_confirmed_at || user.confirmed_at)) return json({ error: "Este usuário não está autorizado a administrar o portal." }, 403);
      const H = { apikey: chave, authorization: "Bearer " + chave, "content-type": "application/json" };
      const db = async (cam, metodo = "GET", corpo, prefer = "return=representation") => {
        const r = await fetch(raiz + "/rest/v1/" + cam, { method: metodo, headers: { ...H, prefer }, ...(corpo === undefined ? {} : { body: JSON.stringify(corpo) }) });
        const tx = await r.text(); let d; try { d = tx ? JSON.parse(tx) : []; } catch { d = null; }
        if (!r.ok) { if (d?.code === "23505") throw new Aviso("Já existe um registro com este endereço.", 409); if (d?.code === "PGRST205" || d?.code === "42P01") throw new Aviso("Falta rodar cloud/schema.sql no Supabase.", 503); console.error("banco", r.status, d?.code || ""); throw new Aviso("O banco recusou a operação. Nada foi gravado.", 502); }
        return d;
      };
      let papel = email === limpo(env.ADMIN_EMAIL).toLowerCase() && (!env.ADMIN_USER_ID || env.ADMIN_USER_ID === user.id) ? "dono" : "";
      if (!papel) { const u = await db(`sariema_usuarios?email=eq.${encodeURIComponent(email)}&ativo=is.true&select=papel&limit=1`); papel = Array.isArray(u) && ["dono", "redator"].includes(u[0]?.papel) ? u[0].papel : ""; }
      if (!papel) return json({ error: "Este usuário não está autorizado a administrar o portal." }, 403);
      const soDono = () => { if (papel !== "dono") throw new Aviso("Seu usuário não tem acesso a esta parte.", 403); };
      const anota = (acao, alvo = "") => db("sariema_historico", "POST", { quem: email, acao: limpo(acao, 120), alvo: limpo(alvo, 200) }, "return=minimal").catch(() => {}); // histórico nunca derruba a gravação
      const corpo = async () => {
        if (!(request.headers.get("content-type") || "").includes("application/json")) throw new Aviso("Envie os dados em JSON.", 415);
        if (Number(request.headers.get("content-length") || 0) > LIM_CORPO) throw new Aviso("O envio é grande demais.", 413);
        const t = await request.text(); if (t.length > LIM_CORPO) throw new Aviso("O envio é grande demais.", 413);
        let d; try { d = JSON.parse(t); } catch { throw new Aviso("Dados inválidos."); }
        if (!d || typeof d !== "object" || Array.isArray(d)) throw new Aviso("Dados inválidos."); return d;
      };

      if (P === "/api/eu" && R === "GET") return json({ email, papel });

      // ---------- matérias
      if (P === "/api/materias" && R === "GET") {
        const pg = Math.max(0, Math.min(200, Number(url.searchParams.get("pagina")) || 0));
        const sel = url.searchParams.get("leve") ? "id,slug,titulo,status,criado_em,atualizado_em,linha:conteudo->>linha,editoria:conteudo->>editoria,capa:conteudo->>capa,fonte:conteudo->>fonte,data:conteudo->>data,agendar:conteudo->>agendar,destaque:conteudo->destaque,urgente:conteudo->urgente,robo:conteudo->robo,cidades:conteudo->cidades" : "id,slug,titulo,status,conteudo,criado_em,atualizado_em";
        return json(await db(`sariema_materias?select=${sel}&order=atualizado_em.desc&limit=200&offset=${pg * 200}`));
      }
      const mm = P.match(/^\/api\/materias\/([0-9a-f-]{36})$/i);
      if (mm && !UUID.test(mm[1])) throw new Aviso("Matéria não encontrada.", 404);
      const umaMateria = async id => { const r = await db(`sariema_materias?id=eq.${id}&select=*&limit=1`); if (!r[0]) throw new Aviso("Matéria não encontrada.", 404); return r[0]; };
      if (mm && R === "GET") { const n = await umaMateria(mm[1]); return json({ ...n, texto: paraTexto(n.conteudo?.corpo) }); }
      if (P === "/api/materias" && R === "POST") {
        const b = await corpo(), titulo = exige(b.titulo, 180, "Título obrigatório (até 180 letras).");
        const pedido = b.slug === undefined ? "" : limpo(b.slug, 200).toLowerCase();
        if (b.slug !== undefined && (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(pedido) || pedido.length > 180)) throw new Aviso("Endereço curto inválido.");
        const base = pedido || slugar(titulo); if (!base) throw new Aviso("Escreva um título com letras.");
        const c = conteudoDe(b), st = STATUS.includes(b.status) && b.status !== "lixeira" ? b.status : "rascunho";
        if (st === "publicado") { prontaParaSair(titulo, c); c.data = agoraSP(); }
        if (st === "agendada") { prontaParaSair(titulo, c); if (!c.agendar || c.agendar <= agoraSP()) throw new Aviso("Escolha uma data futura para agendar."); }
        c.data = c.data || agoraSP(); c.autor = email;
        for (let i = 1; ; i++) {
          try { const [n] = await db("sariema_materias", "POST", { slug: i === 1 ? base : `${base}-${i}`, titulo, status: st, conteudo: { ...c, slug: i === 1 ? base : `${base}-${i}`, titulo } }); await anota("criou matéria (" + st + ")", titulo); return json({ ...n, texto: paraTexto(n.conteudo?.corpo) }, 201); }
          catch (e) { if (e.status !== 409 || pedido || i > 6) throw e; }
        }
      }
      if (mm && R === "PATCH") {
        const b = await corpo(), n = await umaMateria(mm[1]), titulo = b.titulo === undefined ? n.titulo : exige(b.titulo, 180, "Título obrigatório (até 180 letras).");
        if (b.base && b.base !== n.atualizado_em) throw new Aviso("Outra pessoa salvou esta matéria depois que você abriu. Abra de novo antes de salvar.", 409);
        if (!CAMPOS_MATERIA.some(k => k in b) && !("status" in b)) throw new Aviso("Nenhum campo válido.");
        const c = conteudoDe(b, n.conteudo || {}), st = b.status === undefined ? n.status : b.status;
        if (!STATUS.includes(st)) throw new Aviso("Situação inválida.");
        if (st === "publicado") { prontaParaSair(titulo, c); if (n.status !== "publicado") { c.data = agoraSP(); c.agendar = ""; } else c.mudou = agoraSP(); }
        if (st === "agendada") { prontaParaSair(titulo, c); if (!c.agendar || (n.status !== "agendada" && c.agendar <= agoraSP())) throw new Aviso("Escolha uma data futura para agendar."); }
        Object.assign(c, { titulo, slug: n.slug }); delete c.status;
        const r = await db(`sariema_materias?id=eq.${n.id}&atualizado_em=eq.${encodeURIComponent(n.atualizado_em)}`, "PATCH", { titulo, status: st, conteudo: c, atualizado_em: new Date().toISOString() });
        if (!r[0]) throw new Aviso("Outra pessoa salvou esta matéria agora. Abra de novo antes de salvar.", 409);
        await anota(st !== n.status ? `matéria: ${n.status} para ${st}` : "editou matéria", titulo);
        return json({ ...r[0], texto: paraTexto(r[0].conteudo?.corpo) });
      }

      // ---------- anúncios (só o dono)
      if (P.startsWith("/api/anuncios")) {
        soDono();
        if (P === "/api/anuncios" && R === "GET") return json(await db("sariema_anuncios?select=*&ativo=is.true&order=criado_em.desc&limit=300"));
        if (P === "/api/anuncios" && R === "POST") { const a = anuncioDe(await corpo(), { arte: "", link: "", valor: 0, pago: "nao" }); const [n] = await db("sariema_anuncios", "POST", { ...a, id: crypto.randomUUID().replace(/-/g, "").slice(0, 8) }); await anota("novo anúncio", a.empresa); return json(n, 201); }
        const ma = P.match(/^\/api\/anuncios\/([a-z0-9]{6,16})$/i);
        if (ma && R === "PATCH") {
          const b = await corpo(), [x] = await db(`sariema_anuncios?id=eq.${ma[1]}&select=*&limit=1`); if (!x) throw new Aviso("Anúncio não encontrado.", 404);
          const u = b.ativo === false ? { ativo: false } : (({ empresa, vaga, arte, link, de, ate, valor, pago }) => ({ empresa, vaga, arte, link, de, ate, valor, pago }))(anuncioDe(b, x));
          const [n] = await db(`sariema_anuncios?id=eq.${ma[1]}`, "PATCH", { ...u, atualizado_em: new Date().toISOString() }); await anota(b.ativo === false ? "tirou anúncio" : "mudou anúncio", x.empresa); return json(n);
        }
      }

      // ---------- módulos
      const mo = P.match(/^\/api\/modulos\/([a-z]{3,20})(?:\/([0-9a-f-]{36}))?$/);
      if (mo) {
        const m = mo[1]; if (!Object.hasOwn(DEF.modulos, m)) throw new Aviso("Módulo não existe.", 404);
        if (m === "clientes") soDono();
        if (R === "GET" && !mo[2]) return json((await db(`sariema_itens?modulo=eq.${m}&ativo=is.true&select=id,dados,atualizado_em&order=criado_em.desc&limit=500`)).map(i => ({ ...i.dados, id: i.id })));
        const b = await corpo(), tit = DEF.modulos[m].titulo;
        if (R === "POST" && !mo[2]) { const d = itemModulo(m, b); const [n] = await db("sariema_itens", "POST", { modulo: m, dados: d }); await anota("novo em " + DEF.modulos[m].nome, d[tit]); return json({ ...n.dados, id: n.id }, 201); }
        if (R === "PATCH" && mo[2]) {
          if (!UUID.test(mo[2])) throw new Aviso("Item não encontrado.", 404);
          const [x] = await db(`sariema_itens?id=eq.${mo[2]}&modulo=eq.${m}&select=*&limit=1`); if (!x) throw new Aviso("Item não encontrado.", 404);
          const u = b.ativo === false ? { ativo: false } : { dados: itemModulo(m, b, x.dados) };
          const [n] = await db(`sariema_itens?id=eq.${mo[2]}`, "PATCH", { ...u, atualizado_em: new Date().toISOString() }); await anota((b.ativo === false ? "tirou de " : "mudou em ") + DEF.modulos[m].nome, x.dados[tit]); return json({ ...n.dados, id: n.id });
        }
      }

      // ---------- configurações, widgets, cores e logo (só o dono)
      if (P === "/api/config") {
        const [x] = await db("sariema_config?id=eq.1&select=dados&limit=1"), at = x?.dados || {};
        if (R === "GET") { if (papel === "dono") return json(at); return json({ nome: at.nome, sobrenome: at.sobrenome, simbolo: at.simbolo, instagram: at.instagram, endereco: at.endereco }); }
        if (R === "PATCH") {
          soDono(); const b = await corpo(), n = {};
          for (const k of DEF.config) if (k in b) n[k] = limpo(b[k], k === "expediente" ? 900 : 300);
          for (const k of ["facebook", "youtube", "radio", "radar", "endereco"]) if (n[k] && !/^https:\/\/[^\s"<>]+$/.test(n[k])) throw new Aviso("Confira o link de " + k + ": começa com https://");
          for (const k of ["instagram", "tiktok"]) if (k in n) n[k] = n[k].replace(/[^\w.]/g, "");
          if ("whatsapp_mostra" in n) { const z = n.whatsapp_mostra.replace(/\D/g, ""); if (z.length < 10 || z.length > 13) throw new Aviso("Confira o WhatsApp com DDD."); n.whatsapp = z.length > 11 ? z : "55" + z; }
          if ("lema" in n && !n.lema) throw new Aviso("Informe o slogan.");
          if (b.widgets && typeof b.widgets === "object") { n.widgets = { ...(at.widgets || {}) }; for (const w of DEF.widgets) if (w.k in b.widgets) n.widgets[w.k] = !!b.widgets[w.k]; if (n.widgets.radio && !(n.radio ?? at.radio)) throw new Aviso("Ponha antes o link da rádio em Informações."); }
          if (b.cores && typeof b.cores === "object") { n.cores = {}; for (const c of DEF.cores) { const v = String(b.cores[c.k] ?? at.cores?.[c.k] ?? c.p).toLowerCase(); if (!/^#[0-9a-f]{6}$/.test(v)) throw new Aviso("Confira: " + c.n); if (contraste(v, c.k === "sol" ? "#171a18" : "#ffffff") < 4.5) throw new Aviso(`${c.n}: esta cor deixa o texto difícil de ler.`); n.cores[c.k] = v; } }
          if ("logo" in b) { if (!DEF.logos.some(l => l.k === b.logo)) throw new Aviso("Escolha uma logo."); n.logo = b.logo; }
          if (!Object.keys(n).length) throw new Aviso("Nenhuma configuração reconhecida.");
          const [r] = await db("sariema_config?on_conflict=id", "POST", { id: 1, dados: { ...at, ...n }, atualizado_em: new Date().toISOString() }, "resolution=merge-duplicates,return=representation"); await anota("mudou configurações", Object.keys(n).join(", ")); return json(r.dados);
        }
      }

      // ---------- imagens
      if (P === "/api/upload" && R === "POST") {
        const b = await corpo(), m = limpo(b.data, LIM_CORPO).match(/^data:(image\/(?:jpeg|png|webp));base64,([A-Za-z0-9+/]+={0,2})$/);
        if (!m || (b.mime !== undefined && m[1] !== b.mime)) throw new Aviso("Envie uma imagem JPG, PNG ou WebP válida.");
        if (m[2].length * .75 > LIM_IMG + 3) throw new Aviso("A imagem deve ter no máximo 8 MB.", 413);
        let cru; try { cru = atob(m[2]); } catch { throw new Aviso("Envie uma imagem JPG, PNG ou WebP válida."); }
        if (cru.length > LIM_IMG) throw new Aviso("A imagem deve ter no máximo 8 MB.", 413);
        const bytes = Uint8Array.from(cru, c => c.charCodeAt(0)), tp = tipoImagem(bytes);
        if (!tp || tp[0] !== m[1]) throw new Aviso("O arquivo não é uma imagem JPG, PNG ou WebP de verdade.");
        const id = crypto.randomUUID(), nome = `${id}.${tp[1]}`;
        const up = await fetch(`${raiz}/storage/v1/object/sariema-media/${nome}`, { method: "POST", headers: { apikey: chave, authorization: "Bearer " + chave, "content-type": tp[0], "x-upsert": "false", "cache-control": "31536000" }, body: bytes });
        if (!up.ok) throw new Aviso("Falha ao armazenar a imagem.", 502);
        await db("sariema_arquivos", "POST", { id, caminho: nome, nome: limpo(b.nome, 120) || nome, tipo: tp[0], tamanho: bytes.length, quem: email }, "return=minimal");
        await anota("enviou imagem", limpo(b.nome, 120)); return json({ id: "nuvem-" + id, path: nome, url: `${raiz}/storage/v1/object/public/sariema-media/${nome}` }, 201);
      }
      if (P === "/api/arquivos" && R === "GET") return json((await db("sariema_arquivos?ativo=is.true&select=id,caminho,nome,tipo,tamanho,criado_em&order=criado_em.desc&limit=300")).map(a => ({ ...a, id: "nuvem-" + a.id, url: `${raiz}/storage/v1/object/public/sariema-media/${a.caminho}` })));
      const mq = P.match(/^\/api\/arquivos\/nuvem-([0-9a-f-]{36})$/);
      if (mq && R === "PATCH") { if (!UUID.test(mq[1])) throw new Aviso("Imagem não encontrada.", 404); const b = await corpo(), [a] = await db(`sariema_arquivos?id=eq.${mq[1]}`, "PATCH", b.ativo === false ? { ativo: false } : { nome: exige(b.nome, 120, "Escreva o nome.") }); if (!a) throw new Aviso("Imagem não encontrada.", 404); await anota(b.ativo === false ? "escondeu imagem" : "renomeou imagem", a.nome); return json(a); }

      // ---------- histórico e usuários (só o dono)
      if (P === "/api/historico" && R === "GET") { soDono(); return json(await db("sariema_historico?select=quando,quem,acao,alvo&order=quando.desc&limit=300")); }
      if (P === "/api/usuarios") {
        soDono();
        if (R === "GET") return json([{ email: limpo(env.ADMIN_EMAIL).toLowerCase(), papel: "dono", ativo: true, fixo: true }, ...await db("sariema_usuarios?select=email,papel,ativo&order=email.asc")]);
        if (R === "POST") {
          const b = await corpo(), e = limpo(b.email, 200).toLowerCase(); if (!/^[^\s@"<>,;]+@[^\s@"<>,;]+\.[a-z]{2,}$/.test(e)) throw new Aviso("Confira o e-mail.");
          if (e === limpo(env.ADMIN_EMAIL).toLowerCase()) throw new Aviso("O dono já tem acesso.");
          const [u] = await db("sariema_usuarios?on_conflict=email", "POST", { email: e, papel: b.papel === "dono" ? "dono" : "redator", ativo: b.ativo !== false }, "resolution=merge-duplicates,return=representation"); await anota(b.ativo === false ? "tirou usuário" : "liberou usuário", e); return json(u, 201);
        }
      }
      return json({ error: "Rota não encontrada." }, 404);
    } catch (e) {
      if (e instanceof Aviso) return json({ error: e.message }, e.status);
      console.error("falha", e?.message);
      return json({ error: "Falha ao acessar o armazenamento. Nenhuma confirmação foi emitida." }, 502);
    }
  }
};
