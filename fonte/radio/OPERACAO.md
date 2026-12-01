# Rádio Sariema — operação e próximos passos

## O que existe neste protótipo

- `index.html`: pesquisa o catálogo público do Internet Archive.
- Exibe apenas itens cujos metadados declaram domínio público, CC0, CC BY ou CC BY-SA.
- Reproduz um MP3 no navegador do visitante.
- Mostra a página do item para conferência da licença.

## O que ainda NÃO existe

- Não há transmissão contínua 24/7.
- Não há conexão automática com o CentovaCast.
- Não há robô de programação em servidor permanente.
- Não há boletins de notícias com voz gerados automaticamente.
- O player de demonstração no navegador não é o sinal de rádio da emissora.

## Arquitetura de transmissão prevista

1. Um serviço de automação permanente (Liquidsoap ou AzuraCast) pesquisa e mantém uma fila de fontes de áudio autorizadas.
2. O serviço valida os metadados e registra a origem, a licença e a atribuição de cada faixa.
3. A automação gera a programação, insere vinhetas e boletins editoriais e mantém o fluxo contínuo.
4. O fluxo é enviado como fonte ao servidor SHOUTcast/CentovaCast, usando host, porta, mount (se aplicável), usuário e senha fornecidos pelo painel.
5. O portal incorpora somente a URL pública do stream, nunca a senha de transmissão.

## Regras de direitos

- Um campo `licenseurl` no Internet Archive é uma declaração de metadados feita pelo remetente; não é uma garantia jurídica independente.
- A licença da composição não prova que o fonograma, a interpretação e a gravação podem ser retransmitidos.
- CC BY e CC BY-SA exigem atribuição e cumprimento das condições da licença.
- Não usar licenças NC, ND, ausentes ou ambíguas para a programação automatizada.
- Não extrair áudio de Spotify, YouTube ou serviços semelhantes para retransmitir.
- Manter registro de URL do item, titular declarado, licença, data de verificação e atribuição.

## Segredos e infraestrutura necessários para colocar no ar

- Host, porta, mountpoint e credencial de fonte do CentovaCast (guardar em secrets, nunca no repositório ou no HTML).
- Um servidor de execução contínua com rede e política que permita streaming de áudio.
- URL HTTPS pública do stream.
- Uma rotina de monitoramento, reconexão e registro de falhas.

## Importante sobre custo

O GitHub Pages hospeda arquivos estáticos; não executa um processo de áudio contínuo. GitHub Actions também não deve ser usado como transmissor 24/7. Para operação permanente é necessário um serviço de rádio hospedado que inclua AutoDJ compatível ou um servidor próprio/VPS. A conta gratuita do CentovaCast já aberta deve ser avaliada para verificar se aceita uma fonte externa e quais são os limites do plano.

## Próximo teste técnico

Antes de conectar a transmissão, testar a pesquisa do catálogo em navegador e revisar manualmente cada gravação candidata. Depois, confirmar no painel CentovaCast se há opção de conexão de fonte externa/Live DJ e obter os parâmetros de conexão. Não publicar credenciais no GitHub.
