# Timeout de geração — Rádio Sariema / Algenib

## Limites independentes

A geração usa dois limites separados:

- **Gemini Interactions:** `api_timeout_seconds`, padrão de 120 segundos por bloco de locução. O valor é passado ao método `client.interactions.create(timeout=...)` e limita o orçamento total da chamada, incluindo continuações automáticas do SDK.
- **FFmpeg:** `timeout_seconds`, também padrão de 120 segundos na ponte de áudio. Limita somente a conversão local do WAV para o formato estéreo usado pelo pipeline.

Os dois parâmetros aceitam apenas números positivos e finitos. Booleanos, zero, números negativos, NaN, infinito e tipos incorretos são rejeitados antes da etapa correspondente.

## Comportamento em falhas

- Um timeout ou erro do Gemini é propagado pela ponte para que a integração possa descartar áudio parcial e acionar Edge TTS.
- O timeout do cliente não deve ser interpretado como garantia de que o processamento remoto foi cancelado no servidor.
- O gerador CLI evita imprimir o texto completo da exceção do SDK. Registra somente a classe da exceção, para reduzir o risco de expor texto enviado, respostas ou metadados sensíveis nos logs.
- Nenhuma chamada real à API é feita pelos testes automatizados.

## Configuração

A função `generate_audio()` usa `API_TIMEOUT_SECONDS = 120.0` como padrão e permite substituir por `timeout_seconds`.

A ponte `synthesize_radio_voice()` expõe `api_timeout_seconds` para o limite de rede e mantém `timeout_seconds` para FFmpeg. Não confundir os dois.

## Validação

O arquivo `test_timeout_api_gemini.py` verifica:
- aceitação de limites positivos;
- rejeição de valores inválidos, inclusive inteiros grandes demais para conversão finita;
- encaminhamento do timeout para `interactions.create`;
- interrupção antes da chamada ao cliente quando o limite é inválido;
- separação dos tempos limite de API e FFmpeg.

Os testes usam respostas e clientes simulados. Não exigem `GEMINI_API_KEY`, não fazem chamadas externas e não geram áudio real.

## Referências

- [Gemini TTS — geração de fala](https://ai.google.dev/gemini-api/docs/speech-generation)
- [Google Gen AI Python SDK — Interactions.create e timeout](https://googleapis.github.io/python-genai/genai.html)
