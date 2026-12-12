# Privacidade na geração de locução — Rádio Sariema

## Configuração aplicada

O gerador `gerar_audio_gemini.py` envia cada pedido com `store=False` na API Interactions. Segundo a documentação do Google, isso impede que o objeto Interaction seja mantido no histórico de interações para continuidade de conversa ou consulta posterior.

Essa opção reduz a retenção do objeto da chamada, mas **não muda por si só os termos de tratamento de dados do plano gratuito**.

## Regra para o conteúdo enviado

A documentação de preços do Gemini informa que o conteúdo do nível gratuito pode ser usado para melhorar os produtos do Google. Por isso, a rotina deve receber somente textos:

- já publicados ou aprovados editorialmente;
- de caráter público;
- sem dados pessoais desnecessários;
- sem informações confidenciais, embargadas, privadas ou recebidas sob sigilo.

Não enviar rascunhos internos, mensagens de fontes, documentos de vítimas, dados de denunciantes ou informações de crianças.

## O que não é garantido

- `store=False` não equivale a uma garantia de que o conteúdo nunca será processado para melhoria do serviço.
- Não substitui a leitura dos termos e da política de dados aplicáveis à conta.
- Não transforma a faixa gratuita em serviço com disponibilidade garantida ou SLA.
- Não autoriza publicar ou transmitir automaticamente a locução sem revisão editorial.

## Referências oficiais

- Guia de TTS: https://ai.google.dev/gemini-api/docs/speech-generation
- Interactions API e retenção: https://ai.google.dev/gemini-api/docs/interactions
- Preços e tratamento de dados por nível: https://ai.google.dev/gemini-api/docs/pricing

Documento técnico de apoio. Revisar novamente antes de uso operacional, pois modelos, preços, quotas e políticas podem mudar.
