# Integração da voz Algenib ao pipeline atual

**Status:** ponte reversível e adaptador de integração implementados e testados por unidade; ativação no pipeline principal ainda não realizada.  
**Referência do repositório:** branch main, código e contrato de integração revalidados em 25/12/2026.

## 1. Como o pipeline funciona hoje

A leitura do código atual de `radio.py`, `radio_gemini.py` e `.github/workflows/deploy-pages.yml` identificou estes pontos:

- `radio.py` define `VOZ = "pt-BR-AntonioNeural"` e `VOZ2 = "pt-BR-FranciscaNeural"`.
- A função `ler()` decodifica arquivos com FFmpeg e devolve áudio como matriz estéreo float32 a 44.100 Hz.
- A função `voz()` usa `edge-tts`, converte o arquivo por FFmpeg e devolve áudio normalizado por `R.nivel(R.aparar(R.ler(...)), -16)`.
- `radio.py boletim` monta os jornais e chama `radio_gemini` para alguns programetes e para as edições principais.
- `radio_gemini.py` usa a Gemini Developer API por `generateContent`, com configuração de dois locutores (Fenrir e Fola). As edições principais estão programadas para 7h, 12h e 18h. Se a síntese Gemini falhar, o fluxo atual mantém a alternativa Edge TTS.
- O workflow de publicação instala `edge-tts`, `numpy` e `pypdf`, disponibiliza o segredo `GEMINI_API_KEY` ao passo do boletim e executa `python radio.py boletim`. Esse workflow pertence à `main`; não foi alterado nesta PR.

## 2. O que a implementação desta PR entrega

`gerar_audio_gemini.py` é um gerador independente:

- Usa o SDK `google-genai` e a Gemini Developer API pela API Interactions (v1beta), por `client.interactions.create`.
- Solicita o modelo `gemini-3.8-flash-tts`, com a voz predefinida Algenib.
- Recebe WAV PCM completo, valida os quadros e permite salvar WAV ou converter para MP3.
- Não lê notícias, não monta a grade, não publica arquivos e não transmite áudio.
- A voz Algenib desta API não é tecnicamente a mesma implementação `pt-BR-Chirp3-HD-Algenib` do Google Cloud TTS, aprovada auditivamente como referência original.

## 3. Adaptador WAV para o contrato do pipeline

Foi criado `adaptador_audio.py` sem acoplamento a `radio.py`, para permitir validação antes da reconciliação das branches.

- Recebe bytes de um WAV PCM completo.
- Valida cabeçalho, parâmetros e quantidade de quadros antes de executar o FFmpeg.
- Converte para PCM float32, estéreo, a 44.100 Hz, no mesmo formato retornado por `radio.py:ler()`.
- Rejeita saída vazia, quadros estéreo incompletos e amostras NaN/infinitas.
- Aplica tempo limite ao FFmpeg e converte falhas do processo em erros explícitos.
- Não normaliza o áudio. Na integração futura, a camada chamadora deve manter `R.aparar()` e `R.nivel(..., -16)`, como no fluxo existente.

## 4. Ponte reversível de locução Algenib

Foi criado `voz_algenib.py`, que compõe o gerador TTS e o adaptador de áudio sem importar `radio.py`:

- Recebe um cliente Gemini já configurado e o texto aprovado do boletim.
- Usa Algenib por padrão e permite informar outra voz explicitamente.
- Verifica texto, taxa de amostragem, tempos limite finitos positivos e presença do FFmpeg antes de solicitar o áudio ao Gemini.
- `timeout_seconds` limita somente a conversão FFmpeg; `api_timeout_seconds` limita a chamada Gemini Interactions completa, incluindo continuações automáticas do SDK. Ambos têm padrão de 120 segundos e são expressos em segundos.
- Devolve uma matriz NumPy `float32`, estéreo, no formato que o pipeline de rádio consome.
- Não apara nem normaliza; o chamador deve aplicar `R.nivel(R.aparar(audio), -16)`.
- Não captura falhas do Gemini ou do FFmpeg. Isso permite que o chamador registre a falha e invoque explicitamente a função Edge TTS atual como fallback.
- O gerador CLI registra somente a classe da exceção do SDK, evitando imprimir o texto completo da resposta de erro nos logs.
- Não cria cliente, não lê segredo, não altera a grade e não chama o streaming.

O módulo é uma ponte testável, não uma integração ativada. O código principal de `radio.py` e `radio_gemini.py` permanece inalterado nesta PR.

## 5. Testes de aceitação antes de ativar

- Testes unitários sem chave: montagem da requisição, resposta WAV, conversão para o formato de áudio interno, validação da ponte e propagação de falhas para o fallback.
- `adaptador_audio.py` possui 11 testes determinísticos com FFmpeg simulado e um teste de integração opcional que usa o binário real quando disponível.
- `voz_algenib.py` possui 10 testes com cliente Gemini simulado; nenhum faz chamada de rede ou consome quota.
- `test_timeout_api_gemini.py` cobre a validação do timeout de rede, o encaminhamento ao método Interactions e a separação entre tempo limite da API e do FFmpeg.
- Os testes usam clientes e respostas simulados; não fazem chamada real ao Gemini nem produzem amostra auditável.
- Teste real, manual e curto, com texto jornalístico público já aprovado.
- Conferir pronúncia de Coromandel, nomes próprios, siglas, datas e números.
- Após uma amostra real, comparar uma transcrição manual ou local com o roteiro aprovado usando `python fonte/radio/validar_transcricao.py --roteiro roteiro-aprovado.txt --transcricao transcricao-reconhecida.txt`. A ferramenta não faz ASR nem lê áudio; serve apenas como conferência textual complementar. A audição integral continua obrigatória.
- Ouvir a amostra e comparar com a referência original `pt-BR-Chirp3-HD-Algenib`; a aprovação de uma voz não transfere automaticamente para a outra.
- Medir duração, nível, silêncio inicial/final e ausência de clipping.
- Simular chave ausente, HTTP 429, timeout, erro de API e WAV truncado; todos devem preservar o boletim anterior e acionar o fallback.
- Somente depois da revisão, habilitar a voz por configuração explícita, mantendo Edge TTS como padrão/fallback.

## 6. Privacidade, custo e operação

- A chave deve existir somente em variável de ambiente ou segredo privado; nunca no código, HTML, logs ou histórico de commits.
- A documentação de 27/12/2026 da Gemini Developer API / AI Studio continua listando entrada e saída Standard gratuitas no Free Tier, com conteúdo sujeito ao uso para melhoria dos produtos do Google. A elegibilidade e eventual exigência de cartão dependem da conta. A tabela do Google Cloud Text-to-Speech é de outro produto: nela, Gemini 3.8 TTS não tem franquia gratuita e exige faturamento ativo. Esta branch usa Gemini Developer API / Interactions, não Cloud TTS. `store=False` não altera os termos de dados do Free Tier. Enviar apenas textos públicos e aprovados.
- Não presumir que o uso gratuito dispense cartão em toda conta ou região; confirmar na própria conta antes de qualquer teste real.
- Por padrão, a síntese exige `RADIO_GEMINI_FREE_TIER_CONFIRMED=1`. A variável só deve ser definida depois de conferir no Google AI Studio que o projeto associado à chave está no Free Tier e sem faturamento ativo. O código não consegue verificar o tier da conta automaticamente; a variável é uma confirmação operacional, não uma prova. Sem ela, o CLI bloqueia antes de importar o SDK e a ponte retorna ao Edge antes de criar o cliente.
- Não ativar Google Cloud Billing nem serviço pago para esta integração.
- Nenhum arquivo musical deve ser incorporado por este adaptador. A seleção de música depende de licença comprovada para composição, fonograma e execução pública.

## 7. Bloqueios atuais

1. Chave `GEMINI_API_KEY` e confirmação `RADIO_GEMINI_FREE_TIER_CONFIRMED=1`: ainda necessárias para produzir uma amostra real. A confirmação só deve ser definida após verificar o tier da conta no AI Studio; sem ela, nenhuma chamada é iniciada.
2. Avaliação auditiva: a variante Algenib do Gemini ainda precisa ser ouvida e aprovada separadamente da Chirp 3 HD.
3. Reconciliação da branch: a PR está divergente da `main`; integrar diretamente agora pode conflitar com o pipeline atual. Não foi feito merge nem atualização automática da branch.
4. Streaming e música: credenciais do servidor de transmissão e comprovação de licenças continuam pendentes.

Este documento registra a ponte isolada e os critérios de segurança; não declara a voz integrada nem a rádio em transmissão.


## 8. Adaptador opt-in para o jornal atual

Foi acrescentado integracao_radio.py, que captura a lista de partes produzida por radio.py:jornal() sem executar Edge TTS e restaura a função voz() original em um bloco finally. A captura associa cada texto à parte voz correspondente e valida a ordem das partes retornadas.

- montar_roteiro() reaproveita os títulos, resumos, chamadas e texto meteorológico já preparados pelo jornal atual.
- A grafia fonética Koromandéu, usada na preparação de texto do Edge, é convertida para Coromandéu antes do envio ao Gemini. Essa correção segue a convenção de pronúncia já adotada em radio_gemini.py. O verificador offline de transcrição trata exclusivamente `Coromandéu` como alias canônico de `Coromandel`; os demais acentos continuam sendo comparados.
- As falas consecutivas são agrupadas entre os stings. Cada bloco gera uma solicitação TTS, em vez de uma chamada por frase ou uma única chamada para o jornal inteiro. O limite padrão é de 12 solicitações por jornal e é verificado antes de criar o cliente Gemini; acima dele, o adaptador devolve o jornal Edge original sem consumir quota.
- O log de fallback registra apenas a classe da exceção; não registra texto da chave, cabeçalhos ou detalhes potencialmente sensíveis.
- O áudio Algenib passa por R.aparar() e R.nivel(..., -16) e é devolvido como [("voz", audio)], formato aceito por radio.mixar().
- Os stings originais são mantidos como partes separadas e na mesma posição, para que radio.mixar() continue inserindo os arquivos de identidade sonora entre os blocos de fala. As pausas internas são representadas por <short pause> ou <long pause>; a duração produzida pelo TTS é aproximada, não uma reprodução exata em milissegundos. A abertura, a cama e a assinatura continuam sob responsabilidade de radio.mixar().
- A captura substitui temporariamente radio_module.voz; portanto, deve ser chamada de forma síncrona e não concorrente no mesmo módulo radio. O fluxo atual de radio.py boletim é sequencial.

O ponto de entrada raiz radio_algenib.py evita importar uma segunda instância de radio.py quando o script é executado como __main__. O chamador passa explicitamente o módulo da rádio.

A opção só é considerada habilitada quando RADIO_TTS_PROVIDER=gemini-algenib. O padrão é edge; esta PR não altera radio.py, não define essa variável e não ativa a locução automaticamente.

Exemplo para uma futura alteração controlada no chamador:

~~~python
import sys
import radio_algenib

if radio_algenib.habilitado():
    partes = radio_algenib.jornal(
        sys.modules[__name__], sel, tmp,
        completo=True, troca=False, clima=clima,
    )
else:
    partes = jornal(sel, tmp, completo=True, troca=False, clima=clima)
~~~

Esse trecho é apenas o ponto de integração documentado; não foi inserido no radio.py nesta etapa. A ativação continua condicionada à chave privada, à amostra auditiva aprovada e à reconciliação da branch.

### Testes do adaptador

test_integracao_radio.py cobre captura do roteiro, restauração da função original, normalização de Coromandel, chamada única de Algenib, fallback Edge, chave ausente, texto vazio e limite de tamanho. test_radio_algenib.py verifica que Edge continua sendo o padrão e que o módulo só encaminha a integração quando chamado explicitamente.

Os testes usam rádio e cliente simulados; não enviam chamadas à Gemini API nem geram áudio real.


## 9. Teste de contrato contra a versão atual da main

Foi acrescentado `test_compatibilidade_radio_main.py`. O workflow baixa a branch `main` em uma pasta separada (`base-main/`) e carrega o `radio.py` real dessa revisão para verificar a integração.

O teste executa `radio.py:jornal()` com notícias sintéticas e substitui temporariamente somente a função `voz()`, de modo que:
- a assinatura e os argumentos reais de `jornal()` são exercitados;
- o texto produzido pelo pipeline atual é capturado sem chamar Edge TTS;
- a pronúncia normalizada de Coromandel e o conteúdo de abertura, notícias, resumo e encerramento são verificados;
- a função `voz()` original é restaurada mesmo após a captura;
- um segundo teste passa o roteiro real pela ponte Algenib com sintetizador simulado e verifica a matriz estéreo `float32`;
- um terceiro teste chama o `radio.py:mixar()` real com arquivos de áudio sintéticos e confirma que a saída é estéreo, não vazia e finita.

O teste não faz merge nem altera `radio.py`, não chama a Gemini API, não gera áudio real e não ativa a transmissão. Ele serve como barreira de compatibilidade: se a assinatura ou a montagem do jornal mudar na `main`, o CI desta branch deverá acusar a divergência antes de uma futura ativação.


## 10. Proteção do opt-in no próprio ponto de entrada

A revisão identificou que a primeira versão de `radio_algenib.jornal()` encaminhava a chamada ao adaptador Gemini mesmo quando `RADIO_TTS_PROVIDER` não estava configurada. A função `habilitado()` existia, mas dependia de o chamador lembrar de verificá-la antes.

O ponto de entrada foi endurecido para que a própria função `jornal()` aplique a proteção:

- Sem `RADIO_TTS_PROVIDER=gemini-algenib`, delega diretamente a `radio_module.jornal()` com os mesmos argumentos. Não monta roteiro, não cria cliente Gemini, não chama TTS e não consome quota.
- Com o valor explícito `gemini-algenib`, encaminha para a integração Algenib e mantém o fallback Edge conforme a configuração.
- Valores ausentes, `edge` ou desconhecidos permanecem no caminho Edge.
- O parâmetro opcional `ambiente` permite testar a seleção sem alterar o ambiente global; em operação normal, a função consulta `os.environ`.

O chamador futuro poderá usar diretamente:

~~~python
partes = radio_algenib.jornal(
    sys.modules[__name__], sel, tmp,
    completo=True, troca=False, clima=clima,
)
~~~

A decisão de ativar continua sendo externa e explícita: enquanto a variável não estiver configurada, o caminho Edge original é usado automaticamente. Foram acrescentados testes que verificam tanto o caminho padrão quanto o encaminhamento quando a opção está habilitada.


## Escolha da API — 16/12/2026

A implementação desta branch usa a **Gemini Developer API do Google AI Studio**, autenticada por `GEMINI_API_KEY`, e segue o exemplo oficial de TTS com `client.interactions.create()` em `v1beta`. A resposta é lida de `interaction.output_audio.data` (base64) e validada como WAV.

Há também documentação do produto Gemini Enterprise / Vertex AI que apresenta uma rota GenerateContent separada, autenticada por projeto e localização (`genai.Client(enterprise=True, project=..., location=...)`). Essa é outra superfície de API e não deve ser misturada com a chave Gemini Developer do AI Studio. Para manter a opção de faixa gratuita sem habilitar billing, esta PR permanece na rota Developer API/Interactions.

Referências oficiais:
- Gemini API TTS — exemplo Python com Interactions: https://ai.google.dev/gemini-api/docs/speech-generation
- Preços da Gemini Developer API: https://ai.google.dev/gemini-api/docs/pricing
- Gemini Enterprise / Vertex AI — rota GenerateContent separada: https://docs.cloud.google.com/gemini/platform/models/gemini/3-8-flash-tts


## 11. Alternância de locutores — implementação experimental

A captura agora preserva os metadados recebidos em cada chamada de `radio.py:voz()`:

- `VOZ` é mapeada para o papel Gemini `locutor_principal`, com a voz **Algenib**.
- `VOZ2` só recebe uma voz quando ela é informada explicitamente por parâmetro ou pela variável privada `RADIO_GEMINI_VOICE_2`.
- **Não existe segunda voz padrão.** Sem essa configuração, se o roteiro exigir `VOZ2`, o jornal inteiro retorna ao Edge antes de criar o cliente Gemini ou consumir quota.
- Kore continua como candidata de teste, não como voz selecionada ou aprovada. A variável não é gravada no repositório.
- Os perfis `MANCHETE` e `TOM` são convertidos em instruções de estilo por turno. Se o bloco contiver apenas um locutor, o gerador usa a configuração single-speaker; se contiver os dois, usa a estrutura multi-speaker documentada pela API Interactions.
- A validação exige vozes distintas para os dois locutores e rejeita localmente qualquer bloco com mais de dois locutores, limite da API Gemini TTS multi-speaker. Um identificador Edge desconhecido ou uma configuração inválida provoca fallback para o jornal Edge original, antes de sintetizar qualquer bloco.
- O limite de 12 solicitações continua contando blocos entre stings, não a quantidade de turnos.

**Algenib permanece a referência principal.** A comparação auditiva com a implementação original `pt-BR-Chirp3-HD-Algenib` ainda está pendente. Nenhuma segunda voz deve ser considerada aprovada sem amostra e avaliação auditiva.

A integração continua opt-in e ainda não foi conectada ao `radio.py` principal. Nenhuma voz foi ativada na programação.


## 10. Preservação da identidade sonora — 17/12/2026

A integração foi ajustada para não descartar os stings do jornal atual:

- montar_partes() captura os textos e preserva a sequência de partes voz, sting e pausa retornada por radio.jornal(). Se a quantidade de textos não corresponder às partes de voz, a integração falha de forma segura e usa Edge TTS.
- agrupar_falas_por_sting() agrupa falas consecutivas entre stings. Isso reduz o número de chamadas sem eliminar os stings existentes.
- Cada bloco preserva os turnos e o locutor original: Algenib para `VOZ` e Kore (candidata configurável) para `VOZ2`. O limite padrão de 12 solicitações por jornal é validado antes da criação do cliente Gemini; se o limite for excedido, Edge TTS é usado sem chamada à API.
- Pausas internas são representadas com as tags <short pause> e <long pause> documentadas pelo Gemini TTS. A duração é aproximada pelo modelo; os stings, por sua vez, permanecem como partes separadas para radio.mixar().
- Se qualquer bloco falhar depois de uma ou mais solicitações, o resultado parcial é descartado e o jornal Edge original é reconstruído. As solicitações já concluídas podem ter consumido quota, mas nenhum áudio parcial é gravado ou transmitido por esta função.

A documentação oficial atual do Gemini TTS confirma o uso de tags de pausa em texto e a estrutura de múltiplos blocos de conteúdo. A tabela de preços consultada em 17/12/2026 lista o Standard do Gemini 3.8 Flash TTS como gratuito no Free Tier; o conteúdo do nível gratuito pode ser usado para melhoria dos produtos. O preço pago de referência muda em 01/01/2027. Quotas, elegibilidade e eventual exigência de cartão continuam dependentes da conta. Esta PR não habilita billing nem executa chamadas reais.

Referências:
- https://ai.google.dev/gemini-api/docs/speech-generation
- https://ai.google.dev/gemini-api/docs/pricing

## 12. Atualização técnica — 21/12/2026

A integração experimental passou a usar o formato single-speaker ou multi-speaker da Gemini TTS conforme os locutores presentes em cada bloco. A estrutura segue o guia oficial de Speech Generation: cada turno recebe `speech_metadata` com estilo e, no caso multi-speaker, identificador de locutor; `speech_config.speakers` associa cada papel a uma voz predefinida.

- A captura de `radio.py:jornal()` preserva `VOZ`, `VOZ2`, `MANCHETE` e `TOM`.
- Algenib permanece a voz principal. Kore é uma candidata secundária provisória, configurável por `RADIO_GEMINI_VOICE_2`, e ainda não foi ouvida/aprovada.
- Os blocos sem alternância usam single-speaker TTS, evitando configurar um diálogo com locutor não utilizado.
- Os blocos com alternância usam multi-speaker TTS em uma única solicitação por bloco entre stings.
- A montagem, os stings, as pausas, o fallback Edge e o limite de 12 solicitações permanecem preservados.
- Os testes cobrem o formato do pedido, a captura dos dois locutores e a compatibilidade com o `radio.py` real da `main`; usam clientes simulados e não chamam o Gemini.

Referência da API: https://ai.google.dev/gemini-api/docs/speech-generation


## 13. Qualificação do Gemini 3.8 TTS — 23/12/2026

A revisão das informações públicas mais recentes encontrou relatos de dois comportamentos que impedem tratar uma resposta HTTP 200 e um WAV válido como aprovação de locução:

- Em 17/12/2026, um usuário relatou fala adicional não presente no texto em três gerações single-speaker do `gemini-3.8-flash-tts`. Em 21/12/2026, uma resposta da equipe do Google no fórum informou que o comportamento foi reproduzido e estava sendo investigado.
- Em relatos de consistência vocal, usuários descreveram mudanças de timbre em gerações longas e multi-speaker. A equipe do Google informou melhorias em 14/12/2026; relatos de persistência continuaram em 16 e 18/12. Um caso controlado com Zephyr e Algenib em mandarim atribuiu a mudança principalmente às falas de Zephyr; Algenib permaneceu estável naquele teste. Isso não prova que a configuração de português da Rádio Sariema será afetada, mas reforça a necessidade de ouvir a amostra.

A implementação desta branch não envia `mode="conversational"`; portanto, o relato público de rejeição desse parâmetro não é uma dependência do payload atual.

**Critério de liberação:** gerar somente uma amostra curta com texto público aprovado, ouvir toda a gravação, conferir que não existe fala além do roteiro, validar pronúncia e identificar corretamente cada locutor. O pipeline atual valida a estrutura WAV, mas não dispõe de reconhecimento de fala para provar correspondência textual. Até essa avaliação, manter Algenib opt-in, Edge como fallback e nenhuma publicação/transmissão automática.

Referências:
- Guia oficial TTS: https://ai.google.dev/gemini-api/docs/speech-generation
- Relato de fala adicional e resposta do Google em 21/12: https://discuss.ai.google.dev/t/tts-bug-gemini-3-8-flash-tts-invents-a-second-speakers-reply-after-the-input-text-in-single-speaker-requests-3-3-reproducible/215217
- Relatos de consistência vocal e atualizações do Google em 14 e 18/12: https://discuss.ai.google.dev/t/gemini-3-8-tts-voice-consistency-issue/186103?page=2


## 14. Coexistência com o Gemini TTS já existente na main — 23/12/2026

A revisão da versão atual da `main` confirmou que o projeto já possui `radio_gemini.py`, separado desta ponte Algenib. O módulo atual define as vozes **Fenrir** e **Fola**, programa edições principais às 7h, 12h e 18h e expõe as rotinas `edicao()` e `programete()`, chamadas pelo fluxo existente de `radio.py`.

Esta PR não substitui, importa nem altera esse módulo. A ponte Algenib permanece isolada e não foi conectada ao `radio.py`. Antes de qualquer integração futura, será necessário decidir tecnicamente se Algenib substituirá alguma edição, será uma opção paralela ou ficará restrita a uma amostra de avaliação. Não ativar duas rotas TTS para o mesmo boletim nem presumir que os limites de quota sejam compartilhados.

O teste `test_compatibilidade_radio_main.py` agora carrega também o `radio_gemini.py` real da `main`, com o `radio.py` correspondente, e verifica os locutores, horários e funções existentes. O teste não chama a API, não gera áudio e não altera a programação.
