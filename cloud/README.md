# Painel online — Sariema Notícias

Implementação em desenvolvimento na branch `painel-online-zero-custo`. Não altera o site público nem substitui o painel local.

## Arquitetura
- Cloudflare Pages: interface web.
- Cloudflare Workers: API privada.
- Supabase Auth: autenticação.
- Supabase Postgres: matérias, anúncios e configurações.
- Supabase Storage: imagens.
- GitHub Pages: portal público atual, preservado.

Os planos gratuitos têm limites e regras que podem mudar. Não há garantia de custo zero se os limites forem excedidos. Não habilite faturamento automático nem escolha planos pagos.

## Recursos já preparados nesta branch
- Login com Supabase Auth e autorização da conta pelo e-mail configurado no Worker.
- Cadastro, listagem, edição e lixeira de matérias.
- Cadastro e listagem de anúncios com espaço, empresa, datas, link, valor e situação de pagamento.
- Upload de arte JPG, PNG e WebP até 8 MB para bucket Supabase Storage.
- Edição de dados de identidade e contato do portal.
- Script para importar matérias, anúncios e configurações dos arquivos locais.
- Testes automatizados da API e verificação de sintaxe do painel/scripts.

## Configuração externa necessária
1. Criar projeto Supabase no plano Free.
2. Executar `schema.sql` no SQL Editor. Ele cria as tabelas e o bucket público de mídia.
3. Criar usuário da redação em Authentication > Users e confirmar o e-mail.
4. Criar Worker na Cloudflare e publicar `worker.js`.
5. Definir no Worker:
   - `SUPABASE_URL`
   - `SUPABASE_ANON_KEY`
   - `SUPABASE_SERVICE_ROLE_KEY` (segredo privado)
   - `ALLOWED_ORIGIN` (origem exata do painel)
   - `ADMIN_EMAIL` (e-mail exato autorizado)
6. Criar Cloudflare Pages apontando para este repositório, branch `painel-online-zero-custo`, diretório raiz `cloud/painel`, sem comando de build e saída `.`.
7. Na primeira abertura, informar URL Supabase, chave pública anon e URL do Worker.

Não coloque a chave `service_role` no navegador, no Git ou em mensagens. Configure-a apenas como segredo do Worker.

## Importação dos dados existentes
Faça backup local antes da importação. No computador da redação, configure `SUPABASE_URL` e `SUPABASE_SERVICE_ROLE_KEY` como variáveis de ambiente e execute:
- `python cloud/migrar_materias.py`
- `python cloud/migrar_portal.py`

O script de matérias preserva o registro original em `conteudo`. O script do portal importa anúncios e configurações. As artes antigas não são copiadas automaticamente para Storage; precisam ser migradas separadamente e verificadas.

## Rotas da API
- `GET /health`: verificação simples.
- `GET /api/materias`, `POST /api/materias`, `PATCH /api/materias/:uuid`.
- `GET /api/anuncios`, `POST /api/anuncios`, `PATCH /api/anuncios/:id`.
- `GET /api/config`, `PATCH /api/config`.
- `POST /api/upload`: upload de imagem.

Todas as rotas de conteúdo exigem token válido e e-mail administrador autorizado. O bucket de mídia é público para leitura porque as artes precisam aparecer no portal; somente o Worker usa a chave privilegiada para upload.

## Prévia automatizada usando Supabase

Foi adicionado o workflow manual `.github/workflows/cloud-preview-from-supabase.yml`. Para habilitá-lo, configure no GitHub (Settings > Secrets and variables > Actions) os segredos de repositório `SUPABASE_URL` e `SUPABASE_SERVICE_ROLE_KEY`. Não use valores públicos para a chave privilegiada e nunca a envie pelo chat. Depois, em Actions, execute “Prévia com dados do Supabase (sem publicar)”. O fluxo exporta somente matérias com status publicado, anúncios e configurações, executa `gerar.py` e guarda o resultado como artefato por 7 dias. A prévia força domínio vazio e não tem permissão de escrita no repositório; não publica em GitHub Pages.

O exportador interrompe a geração se uma matéria não contiver os campos obrigatórios esperados pelo gerador. Ele não faz upload das imagens antigas locais para o Storage; URLs públicas já gravadas nas matérias podem ser usadas, mas caminhos locais ainda exigem migração das imagens.

## Publicação automática — ainda não liberada
O painel já grava matérias, anúncios, configurações e imagens na nuvem, mas isso **não atualiza automaticamente o portal GitHub Pages**. O gerador atual depende de arquivos locais e de caminhos de imagens relativos. Antes de ligar a publicação:
1. Adaptar a exportação dos registros Supabase para o formato exato esperado por `gerar.py`.
2. Baixar e validar imagens do Storage para os caminhos locais corretos.
3. Gerar um preview em artefato de teste, sem publicar em Pages.
4. Conferir contagem de notícias, links, imagens, anúncios e páginas.
5. Só depois criar a ação de publicação real, com token de GitHub guardado como segredo e aprovação explícita.

**Não mescle esta branch nem conecte o painel ao portal em produção ainda.** O site público deve permanecer como está até a migração e a publicação de teste serem aprovadas.
