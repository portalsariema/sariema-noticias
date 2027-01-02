# Privacidade na geração de locução — Rádio Sariema

## Configuração aplicada

O gerador `gerar_audio_gemini.py` envia os pedidos pela Gemini Developer API / API Interactions (`v1beta`) com `store=False`. Essa opção seleciona o modo sem estado: a interação não fica disponível como histórico de conversa no servidor para continuação posterior via `previous_interaction_id`.

Isso **não muda por si só os termos de tratamento de dados do nível gratuito**. A tabela oficial da Gemini Developer API informa que o conteúdo do Free Tier pode ser usado para melhorar os produtos do Google.

Na consulta de 01/01/2027, a tabela Standard da Gemini Developer API lista entrada e saída do `gemini-3.8-flash-tts` como gratuitas no Free Tier. Desde 01/01/2027, a modalidade paga Standard custa US$ 1,00 por 1 milhão de tokens de texto e US$ 18,00 por 1 milhão de tokens de áudio. A página separada do Google Cloud Text-to-Speech informa que Gemini 3.8 TTS não tem franquia gratuita nesse produto e exige faturamento ativo; essa não é a rota usada pelo gerador desta branch. A elegibilidade e a disponibilidade sem cartão da conta Sariema continuam sem verificação.

## Proteção contra uso pago acidental

A chave da API não informa ao código, de forma confiável, se o projeto está no Free Tier ou em uma modalidade paga. Por isso, todas as rotas de síntese exigem a variável `RADIO_GEMINI_FREE_TIER_CONFIRMED=1`. Ela deve ser configurada somente depois de verificar, no Google AI Studio, que o projeto associado à `GEMINI_API_KEY` está no Free Tier e sem faturamento ativo. Essa variável é uma confirmação operacional do responsável, não uma verificação automática feita pelo programa.

Sem a confirmação:

- `gerar_audio_gemini.py` encerra com código 3 antes de importar o SDK ou chamar a API;
- `criar_cliente_gemini()` bloqueia antes de importar o SDK;
- `generate_audio()` e `generate_dialogue_audio()` bloqueiam antes de `interactions.create()`, inclusive quando recebem um cliente injetado;
- `jornal_algenib_ou_edge()` repete a confirmação antes de usar um cliente já criado ou chamar um sintetizador injetado; um cliente pré-criado não contorna a barreira. Sem confirmação, a ponte usa o jornal Edge original sem executar a síntese.

A proteção não ativa faturamento, não cria projetos e não altera a conta Google. Não defina a variável apenas para contornar o bloqueio.

## Regra para o conteúdo enviado

A rotina deve receber somente textos:

- já publicados ou aprovados editorialmente;
- de caráter público;
- sem dados pessoais desnecessários;
- sem informações confidenciais, embargadas, privadas ou recebidas sob sigilo.

Não enviar rascunhos internos, mensagens de fontes, documentos de vítimas, dados de denunciantes ou informações de crianças.

## O que não é garantido

- `store=False` não equivale a uma garantia de que o conteúdo nunca será processado para melhoria do serviço; ele controla o estado de conversa da API, não a política de dados do plano.
- `store=False` não altera as condições de retenção, treinamento ou tratamento de dados aplicáveis ao plano/conta.
- A faixa gratuita não oferece SLA e está sujeita a quotas, elegibilidade e disponibilidade da conta.
- O timeout local de 120 segundos limita a espera do cliente pela chamada Interactions; não é uma garantia de cancelamento do processamento remoto.
- O gerador CLI registra apenas a classe da exceção do SDK, evitando incluir o texto completo da resposta de erro nos logs.
- Não habilitar faturamento ou migrar para modalidade paga para contornar bloqueios.
- A locução gerada exige revisão editorial e aprovação auditiva antes de qualquer publicação ou transmissão.
- A validação do WAV rejeita somente silêncio digital integral; não detecta silêncio parcial, fala truncada nem divergência entre roteiro e áudio.

## Separação entre APIs Google

Esta rotina usa a Gemini Developer API, com chave do Google AI Studio e API Interactions. A documentação do Gemini Enterprise/Vertex AI apresenta uma rota GenerateContent separada, autenticada por projeto e localização. Não misturar os contratos nem as credenciais.

## Referências oficiais

- Gemini API TTS e Interactions: https://ai.google.dev/gemini-api/docs/speech-generation
- Preços e tratamento de dados por nível: https://ai.google.dev/gemini-api/docs/pricing
- Gemini Enterprise / Vertex AI: https://docs.cloud.google.com/gemini/platform/models/gemini/3-8-flash-tts

Documento técnico de apoio. Revisar novamente antes de uso operacional, pois modelos, preços, quotas e políticas podem mudar.
