# Sariema Notícias

Projeto do portal Sariema Notícias.

## Estrutura
- `fonte/`: CSS, JavaScript, fontes e recursos do site e painel.
- `publico/`: versão estática gerada do portal.
- `dados/`: dados geográficos e conteúdo público utilizado pelo gerador.
- `gerar.py`: gera as páginas estáticas em `publico/`.
- `painel.py`: painel administrativo local.
- `robo.py`, `redator.py`, `robo_diario.py`: coleta e automação editorial.

## Requisitos
- Python 3.10 ou superior.
- Pillow (`pip install Pillow`) para recursos de imagem.
- Anthropic SDK (`pip install anthropic`) somente para os recursos de redação com IA.

## Executar localmente
1. Instale as dependências necessárias.
2. Execute `python gerar.py` para reconstruir o site.
3. Execute `python painel.py` para abrir o painel local.

O painel foi desenvolvido para uso local e não deve ser exposto diretamente à internet.

## Segredos e dados locais
Chaves de API e tokens devem ser configurados por variáveis de ambiente ou em arquivo `.env` local, nunca enviados ao GitHub. O arquivo de autenticação local, históricos e pautas internas foram omitidos desta cópia pública.
