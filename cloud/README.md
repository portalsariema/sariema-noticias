# Painel online — Sariema Notícias

Esta é uma implementação em desenvolvimento, isolada na branch `painel-online-zero-custo`. Não altera o site público nem substitui o painel local.

## Arquitetura prevista
- Cloudflare Pages: interface web do painel.
- Cloudflare Workers: API privada.
- Supabase Auth: autenticação.
- Supabase Postgres: matérias e metadados.
- Supabase Storage: fotos e PDFs (integração ainda pendente).
- GitHub Pages: portal público atual, preservado.

Os planos gratuitos têm limites e regras que podem mudar. Não há garantia de custo zero se os limites forem excedidos. Não habilite faturamento automático nem escolha planos pagos.

## O que já existe nesta branch
- Interface inicial de login e gerenciamento de matérias.
- Login por Supabase Auth.
- API com validação do token e autorização por e-mail administrador.
- Criação, edição e envio de matéria para a lixeira.
- Esquema SQL e script para importar as matérias do arquivo local.

## Preparação da infraestrutura (ainda depende de configurar as contas)
1. Criar projeto Supabase no plano Free.
2. Executar `schema.sql` no SQL Editor.
3. Em Authentication > Users, criar o usuário da redação e confirmar o e-mail.
4. Criar Worker na Cloudflare a partir de `worker.js`.
5. Definir no Worker estes segredos/variáveis:
   - `SUPABASE_URL`
   - `SUPABASE_ANON_KEY`
   - `SUPABASE_SERVICE_ROLE_KEY` (segredo privado)
   - `ALLOWED_ORIGIN` (origem exata da interface Pages, incluindo https)
   - `ADMIN_EMAIL` (e-mail exato do usuário autorizado)
6. Publicar o Worker somente depois de preencher os segredos.
7. Criar projeto Cloudflare Pages apontando para este repositório, branch `painel-online-zero-custo`, diretório raiz `cloud/painel`, sem comando de build e saída `.`.
8. Na primeira abertura do painel, informar URL Supabase, chave pública anon e URL do Worker. A configuração fica no armazenamento local daquele navegador.

## Importação inicial das matérias
O script `migrar_materias.py` lê `dados/noticias.json` no checkout local do projeto. Ele envia os registros para a tabela usando o slug como chave de conflito. Faça backup do banco antes de repetir a importação. O script não envia fotos nem PDFs.

Nunca coloque a chave `service_role` no navegador, em arquivo versionado ou em mensagens. Use variável de ambiente apenas no computador seguro da redação ou segredo do Worker.

## Rotas disponíveis
- `GET /health`: verificação pública simples.
- `GET /api/materias`: lista até 200 matérias para o administrador.
- `POST /api/materias`: cria rascunho/agendamento.
- `PATCH /api/materias/:uuid`: edita título/conteúdo/status; mover para lixeira é reversível.

Todas as rotas de conteúdo exigem token válido do Supabase Auth e correspondência exata com `ADMIN_EMAIL`. A chave service_role fica somente no Worker.

## O que ainda NÃO está pronto
- Upload e armazenamento de fotos/PDFs.
- Migração de anúncios, configurações, usuários, histórico, pautas e módulos adicionais.
- Preservação integral dos campos editoriais do painel atual na interface.
- Rotina segura de geração e publicação do portal estático no GitHub Pages.
- Testes ponta a ponta com projeto real e revisão de segurança.
- Testes de recuperação, backup e restauração.

**Não mescle esta branch nem conecte o painel ao portal em produção ainda.** O painel não está pronto para substituir o sistema local. O site público atual deve permanecer como está até que a migração completa seja validada.
