# Rádio Sariema — padrão de locução e jornalismo

## Identidade sonora

A Rádio Sariema combina música brasileira com informação jornalística. A locução deve ter presença de rádio profissional, ritmo ágil e clareza, inspirada na linguagem de rádios jornalísticas de grande audiência — sem imitar a voz, os bordões, as vinhetas ou a identidade exclusiva de outra emissora.

### Voz de referência escolhida

- **Google Cloud Text-to-Speech — pt-BR-Chirp3-HD-Algenib**
- Voz masculina, categoria Premium / Chirp 3 HD.
- **Seleção auditiva:** aprovada pelo responsável pelo projeto como referência sonora da Rádio Sariema.
- Direção desejada: voz masculina adulta, firme, natural, com presença e credibilidade; dicção clara, ritmo dinâmico e pausas bem colocadas.
- Antes de automatizar a produção, confirmar preço por caracteres, franquia aplicável e eventuais cobranças da conta Google Cloud. Não presumir que a voz Premium/Chirp 3 HD esteja incluída na faixa gratuita.

Esta é a voz de referência aprovada para os próximos testes. A integração técnica, os custos e a qualidade em textos jornalísticos longos ainda precisam ser validados antes de produção contínua.

### Perfil vocal desejado

- Voz adulta masculina, médio-grave a grave, encorpada e natural.
- Timbre firme, acolhedor e seguro; autoridade sem soar agressivo.
- Dicção precisa, pronúncia brasileira natural e boa articulação de nomes próprios.
- Ritmo dinâmico, com pausas para compreensão; sem leitura corrida ou teatral.
- Energia de rádio ao vivo, mas sem sensacionalismo, gritos ou dramatização.
- Evitar voz sintética metálica, excessivamente grave, caricata ou com entonação artificial.

## Opções gratuitas para avaliação

### 1. Tiny Voca PT-BR — descartado

Esta alternativa foi avaliada e rejeitada pelo responsável pelo projeto. Não considerar para a operação, não integrar ao pipeline e não voltar a sugeri-la como substituta da voz Algenib.

### 2. TTSMaker — candidato para audição manual

- Página: https://ttsmaker.com/br
- Oferece conversão gratuita e informa que o áudio gerado pode ser usado comercialmente conforme seus termos.
- É útil para experimentar diferentes vozes sem instalar software.
- Atenção: as condições podem variar entre vozes locais/de navegador e vozes em nuvem; verificar a licença específica da voz escolhida. Não automatizar consultas ou geração em lote sem autorização expressa do serviço.

**Uso recomendado:** comparar timbres manualmente, não assumir que é uma API gratuita de produção 24/7.

### 3. Google Cloud Text-to-Speech — voz escolhida, custos a validar

- Lista de vozes: https://cloud.google.com/text-to-speech/docs/list-voices-and-types?hl=pt-BR
- Voz selecionada: **pt-BR-Chirp3-HD-Algenib (masculina)**.
- A categoria Premium / Chirp 3 HD pode ter preço diferente das vozes Standard ou WaveNet. Conferir a tabela de preços vigente e a franquia específica antes de ativar geração automática.
- Configurar alertas de orçamento e limites de uso para evitar cobranças inesperadas.

**Uso recomendado:** manter Algenib como padrão sonoro aprovado e validar o custo real com um teste controlado antes da integração em produção.

### 4. ElevenLabs — referência de qualidade, não opção gratuita para a rádio

- Plano gratuito limitado; não autoriza uso comercial.
- Pode servir para comparação pessoal, mas não deve ser escolhido para boletins transmitidos comercialmente sem licença adequada.

## Teste padronizado de audição

Usar exatamente o mesmo texto em cada voz. Avaliar: peso e naturalidade do timbre, dicção, ritmo, pausas, pronúncia de nomes e números, e fadiga auditiva após repetição.

### Texto de teste

“Está no ar o Sariema Informa. Informação com responsabilidade, direto da nossa região para você.

Uma ocorrência registrada no Alto Paranaíba mobilizou equipes de atendimento nesta manhã. As circunstâncias estão sendo apuradas pelas autoridades. Nossa equipe acompanha o caso e vai atualizar as informações assim que houver confirmação oficial.

Você acompanha os principais fatos da região, do Brasil e do mundo, com credibilidade e responsabilidade. Sariema Notícias. Informação que aproxima você da notícia.”

## Formato dos boletins

### Chamada curta — 15 a 25 segundos
Vinheta curta, manchete principal e identificação da fonte. Usar apenas quando houver informação confirmada e relevante.

### Giro de notícias — 60 a 90 segundos
Abertura, duas ou três notícias curtas, contexto essencial e encerramento. Priorizar notícias regionais do Sariema Notícias e completar com assuntos nacionais quando houver fonte confiável.

### Edição principal — 3 a 5 minutos
Apresentação, destaques, desenvolvimento das notícias, serviço ao ouvinte e fechamento. Não preencher tempo com repetição ou informação sem relevância.

## Estrutura obrigatória de cada notícia lida

1. **O que aconteceu:** fato principal, sem suspense artificial.
2. **Onde e quando:** local e data/hora, quando confirmados.
3. **Quem está envolvido:** nomes e cargos somente quando publicados e relevantes.
4. **Contexto:** o que ajuda o ouvinte a entender o fato.
5. **Situação e próximos passos:** o que está confirmado e o que ainda está em apuração.
6. **Fonte:** identificar o Sariema Notícias e, quando aplicável, a fonte primária ou autoridade consultada.

Não transformar suspeita em certeza, acusação em culpa, estimativa em número oficial ou informação antiga em notícia atual. Diferenciar claramente fato confirmado, declaração de uma parte e informação ainda não confirmada. Em acidentes, crimes e saúde, preservar vítimas e evitar detalhes gráficos ou identificação indevida.

## Exemplo de abertura

“Está no ar o Sariema Informa. Informação com responsabilidade, direto da nossa região para você. Confira agora os principais destaques do Sariema Notícias.”

## Exemplo de passagem para música

“Essas foram as principais informações deste boletim. Acompanhe as atualizações em Sariema Notícias. E agora, música brasileira na programação da Rádio Sariema.”

## Identidade de vinhetas

- Assinatura sonora original baseada no canto da seriema, com gravação de origem autorizada.
- Nome da emissora pronunciado com clareza: “Rádio Sariema”.
- Vinhetas curtas e limpas; não competir com a fala.
- Versões de abertura, passagem, identificação horária e encerramento.
- Edições sazonais, como Natal, sem alterar a assinatura principal.

## Princípios editoriais e automação

- Usar notícias publicadas e aprovadas no portal; não ler rascunhos, conteúdo pendente ou material removido.
- Guardar título, URL, horário de publicação/atualização e fonte de cada texto lido.
- Conferir a atualidade antes de gerar a locução.
- Não inventar declarações, números, aspas ou contexto.
- Se a fonte estiver indisponível ou houver conflito de informações, não automatizar a leitura: encaminhar para revisão humana.
- Identificar boletins gravados como boletins; não fingir que são entradas ao vivo.
- Ter revisão editorial antes de colocar no ar, especialmente para notícias sensíveis.

## Grade-base sugerida

- Música brasileira como conteúdo predominante.
- Boletins rápidos em intervalos regulares, após checagem de notícias novas.
- Edição principal em horários de maior audiência, com duração controlada.
- Faixas instrumentais e vinhetas discretas nas transições.
- Repetir um boletim somente enquanto as informações permanecerem atuais; retirar ou atualizar conteúdo superado.

## Estado atual

A voz **pt-BR-Chirp3-HD-Algenib** foi aprovada auditivamente como referência pelo responsável pelo projeto. A integração com Google Cloud, a confirmação dos custos, a geração automática dos boletins, a montagem da programação horária e a transmissão contínua ainda precisam ser implementadas e testadas antes de serem anunciadas como disponíveis.


### Gemini API / AI Studio — rota alternativa em faixa gratuita

- Modelo: `gemini-3.8-flash-tts`.
- Voz masculina predefinida: `Algenib`.
- O nível gratuito da Gemini Developer API lista entrada e saída TTS sem custo, sujeito a limites de uso e disponibilidade. Isso não é a mesma coisa que a API Cloud Text-to-Speech e não requer necessariamente ativar faturamento Cloud; a disponibilidade de chave gratuita deve ser confirmada na conta.
- **Atenção:** Algenib no Gemini é uma voz predefinida do Gemini, não a mesma implementação `pt-BR-Chirp3-HD-Algenib` do Cloud TTS. Manter a aprovação sonora pendente até ouvir uma amostra.
- A política do nível gratuito permite que o Google use conteúdo enviado para melhoria dos produtos. Usar somente notícias públicas aprovadas; nunca enviar dados pessoais, confidenciais ou embargados.
- Script: `fonte/radio/gerar_audio_gemini.py`. Usa a Gemini Developer API pela API Interactions (`v1beta`) com `GEMINI_API_KEY`; não grava a chave no repositório e valida o WAV retornado antes de salvá-lo. Antes de qualquer síntese, exige `RADIO_GEMINI_FREE_TIER_CONFIRMED=1`, que só deve ser definida após conferir que o projeto da chave está no Free Tier e sem faturamento ativo. A conta não é verificada automaticamente. A documentação do Gemini Enterprise/Vertex AI descreve outra rota GenerateContent, com projeto/localização, que não deve ser misturada com a chave AI Studio.
- Testes locais sem chave: `python -m unittest discover -s fonte/radio -p 'test_*.py' -v`.
- Documentação oficial: https://ai.google.dev/gemini-api/docs/speech-generation e https://ai.google.dev/gemini-api/docs/pricing.

## Alternância experimental no Gemini TTS — 23/12/2026

**Algenib continua sendo a única voz predefinida da integração.** O papel `VOZ` usa Algenib. O papel `VOZ2` não recebe uma voz automática: a segunda voz só pode ser selecionada por parâmetro explícito ou pela variável privada `RADIO_GEMINI_VOICE_2`.

Kore permanece apenas uma candidata de teste, não uma escolha aprovada. Sem uma segunda voz configurada, se o roteiro exigir `VOZ2`, o jornal inteiro retorna ao Edge TTS antes de criar o cliente Gemini ou consumir quota. Isso evita misturar Algenib e Edge no mesmo jornal e impede ativar uma voz ainda não avaliada.

Não gravar `RADIO_GEMINI_VOICE_2` em arquivos de configuração versionados. A seleção de uma segunda voz depende de amostra real e aprovação auditiva. Edge TTS continua padrão e a integração Algenib continua desativada no pipeline principal.

A documentação do Gemini TTS permite solicitações single-speaker e multi-speaker com metadados de locutor e estilo por turno. O formato correto da requisição não garante, por si só, identidade vocal estável nem transcrição exata; ver também `RISCO_TTS.md`.
