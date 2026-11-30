# Checklist de validação antes de liberar o painel

## Infraestrutura
- [ ] Supabase no plano Free, sem faturamento automático.
- [ ] Executar `schema.sql` sem erros.
- [ ] Criar usuário administrador e confirmar e-mail.
- [ ] Criar Worker e configurar os segredos: SUPABASE_URL, SUPABASE_ANON_KEY, SUPABASE_SERVICE_ROLE_KEY, ALLOWED_ORIGIN e ADMIN_EMAIL.
- [ ] Criar Pages para a pasta `cloud/painel`, branch de teste.
- [ ] Confirmar que a chave service_role não aparece no navegador nem no Git.

## Testes funcionais
- [ ] Abrir /health e confirmar `ok: true`.
- [ ] Sem login, API deve retornar 401.
- [ ] Usuário diferente do ADMIN_EMAIL deve receber 403.
- [ ] Entrar como administrador e listar matérias.
- [ ] Criar, editar e mover matéria para lixeira.
- [ ] Cadastrar anúncio sem arte nos espaços que permitem; cadastrar com arte nos demais.
- [ ] Conferir datas, link, valor e pagamento dos anúncios.
- [ ] Fazer upload de JPG, PNG e WebP e confirmar acesso à imagem.
- [ ] Salvar e recarregar configurações.
- [ ] Testar em computador e celular.

## Migração de dados
- [ ] Fazer backup dos arquivos locais.
- [ ] Importar matérias e conferir total e campos.
- [ ] Importar anúncios e configurações.
- [ ] Migrar artes antigas para Storage e conferir todos os caminhos.
- [ ] Migrar histórico, usuários, pautas e módulos restantes.
- [ ] Testar restauração de backup.

## Publicação
- [ ] Adaptar exportação Supabase para o formato de dados do gerador atual.
- [ ] Baixar as imagens do Storage e criar os arquivos locais esperados pelo site.
- [ ] Gerar artefato de preview sem publicar em Pages.
- [ ] Conferir páginas, URLs, anúncios, imagens, busca e RSS.
- [ ] Só depois preparar publicação real, com segredo GitHub e aprovação expressa.
- [ ] Manter o site atual intacto até a aprovação final.
