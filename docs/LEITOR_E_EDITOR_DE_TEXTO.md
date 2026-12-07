# Leitor e editor do texto — versão 0.5

## Princípio de preservação

O arquivo TXT importado é mantido no campo `source_text`. As alterações feitas no leitor do Editorial Engine são salvas separadamente em `edited_text`. Enquanto não existir uma cópia editada, o conteúdo de trabalho corresponde ao TXT original.

Substituir o arquivo TXT reinicia a cópia editada e invalida o mapa estrutural anterior.

## Leitor estrutural

A janela de estrutura apresenta o texto de trabalho em uma área de edição. Para cadastrar uma seção, o usuário posiciona o cursor na linha desejada e escolhe **Cadastrar linha selecionada**. O programa captura a posição inicial e o texto daquela linha como ponto de partida; o usuário ainda escolhe manualmente o tipo e confirma a inclusão.

Não há detecção automática de capítulos, títulos ou categorias.

## Salvamento e integridade

Salvar alterações no texto preserva o TXT original. Como mudanças podem deslocar os caracteres, o mapa estrutural anterior é limpo quando o conteúdo muda. O usuário recebe aviso antes dessa operação e pode cadastrar novamente as seções com as novas posições.

O diagnóstico, o mapa estrutural e o gerador de PDF utilizam o conteúdo de trabalho. A duplicação de projetos preserva tanto o original quanto a cópia editada.

## Limites desta etapa

Esta etapa inaugura a camada de conteúdo editável e torna o cadastro estrutural baseado em seleção, sem exigir que o usuário conte caracteres. A visualização de miniaturas, edição de blocos já diagramados, inserção/exclusão/reordenação de páginas e histórico de versões permanecem como próximas etapas do editor visual.
