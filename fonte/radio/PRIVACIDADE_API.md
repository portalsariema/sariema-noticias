# Privacidade na geração de locução — Rádio Sariema

## Endpoint utilizado

O gerador `gerar_audio_gemini.py` usa a Gemini Developer API pela **GenerateContent API (`v1beta`)**, no modelo `gemini-3.8-flash-tts`. A documentação do modelo lista GenerateContent como compatível e a API Interactions como não compatível.

Esta chamada não usa o parâmetro `store=False`: esse parâmetro pertence ao contrato da API Interactions e não deve ser apresentado como proteção desta integração.

## Regra para o conteúdo enviado

A tabela oficial de preços informa que, na faixa gratuita, o conteúdo pode ser usado para melhorar os produtos do Google. Por isso, a rotina deve receber somente textos:

- já publicados ou aprovados editorialmente;
- de caráter público;
- sem dados pessoais desnecessários;
- sem informações confidenciais, embargadas, privadas ou recebidas sob sigilo.

Não enviar rascunhos internos, mensagens de fontes, documentos de vítimas, dados de denunciantes ou informações de crianças.

## O que não é garantido

- A validação local do WAV não altera os termos de tratamento de dados do plano utilizado.
- A faixa gratuita e seus limites dependem da elegibilidade, região, quotas e regras vigentes da conta.
- A indicação de preço gratuito na tabela não garante que toda conta tenha acesso irrestrito, nem oferece SLA.
- Não habilitar faturamento ou migrar para modalidade paga para contornar bloqueios de acesso.
- A locução gerada exige revisão editorial e aprovação auditiva antes de qualquer publicação ou transmissão.

## Referências oficiais

- Modelo TTS e APIs compatíveis: https://docs.cloud.google.com/gemini/platform/models/gemini/3-8-flash-tts
- Guia de TTS: https://docs.cloud.google.com/gemini/platform/models/text-to-speech
- Preços e tratamento de dados por nível: https://ai.google.dev/gemini-api/docs/pricing

Documento técnico de apoio. Revisar novamente antes de uso operacional, pois modelos, preços, quotas e políticas podem mudar.
