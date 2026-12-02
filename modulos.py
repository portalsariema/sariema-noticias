"""Módulos do portal: cada um é uma lista de itens que o painel edita e o gerar.py transforma em página.
Campo: (chave, rótulo, tipo, opções). Tipos: texto, longo, data, hora, link, zap, foto, escolha, numero, sim, pdf. Rótulo com * é obrigatório."""

MODULOS = {
    "guia": dict(nome="Guia comercial", grupo="Negócios", titulo="nome", campos=[
        ("nome", "Empresa*", "texto"), ("ramo", "Ramo*", "escolha", "Comer e beber|Saúde|Casa e construção|Carro e moto|Campo|Moda e beleza|Serviços|Lazer|Onde ficar|Onde estudar"),
        ("cidade", "Cidade", "cidade"), ("endereco", "Endereço", "texto"), ("zap", "WhatsApp", "zap"), ("horario", "Horário", "texto"), ("texto", "Descrição", "longo"), ("link", "Site ou Instagram", "link"), ("foto", "Foto ou logo", "foto"), ("destaque", "Destaque (pago)", "sim"), ("ate", "Contrato até", "data")]),
    "cupons": dict(nome="Cupons de desconto", grupo="Negócios", titulo="titulo", campos=[
        ("titulo", "Desconto*", "texto"), ("categoria", "Categoria", "escolha", "Comida|Moda|Beleza|Saúde|Casa|Lazer|Outros"), ("empresa", "Empresa*", "texto"), ("codigo", "Código", "texto"), ("regras", "Regras", "longo"), ("zap", "WhatsApp da empresa", "zap"), ("link", "Link", "link"), ("foto", "Imagem", "foto"), ("ate", "Vale até*", "data")]),
    "classificados": dict(nome="Classificados", grupo="Negócios", titulo="titulo", campos=[
        ("titulo", "O que é*", "texto"), ("tipo", "Tipo*", "escolha", "Imóveis|Veículos|Motos|Máquinas e campo|Animais|Serviços|Empregos|Celulares e eletrônicos|Eletrodomésticos|Móveis|Material de construção|Empresas à venda|Outros"), ("preco", "Preço", "texto"), ("cidade", "Cidade", "cidade"), ("texto", "Descrição", "longo"), ("zap", "WhatsApp*", "zap"), ("foto", "Foto", "foto"), ("ate", "Sai do ar em*", "data")]),
    "legal": dict(nome="Publicidade legal", grupo="Negócios", titulo="titulo", campos=[
        ("titulo", "Título*", "texto"), ("orgao", "Quem publica*", "texto"), ("secao", "Seção", "escolha", "Edital|Balanço|Licença ambiental|Convocação|Leilão|Outros"), ("data", "Data*", "data"), ("texto", "Texto completo", "longo"), ("pdf", "Arquivo PDF", "pdf")]),
    "eventos": dict(nome="Agenda de eventos", grupo="Comunidade", titulo="titulo", campos=[
        ("titulo", "Evento*", "texto"), ("data", "Data*", "data"), ("hora", "Hora", "hora"), ("ate", "Termina em", "data"), ("cidade", "Cidade*", "cidade"), ("local", "Local", "texto"), ("preco", "Entrada", "texto"), ("texto", "Detalhes", "longo"), ("link", "Ingressos ou site", "link"), ("foto", "Cartaz", "foto")]),
    "vagas": dict(nome="Vagas de emprego", grupo="Comunidade", titulo="titulo", campos=[
        ("titulo", "Vaga*", "texto"), ("empresa", "Empresa", "texto"), ("cidade", "Cidade*", "cidade"), ("salario", "Salário", "texto"), ("texto", "Requisitos", "longo"), ("zap", "WhatsApp", "zap"), ("link", "Link para se inscrever", "link"), ("ate", "Inscrição até*", "data")]),
    "concursos": dict(nome="Concursos", grupo="Comunidade", titulo="titulo", campos=[
        ("titulo", "Concurso*", "texto"), ("orgao", "Órgão*", "texto"), ("vagas", "Vagas", "texto"), ("salario", "Salário", "texto"), ("cidade", "Cidade", "cidade"), ("texto", "Resumo", "longo"), ("link", "Edital*", "link"), ("ate", "Inscrição até*", "data")]),
    "licitacoes": dict(nome="Licitações", grupo="Comunidade", titulo="titulo", campos=[
        ("titulo", "Objeto*", "texto"), ("orgao", "Órgão*", "texto"), ("numero", "Número", "texto"), ("valor", "Valor estimado", "texto"), ("cidade", "Cidade", "cidade"), ("link", "Link oficial*", "link"), ("ate", "Abertura em*", "data")]),
    "farmacias": dict(nome="Farmácias de plantão", grupo="Comunidade", titulo="nome", campos=[
        ("nome", "Farmácia*", "texto"), ("cidade", "Cidade*", "cidade"), ("data", "Plantão de*", "data"), ("ate", "Plantão até*", "data"), ("endereco", "Endereço", "texto"), ("zap", "Telefone ou WhatsApp", "zap"), ("horario", "Horário", "texto")]),
    "notas": dict(nome="Notas e obituário", grupo="Comunidade", titulo="titulo", campos=[
        ("titulo", "Título*", "texto"), ("tipo", "Tipo*", "escolha", "Obituário|Aviso|Utilidade pública|Achados e perdidos"), ("data", "Data*", "data"), ("cidade", "Cidade", "cidade"), ("texto", "Texto*", "longo"), ("foto", "Foto (com autorização da família)", "foto")]),
    "colunas": dict(nome="Colunas", grupo="Conteúdo", titulo="titulo", campos=[
        ("titulo", "Título*", "texto"), ("autor", "Colunista*", "texto"), ("categoria", "Categoria", "escolha", "Opinião|Política|Campo|Cultura|Religião|Saúde"), ("data", "Data*", "data"), ("texto", "Texto*", "longo"), ("foto", "Foto do colunista", "foto")]),
    "videos": dict(nome="Vídeos", grupo="Conteúdo", titulo="titulo", campos=[
        ("titulo", "Título*", "texto"), ("youtube", "Link do YouTube*", "link"), ("data", "Data*", "data"), ("texto", "Descrição", "longo")]),
    "podcasts": dict(nome="Podcasts", grupo="Conteúdo", titulo="titulo", campos=[
        ("titulo", "Episódio*", "texto"), ("programa", "Programa", "texto"), ("categoria", "Categoria", "escolha", "Jornalismo|Esporte|Entrevista|Campo|Cultura"), ("data", "Data*", "data"), ("link", "Link para ouvir*", "link"), ("texto", "Sobre", "longo"), ("foto", "Capa", "foto")]),
    "albuns": dict(nome="Álbuns de fotos", grupo="Conteúdo", titulo="titulo", campos=[
        ("titulo", "Álbum*", "texto"), ("data", "Data*", "data"), ("cidade", "Cidade", "cidade"), ("texto", "Legenda", "longo"), ("credito", "Crédito*", "texto"), ("foto", "Foto 1*", "foto"), ("foto2", "Foto 2", "foto"), ("foto3", "Foto 3", "foto"), ("foto4", "Foto 4", "foto"), ("foto5", "Foto 5", "foto"), ("foto6", "Foto 6", "foto")]),
    "edicoes": dict(nome="Edições em PDF", grupo="Conteúdo", titulo="titulo", campos=[
        ("titulo", "Edição*", "texto"), ("data", "Data*", "data"), ("pdf", "Arquivo PDF*", "pdf"), ("foto", "Capa", "foto")]),
    "jornal": dict(nome="Jornal digital", grupo="Conteúdo", titulo="titulo", campos=[
        ("titulo", "Edição*", "texto"), ("data", "Data*", "data"), ("pdf", "Arquivo PDF*", "pdf"), ("texto", "Destaques da edição", "longo"), ("foto", "Capa", "foto")]),
    "cameras": dict(nome="Câmeras ao vivo", grupo="Conteúdo", titulo="titulo", campos=[
        ("titulo", "Câmera*", "texto"), ("categoria", "Categoria", "escolha", "Rodovia|Cidade|Turismo|Clima"), ("cidade", "Cidade", "cidade"), ("link", "Link da transmissão*", "link"), ("texto", "Sobre", "longo")]),
    "equipes": dict(nome="Equipes", grupo="Futebol", titulo="nome", campos=[
        ("nome", "Equipe*", "texto"), ("cidade", "Cidade", "cidade"), ("foto", "Escudo (com autorização)", "foto"), ("texto", "Sobre", "longo")]),
    "futebol": dict(nome="Jogos", grupo="Futebol", titulo="titulo", campos=[
        ("titulo", "Campeonato e rodada*", "texto"), ("mandante", "Mandante*", "texto"), ("gols_m", "Gols do mandante", "numero"), ("visitante", "Visitante*", "texto"), ("gols_v", "Gols do visitante", "numero"), ("situacao", "Situação", "escolha", "Vai jogar|Ao vivo|Encerrado|Adiado"), ("data", "Data*", "data"), ("hora", "Hora", "hora"), ("local", "Estádio ou campo", "texto"), ("cidade", "Cidade", "cidade"), ("texto", "Detalhes", "longo"), ("link", "Transmissão", "link")]),
    "enquetes": dict(nome="Enquetes", grupo="Comunidade", titulo="titulo", campos=[
        ("titulo", "Pergunta*", "texto"), ("op1", "Resposta 1*", "texto"), ("op2", "Resposta 2*", "texto"), ("op3", "Resposta 3", "texto"), ("op4", "Resposta 4", "texto"), ("op5", "Resposta 5", "texto"), ("ate", "Votação até*", "data"), ("texto", "Explicação", "longo")]),
    "faq": dict(nome="Perguntas frequentes", grupo="Conteúdo", titulo="titulo", campos=[
        ("titulo", "Pergunta*", "texto"), ("texto", "Resposta*", "longo")]),
}
CLIENTES = dict(nome="Clientes e propostas", grupo="Publicidade", titulo="nome", campos=[
    ("nome", "Empresa*", "texto"), ("contato", "Falar com", "texto"), ("zap", "WhatsApp*", "zap"), ("cidade", "Cidade", "cidade"), ("situacao", "Situação*", "escolha", "Para visitar|Proposta enviada|Fechado|Não agora"), ("valor", "Valor combinado por mês (R$)", "numero"), ("retorno", "Voltar a falar em", "data"), ("texto", "Anotações", "longo")])
# "clientes" é particular: nunca vira página
TELAS = dict(nome="Telas", grupo="Mídia Indoor", titulo="nome", campos=[
    ("nome", "Nome da tela*", "texto"), ("local", "Onde fica", "texto"), ("cidade", "Cidade", "cidade"), ("mostrar", "O que passa*", "escolha", "Notícias e anúncios|Só notícias|Só anúncios"), ("segundos", "Segundos por cartaz", "numero"), ("aviso", "Aviso do comércio (aparece entre as notícias)", "texto")])
TODOS = {**MODULOS, "clientes": CLIENTES, "telas": TELAS}
# campo que guarda a categoria de cada módulo; a lista pode ser trocada no painel
MCAT = dict(guia="ramo", classificados="tipo", legal="secao", notas="tipo", colunas="categoria", podcasts="categoria", cameras="categoria", cupons="categoria")
