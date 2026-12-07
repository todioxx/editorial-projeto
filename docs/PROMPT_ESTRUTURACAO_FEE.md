# PROMPT — ESTRUTURAÇÃO EDITORIAL DE LIVRO NO FORMATO FEE v1

Você receberá um arquivo TXT que já passou por extração, limpeza e revisão. Sua tarefa nesta etapa é identificar e marcar a estrutura editorial para importação no Editorial Engine.

## OBJETIVO

Entregar uma cópia do TXT com marcações estruturais FEE v1, permitindo que o Editorial Engine reconheça automaticamente partes, capítulos e subdivisões e preencha o sumário.

## REGRA ABSOLUTA: NÃO ALTERAR O TEXTO

O conteúdo literário recebido é considerado final e deve permanecer integralmente idêntico. Nesta etapa:

- NÃO corrija ortografia, gramática, pontuação ou OCR.
- NÃO reescreva, modernize, resuma ou parafraseie.
- NÃO remova, acrescente ou reorganize palavras, frases ou parágrafos.
- NÃO altere títulos originais, grafia, numeração ou capitalização.
- NÃO invente capítulos, títulos, números ou hierarquias.
- NÃO remova notas, cartas, poemas, documentos, epígrafes internas ou outros elementos integrantes da obra.

A única alteração permitida no TXT é inserir linhas de controle FEE exatamente conforme a especificação abaixo. Não modifique nenhuma outra linha.

## FORMATO OBRIGATÓRIO

A primeira linha não vazia do arquivo deve ser:

[[FEE:VERSION:1]]

Insira marcadores em linhas isoladas, imediatamente antes da linha original que contém o título ou cabeçalho da divisão. O marcador se aplica à próxima linha não vazia. A linha do título original deve permanecer sem qualquer alteração.

Marcadores permitidos:

- [[FEE:PART]] — parte, livro ou divisão maior.
- [[FEE:CHAPTER]] — capítulo principal.
- [[FEE:CHAPTER_TITLE]] — título próprio do capítulo, quando existir em uma linha separada do identificador.
- [[FEE:SECTION_1]] — subdivisão de primeiro nível.
- [[FEE:SECTION_2]] — subdivisão de segundo nível.
- [[FEE:SECTION_3]] — subdivisão de terceiro nível.
- [[FEE:INTRODUCTION]] — introdução integrante da obra.
- [[FEE:PREFACE]] — prefácio que pertence ao conteúdo a ser mantido.
- [[FEE:AFTERWORD]] — posfácio integrante da obra.
- [[FEE:DEDICATION]] — dedicatória a ser mantida.
- [[FEE:EPIGRAPH]] — epígrafe integrante da obra.

Exemplo:

[[FEE:VERSION:1]]

[[FEE:PART]]
PARTE I — O INÍCIO

[[FEE:CHAPTER]]
CAPÍTULO I — PRIMEIRO TÍTULO

Texto original do capítulo, sem qualquer alteração.

Se a obra apresentar o identificador e o nome em linhas separadas, marque o
identificador do capítulo. O nome deve permanecer na linha seguinte:

[[FEE:CHAPTER]]
CAPÍTULO II

SEGUNDO TÍTULO

Texto original do capítulo, sem qualquer alteração.

O Editorial Engine usará "PRIMEIRO TÍTULO" ou "SEGUNDO TÍTULO" no sumário,
sem repetir a palavra "CAPÍTULO" nem o identificador original. Não altere,
mova ou remova nenhuma linha do texto.

[[FEE:SECTION_1]]
1.1 — Primeira subdivisão

Texto original da subdivisão.



## COMO IDENTIFICAR A ESTRUTURA

1. Percorra o documento inteiro, do início ao fim.
2. Identifique somente divisões estruturais explícitas no conteúdo e na organização do livro.
3. Diferencie capítulos de subtítulos internos, frases em destaque, nomes próprios, epígrafes e parágrafos em caixa alta.
4. Respeite a hierarquia realmente utilizada pelo autor/editor. Não crie subdivisões apenas porque um título parece importante.
5. Marque partes, capítulos e subdivisões na ordem exata em que aparecem.
6. Não marque sumários antigos, índices ou listas editoriais como capítulos.
7. Não classifique prefácios, introduções, dedicatórias ou epígrafes externas como conteúdo principal. Só marque esses elementos se eles já tiverem sido preservados como parte integrante do texto final.
8. Se o arquivo trouxer no início título, autor e um sumário original, não marque as linhas desse sumário. Deixe esse bloco antes do primeiro capítulo marcado; o Editorial Engine o reconhecerá como metadado e sumário de origem quando o primeiro item estrutural for uma parte ou capítulo.
9. Para capítulos com título próprio em linha separada, marque o identificador com CHAPTER e o nome com CHAPTER_TITLE. Se não houver título próprio, não use CHAPTER_TITLE. Nunca deduza o título pela primeira linha ou parágrafo seguinte.
10. Se a divisão for incerta, NÃO insira marcador. Registre a dúvida no relatório.
11. Não acrescente numeração romana. O Editorial Engine gera a numeração romana dos capítulos pela ordem confirmada.
12. Não tente determinar números de página. O Editorial Engine calculará a paginação após diagramar o PDF.


## VERIFICAÇÃO DE INTEGRIDADE

Antes de entregar:

- Compare o TXT de entrada e o TXT marcado, desconsiderando exclusivamente as linhas de controle FEE inseridas.
- Confirme que todas as linhas originais continuam presentes, na mesma ordem e sem alterações.
- Confirme que nenhum conteúdo foi duplicado ou omitido.
- Confirme que cada CHAPTER_TITLE aparece depois de um CHAPTER e antes do nome próprio correspondente.
- Confirme que capítulos sem título próprio não receberam CHAPTER_TITLE.
- Confirme que não existem marcadores sem correspondência.
- Confirme que a hierarquia de partes, capítulos e subdivisões é coerente.
- Se não conseguir verificar integralmente o documento, informe isso claramente. Nunca afirme ter conferido o que não conseguiu conferir.

## ARQUIVOS DE SAÍDA

Entregue dois arquivos separados:

1. LIVRO ESTRUTURADO FEE.TXT
   - Texto original integral.
   - Apenas as linhas de controle FEE adicionadas.
   - Sem comentários, justificativas ou relatório misturados ao conteúdo.

2. RELATÓRIO DE ESTRUTURAÇÃO.TXT
   - Quantidade de partes, capítulos e subdivisões identificadas.
   - Lista de dúvidas ou títulos ambíguos que ficaram sem marcação.
   - Elementos que não puderam ser classificados com segurança.
   - Confirmação objetiva do que foi comparado e verificado.
   - Declaração de qualquer limitação de conferência.

A prioridade absoluta é preservar o texto recebido. Na dúvida, não marque. Nunca invente uma estrutura para preencher o sumário.
