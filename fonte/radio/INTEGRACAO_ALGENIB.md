# Integração da voz Algenib ao pipeline atual

**Status:** planejamento técnico verificado; ainda não integrado.  
**Referência do repositório:** branch main, snapshot consultado em 08/12/2026 (commit-base observado: 54a2221604c7cbdf16d7b6d6a53c754160b7bfad).

## 1. Como o pipeline funciona hoje

A leitura do código atual de radio.py, radio_gemini.py e .github/workflows/deploy-pages.yml identificou estes pontos:

- radio.py define VOZ = "pt-BR-AntonioNeural" e VOZ2 = "pt-BR-FranciscaNeural".
- A função voz() usa edge-tts, converte o arquivo por FFmpeg e devolve áudio como matriz estéreo float32, normalizada por R.nivel(R.aparar(R.ler(...)), -16).
- radio.py boletim monta os jornais e chama radio_gemini para alguns programetes e para as edições principais.
- radio_gemini.py usa a Gemini Developer API por generateContent, com configuração de dois locutores (Fenrir e Fola). As edições principais estão programadas para 7h, 12h e 18h. Se a síntese Gemini falhar, o fluxo atual mantém a alternativa Edge TTS.
- O workflow de publicação instala edge-tts, numpy e pypdf, disponibiliza o segredo GEMINI_API_KEY ao passo do boletim e executa python radio.py boletim. Esse workflow pertence à main; não foi alterado nesta PR.

## 2. O que a implementação desta PR entrega

fonte/radio/gerar_audio_gemini.py é um gerador independente:

- Usa o SDK google-genai e a API Interactions (v1beta).
- Solicita o modelo gemini-3.8-flash-tts, com a voz predefinida Algenib.
- Recebe WAV, valida os quadros PCM e permite salvar WAV ou converter para MP3.
- Não lê notícias, não monta a grade, não publica arquivos e não transmite áudio.
- A voz Algenib desta API não é tecnicamente a mesma implementação pt-BR-Chirp3-HD-Algenib do Google Cloud TTS, aprovada auditivamente como referência original.

Portanto, não basta trocar o nome de uma voz em radio_gemini.py: o pipeline atual usa configuração multi-speaker e um formato de resposta PCM diferente do WAV entregue pelo gerador desta PR.

## 3. Ponto de integração recomendado

A integração futura deve ser feita por um adaptador de voz de um único locutor, mantendo o contrato de áudio que radio.py já consome:

1. Receber o texto jornalístico já revisado e aprovado.
2. Gerar WAV com Algenib por meio do gerador desta PR.
3. Validar o WAV antes de decodificar.
4. Carregar o WAV com a rotina de áudio do pipeline (R.ler), aparar silêncio e normalizar com R.aparar e R.nivel(..., -16).
5. Devolver a matriz estéreo float32 esperada pelo montador radio.mixar.
6. Se a chave estiver ausente, a quota acabar, houver timeout ou a resposta for inválida, registrar a falha e manter o fallback Edge TTS existente.
7. Manter a seleção Algenib desativada por padrão até o teste auditivo e a revisão editorial serem aprovados.

Não alterar a configuração multi-speaker de Fenrir/Fola para tentar encaixar Algenib. A integração deve ser isolada e reversível, sem mudar a grade nem aumentar a quantidade de chamadas por boletim.

## 4. Testes de aceitação antes de ativar

- Testes unitários sem chave: montagem da requisição, resposta WAV, conversão para o formato de áudio interno e fallback.
- Teste real, manual e curto, com texto jornalístico público já aprovado.
- Conferir pronúncia de Coromandel, nomes próprios, siglas, datas e números.
- Ouvir a amostra e comparar com a referência original pt-BR-Chirp3-HD-Algenib; a aprovação de uma voz não transfere automaticamente para a outra.
- Medir duração, nível, silêncio inicial/final e ausência de clipping.
- Simular chave ausente, HTTP 429, timeout, erro de API e WAV truncado; todos devem preservar o boletim anterior e acionar o fallback.
- Somente depois da revisão, habilitar a voz por configuração explícita, mantendo Edge TTS como padrão/fallback.

## 5. Privacidade, custo e operação

- A chave deve existir somente em variável de ambiente ou segredo privado; nunca no código, HTML, logs ou histórico de commits.
- A faixa gratuita da Gemini API está sujeita a quotas, elegibilidade e termos de dados. store=False não altera esses termos. Enviar apenas texto público e aprovado.
- Não presumir que o uso gratuito dispense cartão em toda conta ou região; confirmar na própria conta antes de qualquer teste real.
- Não ativar Google Cloud Billing nem serviço pago para esta integração.
- Nenhum arquivo musical deve ser incorporado por este adaptador. A seleção de música depende de licença comprovada para composição, fonograma e execução pública.

## 6. Bloqueios atuais

1. Chave GEMINI_API_KEY: ainda necessária para produzir uma amostra real. Sem ela, somente os testes simulados podem ser executados.
2. Avaliação auditiva: a variante Algenib do Gemini ainda precisa ser ouvida e aprovada separadamente da Chirp 3 HD.
3. Reconciliação da branch: a PR está divergente da main; integrar diretamente agora pode conflitar com o pipeline atual. Não foi feito merge nem atualização automática da branch.
4. Streaming e música: credenciais do servidor de transmissão e comprovação de licenças continuam pendentes.

Este documento registra o ponto de integração e os critérios de segurança; não declara a voz integrada nem a rádio em transmissão.
