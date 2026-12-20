# Timeout de geração — Rádio Sariema / Algenib

## Limites independentes

A geração usa limites independentes, todos com padrão de 120 segundos:

- **Gemini Interactions:** `api_timeout_seconds` na ponte (ou `timeout_seconds` em `generate_audio()`). O valor é passado ao método `client.interactions.create(timeout=...)` e limita o orçamento total da chamada, incluindo continuações automáticas do SDK.
- **FFmpeg — WAV para áudio da rádio:** `timeout_seconds` em `wav_to_radio_audio()`. Limita somente a conversão local para float32 estéreo.
- **FFmpeg — WAV para MP3 no CLI:** `timeout_seconds` em `write_mp3_atomically()`. Limita a conversão manual e remove o temporário se o processo exceder o limite. O arquivo MP3 anterior permanece intacto.

Os dois parâmetros aceitam apenas números positivos e finitos. Booleanos, zero, números negativos, NaN, infinito e tipos incorretos são rejeitados antes da etapa correspondente.

## Comportamento em falhas

- Um timeout ou erro do Gemini é propagado pela ponte para que a integração possa descartar áudio parcial e acionar Edge TTS.
- O timeout do cliente não deve ser interpretado como garantia de que o processamento remoto foi cancelado no servidor.
- O gerador CLI evita imprimir o texto completo da exceção do SDK. Registra somente a classe da exceção, para reduzir o risco de expor texto enviado, respostas ou metadados sensíveis nos logs.
- Nenhuma chamada real à API é feita pelos testes automatizados.

## Configuração

A função `generate_audio()` usa `API_TIMEOUT_SECONDS = 120.0` como padrão e permite substituir por `timeout_seconds`.

A ponte `synthesize_radio_voice()` expõe `api_timeout_seconds` para o limite de rede e mantém `timeout_seconds` para FFmpeg. O CLI usa `FFMPEG_TIMEOUT_SECONDS = 120.0` na conversão WAV→MP3. Os validadores rejeitam booleanos, zero, negativos, infinito, NaN, tipos incorretos e inteiros grandes demais para conversão finita.

## Validação

O arquivo `test_timeout_api_gemini.py` verifica:
- aceitação de limites positivos;
- rejeição de valores inválidos, inclusive inteiros grandes demais para conversão finita;
- encaminhamento do timeout para `interactions.create`;
- interrupção antes da chamada ao cliente quando o limite é inválido;
- separação dos tempos limite de API e FFmpeg;
- timeout do conversor MP3, preservação do arquivo anterior e limpeza do temporário após timeout.

Os testes usam respostas e clientes Gemini simulados. Não exigem `GEMINI_API_KEY`, não fazem chamadas à API e não geram locução real. O workflow de CI instala FFmpeg no runner público quando necessário e executa testes reais de conversão WAV→float32 estéreo e WAV→MP3, incluindo decodificação do MP3 resultante. Esses testes validam somente a cadeia local de áudio, não a qualidade de uma locução Gemini.

## Referências

- [Gemini TTS — geração de fala](https://ai.google.dev/gemini-api/docs/speech-generation)
- [Google Gen AI Python SDK — Interactions.create e timeout](https://googleapis.github.io/python-genai/genai.html)
