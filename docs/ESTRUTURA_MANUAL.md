# Mapa estrutural do livro

O Editorial Engine aceita duas formas de preencher o mapa estrutural:

1. **Importação FEE:** o TXT contém marcações explícitas no Formato Editorial Estruturado. O programa converte essas marcações em seções confirmadas.
2. **Cadastro manual:** arquivos TXT comuns continuam sem detecção automática. O usuário cadastra cada seção, título e posição.

## Fluxo FEE

1. A outra IA revisa o livro em uma etapa anterior e preserva integralmente o texto.
2. Em uma etapa separada, insere somente as linhas de controle FEE v1.
3. O usuário importa o TXT estruturado normalmente.
4. O importador remove as linhas de controle, mantém o conteúdo e cria o mapa estrutural com origem `fee`.
5. O usuário pode conferir e corrigir as seções no editor de estrutura.
6. As seções confirmadas alimentam a composição do PDF e o sumário automático.

A especificação completa está em [FORMATO_EDITORIAL_ESTRUTURADO_FEE_V1.md](FORMATO_EDITORIAL_ESTRUTURADO_FEE_V1.md), e o prompt para a IA externa em [PROMPT_ESTRUTURACAO_FEE.md](PROMPT_ESTRUTURACAO_FEE.md).

## Fluxo manual

1. O usuário importa um TXT comum.
2. O sistema guarda o texto e calcula estatísticas objetivas.
3. O mapa estrutural começa vazio.
4. O usuário cadastra seções no editor, informando título, tipo e posição inicial no texto.
5. Somente seções salvas e confirmadas entram na composição do PDF.

## Tipos de seção

- `part`: parte ou divisão maior.
- `chapter`: capítulo.
- `section_1`, `section_2`, `section_3`: subdivisões hierárquicas.
- `introduction`: introdução.
- `preface`: prefácio.
- `afterword`: posfácio.
- `dedication`: dedicatória.
- `epigraph`: epígrafe.
- `summary`: sumário existente no texto-fonte.

## Dados persistidos

Cada seção guarda projeto, título, tipo, posição inicial/final, confiança, origem, confirmação e número da linha. As posições são medidas em caracteres do texto limpo importado.

Ao substituir o TXT, o mapa anterior é substituído. Ao editar o texto de trabalho, o mapa é limpo porque os offsets podem deixar de corresponder ao conteúdo.

## Composição do PDF

O gerador consulta exclusivamente as seções confirmadas. Partes, capítulos e subdivisões podem alimentar a folha de sumário. A numeração romana dos capítulos e os números de página são gerados pelo motor de PDF. Nenhuma divisão ausente é inferida.
