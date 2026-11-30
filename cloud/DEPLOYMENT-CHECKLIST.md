# Painel online: o que falta para ligar

O código está pronto e testado com um Supabase de mentira. **Nada foi testado com as contas de verdade.**
Nenhum passo abaixo publica no portal, mexe na `main` ou custa dinheiro (planos gratuitos, sem cartão).

## 1. Supabase (projeto `fxhweyshnyzozubbtglu`, São Paulo)
- [ ] SQL Editor: colar e rodar `cloud/schema.sql` inteiro. Pode rodar de novo: só acrescenta.
- [ ] Authentication > Sign In / Providers > Email: **desligar "Allow new users to sign up"** e manter "Confirm email" ligado.
- [ ] Authentication > Users > Add user: criar o dono com o mesmo e-mail de `ADMIN_EMAIL`, senha de 12 letras ou mais, confirmado.
- [ ] Authentication > URL Configuration: pôr o endereço do painel em Site URL e em Redirect URLs (recuperação de senha).
- [ ] Project Settings > Auth: tamanho mínimo de senha 12.

## 2. Cloudflare Worker `sariema-noticias-api`
- [ ] Editar código: colar `cloud/worker.js` e publicar o Worker.
- [ ] Já existem: `ADMIN_EMAIL`, `SUPABASE_URL`, `SUPABASE_ANON_KEY` e o segredo `SUPABASE_SERVICE_ROLE_KEY`.
- [ ] **Falta `ALLOWED_ORIGIN`** (variável): o endereço exato do painel, sem barra no fim, por exemplo `https://sariema-painel.pages.dev`. Sem ela a API recusa tudo (é o 403 de hoje).
- [ ] Opcional e recomendado: `ADMIN_USER_ID` com o id do usuário dono no Supabase.

## 3. Cloudflare Pages (painel)
- [ ] Criar o projeto `sariema-painel` ligado a este repositório: branch `painel-online-zero-custo`, sem comando de build, pasta `cloud/painel`.
- [ ] Conferir que `cloud/painel/config.js` e o `Content-Security-Policy` de `cloud/painel/_headers` têm o endereço certo da API.

## 4. Conferência
- [ ] Abrir o painel, entrar, criar um rascunho, editar, mandar para a lixeira.
- [ ] Enviar uma foto e usá-la numa matéria.
- [ ] Entrar com outro e-mail: tem que recusar.
- [ ] Testar "Esqueci a senha".

## 5. Dados (só acrescenta; não apaga nem sobrescreve)
- [ ] `python cloud/migrar_materias.py` e `python cloud/migrar_portal.py`, com as chaves no ambiente. Conferir **50 matérias**.

## 6. Prévia, sem publicar
- [ ] Segredos `SUPABASE_URL` e `SUPABASE_SERVICE_ROLE_KEY` no GitHub Actions; rodar "Prévia com dados do Supabase". Gera só um arquivo para conferir.

## Fora desta fase, por decisão
- Publicação no portal (a exportação é manual e não publica).
- Arquivos que não são imagem (o banco aceita só JPG, PNG e WebP, até 8 MB). PDF entra por link.
- Robô, agendamento automático (a hora vale na próxima exportação), enquetes, comentários e notificações.
