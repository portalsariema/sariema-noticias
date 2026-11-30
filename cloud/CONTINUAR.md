# Continuar o projeto com outra ferramenta (ChatGPT, Codex ou outra)

Leia este arquivo inteiro antes de mexer. Fale em português do Brasil, simples, uma pergunta por vez.

## O que já funciona sem nenhum assistente aberto
- **Site:** https://sariema.com.br/ (www também) (GitHub Pages, gerado por `gerar.py`).
- **Painel:** https://sariema-painel.pages.dev (Cloudflare Pages, arquivos de `cloud/painel`).
- **API:** https://sariema-noticias-api.portalsariema.workers.dev (`cloud/worker.js`; `/health` mostra a versão).
- **Banco, login e arquivos:** Supabase (`cloud/schema.sql`, cinco partes, todas podem rodar de novo).
- **Publicação:** `.github/workflows/deploy-pages.yml`, na main, busca o Supabase a cada 15 minutos (pode atrasar no GitHub) e publica só se algo mudou.
- **Robô de pautas:** widget Robô de pautas; a cada 10 minutos lê um terço das fontes (cada fonte de 30 em 30), reescreve e deixa em Notícias, Pautas do robô. Com a opção Publicar sozinho ligada, publica a mais relevante a cada 30 minutos; morte, acidente, crime e política nunca. As artes das redes são feitas na geração do site (img/redes).
- **App:** https://sariema.com.br/app/ (instala pelo navegador).
- **Robô:** o gatilho cron do Worker roda a fila do Auto Share e busca RSS. Com a associação `AI`, reescreve e deixa em rascunho.

## Regras da pessoa dona do projeto
1. Custo zero: nada pago, sem cartão.
2. Nunca apagar dados. Antes de mudar, guardar cópia.
3. Nunca expor `SUPABASE_SERVICE_ROLE_KEY` nem outro segredo. Chave só em segredo do Cloudflare ou do GitHub. Nunca pedir chave no chat, nunca ler nem listar `.env`.
4. Trabalhar na branch `painel-online-zero-custo`. Mexer na main ou publicar só com um sim claro para aquela vez. Não fazer merge do PR 2 sem autorização.
5. Não inventar configuração, notícia, número, fonte ou resultado de teste.
6. Foto de imprensa não é copiada nem recriada. Só foto oficial com crédito, foto própria ou arte do portal.
7. Nada de propaganda eleitoral. Anúncio sempre marcado.
8. WhatsApp: a mensagem abre pronta e a pessoa toca em enviar. Robô não oficial em grupo não.
9. Marca com ™ até o registro no INPI. O crédito do canto da sariema no rodapé não pode sair.
10. Nunca usar `no_ar.py` nem `subir_site` neste repositório: apagam o código.

## Como mudar
- Módulos em `modulos.py`, widgets em `marcas.py`, site em `gerar.py` e `fonte/`. Depois: `python cloud/montar.py`.
- Testes: `node --test cloud/tests/worker.test.mjs` e `python cloud/tests/test_exportar.py`.
- Ensaio do painel sem tocar em nada real: `node cloud/tests/servidor_local.mjs` (porta 8790).
- Publicar o Worker: colar `cloud/worker.js` no editor da Cloudflare e implantar. Publicar o painel: enviar a pasta `cloud/painel` em Pages, projeto `sariema-painel`, ambiente Produção.
- Banco: rodar `cloud/schema.sql` no SQL Editor do Supabase.
- Na pasta do computador: `portal-sariema/` (origem do site), `portal-nuvem/` (cópia da branch), `portal-nuvem/enviar.py` (manda para a branch), `portal-nuvem/publicar_main.py --enviar` (main, só com autorização).

## Pendências em 29/11/2026
- Worker: conferir se `/health` está na versão 10 (robô de pautas, publica sozinho, legendas, agendadas); segredo opcional `GITHUB_DISPARO` (chave do GitHub só com Actions, para o site atualizar na hora); adicionar cron `*/10 * * * *`; associação `AI` (nome `AI`).
- Auto Share: ligar a página Sariema Notícias do Facebook ao @sariemanoticias (tela Conectar ao Instagram), segredo `META_TOKEN`, números da página e da conta em Widgets.
- Meta (30/11/2026): página Sariema Notícias (número 1428879916981600) ligada ao @sariemanoticias; app Sariema AutoShare 1842795216955237 no portfólio sariemanoticias (1168098565933601), ainda não publicado (falta a URL de privacidade https://sariema.com.br/privacidade/ e o modo ativo); usuário do sistema Sariema Robo com Conteúdo na página e no Instagram. Falta: a pessoa gerar o token (pages_show_list, pages_read_engagement, pages_manage_posts, instagram_basic, instagram_content_publish, business_management) e colar como META_TOKEN; pôr o número da página e o da conta do Instagram em Widgets, Auto Share.
- Robô: em 30/11 de manhã achou 12 pautas e a IA não reescreveu nenhuma (Worker 7); a versão 10 grava o motivo em conteudo.motivo e no histórico. Conferir a primeira rodada depois de colar.
- Notificações: conta na OneSignal e segredo `ONESIGNAL_KEY`.
- Domínio `sariema.com.br` já aponta e tem certificado. Na zona do Registro.br: A na raiz 185.199.108.153, 185.199.109.153, 185.199.110.153 e 185.199.111.153; CNAME `www` para `portalsariema.github.io`.
- Preencher o responsável e o CNPJ (LGPD) em Config, Expediente. Escolher a logo.
- Vídeos antigos ainda são carregados do ZapCoró.
- Telefone e WhatsApp: (34) 92004-3717.

## Pedido pronto para colar no ChatGPT
> Continue o projeto Sariema Notícias. Leia `cloud/CONTINUAR.md` da branch `painel-online-zero-custo` do repositório `portalsariema/sariema-noticias` e siga as regras de lá. Não leia nem peça chaves. Primeiro me diga o estado de cada pendência e pergunte qual faço.

## Situação em 30/11/2026, 15h20 (vale mais que o texto acima)
- Worker versão 14. Robô publica sozinho (teste real: 14h30 e 15h02). Publica uma a cada meia hora, 6h às 22h30, até 24 por dia.
- Auto Share: página do Facebook 1428879916981600 já gravada; a conta do Instagram o Worker acha pela página. A fila solta 1 post por canal a cada 10 minutos.
- FALTA só o segredo META_TOKEN no Worker (a pessoa gera na Meta: Usuários do sistema > Sariema Robo > Gerar token, app Sariema AutoShare). Sem ele nada sai no Facebook e no Instagram.
- Site: main c84aeb37. relogio-1/2/3.yml pedem a publicação do site, porque o GitHub atrasa agendas. GITHUB_DISPARO (segredo opcional no Worker) deixa a matéria no ar na hora.
- Capa: sempre a matéria mais nova. Google ainda bloqueado a pedido.
