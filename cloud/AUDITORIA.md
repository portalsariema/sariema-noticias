# Auditoria e correções (30/11/2026)

| Achado | Correção |
|---|---|
| Matéria criada no painel não tinha os campos do portal; a exportação parava inteira | A API monta `corpo`, `data`, `editoria` e os outros campos; a exportação pula só o registro ruim |
| Editar mudava `conteudo.texto`, mas o portal lê `conteudo.corpo`: a edição nunca aparecia | O texto vira blocos em `corpo`; vídeos e campos das matérias antigas são mantidos |
| Ao editar, parágrafos eram unidos com `\n` literal | Conversão ida e volta, com teste |
| Agendada nunca era exportada | Entra quando chega a hora (horário de São Paulo) |
| Imagens ficavam só no Storage e o portal não as achava | A exportação baixa e grava nos formatos do portal |
| Migração sobrescrevia o que fosse editado na nuvem | Por padrão só acrescenta; `--atualizar` para sobrescrever |
| Migração e painel levavam `dominio` e `em_teste` | Ficam fora da nuvem |
| Nuvem vazia apagaria o portal na exportação | Para se vier menos da metade das matérias |
| Upload confiava no tipo declarado | Confere os bytes; o painel regrava a foto e tira localização e dados escondidos |
| Detalhes de erro do banco iam para a tela e para o log | Mensagem genérica |
| Qualquer e-mail igual ao do dono entrava, mesmo não confirmado | Exige e-mail confirmado; `ADMIN_USER_ID` opcional |
| Duas pessoas editando se sobrescreviam | Aviso de conflito |
| Biblioteca externa de CDN e chave guardada no navegador | Sem terceiros; a API entrega a chave pública; CSP restritiva; sessão some ao fechar a aba |
| Sem histórico, usuários, módulos, widgets, lixeira de anúncios | Incluídos, com papéis dono e redator |
| `ALLOWED_ORIGIN` ausente no Worker | Mensagem clara; pendente de configuração |

Testes: `node --test cloud/tests/worker.test.mjs` (20) e `python cloud/tests/test_exportar.py` (2, gera o portal inteiro sem publicar).
Ensaio na tela: `node cloud/tests/servidor_local.mjs` e http://localhost:8790.
