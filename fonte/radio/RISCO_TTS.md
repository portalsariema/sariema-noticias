## Revalidação de API e preço — 01/01/2027

A documentação atual da Gemini Developer API / Google AI Studio documenta o modelo `gemini-3.8-flash-tts` por `client.interactions.create`, com API `v1beta`, tanto para single-speaker quanto para multi-speaker. A estrutura usada por esta branch corresponde ao exemplo oficial. A documentação também orienta fixar `v1beta` no SDK e lista Algenib entre as vozes predefinidas, com perfil Gravelly.

Na tabela oficial de preços da Gemini Developer API, o nível Standard lista entrada e saída gratuitas no Free Tier; o conteúdo desse nível pode ser usado para melhorar os produtos do Google. Desde 01/01/2027, a tabela Standard do nível pago mostra US$ 1,00 por milhão de tokens de texto e US$ 18,00 por milhão de tokens de áudio (até 31/12/2026: US$ 0,50 e US$ 9,00, respectivamente).

Não confundir com a página de preços do Google Cloud Text-to-Speech: para esse produto separado, a tabela informa que Gemini 3.8 TTS não tem franquia gratuita e exige faturamento ativo. A branch usa Gemini Developer API / Interactions, não Cloud TTS. A elegibilidade da conta Sariema e eventual exigência de cartão só podem ser confirmadas no AI Studio; não houve chamada real nem alteração de faturamento.

Referências oficiais:
- Gemini API — geração de fala: https://ai.google.dev/gemini-api/docs/speech-generation
- Gemini Developer API — preços: https://ai.google.dev/gemini-api/docs/pricing
- Google Cloud Text-to-Speech — preços: https://cloud.google.com/text-to-speech/pricing?hl=pt-BR

# Qualificação e riscos do Gemini TTS — Rádio Sariema

Atualizado em 01/01/2027.

## Estado seguro atual

- Algenib permanece a referência principal da integração experimental.
- A integração continua opt-in; Edge TTS continua sendo o padrão e o fallback.
- A segunda voz não tem valor padrão. Para usar dois locutores, é obrigatório configurar explicitamente `RADIO_GEMINI_VOICE_2` ou informar `voz_secundaria`.
- Se o roteiro exigir `VOZ2` e nenhuma segunda voz estiver configurada, o jornal inteiro retorna ao Edge antes de criar o cliente Gemini e antes de qualquer solicitação TTS.
- Os testes usam respostas simuladas. Nenhuma amostra real foi gerada nesta etapa.

## Sinais públicos recentes

### Fala adicional fora do roteiro

Em 17/12/2026, um relato técnico no fórum do Google descreveu **três solicitações idênticas (3/3)** com `gemini-3.8-flash-tts`, pela API Interactions `v1beta`, em modo single-speaker e com um único bloco de texto. O áudio continuou depois da pergunta final e inventou a resposta de um segundo participante, embora não houvesse segundo locutor nem essa resposta na entrada. O teste usava uma voz personalizada derivada de Achernar e texto em alemão; os áudios ficaram entre 20 e 45 segundos mais longos que a fala solicitada. Em 21/12/2026, uma resposta da equipe do Google informou que o comportamento havia sido reproduzido e estava sendo investigado.

Esse relato usa o mesmo modelo e a mesma família de endpoint da integração Sariema, mas não a voz predefinida Algenib nem português brasileiro. Portanto, não prova que a Algenib em português tenha o mesmo comportamento. É, contudo, um risco diretamente relevante: HTTP 200 e WAV estruturalmente válido não garantem recitação literal, inclusive em single-speaker.

### Consistência entre vozes

Em 14/12/2026, a equipe do Google informou melhorias de consistência para gerações longas, single-speaker e multi-speaker. Usuários ainda relataram problemas em 16 e 18/12. Um relato multi-speaker com Zephyr e Algenib em mandarim apontou mudança de timbre principalmente nas falas de Zephyr, enquanto Algenib permaneceu estável naquele teste. Não extrapolar esse resultado para a combinação e o idioma da Rádio Sariema.

### Repetição do encerramento e diferenças em linhas curtas — relatos de 23 e 24/12

Em 24/12/2026, um usuário relatou que o **Gemini 3.8 Flash TTS** repetiu a última frase ou o último parágrafo em algumas gerações, embora o texto aparecesse uma única vez na entrada. O relato descreveu cinco ocorrências em três projetos durante dezembro, com voz predefinida Charon, espanhol e chamada por `generateContent`. É um relato comunitário, não uma confirmação de que o mesmo defeito ocorra com Algenib em português ou com a rota Interactions usada por esta branch. Ainda assim, reforça que uma resposta bem-sucedida e um WAV válido não garantem que a fala corresponda exatamente ao roteiro.

Em 23/12/2026, outro usuário relatou substituição de palavras curtas e frases extras com **Gemini 3.8 Flash-Lite TTS** ao colocar `<long pause>` em linha separada. Em 24/12, uma resposta da equipe do Google informou que o relato foi encaminhado e sugeriu colocar a tag inline no fim da linha. Esse caso usa o modelo Flash-Lite, não o `gemini-3.8-flash-tts` desta integração. A ponte Sariema já coloca as tags de pausa inline; portanto, o relato é um risco adjacente, não uma reprodução comprovada do nosso payload.

**Impacto operacional:** manter a geração fora da programação até ouvir a amostra inteira e conferir palavra por palavra, com atenção especial ao último parágrafo, a frases curtas depois de pausas e a qualquer trecho que pareça repetido ou acrescentado. O caso de resposta inventada após uma pergunta final também exige conferir se o áudio termina logo após a última palavra do roteiro. Não adotar corte automático por duração como correção: duração é apenas um sinal de triagem e pode cortar uma leitura legítima. Não tentar regenerações automáticas: cada nova tentativa pode consumir quota. O código ainda não faz reconhecimento automático de fala nem prova correspondência entre transcrição e áudio.

## Critério antes de qualquer ativação

1. Usar somente texto jornalístico público e aprovado.
2. Gerar uma amostra curta com chave privada em conta que confirme acesso gratuito, sem habilitar faturamento.
3. Ouvir a amostra inteira e comparar cada palavra com o roteiro.
4. Confirmar que não há resposta, frase ou comentário adicional depois do último texto fornecido.
5. Conferir a identidade vocal de Algenib e, se houver segundo locutor, a identidade e distinção da segunda voz.
6. Conferir pronúncia de Coromandel, nomes próprios, siglas, datas e números.
7. Manter a amostra fora da programação até aprovação auditiva.

O pipeline principal não faz reconhecimento automático de fala. A branch inclui agora um CLI opcional de ASR local, com modelo Faster-Whisper previamente armazenado no computador e sem download automático. A transcrição resultante é somente uma triagem: não declara correspondência exata entre texto e áudio, não avalia pronúncia ou timbre e não substitui a audição integral.

## Comparação offline de transcrição

Foi acrescentado `validar_transcricao.py`, uma ferramenta local e sem dependências externas para comparar o roteiro aprovado com uma transcrição manual ou produzida por ASR local:

```bash
python fonte/radio/validar_transcricao.py --roteiro roteiro-aprovado.txt --transcricao transcricao-reconhecida.txt
```

A ferramenta ignora caixa, espaços e pontuação e aplica somente o alias fonético controlado `Coromandéu` → `Coromandel`, usado pela integração Algenib. Os demais acentos e a ordem das palavras permanecem preservados; trechos ausentes, extras ou substituídos continuam sendo apontados. Retorna código `0` para sequência igual, `1` para divergência e `2` para erro de entrada. Não executa ASR, não lê áudio, não chama Gemini e não consome quota. Uma transcrição igual não substitui a audição integral: ASR pode errar e não avalia pronúncia, timbre, ritmo ou clipping.

## Referências

- Guia oficial de TTS: https://ai.google.dev/gemini-api/docs/speech-generation
- Relato de fala adicional e resposta do Google em 21/12/2026: https://discuss.ai.google.dev/t/tts-bug-gemini-3-8-flash-tts-invents-a-second-speakers-reply-after-the-input-text-in-single-speaker-requests-3-3-reproducible/215217
- Relatos de consistência vocal e atualizações do Google em 14 e 18/12/2026: https://discuss.ai.google.dev/t/gemini-3-8-tts-voice-consistency-issue/186103?page=2
- Repetição do último parágrafo no Flash TTS, relato de 24/12/2026: https://discuss.ai.google.dev/t/gemini-3-8-flash-tts-reads-the-last-paragraph-twice-single-speaker-no-repeated-text-in-the-input/217465
- Substituição de linhas curtas/extra frase no Flash-Lite com tag de pausa, relato e resposta de 23–24/12/2026: https://discuss.ai.google.dev/t/gemini-3-8-flash-lite-tts-with-long-pause-tags-a-short-line-is-sometimes-replaced-or-an-extra-phrase-is-spoken-status-completed/217206

## Separação de preços e faturamento — consulta em 01/01/2027

A documentação de preços da **Gemini Developer API / AI Studio**, que é a rota usada por esta branch, lista o Standard de `gemini-3.8-flash-tts` com entrada e saída gratuitas no Free Tier. O conteúdo desse nível pode ser usado para melhorar os produtos do Google. Desde 01/01/2027, a tabela mostra US$ 1,00 por 1 milhão de tokens de texto e US$ 18,00 por 1 milhão de tokens de áudio (até 31/12/2026: US$ 0,50 e US$ 9,00, respectivamente).

Isso não deve ser confundido com a página de preços do **Google Cloud Text-to-Speech**, que lista Gemini-TTS sem franquia gratuita e exige faturamento ativo. A rota Cloud/Chirp 3 HD continua bloqueada por padrão no gerador separado `gerar_audio_google.py`.

A tabela pública não confirma se a conta específica da Sariema terá acesso ao Free Tier sem cartão. Essa elegibilidade só pode ser confirmada na conta do AI Studio; não foi feita chamada real nem alteração de faturamento.

Referências:
- Gemini Developer API: https://ai.google.dev/gemini-api/docs/pricing
- Google Cloud Text-to-Speech: https://cloud.google.com/text-to-speech/pricing?hl=pt-BR


## Verificação estrutural de silêncio integral — 01/01/2027

`validate_wav_bytes()` agora rejeita um WAV PCM estruturalmente válido que contenha somente silêncio digital: para PCM de 8 bits, todos os bytes de amostra iguais a 128; para PCM de 16, 24 ou 32 bits, todos os bytes de amostra iguais a zero. Isso impede que um arquivo completamente silencioso seja aceito como boletim gerado com sucesso. A checagem é deliberadamente restrita ao silêncio integral: não mede pausas longas ou silêncio parcial, não detecta fala truncada e não verifica se o conteúdo falado corresponde ao roteiro. Não há regeneração automática; a revisão auditiva continua obrigatória.


## ASR local como triagem — 02/01/2027

Foi adicionado o adaptador transcrever_local.py para produzir uma transcrição preliminar com Faster-Whisper. A ferramenta exige um diretório de modelo CTranslate2 local com config.json, model.bin, tokenizer.json e preprocessor_config.json, e inicializa o modelo com local_files_only=True, CPU e int8. Não aceita identificadores remotos de modelo, não baixa pesos e não envia o áudio a terceiros.

A dependência é opcional e não foi adicionada ao requirements.txt padrão nem ao CI. Os testes usam um modelo simulado; não comprovam precisão de ASR real nem a qualidade de uma transcrição em português mineiro. Verificar a licença e os termos dos pesos antes de usar.

Uma transcrição igual ao roteiro não prova que a locução foi pronunciada corretamente. O ASR pode errar nomes, números, siglas, sotaques e palavras curtas. A aprovação continua dependendo de audição humana integral e comparação com o roteiro aprovado.
