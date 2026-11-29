# Painel online — arquitetura de implantação

## Estado desta preparação

Esta branch prepara a execução do painel existente em um serviço web com HTTPS e armazenamento persistente. Ela **não cria nem cobra um serviço Render**. A implantação só deve ser iniciada depois de conectar a conta Render, revisar o plano/preço e confirmar a criação do serviço.

## Componentes

- Site público: continua estático no GitHub Pages.
- Painel: serviço Python separado, com HTTPS fornecido pelo Render.
- Dados: diretório persistente montado em `/var/data`; os diretórios `dados/`, `publico/` e o arquivo `config.json` são inicializados/mantidos nesse volume.
- Segredos: variáveis de ambiente do serviço Render; nunca gravar tokens no Git.
- Autenticação: login e sessões existentes do painel; cookie HttpOnly, SameSite=Strict e Secure em produção; validação de Host e Origin por allowlist.

## Implantação

1. Conectar Render ao repositório `portalsariema/sariema-noticias`.
2. Selecionar a branch `cloud-panel-foundation`.
3. Revisar `render.yaml`: serviço Starter e disco persistente de 1 GB. O plano Free do Render não aceita disco persistente.
4. Confirmar o custo antes de criar o serviço.
5. Depois do primeiro deploy, validar login, criação de notícia, upload de imagem, publicação no GitHub e persistência após reinicialização.
6. Só então integrar o endereço do painel ao site público.

## Limitações que precisam ser tratadas antes de produção

- O painel atual usa arquivos JSON e grava imagens no diretório público. O disco persistente evita perda em reinícios, mas o projeto ainda não foi convertido para banco relacional nem armazenamento de objetos.
- Sessões são mantidas em memória e serão encerradas em reinícios/deploys.
- Publicações e integrações sociais dependem dos tokens e IDs configurados no serviço.
- O primeiro acesso cria a senha de proprietário se ainda não existir arquivo de autenticação. Criar uma senha forte e única.
- O robô editorial e o agendador são processos em segundo plano dentro do servidor atual; precisam de testes de execução e duplicidade antes de escalar para múltiplas instâncias.
- Não configurar domínio personalizado até os testes finais.

## Variáveis e segredos

Os segredos de integração devem ser cadastrados no painel de Environment do Render, nunca no repositório. Exemplos: `GITHUB_TOKEN_PORTAL`, `META_TOKEN_PORTAL`, `TELEGRAM_TOKEN_PORTAL` e quaisquer chaves de IA efetivamente usadas pelo projeto.
