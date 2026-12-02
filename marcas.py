"""Desenhos da marca (classe .ave): a logo escolhida no painel entra no site todo."""
CAB = '<g fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"><path d="M38 19C35 12 37 6 42 2"/><path d="M41 18C40 11 44 6 50 4"/><path d="M43.500 19C44 13 49 9 56 9"/></g><path fill="currentColor" d="M9 64C17 48 15 40 18.500 30 22 19 32 14.500 40 17.500c6 2.200 8.200 8.500 5 14-4.500 7.500-11 14-9.500 32.500z"/>'
OLHO = '<path class="olhoazul" d="M31.500 24.500c2.500-4 9-4.500 12.500-.5-3 4-9.500 4.500-12.500.5z"/><circle cx="38" cy="24" r="2.300" fill="#fff"/><circle cx="38.300" cy="24" r="1.200" fill="#10201a"/>'
BICO = '<path class="bico" d="M44 18.500c9 .5 17 5 20.500 14.500-6.500-2.500-12.500-2-19 .8 2-5 1.500-10.500-1.500-15.300z"/>'
LOGOS = {
    "ave": ("A ave", f'<svg class="ave" viewBox="0 0 66 64" aria-hidden="true">{CAB}{BICO}{OLHO}</svg>'),
    "s": ("O S que é sariema", '<svg class="ave" viewBox="6 -8 62 80" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"><path d="M36 5C33-1 35-5 39-8"/><path d="M41 4C40-2 44-6 49-8"/><path d="M45 6c2-5 6-7 11-7"/></g><path fill="none" stroke="currentColor" stroke-width="13" d="M45 17C40 9 28 9 22 16c-7 9-1 17 9 21 11 4 17 9 15 18-2 10-17 13-34 5"/><circle fill="currentColor" cx="42" cy="15" r="11.500"/><path class="bico" d="M47 5.500C56 7 64 12 67 22c-7-3-13-2.500-19 1 3-6 2.500-12-1-17.500z"/><path class="olhoazul" d="M34 14c3-5 10-5 13-.5-3 5-10 5-13 .5z"/><circle fill="#fff" cx="40.500" cy="13.700" r="2.600"/><circle fill="#10201a" cx="40.800" cy="13.700" r="1.300"/></svg>'),
    "canto": ("O canto", f'<svg class="ave" viewBox="6 0 60 64" aria-hidden="true">{CAB}<path class="bico" d="M43 17.500c9-1 17 1 22 7.500-8 1-13 2-19.500 2.500z"/><path class="bico" d="M45 28.500c6 .5 12 2.500 16 8-7 1-13 0-19-3z"/>{OLHO}</svg>'),
    "pino": ("O pino", f'<svg class="ave" viewBox="0 0 74 84" aria-hidden="true"><path fill="currentColor" d="M34 84C28 68 2 56 2 33a32 32 0 1 1 64 0C66 56 40 68 34 84z"/><g style="color:var(--fundo-logo,#fff)" transform="translate(-1 9) scale(.92)">{CAB.replace("M9 64C17 48 15 40", "M17 58C18 48 15 40").replace("-11 14-9.500 32.500z", "-9 12-9.500 26.500z")}<path class="bico" d="M44 18.500c11 .5 24 5 31 16.500-9-4-19-4.500-29.500-1.200 2-5 1.500-10.500-1.500-15.300z"/>{OLHO}</g></svg>'),
}
CORES = dict(mata=("Cor principal (menu e botões verdes)", "#0b5233"), bico=("Cor de destaque (botões e avisos)", "#d93a20"), folha=("Cor das editorias e detalhes", "#0f7346"), heroi=("Fundo da capa com o mapa", "#072a1d"), sol=("Cor de chamada (amarelo)", "#f6c915"))
WIDGETS = [  # chave, nome, explicação, ligado de fábrica
    ("eleicoes", "Apuração das eleições", "Faixa na capa com o link da apuração.", False), ("feed", "Imagens para feed", "Artes de feed e story feitas com a matéria.", True), ("postagem", "Postagem automática", "Busca notícias em fontes com licença e guarda como rascunho.", False),
    ("robo", "Robô de pautas", "De meia em meia hora lê os portais da região, reescreve no padrão Sariema e deixa para você escolher.", False),
    ("ia", "IA editora", "Sugere título, resumo e revisão com a IA gratuita do Cloudflare.", False), ("autoshare", "Auto Share", "Posta no Facebook e no Instagram pela Meta.", False), ("marca_dagua", "Marca d'água", "Logo no canto das fotos enviadas.", False),
    ("leitor", "Leitor de voz", "Botão Ouvir dentro das matérias.", True), ("adblock", "Aviso de bloqueador", "Avisa quem usa bloqueador de anúncios.", False), ("notificacoes", "Notificações", "Aviso no celular pela OneSignal.", False),
    ("botao_zap", "Botão WhatsApp", "Botão flutuante para falar com a redação.", True), ("canais", "Canais de mensagem", "Chamada para WhatsApp, Telegram e Facebook.", True), ("app", "Web App", "Deixa instalar o site como aplicativo.", True),
    ("radio", "Streaming", "Tocador de rádio ou vídeo ao vivo.", False), ("tradutor", "Tradutor de idiomas", "Atalho para ler o site em outra língua.", False), ("tempo", "Previsão do tempo", "Temperatura e chuva no topo do site.", True),
    ("licitacoes", "Licitações", "Licitações abertas, direto do PNCP.", False), ("android", "Aplicativo Android", "Como instalar no celular.", True), ("alexa", "Alexa", "Boletim de notícias para a Alexa.", True),
    ("estatisticas", "Estatísticas", "Conta visitas sem identificar o leitor. Alimenta as mais lidas.", True),
    ("leitor_painel", "Painel do Leitor", "Página Participe, comentários com aprovação e lista de assinantes.", False),
    ("mapa", "Mapa interativo", "Mapa das três regiões na capa.", True), ("alta", "Em alta", "Assuntos mais repetidos da semana.", True), ("canto", "O canto de hoje", "Boletim com as manchetes lidas em voz alta.", True),
    ("grito_entrada", "Grito na entrada", "Um grito da sariema por visita.", True), ("grito_novo", "Aviso de notícia nova", "Aviso na tela e grito, com a página aberta.", True), ("aves", "Cantos por seção", "Ave ao lado do título de cada seção.", True),
    ("utilidades", "Utilidades na capa", "Farmácia, agenda, vagas, cupons e outros.", True), ("rodape_anuncio", "Anúncio no rodapé do celular", "Faixa fixa, com botão de fechar.", True), ("postagem_auto", "Redes já marcadas", "Deixa as redes ligadas já marcadas ao publicar.", True)]
TEMPO = {"Coromandel": (-18.473, -47.200), "Patos de Minas": (-18.579, -46.518), "Patrocínio": (-18.944, -46.993), "Monte Carmelo": (-18.725, -47.499), "Uberlândia": (-18.919, -48.278), "Uberaba": (-19.748, -47.932), "Araguari": (-18.649, -48.187), "Araxá": (-19.593, -46.941), "Ituiutaba": (-18.969, -49.465), "Paracatu": (-17.222, -46.875), "Unaí": (-16.358, -46.906), "João Pinheiro": (-17.743, -46.173)}
WCAMPOS = {  # opções de cada widget, no mesmo formato dos módulos
    "eleicoes": [("titulo", "Texto da faixa", "texto"), ("link", "Link da apuração", "link")],
    "feed": [("modelo", "Modelo", "escolha", "Foto em cima|Foto cheia|Faixa colorida"), ("fundo", "Cor do fundo", "cor"), ("destaque", "Cor da categoria", "cor"), ("logo", "Posição da logo", "escolha", "Rodapé|Topo"), ("alinha", "Alinhamento do texto", "escolha", "Esquerda|Centro"), ("endereco", "Mostrar o endereço do site", "sim"), ("semanuncio", "Não usar em matéria com estas palavras", "texto")],
    "postagem": [("agencia_brasil", "Agência Brasil (conteúdo livre, com crédito)", "sim"), ("rss1", "Outra fonte RSS 1", "link"), ("rss2", "Outra fonte RSS 2", "link"), ("rss3", "Outra fonte RSS 3", "link"), ("rss4", "Outra fonte RSS 4", "link"), ("rss5", "Outra fonte RSS 5", "link"), ("rss6", "Outra fonte RSS 6", "link"), ("camara", "Agência Câmara (com crédito)", "sim"), ("senado", "Agência Senado (com crédito)", "sim"), ("youtube", "Canal do YouTube (código que começa com UC)", "texto"), ("reescrever", "Reescrever com a IA gratuita (fica rascunho)", "sim"), ("so_regiao", "Só o que citar cidades da região", "sim"), ("limite", "Máximo por busca", "numero")],
    "robo": [("publicar", "Publicar sozinho a mais relevante, de 30 em 30 minutos", "sim"), ("por_dia", "Máximo publicado por dia", "numero"), ("das", "Publica a partir de (hora)", "hora"), ("as", "Publica até (hora)", "hora"), ("por_vez", "Matérias por rodada (1 a 3)", "numero"), ("ilustrar", "Pôr foto oficial ou de banco livre (menos em assunto delicado)", "sim"), ("toda_fonte", "Aceitar também o que não cita cidade da região", "sim"), ("extras", "Outras fontes RSS (uma por linha)", "longo"), ("autorizados", "Portais que autorizaram por escrito usar as fotos (um endereço por linha)", "longo"), ("fora", "Palavras que o robô ignora (com vírgula)", "texto"), ("modelo", "Modelo do Workers AI", "texto")],
    "ia": [("modelo", "Modelo do Workers AI", "texto")],
    "autoshare": [("automatico", "Postar sozinho quando eu publicar", "sim"), ("facebook", "Facebook", "sim"), ("instagram", "Instagram", "sim"), ("story", "Story do Instagram", "sim"), ("story_fb", "Story do Facebook", "sim"), ("reels", "Reels do Instagram", "sim"), ("reels_fb", "Reels do Facebook", "sim"), ("pagina_fb", "Número da página do Facebook", "numero"), ("id_ig", "Número da conta do Instagram", "numero"), ("grupos", "Grupos de WhatsApp (um por linha)", "longo")],
    "marca_dagua": [("img", "Imagem (PNG sem fundo)", "foto"), ("opacidade", "Opacidade", "escolha", "50%|70%|100%"), ("posicao", "Posição", "escolha", "Canto inferior direito|Canto inferior esquerdo|Canto superior direito|Canto superior esquerdo|Centro")],
    "adblock": [("mensagem", "Mensagem", "texto")],
    "notificacoes": [("app_id", "App ID da OneSignal", "texto")],
    "botao_zap": [("numero", "Número com DDD", "zap"), ("frase", "Mensagem inicial", "texto")],
    "canais": [("whatsapp", "Canal do WhatsApp", "link"), ("comunidade", "Comunidade ou grupo do WhatsApp", "link"), ("telegram", "Telegram", "link"), ("facebook", "Facebook", "link")],
    "radio": [("modo", "Onde aparece", "escolha", "Rodapé (áudio)|Capa (vídeo do YouTube)"), ("titulo", "Título", "texto"), ("audio", "Link do áudio", "link"), ("video", "Link do YouTube", "link")],
    "tradutor": [("posicao", "Onde aparece", "escolha", "Topo|Rodapé")],
    "tempo": [("cidade", "Cidade", "escolha", "|".join(TEMPO))],
    "licitacoes": [("cidade", "Cidade", "cidade"), ("cidade2", "Segunda cidade", "cidade"), ("cidade3", "Terceira cidade", "cidade")],
}
AJUDA = {
    "postagem": "Precisa do gatilho cron no Worker (por exemplo 0 */3 * * *). Tudo entra como rascunho: você lê, adapta e publica. Use só fontes que permitem republicar.",
    "robo": "Precisa da associação AI e do gatilho cron */10 * * * * no Worker. Deixa tudo em Notícias, Pautas do robô. Se você ligar Publicar sozinho, sai uma matéria a cada 30 minutos, a mais relevante, e já vai para as redes do Auto Share. Morte, acidente, crime e política ficam sempre para você decidir. Usa só os fatos, com a fonte, e descarta texto parecido com o original ou com número novo. Leia antes de publicar.",
    "ia": "Precisa da associação AI no Worker, com o nome AI. O plano gratuito tem cota por dia. Confira sempre o que a IA sugerir.",
    "autoshare": "Precisa do segredo META_TOKEN no Worker e da conta profissional do Instagram ligada a uma página. Com o gatilho cron, a fila anda sozinha. No WhatsApp, a mensagem sai pronta e você toca em enviar: a API oficial não posta em grupo comum, e robô não oficial pode derrubar o número.",
    "notificacoes": "Crie a conta gratuita na OneSignal. A chave REST vai como segredo ONESIGNAL_KEY no Worker, nunca aqui. No site, só carrega quando a pessoa pede.",
    "marca_dagua": "Vale para fotos enviadas depois de ligar.",
    "app": "O leitor instala pelo menu do navegador: Instalar aplicativo ou Adicionar à tela inicial.",
    "android": "No Android: abrir o site no Chrome, menu, Instalar aplicativo. Publicar na Google Play tem taxa deles, então fica fora do custo zero.",
    "alexa": "Endereço do boletim para criar a skill Flash Briefing no painel gratuito da Amazon: alexa.json, na raiz do portal.",
    "licitacoes": "A busca no PNCP acontece na exportação do portal.",
    "adblock": "Não bloqueia a leitura: avisa e deixa fechar.",
    "leitor_painel": "Nada do leitor aparece sem a sua aprovação. O portal guarda nome, contato e texto só com o aceite dele, e você pode apagar em Painel do Leitor.",
    "feed": "As artes são feitas no seu navegador, em Uploads, Imagens para feed.",
}
