# Rádio Sariema — operação e estado técnico

**Revisão:** 01/01/2027  
**Estado:** protótipo e integração Algenib em preparação; não é uma rádio em transmissão contínua.

## O que existe neste protótipo

- `index.html`: consulta metadados públicos do Internet Archive e oferece links para os registros originais. Não tem player, download de áudio nem retransmissão.
- `gerar_audio_google.py`: gerador manual separado para a referência auditiva `pt-BR-Chirp3-HD-Algenib`. A rota Google Cloud exige faturamento ativo e pode gerar cobranças; agora fica bloqueada por padrão e só prossegue com `--confirmar-uso-pago`. Não usar essa opção enquanto a orientação for não habilitar cobrança. A biblioteca Cloud TTS foi retirada das dependências padrão.
- `gerar_audio_gemini.py`: gerador manual da Gemini Developer API, modelo `gemini-3.8-flash-tts`, voz predefinida `Algenib`, via API Interactions em `v1beta`.
- `adaptador_audio.py` e `voz_algenib.py`: convertem o WAV para o formato float32 estéreo usado pela rádio, sem alterar o pipeline principal.
- `integracao_radio.py` e `radio_algenib.py`: ponte opt-in que preserva locutor e estilo por turno, stings e pausas; usa Algenib para `VOZ`. `VOZ2` não tem segunda voz padrão: uma segunda voz só entra após configuração explícita e avaliação auditiva. Kore permanece apenas candidata não aprovada. Edge TTS é o fallback.
- Os testes automatizados usam WAVs, clientes e processos simulados. Não fazem chamada real à Gemini API nem geram uma amostra auditável.

## Voz e escolha de custo

A referência auditiva já aprovada pelo responsável pelo projeto é `pt-BR-Chirp3-HD-Algenib`, do Cloud Text-to-Speech. A voz predefinida `Algenib` do Gemini é uma implementação diferente, de perfil *Gravelly*; ela precisa de amostra e aprovação próprias. A rota Cloud TTS exige faturamento ativo e pode gerar cobranças após a franquia gratuita; o gerador manual agora bloqueia chamadas por padrão.

A tabela oficial da Gemini Developer API / Google AI Studio reconsultada em 01/01/2027 lista entrada e saída Standard do `gemini-3.8-flash-tts` como gratuitas no Free Tier; o conteúdo desse nível pode ser usado para melhorar os produtos do Google. Na modalidade paga Standard, os valores vigentes desde 01/01/2027 são US$ 1,00 por 1 milhão de tokens de texto e US$ 18,00 por 1 milhão de tokens de áudio (até 31/12/2026: US$ 0,50 e US$ 9,00). A página separada do Google Cloud Text-to-Speech informa que Gemini 3.8 TTS não tem franquia gratuita e exige faturamento ativo. Esta branch usa Gemini Developer API / Interactions, não a rota Cloud TTS. Quotas, elegibilidade e disponibilidade sem cartão continuam dependentes da conta; a situação da conta Sariema não foi verificada.

**Regra operacional:** usar somente a modalidade gratuita se a conta oferecer acesso sem cadastrar pagamento. Se a interface exigir cartão, billing ou upgrade, interromper o teste e manter Edge TTS. Não habilitar faturamento para contornar bloqueios.

Enviar à Gemini somente textos jornalísticos públicos e aprovados, sem dados pessoais desnecessários, material embargado, informações confidenciais ou conteúdo de fontes privadas. `store=False` não altera os termos de tratamento de dados do nível gratuito.

Referências oficiais:
- [Gemini TTS — guia de geração de fala](https://ai.google.dev/gemini-api/docs/speech-generation)
- [Preços da Gemini Developer API](https://ai.google.dev/gemini-api/docs/pricing)
- [Chaves da Gemini API](https://aistudio.google.com/api-keys)
- [Google Cloud Text-to-Speech — preços](https://cloud.google.com/text-to-speech/pricing?hl=pt-BR)

## Gerar uma amostra manual (somente quando houver acesso gratuito sem pagamento)

1. Criar uma chave no Google AI Studio, caso a conta ofereça a faixa gratuita sem exigir cartão.
2. Configurar `GEMINI_API_KEY` somente como variável de ambiente local ou segredo privado.
3. Conferir no AI Studio que o projeto associado à chave está no Free Tier e sem faturamento ativo; só depois definir `RADIO_GEMINI_FREE_TIER_CONFIRMED=1`. O código não verifica o tier automaticamente e bloqueia a síntese sem essa confirmação.
4. Instalar as dependências: `python -m pip install -r fonte/radio/requirements.txt`.
5. Salvar um roteiro público já aprovado em arquivo UTF-8.
6. Gerar WAV: `python fonte/radio/gerar_audio_gemini.py --input boletim.txt --output teste-algenib.wav`.
7. Se necessário, gerar MP3: `python fonte/radio/gerar_audio_gemini.py --input boletim.txt --output teste-algenib.mp3`. Essa conversão exige FFmpeg local.

O gerador não publica, não substitui o boletim da rádio e não transmite. Não usar notícias privadas ou rascunhos como amostra.

## Integração com o jornal existente

- Edge TTS continua sendo o padrão.
- Algenib só é selecionada quando `RADIO_TTS_PROVIDER=gemini-algenib` é configurada explicitamente no ambiente de execução.
- A ponte repete `require_free_tier_confirmation()` antes de usar qualquer cliente ou sintetizador injetado. Passar um cliente já criado não contorna a confirmação; sem ela, o jornal Edge original é usado sem executar a síntese.
- A ponte captura o roteiro do `radio.py:jornal()`, mantém `VOZ`/`VOZ2` e `MANCHETE`/`TOM` por turno, mantém stings e pausas em partes separadas e agrupa as falas consecutivas entre stings.
- Algenib é a voz principal. Não há segunda voz padrão: `RADIO_GEMINI_VOICE_2` só deve ser definida depois de selecionar e aprovar auditivamente outra voz. Kore é apenas candidata não aprovada.
- Blocos com um único locutor usam single-speaker TTS; blocos com os dois usam multi-speaker TTS. A documentação oficial do Gemini confirma ambas as modalidades e o mapeamento de locutores por turno.
- O limite padrão é de 12 solicitações TTS por jornal e é verificado antes de criar o cliente Gemini.
- Se qualquer bloco falhar, o áudio parcial é descartado e o jornal original Edge é reconstruído.
- A ponte ainda não foi conectada ao `radio.py` da programação principal. Não há geração automática, publicação de boletins ou transmissão por esta PR.

## Qualidade de áudio e riscos TTS — revisão de 31/12/2026

Relatos públicos de 23–24/12/2026 descrevem repetição do último parágrafo no Gemini 3.8 Flash TTS e substituição de linhas curtas/áudio extra no Flash-Lite quando uma tag `<long pause>` era usada em linha separada. Além disso, um relato de 17/12/2026 descreveu três respostas extras em três solicitações single-speaker idênticas ao `gemini-3.8-flash-tts`, pela API Interactions `v1beta`; a equipe do Google informou em 21/12 que reproduziu o comportamento e o investigava. Esse caso usava voz personalizada baseada em Achernar e alemão, não a voz Algenib em português, portanto não prova o mesmo defeito na Sariema. Os relatos, escopos e links estão registrados em `RISCO_TTS.md`.

Antes de qualquer publicação ou transmissão, ouvir a amostra completa e comparar com o roteiro aprovado, incluindo o final do boletim, perguntas que possam induzir uma resposta não solicitada e frases curtas próximas a pausas. Não confiar apenas no status de sucesso da API ou na validade estrutural do WAV. O gerador rejeita também um WAV PCM que contenha somente silêncio digital; essa checagem não identifica silêncio parcial, fala truncada ou conteúdo incorreto. Não fazer regeneração automática, pois cada tentativa pode consumir quota. A integração principal ainda não executa ASR automaticamente nem valida semanticamente o que foi falado. Existe uma ferramenta CLI opcional de reconhecimento local, descrita em ASR_LOCAL.md; seu resultado é apenas triagem e não substitui a audição integral.

## Conferência auxiliar da transcrição

Depois de obter uma transcrição manual ou produzida por uma ferramenta local de reconhecimento, compare-a com o roteiro aprovado:

```bash
python fonte/radio/validar_transcricao.py --roteiro roteiro-aprovado.txt --transcricao transcricao-reconhecida.txt
```

- Código de saída `0`: sequência de palavras igual após ignorar caixa, espaços e pontuação.
- Código de saída `1`: foram encontradas palavras ausentes, extras ou divergentes.
- Código de saída `2`: erro de leitura ou entrada vazia/inválida.

O utilitário usa somente a biblioteca padrão do Python. Ele **não faz reconhecimento de fala (ASR), não lê áudio e não acessa serviços externos**. A transcrição precisa ser fornecida pelo operador ou por uma ferramenta local. A ordem das palavras e os demais acentos são preservados. Há apenas um alias fonético explícito: `Coromandéu` é comparado como `Coromandel`, em correspondência com a grafia de pronúncia enviada pela integração Algenib. Uma correspondência textual não substitui a audição integral nem garante pronúncia, entonação ou fidelidade acústica; qualquer divergência deve ser revisada antes de aprovar a amostra.

## Testes sem chave

Na raiz do repositório:

```bash
python -m unittest discover -s fonte/radio -p 'test_*.py' -v
```

Os testes não exigem chave, não chamam serviços externos e não comprovam a qualidade sonora de Algenib ou Kore. O workflow do GitHub Actions instala FFmpeg no runner temporário quando necessário e executa a conversão WAV→MP3 real; isso valida apenas a cadeia local de áudio, não a geração Gemini.

## Catálogo e direitos musicais

O protótipo do Internet Archive é somente uma ferramenta de consulta de metadados. Um campo de licença informado pelo remetente não comprova os direitos de uma gravação.

Antes de qualquer uso, verificar documentalmente:
- direitos da composição;
- direitos do fonograma;
- autorização de intérpretes e produtor;
- território, prazo, finalidade e condições de atribuição.

Não baixar, reproduzir nem retransmitir faixas com base apenas em metadados. Nenhuma música sem licença comprovada deve entrar na programação.

## O que ainda não existe

- Transmissão contínua 24/7.
- Conexão de fonte ao CentovaCast, SHOUTcast ou outro servidor.
- AutoDJ ou processo permanente de programação.
- Integração ativa do provedor Algenib no `radio.py`.
- Amostra real do Gemini Algenib aprovada auditivamente.
- Publicação automática de áudio no portal.

GitHub Pages hospeda arquivos estáticos e GitHub Actions não deve ser usado como transmissor 24/7.

## Bloqueios e próximos passos

1. **Acesso gratuito Gemini:** faltam uma `GEMINI_API_KEY` privada e a confirmação operacional `RADIO_GEMINI_FREE_TIER_CONFIRMED=1`, que só deve ser definida após verificar o Free Tier sem faturamento ativo no projeto da chave. Sem a confirmação, o código bloqueia a chamada; não enviar a chave pelo chat nem gravá-la no repositório.
2. **Aprovação auditiva:** comparar a Algenib do Gemini com a referência Chirp 3 HD, verificando pronúncia de Coromandel, nomes próprios, siglas, datas, ritmo, duração e clipping.
3. **Reconciliação:** a branch da PR está divergente da `main`; revisar o pipeline antes de qualquer integração no `radio.py`.
4. **Streaming:** faltam host, porta, mountpoint, usuário e senha de fonte do servidor, além de autorização para testar uma conexão.
5. **Músicas:** faltam documentos que comprovem os direitos de composição, fonograma, interpretação e execução pública.

Até que essas condições sejam resolvidas, manter Edge TTS, não ativar Algenib na programação principal, não publicar nem transmitir áudio e não habilitar cobrança.

## Atualização técnica — 21/12/2026

A ponte agora mantém a alternância estrutural de `VOZ` e `VOZ2` no pedido TTS. Algenib continua como voz principal; Kore é uma opção secundária provisória, configurável por `RADIO_GEMINI_VOICE_2`. Nenhuma gravação real foi gerada e nenhuma das vozes Gemini foi aprovada auditivamente nesta execução.

O pipeline principal permanece inalterado. A integração continua desativada por padrão; sem `RADIO_TTS_PROVIDER=gemini-algenib`, o ponto de entrada delega diretamente ao jornal Edge original.


## Atualização técnica — 22/12/2026 (proteção da rota Cloud TTS)

- `gerar_audio_google.py` agora bloqueia a chamada ao Google Cloud Text-to-Speech por padrão. O SDK só é importado e o cliente só é criado quando o operador fornece explicitamente `--confirmar-uso-pago`.
- O script não ativa nem altera faturamento. A opção de confirmação apenas reconhece que a rota Cloud pode gerar cobranças; esta execução não usou essa opção.
- A gravação do MP3 passou a ser atômica: saída vazia ou falha de substituição não apaga o arquivo anterior, e temporários são removidos.
- Logs de erro registram somente a classe da exceção, sem imprimir a mensagem integral do SDK.
- `google-cloud-texttospeech` foi removido de `requirements.txt` padrão; continua sendo dependência opcional e só deve ser instalada após autorização separada de uso pago.
- `test_gerar_audio_google.py` cobre bloqueio padrão, ausência de chamada ao SDK, escrita atômica, preservação do arquivo anterior e caminho explicitamente confirmado com cliente simulado.
- Nenhuma chamada real ao Cloud TTS foi feita.


## Reconhecimento de fala local opcional — 02/01/2027

A branch agora inclui \`transcrever_local.py\`, um adaptador opcional para Faster-Whisper. Ele aceita somente um diretório CTranslate2 já local, exige config.json, model.bin, tokenizer.json e preprocessor_config.json, usa CPU/int8 e passa local_files_only=True. Não baixa modelo, não chama API e não faz parte do pipeline de transmissão.

A dependência Faster-Whisper não foi adicionada a requirements.txt nem ao ambiente padrão de CI. Instalação separada e preparação dos pesos estão descritas em ASR_LOCAL.md. Verificar a licença do modelo antes de usar; os pesos não são incluídos no repositório.

Exemplo:

\`\`\`bash
python fonte/radio/transcrever_local.py --audio teste-algenib.wav --modelo-local ./modelos/faster-whisper-base --saida transcricao-reconhecida.txt
python fonte/radio/validar_transcricao.py --roteiro roteiro-aprovado.txt --transcricao transcricao-reconhecida.txt
\`\`\`

O texto reconhecido é preliminar: nomes próprios, siglas, números e sotaques regionais podem ser transcritos incorretamente. A comparação automática e a audição integral continuam obrigatórias; não aprovar, publicar ou transmitir áudio apenas com base no ASR.
