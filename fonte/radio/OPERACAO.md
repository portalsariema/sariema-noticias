# Rádio Sariema — operação e próximos passos

## O que existe neste protótipo

- `index.html`: pesquisa o catálogo público do Internet Archive.
- Exibe itens cujos metadados declaram domínio público, CC0, CC BY ou CC BY-SA.
- Reproduz um MP3 no navegador do visitante.
- `gerar_audio_google.py`: gerador inicial de MP3 usando a voz aprovada `pt-BR-Chirp3-HD-Algenib`.
- `requirements.txt`: dependência opcional do Google Cloud Text-to-Speech.

## Gerar o primeiro boletim com a voz Algenib

A geração é executada manualmente em um computador ou servidor com Python e acesso ao Google Cloud. Ela ainda não está conectada ao portal nem à transmissão.

1. No Google Cloud Console, crie ou selecione um projeto e habilite a API **Cloud Text-to-Speech**.
2. Configure uma conta de serviço com permissão mínima para usar a API e baixe a chave JSON. Guarde-a fora do repositório.
3. Configure a variável de ambiente `GOOGLE_APPLICATION_CREDENTIALS` apontando para o arquivo JSON. Não envie a chave pelo chat, não a publique no GitHub e não a coloque no site.
4. Instale a dependência: `python -m pip install -r fonte/radio/requirements.txt`.
5. Gere o áudio de teste:
   `python fonte/radio/gerar_audio_google.py --text "Está no ar o Sariema Informa. Informação com responsabilidade, direto da nossa região para você." --output teste-algenib.mp3`
6. Ou use um arquivo de texto UTF-8:
   `python fonte/radio/gerar_audio_google.py --input boletim.txt --output boletim-sariema.mp3`

O gerador usa MP3 e a voz masculina aprovada. Por segurança, limita cada solicitação a 4.500 caracteres. Ele não publica nem transmite o arquivo automaticamente.

## Custos e proteção contra cobrança

A tabela oficial do Google Cloud informa franquia mensal de até **1 milhão de caracteres para Chirp 3 HD**; depois da franquia, o preço publicado é **US$ 30 por milhão de caracteres**. Preços e franquias podem mudar. A conta precisa estar configurada conforme as exigências de faturamento do Google Cloud. Antes de produção, configurar alertas de orçamento, acompanhar o consumo no painel de faturamento e fazer um teste pequeno. Alertas de orçamento não são, por si só, um bloqueio rígido de gastos.

Referência: https://cloud.google.com/text-to-speech/pricing?hl=pt-BR

## Integração com o gerador atual do portal

A página oficial /radio/ é montada por gerar.py a partir do estado da programação e dos controles do player. Não copie fonte/radio/index.html diretamente para publico/radio/index.html: isso sobrescreveria a página oficial gerada e quebraria os controles da rádio. O arquivo index.html desta pasta é apenas um protótipo de catálogo, não deve ser publicado como página principal nem usado para retransmissão.

## O que ainda NÃO existe

- Não há transmissão contínua 24/7.
- Não há conexão automática com o CentovaCast.
- Não há robô de programação em servidor permanente.
- Não há geração automática a partir das notícias do portal.
- O gerador de áudio é manual e requer credenciais Google Cloud configuradas no ambiente.
- O player de demonstração no navegador não é o sinal de rádio da emissora.

## Arquitetura de transmissão prevista

1. Um serviço de automação permanente (Liquidsoap ou AzuraCast) pesquisa e mantém uma fila de fontes de áudio autorizadas.
2. O serviço valida os metadados e registra a origem, a licença e a atribuição de cada faixa.
3. A automação prepara boletins editoriais, gera o áudio com a voz Algenib e coloca os arquivos na programação após revisão editorial.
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

- Credencial de serviço do Google Cloud com acesso à API Text-to-Speech (guardar fora do repositório).
- Host, porta, mountpoint e credencial de fonte do CentovaCast (guardar em secrets, nunca no repositório ou no HTML).
- Um servidor de execução contínua com rede e política que permita streaming de áudio.
- URL HTTPS pública do stream.
- Uma rotina de monitoramento, reconexão e registro de falhas.

## Importante sobre infraestrutura

O GitHub Pages hospeda arquivos estáticos; não executa um processo de áudio contínuo. GitHub Actions também não deve ser usado como transmissor 24/7. Para operação permanente é necessário um serviço de rádio hospedado que inclua AutoDJ compatível ou um servidor próprio/VPS. A conta gratuita do CentovaCast já aberta deve ser avaliada para verificar se aceita uma fonte externa e quais são os limites do plano.

## Próximo teste técnico

Executar o gerador manual com um texto curto, ouvir o MP3 e validar a pronúncia de nomes de cidades, siglas, datas e números. Depois, confirmar no painel CentovaCast se há opção de conexão de fonte externa/Live DJ e obter os parâmetros de conexão. Não publicar credenciais no GitHub.


## Caminho alternativo sem Google Cloud Billing: Gemini API / AI Studio

O Google mantém uma faixa gratuita para modelos selecionados da Gemini Developer API. A tabela oficial atualmente lista o **Gemini 3.8 Flash TTS** com entrada e saída sem custo na faixa gratuita. Essa modalidade é diferente da API Cloud Text-to-Speech/Vertex AI, que exige faturamento. Os limites de uso gratuito podem variar e não equivalem a uma garantia de disponibilidade 24/7.

**Privacidade:** na faixa gratuita, o Google informa que o conteúdo enviado pode ser usado para melhorar os produtos. Enviar somente textos jornalísticos públicos e já aprovados; nunca enviar dados pessoais, informações confidenciais, material embargado ou conteúdo de fontes privadas.

### Gerar um WAV com a voz Algenib

1. Abra https://aistudio.google.com/api-keys e crie uma chave Gemini API no nível gratuito, se a conta oferecer essa opção sem cadastrar pagamento.
2. Guarde a chave em local privado. Não a envie pelo chat, não a coloque no GitHub e não a inclua em arquivos do site.
3. Defina a variável de ambiente `GEMINI_API_KEY` no computador/servidor que executará o gerador.
4. Instale as dependências: `python -m pip install -r fonte/radio/requirements.txt`.
5. Gere um teste: `python fonte/radio/gerar_audio_gemini.py --input boletim.txt --output teste-algenib.wav`.

O script usa a API **GenerateContent** (`v1beta`) por `client.models.generate_content`, com o modelo `gemini-3.8-flash-tts` e a voz predefinida `Algenib`. A requisição usa `contents[].parts[].text`, `speech_metadata` e `config.speech_config.voice_config.voice`; o WAV é extraído de `candidates[].content.parts[].inline_data.data` e validado antes de salvar. A documentação oficial do modelo lista GenerateContent como compatível e a API Interactions como não compatível. A voz Algenib do Gemini não é tecnicamente a mesma implementação `pt-BR-Chirp3-HD-Algenib` do Cloud Text-to-Speech; a avaliação auditiva continua necessária.

A faixa gratuita tem limites de taxa/uso, pode estar sujeita à elegibilidade da conta e pode mudar. O script aceita saída `.wav` (padrão) ou `.mp3`. Para gerar MP3 compatível com o pipeline atual de áudio, use `--output teste-algenib.mp3`; essa conversão requer `ffmpeg` instalado no ambiente. A gravação MP3 também é feita por arquivo temporário e substituição atômica, preservando o boletim anterior em caso de falha. Uma extensão diferente de `.wav` ou `.mp3` é rejeitada para evitar arquivo WAV com nome de MP3. O comando de conversão foi smoke-tested com o binário ffmpeg local usando um WAV sintético e produziu um arquivo reconhecido como MPEG Layer III; isso valida a linha de comando, mas não substitui um teste integrado com áudio retornado pelo Gemini.

O script não liga a rádio, não lê notícias sozinho e não transmite o arquivo.

### Testes locais do gerador

Os testes unitários não usam chave nem fazem chamadas externas. Execute na raiz do repositório:

`python -m unittest discover -s fonte/radio -p 'test_*.py' -v`

Eles verificam validação do texto, montagem do pedido da API, seleção padrão Algenib e leitura/validação de WAV. Uma execução real ainda depende de uma chave válida em `GEMINI_API_KEY` e de disponibilidade/quota no Google AI Studio.

Referências oficiais:
- Preços e faixa gratuita: https://ai.google.dev/gemini-api/docs/pricing
- Guia de geração de fala: https://ai.google.dev/gemini-api/docs/speech-generation
- Criação de chave: https://aistudio.google.com/api-keys


## Compatibilidade do SDK Gemini

O gerador Gemini usa a API GenerateContent em v1beta. A dependência google-genai fica limitada à série 2.x (>=2.33.0,<3.0.0) para evitar mudanças de comportamento na versão principal 3.x. O workflow verifica a presença de `client.models.generate_content` sem enviar uma solicitação de rede.

O workflow instala essa faixa do SDK e instancia um cliente com chave fictícia, sem fazer chamada de rede. Isso valida a disponibilidade local do método GenerateContent, mas não valida autenticação, quota, disponibilidade do modelo nem a qualidade auditiva do áudio.

Referências:
- Guia oficial de TTS: https://ai.google.dev/gemini-api/docs/speech-generation
- SDK Python e mudanças da versão 3: https://github.com/googleapis/python-genai


## Gravação segura dos boletins Gemini

O gerador valida novamente o WAV antes de gravar e usa um arquivo temporário no mesmo diretório, seguido de substituição atômica. Se a gravação ou a substituição falhar, o arquivo anterior permanece intacto e o temporário é removido. Essa proteção evita deixar um boletim parcialmente gravado no caminho de saída.

A validação automatizada cobre gravação válida, rejeição de áudio inválido sem sobrescrever a saída anterior e falha simulada de substituição. Esses testes não chamam a API Gemini nem exigem chave.

## Pré-validação do formato de áudio

Antes de consultar a API Gemini, o gerador verifica o destino informado:

- `.wav`: não depende do FFmpeg.
- `.mp3`: exige que o executável `ffmpeg` esteja disponível no `PATH`.
- Qualquer outra extensão é rejeitada.
- O destino não pode ser um diretório ou outro tipo de objeto que não seja arquivo regular.
- O diretório pai é criado quando necessário e testado com um arquivo temporário removido imediatamente; o arquivo de destino não é alterado nessa verificação.

Se o destino for inválido, o diretório não permitir gravação ou faltar o FFmpeg para MP3, o comando termina com código 2 **antes de importar/inicializar o cliente Gemini e antes de consumir uma solicitação de TTS**. A rotina de gravação também repete a validação para proteger chamadas feitas diretamente pelos testes ou por outros módulos.

Os testes cobrem formatos aceitos, extensão inválida, ausência do FFmpeg e a ordem da validação no comando principal. Eles usam mocks e não chamam a API nem exigem chave.

## Integração experimental Algenib (opt-in, ainda não ativada)

Foi preparado um adaptador para reutilizar o roteiro de radio.py:jornal() com a voz Algenib, mantendo Edge TTS como fallback. O ponto de entrada radio_algenib.py só reconhece a opção quando RADIO_TTS_PROVIDER=gemini-algenib; o padrão permanece edge.

A integração captura as falas do jornal, normaliza a pronúncia de Coromandel para a variante entendida pelo Gemini, gera o boletim em uma única solicitação e devolve áudio no formato consumido por radio.mixar(). Se a chave estiver ausente, o texto exceder 8.000 bytes ou houver falha de TTS/conversão, o jornal original Edge é usado. A versão Algenib em bloco único não insere os stings entre notícias.

A captura da função voz() é síncrona e não deve ser executada em paralelo no mesmo módulo radio. O adaptador não altera radio.py, não grava arquivos, não publica e não transmite.

Para ativação futura, o chamador deverá consultar radio_algenib.habilitado() e passar o próprio módulo da rádio a radio_algenib.jornal(...). Essa alteração não foi feita nesta PR; requer reconciliação da branch com a main, chave GEMINI_API_KEY em ambiente privado e aprovação auditiva de uma amostra Algenib.

Execute os testes sem chave/API com:

python -m unittest discover -s fonte/radio -p 'test_*.py' -v


## Validação dos parâmetros de locução

O gerador valida o tipo do roteiro e o identificador da voz antes de inicializar o cliente Gemini. Roteiros que não sejam texto e nomes de voz vazios ou não textuais são rejeitados localmente. Espaços externos no identificador da voz são removidos. Isso evita enviar solicitações inválidas e consumir quota por erro de entrada.

Os testes cobrem os casos inválidos na função de geração e no CLI, incluindo a confirmação de que o SDK não é importado quando a voz informada é inválida. Essas verificações não fazem chamadas de rede e não exigem chave.


## Catálogo experimental: pesquisa sem reprodução

A página `fonte/radio/index.html` consulta somente os metadados públicos do Internet Archive e oferece links para abrir os registros originais. O player, a URL de download do áudio e qualquer chamada de reprodução foram removidos. A interface identifica a licença como metadado declarado e não verificado.

Não usar nem retransmitir faixas com base apenas nesses metadados. Antes de considerar uma obra para a programação, verificar documentalmente os direitos da composição, do fonograma, dos intérpretes e do produtor, além do território, prazo, finalidade e condições de atribuição. O protótipo não aprova faixas para a rádio.

O teste `test_acervo_seguro.py` impede a reintrodução do player, do endpoint de download e da chamada de reprodução. A pesquisa de metadados não faz download nem reprodução de música.
