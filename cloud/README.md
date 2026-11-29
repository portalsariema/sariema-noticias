# Base do painel online — Sariema Notícias

Esta pasta é uma fundação técnica isolada. Não altera o site público nem substitui ainda o painel local.

## Arquitetura sem mensalidade obrigatória
- Cloudflare Workers: API.
- Supabase Auth: autenticação de usuários.
- Supabase Postgres: matérias e metadados.
- Supabase Storage: próxima etapa para fotos e PDFs.
- GitHub Pages: portal público atual, preservado.

Planos gratuitos têm limites e podem mudar. Não há garantia de custo zero se os limites forem excedidos. Não habilite faturamento automático.

## Preparação
1. Criar projeto Supabase no plano Free.
2. Executar `schema.sql` no SQL Editor.
3. Criar usuário autorizado em Authentication > Users.
4. Criar Worker na Cloudflare.
5. Configurar os segredos no Worker:
   - `SUPABASE_URL`
   - `SUPABASE_ANON_KEY`
   - `SUPABASE_SERVICE_ROLE_KEY`
   - `ALLOWED_ORIGIN` (origem exata da interface do painel)
6. Publicar este Worker somente depois de configurar os segredos.

## Rotas implementadas
- `GET /health`: verificação pública simples.
- `GET /api/materias`: lista matérias autenticadas.
- `POST /api/materias`: cria rascunho/matéria.
- `PATCH /api/materias/:uuid`: atualiza registro.
- `DELETE /api/materias/:uuid`: exclui registro.

Todas as rotas de conteúdo exigem token válido do Supabase Auth. A chave `service_role` fica somente como segredo do Worker, nunca no navegador.

## O que ainda NÃO está pronto
- Interface web do painel adaptada para esta API.
- Migração de matérias antigas, anúncios, usuários, histórico, pautas e configurações.
- Upload e entrega de imagens/PDFs pelo Storage.
- Rotina segura de geração e publicação do site estático no GitHub Pages.
- Testes ponta a ponta e revisão de segurança.

**Não conecte esta API ao portal em produção ainda.** A migração precisa preservar os campos originais do portal e ser validada com uma cópia de dados antes de substituir o painel atual.
