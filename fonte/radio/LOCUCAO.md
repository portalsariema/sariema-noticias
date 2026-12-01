# Rádio Sariema — padrão de locução e jornalismo

## Identidade sonora

A Rádio Sariema combina música brasileira com informação jornalística. A locução deve ter presença de rádio profissional, ritmo ágil e clareza, inspirada na linguagem de rádios jornalísticas de grande audiência — sem imitar a voz, os bordões, as vinhetas ou a identidade exclusiva de outra emissora.

### Perfil vocal desejado

- Voz adulta masculina, médio-grave a grave, encorpada e natural.
- Timbre firme, acolhedor e seguro; autoridade sem soar agressivo.
- Dicção precisa, pronúncia brasileira natural e boa articulação de nomes próprios.
- Ritmo dinâmico, com pausas para compreensão; sem leitura corrida ou teatral.
- Energia de rádio ao vivo, mas sem sensacionalismo, gritos ou dramatização.
- Evitar voz sintética metálica, excessivamente grave, caricata ou com entonação artificial.

A voz definitiva deve ser escolhida por audição e teste com textos reais. A descrição acima é direção de produção, não uma afirmação de que já exista uma voz licenciada ou contratada.

## Opções gratuitas para avaliação

### 1. Tiny Voca PT-BR — candidato para operação local

- Demonstração no navegador: https://huggingface.co/spaces/semfence/tiny-voca-ptbr-demo
- Tem uma voz sintética masculina (M_sm4) e uma feminina (F_s4).
- Roda no próprio navegador; o texto digitado na demonstração não sai do aparelho.
- Pesos sob CC BY 4.0, com crédito obrigatório a SemFence (Gustavo Toledo); código Apache-2.0.
- Limitações declaradas: modelo pequeno, sem fala em fluxo, sem sotaques regionais modelados e sem avaliação auditiva humana publicada.

**Uso recomendado:** primeiro teste gratuito e candidato para integração local/servidor próprio, após avaliação auditiva da naturalidade. Não presumir qualidade de locutor profissional sem ouvir.

### 2. TTSMaker — candidato para audição manual

- Página: https://ttsmaker.com/br
- Oferece conversão gratuita e informa que o áudio gerado pode ser usado comercialmente conforme seus termos.
- É útil para experimentar diferentes vozes sem instalar software.
- Atenção: as condições podem variar entre vozes locais/de navegador e vozes em nuvem; verificar a licença específica da voz escolhida. Não automatizar consultas ou geração em lote sem autorização expressa do serviço.

**Uso recomendado:** comparar timbres manualmente, não assumir que é uma API gratuita de produção 24/7.

### 3. Google Cloud Text-to-Speech — opção com franquia gratuita

- Lista de vozes: https://cloud.google.com/text-to-speech/docs/list-voices-and-types?hl=pt-BR
- Há vozes masculinas pt-BR, incluindo Chirp 3 HD (Charon, Enceladus, Fenrir, Iapetus, Orus, Puck e Rasalgethi) e WaveNet-B/E.
- A página de preços informa limites mensais gratuitos para algumas categorias, sujeitos às regras e à configuração da conta; recursos associados podem gerar cobrança.

**Uso recomendado:** teste de qualidade e possível produção controlada, somente com alerta de orçamento e faturamento revisado.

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

Este documento define o padrão editorial e vocal desejado e registra opções para avaliação. A voz ainda não foi aprovada por audição conjunta. A geração automática de áudio, a montagem dos boletins, a programação horária e a transmissão contínua ainda precisam ser implementadas e testadas antes de serem anunciadas como disponíveis.
