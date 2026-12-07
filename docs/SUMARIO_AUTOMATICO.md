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

O sumário utiliza somente seções do tipo chapter que estejam confirmadas no mapa estrutural do projeto. Seções do tipo part também podem aparecer como divisões de nível superior. Nenhum capítulo é inferido ou inventado pelo gerador.

Se ainda não houver capítulos confirmados, a quarta folha continua sendo criada e apresenta uma mensagem discreta informando que não há capítulos cadastrados.

## Limite atual

O cadastro e a confirmação das seções continuam sendo feitos pelo mapa estrutural existente. A importação automática de capítulos a partir de um TXT marcado pelo futuro Formato Editorial Estruturado será uma etapa separada.
