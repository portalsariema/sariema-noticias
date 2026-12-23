# Qualificação e riscos do Gemini TTS — Rádio Sariema

Atualizado em 23/12/2026.

## Estado seguro atual

- Algenib permanece a referência principal da integração experimental.
- A integração continua opt-in; Edge TTS continua sendo o padrão e o fallback.
- A segunda voz não tem valor padrão. Para usar dois locutores, é obrigatório configurar explicitamente `RADIO_GEMINI_VOICE_2` ou informar `voz_secundaria`.
- Se o roteiro exigir `VOZ2` e nenhuma segunda voz estiver configurada, o jornal inteiro retorna ao Edge antes de criar o cliente Gemini e antes de qualquer solicitação TTS.
- Os testes usam respostas simuladas. Nenhuma amostra real foi gerada nesta etapa.

## Sinais públicos recentes

### Fala adicional fora do roteiro

Em 17/12/2026, foi relatado que o Gemini 3.8 Flash TTS acrescentou uma resposta falada que não existia no texto de entrada em três solicitações single-speaker. Em 21/12/2026, uma resposta da equipe do Google no fórum informou que o comportamento havia sido reproduzido e estava sendo investigado.

O relato foi feito com uma voz personalizada e texto em alemão; não demonstra que a voz Algenib em português tenha o mesmo comportamento. Ainda assim, mostra que HTTP 200 e WAV estruturalmente válido não garantem recitação literal.

### Consistência entre vozes

Em 14/12/2026, a equipe do Google informou melhorias de consistência para gerações longas, single-speaker e multi-speaker. Usuários ainda relataram problemas em 16 e 18/12. Um relato multi-speaker com Zephyr e Algenib em mandarim apontou mudança de timbre principalmente nas falas de Zephyr, enquanto Algenib permaneceu estável naquele teste. Não extrapolar esse resultado para a combinação e o idioma da Rádio Sariema.

## Critério antes de qualquer ativação

1. Usar somente texto jornalístico público e aprovado.
2. Gerar uma amostra curta com chave privada em conta que confirme acesso gratuito, sem habilitar faturamento.
3. Ouvir a amostra inteira e comparar cada palavra com o roteiro.
4. Confirmar que não há resposta, frase ou comentário adicional depois do último texto fornecido.
5. Conferir a identidade vocal de Algenib e, se houver segundo locutor, a identidade e distinção da segunda voz.
6. Conferir pronúncia de Coromandel, nomes próprios, siglas, datas e números.
7. Manter a amostra fora da programação até aprovação auditiva.

O código atual valida o contêiner WAV e os parâmetros de áudio, mas não faz reconhecimento automático de fala. Portanto, não declara correspondência exata entre texto e áudio.

## Referências

- Guia oficial de TTS: https://ai.google.dev/gemini-api/docs/speech-generation
- Relato de fala adicional e resposta do Google em 21/12/2026: https://discuss.ai.google.dev/t/tts-bug-gemini-3-8-flash-tts-invents-a-second-speakers-reply-after-the-input-text-in-single-speaker-requests-3-3-reproducible/215217
- Relatos de consistência vocal e atualizações do Google em 14 e 18/12/2026: https://discuss.ai.google.dev/t/gemini-3-8-tts-voice-consistency-issue/186103?page=2

## Separação de preços e faturamento — consulta em 23/12/2026

A documentação de preços da **Gemini Developer API / AI Studio**, que é a rota usada por esta branch, lista o Standard de `gemini-3.8-flash-tts` com entrada e saída gratuitas no Free Tier. O conteúdo desse nível pode ser usado para melhorar os produtos do Google. Para o nível pago, a tabela mostra US$ 0,50 por 1 milhão de tokens de texto e US$ 9,00 por 1 milhão de tokens de áudio até 31/12/2026; a partir de 01/01/2027, US$ 1,00 e US$ 18,00, respectivamente.

Isso não deve ser confundido com a página de preços do **Google Cloud Text-to-Speech**, que lista Gemini-TTS sem franquia gratuita e exige faturamento ativo. A rota Cloud/Chirp 3 HD continua bloqueada por padrão no gerador separado `gerar_audio_google.py`.

A tabela pública não confirma se a conta específica da Sariema terá acesso ao Free Tier sem cartão. Essa elegibilidade só pode ser confirmada na conta do AI Studio; não foi feita chamada real nem alteração de faturamento.

Referências:
- Gemini Developer API: https://ai.google.dev/gemini-api/docs/pricing
- Google Cloud Text-to-Speech: https://cloud.google.com/text-to-speech/pricing?hl=pt-BR
