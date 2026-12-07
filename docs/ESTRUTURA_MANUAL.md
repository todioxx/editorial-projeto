# Cadastro manual da estrutura do livro

## Diretriz

A identificação editorial de capítulos e seções é feita integralmente por uma pessoa. O Editorial Engine não detecta cabeçalhos automaticamente, não classifica títulos, não atribui níveis de confiança e não cria sugestões de capítulos.

## Fluxo

1. O usuário importa o arquivo TXT.
2. O sistema guarda o texto original e calcula apenas estatísticas objetivas, como palavras, caracteres e parágrafos.
3. O mapa estrutural começa vazio.
4. O usuário abre o editor de estrutura e cadastra cada seção manualmente, informando título, tipo e posição inicial no texto.
5. O usuário salva o mapa. Apenas seções cadastradas e confirmadas manualmente são utilizadas na composição do PDF.

## Tipos de seção disponíveis

- `chapter`: capítulo.
- `part`: parte.
- `introduction`: introdução.
- `preface`: prefácio.
- `afterword`: posfácio.
- `dedication`: dedicatória.
- `epigraph`: epígrafe.
- `summary`: sumário.

## Dados persistidos

Cada seção guarda projeto, título, tipo, posição inicial/final, origem manual, estado de confirmação e número da linha. As posições são medidas em caracteres do texto original.

Ao substituir o TXT, o mapa anterior é apagado porque as posições deixam de ser confiáveis. A duplicação de um projeto copia o texto e o mapa manual. A exclusão remove também as seções associadas.

## Composição do PDF

O gerador consulta exclusivamente o mapa manual salvo. Um cabeçalho só recebe tratamento editorial de seção quando existe um registro correspondente confirmado. Nenhuma identificação automática é executada durante a importação, diagnóstico ou geração do PDF.

## Estatísticas

O diagnóstico pode exibir contagens de palavras, caracteres e parágrafos. Essas métricas não identificam capítulos, não interpretam o conteúdo e não alteram a estrutura editorial.
