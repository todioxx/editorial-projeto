# Formato Editorial Estruturado (FEE) — versão 1

## Finalidade

O FEE é um padrão de marcação em TXT para transferir a estrutura editorial identificada durante a extração e revisão de um livro para o Editorial Engine.

A regra central é: **as marcações descrevem a estrutura; não autorizam reescrever o conteúdo literário**.

O FEE v1 é um TXT UTF-8. As linhas de controle são removidas na importação. O texto literário e as linhas de títulos permanecem no arquivo de trabalho. As posições são calculadas sobre o texto já limpo, e as divisões são registradas no mapa estrutural do projeto.

## Sintaxe

O primeiro conteúdo não vazio do arquivo deve ser:

```text
[[FEE:VERSION:1]]
```

Cada marcação estrutural deve ocupar uma linha isolada. Para capítulos, [[FEE:CHAPTER]] identifica o cabeçalho (por exemplo, CAPÍTULO I). Quando houver um nome próprio separado, [[FEE:CHAPTER_TITLE]] deve ser colocado antes da linha desse nome. Linhas vazias entre marcador e conteúdo são permitidas.

```text
[[FEE:PART]]
PARTE I — TÍTULO DA PARTE

[[FEE:CHAPTER]]
CAPÍTULO I — TÍTULO DO CAPÍTULO

Texto integral do capítulo...

Também são aceitos títulos em duas linhas:

[[FEE:CHAPTER]]
CAPÍTULO II
[[FEE:CHAPTER_TITLE]]
O NOME REAL DO CAPÍTULO

Texto integral do capítulo...

Quando o capítulo não possuir nome próprio separado, não use CHAPTER_TITLE:

[[FEE:CHAPTER]]
CAPÍTULO III

O texto narrativo começa imediatamente aqui...

No sumário, o Editorial Engine apresenta o título explicitamente marcado em CHAPTER_TITLE. Se essa marcação não existir, apresenta o identificador do capítulo (por exemplo, "CAPÍTULO III"). Nunca presume que o primeiro parágrafo seja o título. O texto original permanece intacto.

[[FEE:SECTION_1]]
1.1 — Título da primeira subdivisão

Texto integral da subdivisão...

[[FEE:SECTION_2]]
1.1.1 — Título da subdivisão de segundo nível

[[FEE:SECTION_3]]
Título da subdivisão de terceiro nível
```

## Tipos permitidos

| Marcador | Tipo interno | Uso |
|---|---|---|
| `[[FEE:PART]]` | `part` | Parte, livro ou divisão maior |
| `[[FEE:CHAPTER]]` | `chapter` | Capítulo principal |
| `[[FEE:SECTION_1]]` | `section_1` | Subdivisão de primeiro nível |
| `[[FEE:SECTION_2]]` | `section_2` | Subdivisão de segundo nível |
| `[[FEE:SECTION_3]]` | `section_3` | Subdivisão de terceiro nível |
| `[[FEE:INTRODUCTION]]` | `introduction` | Introdução que integra a obra |
| `[[FEE:PREFACE]]` | `preface` | Prefácio que deve permanecer no texto |
| `[[FEE:AFTERWORD]]` | `afterword` | Posfácio que integra a obra |
| `[[FEE:DEDICATION]]` | `dedication` | Dedicatória que deve permanecer |
| `[[FEE:EPIGRAPH]]` | `epigraph` | Epígrafe que integra a obra |

## Regras obrigatórias

1. Não alterar, resumir, modernizar, corrigir novamente ou reescrever o texto durante a etapa de marcação estrutural.
2. Não excluir parágrafos, frases, notas, cartas, poemas, documentos ou diálogos que já tenham sido preservados na revisão.
3. Não inserir números romanos, números de capítulo ou títulos que não existam no original.
4. Não criar marcações por inferência quando a função de um título for incerta.
5. Cada marcador aplica-se à próxima linha não vazia. Essa linha deve conter o título ou cabeçalho original da divisão e permanece no texto.
6. Marcar apenas títulos de divisões reais. Não marcar frases em caixa alta, dedicatórias internas, epígrafes, nomes de personagens ou chamadas que não sejam divisões estruturais.
7. Usar `SECTION_1`, `SECTION_2` e `SECTION_3` somente quando a hierarquia estiver explícita no livro. Não criar níveis artificiais.
8. Preservar a ordem de aparição. O Editorial Engine calcula os números romanos dos capítulos pela ordem estrutural; não é necessário acrescentá-los.
9. Se um título ou limite estiver duvidoso, deixar sem marcador e registrar a dúvida no relatório.
10. O marcador `VERSION` deve aparecer uma única vez, no início do arquivo. Não inserir comentários ou explicações no corpo do TXT.

## Importação pelo Editorial Engine

Ao importar um TXT cujo primeiro conteúdo seja `[[FEE:VERSION:1]]`, o programa:

- reconhece o formato FEE v1;
- remove as linhas de controle FEE;
- identifica títulos próprios de capítulos por meio de `[[FEE:CHAPTER_TITLE]]`; sem essa marcação, usa o identificador do capítulo como título estrutural e nunca interpreta o primeiro parágrafo como nome do capítulo;
- quando o primeiro item estrutural for uma parte ou capítulo e o texto anterior contiver um cabeçalho isolado `SUMÁRIO`/`SUMARIO`, remove do texto de composição todo esse bloco inicial (título, autor e sumário original), mantendo o capítulo a partir de seu identificador; os dados bibliográficos devem estar preenchidos nos campos do projeto;
- preserva o restante do texto da obra;
- calcula offsets e números de linha;
- cria seções com origem `fee` e estado confirmado;
- disponibiliza capítulos, partes e subdivisões no mapa estrutural;
- alimenta o sumário com partes, capítulos e subdivisões;
- exibe o título explicitamente marcado no sumário e na abertura do capítulo; quando não houver título próprio, exibe o identificador do capítulo;
- calcula a página real de início de cada entrada durante a geração do PDF.

Um TXT sem o cabeçalho FEE continua seguindo o fluxo convencional e não recebe análise estrutural automática.

## Tratamento do cabeçalho e do sumário original

Se o TXT começar com título, autor e um sumário original sem marcações FEE, e o primeiro item marcado for uma parte ou capítulo, esse bloco inicial será excluído apenas do texto de composição importado. O arquivo TXT que o usuário mantém fora do programa não é modificado. O título e o autor devem ser informados nos campos bibliográficos do projeto. O comportamento é restrito a esse padrão para não remover dedicatórias, prefácios ou outras páginas iniciais que tenham sido marcadas como seções FEE.

## Limitações e segurança

- Marcadores sem título subsequente geram aviso e não criam uma seção fictícia.
- O programa não tenta adivinhar marcadores ausentes.
- Ao editar o texto de trabalho depois da importação, o mapa estrutural é limpo porque os offsets podem deixar de corresponder ao conteúdo.
- O FEE v1 não substitui a revisão humana do relatório de dúvidas.
