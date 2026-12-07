# Detecção e revisão da estrutura do livro

## Objetivo

Após importar um TXT, o Editorial Engine identifica possíveis divisões do livro, persiste a estrutura no projeto e permite revisão antes da composição do PDF.

## Tipos reconhecidos

- `chapter`: capítulos numerados ou títulos com sinais estruturais fortes.
- `part`: partes do livro.
- `preface`, `afterword`, `introduction`, `dedication`, `epigraph` e `summary`: divisões pré-textuais ou editoriais reconhecidas por títulos explícitos.

O detector considera padrões como `CAPÍTULO I`, `Chapter 2`, `II — A infância`, `1. A chegada`, `PARTE I` e `PRIMEIRA PARTE`.

Títulos sem numeração, em caixa alta ou em caixa de título, são apenas sugestões de baixa confiança. Eles devem ser conferidos porque uma linha isolada também pode ser um título interno ou outro elemento do texto. Sugestões de baixa confiança não alteram o PDF até serem confirmadas ao salvar a revisão.

## Fluxo

1. A importação salva o texto original sem reescrevê-lo.
2. O detector encontra cabeçalhos e registra suas posições em caracteres.
3. As seções são persistidas na tabela `project_sections`, separada dos metadados bibliográficos.
4. A análise oferece acesso ao revisor, onde é possível renomear, reclassificar, reposicionar, adicionar ou remover seções.
5. A geração do PDF substitui os cabeçalhos originais pelos títulos editoriais revisados. Capítulos subsequentes começam em nova página.

## Dados persistidos

Cada seção guarda projeto, título, tipo, posição inicial/final, confiança, origem (automática/manual), estado de confirmação e número da linha. Os offsets são medidos em caracteres Python do texto original, não em bytes.

A substituição do TXT executa uma nova detecção e substitui o mapa estrutural anterior. A duplicação de um projeto copia também sua estrutura. A exclusão do projeto remove suas seções associadas.

## Revisão manual

A interface apresenta confiança alta ou indicação de revisão. O usuário pode:
- editar título e tipo;
- ajustar a posição inicial;
- remover uma identificação;
- adicionar uma seção informando o título, tipo e posição inicial em caracteres;
- reanalisar o TXT.

Reanalisar substitui a estrutura salva, inclusive alterações manuais. A interface pede confirmação antes dessa operação.

## Limitações deliberadas

- O detector é baseado em padrões e estrutura textual; não usa IA nem serviços externos.
- Títulos sem numeração que não estejam isolados em linhas próprias podem não ser detectados.
- Títulos em caixa alta são sugestões, não certeza editorial.
- O sumário automático com paginação real ainda é uma etapa posterior; a estrutura persistida será a fonte única para construí-lo.
