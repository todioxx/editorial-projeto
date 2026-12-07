# Sumário automático

A quarta folha do PDF é reservada ao **SUMÁRIO**. A página mantém o título centralizado na parte superior e apresenta as entradas em sequência vertical: número romano à esquerda, título do capítulo e número da página à direita.

## Paginação automática

- O sumário começa sempre na página física 4.
- Quando as entradas não couberem, o ReportLab continua o sumário em páginas adicionais.
- Todas as páginas adicionais repetem o título e preservam a mesma tipografia e espaçamento.
- O texto principal começa depois da última página do sumário.
- O número de página exibido em cada entrada é calculado durante a composição do PDF, depois que o motor conhece a posição real do capítulo.
- A numeração romana identifica a sequência dos capítulos; não substitui a numeração das páginas.

## Fonte dos dados

O sumário utiliza somente seções confirmadas no mapa estrutural do projeto. Elas podem ser cadastradas manualmente ou importadas por marcações explícitas do Formato Editorial Estruturado (FEE v1). Partes aparecem como divisões de nível superior, capítulos recebem numeração romana e subdivisões ocupam níveis hierárquicos recuados. Nenhum capítulo é inferido ou inventado pelo gerador.

Se ainda não houver capítulos confirmados, a quarta folha continua sendo criada e apresenta uma mensagem discreta informando que não há capítulos cadastrados.

## Limite atual

O cadastro e a confirmação das seções continuam sendo feitos pelo mapa estrutural existente. A importação automática de capítulos a partir de um TXT marcado pelo futuro Formato Editorial Estruturado será uma etapa separada.


Para importar a estrutura diretamente de um TXT, consulte [a especificação FEE v1](FORMATO_EDITORIAL_ESTRUTURADO_FEE_V1.md) e o [prompt de estruturação](PROMPT_ESTRUTURACAO_FEE.md).
