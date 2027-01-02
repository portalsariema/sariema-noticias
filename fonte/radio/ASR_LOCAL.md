# Reconhecimento de fala local — Rádio Sariema

## Objetivo

Este utilitário gera uma transcrição preliminar de uma amostra de locução para alimentar o comparador de roteiro. Ele não aprova o áudio, não altera o pipeline da rádio e não envia gravações a serviços externos.

A implementação usa Faster-Whisper com um modelo CTranslate2 já armazenado no computador. A pasta do modelo é obrigatória; nomes como "base" ou "small" não são aceitos, para evitar download implícito.

## Instalação opcional

A dependência não foi adicionada a fonte/radio/requirements.txt e não é instalada pelo GitHub Actions:

\`\`\`bash
python -m pip install faster-whisper
\`\`\`

Antes de usar, obtenha e prepare um modelo CTranslate2 por um procedimento separado, verifique a licença e os termos de uso dos pesos e copie a pasta completa para o computador. Não coloque modelos grandes no Git.

A pasta local precisa conter arquivos não vazios:

- config.json
- model.bin
- tokenizer.json
- preprocessor_config.json

Exigir os arquivos do tokenizer evita o fallback de Faster-Whisper para baixar assets de tokenizer. O programa também passa local_files_only=True, usa uma pasta local validada e não oferece opção para buscar modelos na rede.

## Uso

\`\`\`bash
python fonte/radio/transcrever_local.py \\
  --audio teste-algenib.wav \\
  --modelo-local ./modelos/faster-whisper-base \\
  --saida transcricao-reconhecida.txt
\`\`\`

A execução usa CPU, quantização int8, quatro threads e idioma português por padrão. Para imprimir no terminal, omita --saida. É possível ajustar CPU e busca:

\`\`\`bash
python fonte/radio/transcrever_local.py \\
  --audio teste-algenib.wav \\
  --modelo-local ./modelos/faster-whisper-base \\
  --threads 4 \\
  --beam-size 5
\`\`\`

Depois compare com o roteiro aprovado:

\`\`\`bash
python fonte/radio/validar_transcricao.py \\
  --roteiro roteiro-aprovado.txt \\
  --transcricao transcricao-reconhecida.txt
\`\`\`

## Limites de segurança e qualidade

- O utilitário não baixa pesos, não usa API, não precisa de chave e não faz chamadas de rede.
- A dependência Faster-Whisper é opcional; a suíte padrão não precisa instalá-la.
- Os pesos do modelo não são incluídos no repositório. A licença do código e a licença/condições do modelo são questões separadas; verificar ambas antes do uso.
- ASR pode omitir nomes próprios, siglas, números, sotaques regionais e palavras curtas. Uma transcrição coincidente não comprova fidelidade acústica.
- O resultado é apenas uma ferramenta de triagem. Ouvir a amostra inteira e comparar com o roteiro continua obrigatório.
- Nenhum áudio deve ser publicado, transmitido ou inserido na programação com base apenas no resultado do ASR.

## Referência técnica

A interface usada é faster_whisper.WhisperModel, com device="cpu", compute_type="int8" e local_files_only=True. A documentação do projeto descreve o carregamento de diretório CTranslate2 local e a transcrição por segmentos gerados sob demanda:

- https://github.com/SYSTRAN/faster-whisper
- https://github.com/SYSTRAN/faster-whisper/blob/master/faster_whisper/transcribe.py
