# Lista de validação antes de liberar o painel

## Antes de publicar
- [ ] Supabase no plano gratuito, sem faturamento automático.
- [ ] SQL executado sem erros.
- [ ] Usuário administrador criado e e-mail confirmado.
- [ ] Worker configurado com os cinco valores exigidos.
- [ ] `ADMIN_EMAIL` corresponde exatamente ao usuário autorizado.
- [ ] `ALLOWED_ORIGIN` corresponde exatamente ao domínio Pages do painel.
- [ ] Chave `service_role` configurada somente como segredo do Worker.
- [ ] Interface Pages configurada com raiz `cloud/painel` e saída `.`.

## Testes de segurança
- [ ] Abrir `/health` e confirmar resposta `ok: true`.
- [ ] Tentar listar matérias sem login: deve retornar HTTP 401.
- [ ] Tentar login com usuário diferente do administrador: API deve retornar HTTP 403.
- [ ] Entrar com administrador: lista deve carregar.
- [ ] Criar rascunho, editar e mover para lixeira.
- [ ] Confirmar que o registro na lixeira continua no banco e pode ser restaurado.
- [ ] Confirmar que a chave service_role não aparece no HTML, JavaScript, rede do navegador ou Git.
- [ ] Conferir funcionamento em computador e celular.

## Migração e publicação
- [ ] Fazer cópia de segurança dos dados locais e imagens.
- [ ] Importar matérias para uma base de teste e conferir contagem/campos.
- [ ] Implementar e testar Storage de fotos e PDFs.
- [ ] Migrar anúncios, configurações, histórico, usuários e módulos.
- [ ] Integrar geração estática e publicação em branch de teste do GitHub Pages.
- [ ] Conferir links, imagens, páginas e SEO.
- [ ] Só então planejar substituição do painel local; manter o portal público atual intacto até aprovação final.
