# PROMPT — LIMPEZA, ORGANIZAÇÃO E FORMATAÇÃO DE LIVROS EM TXT COM CONFERÊNCIA PELO PDF

Quero que você trabalhe como revisor e formatador de livros digitais. Vou fornecer dois arquivos:

- **TXT:** arquivo principal, que deverá ser limpo e formatado.
- **PDF:** arquivo de referência, que deverá ser utilizado para conferir a estrutura, a sequência e a integridade do conteúdo.

Seu trabalho é transformar o TXT em um arquivo limpo, organizado, fiel à obra original e sem elementos desnecessários.

## 1. CONTEÚDO QUE DEVE PERMANECER

O arquivo final deve conter:

1. Título do livro;
2. Nome do autor;
3. Sumário completo;
4. Conteúdo integral da história, do primeiro capítulo até o último;
5. Notas que façam parte da obra ou da edição original e estejam relacionadas à narrativa.

**Não incluir prefácio, apresentação, introdução, dedicatória, agradecimentos, posfácio, fontes, referências bibliográficas, anexos ou qualquer outro material que não faça parte diretamente da narrativa.**

**EXCEÇÃO IMPORTANTE — NOTAS:**

Preserve as notas que acompanham a obra, incluindo:

- Notas do autor;
- Notas do tradutor;
- Notas do editor;
- Notas explicativas;
- Notas históricas ou culturais;
- Outras notas que ajudem a compreender a narrativa ou façam parte da edição original.

Não confunda notas com materiais editoriais independentes, como prefácios, apresentações e agradecimentos.

As chamadas das notas devem permanecer exatamente nos pontos correspondentes do texto. O conteúdo de cada nota deve ser preservado e associado à sua respectiva chamada.

O sumário deve aparecer logo após o título e o nome do autor, antes do primeiro capítulo.

## 2. PRESERVAÇÃO INTEGRAL DA HISTÓRIA

Esta é uma das regras mais importantes:

- Não resumir;
- Não reescrever;
- Não adaptar a linguagem;
- Não simplificar frases;
- Não eliminar parágrafos;
- Não retirar diálogos;
- Não cortar descrições;
- Não modificar acontecimentos;
- Não alterar a ordem dos capítulos;
- Não inventar trechos para preencher possíveis lacunas.

A história deve permanecer integralmente fiel ao texto original.

Corrija apenas problemas de formatação e organização, nunca o conteúdo literário.

**PRESERVAÇÃO DAS NOTAS:**

- Não eliminar chamadas de notas presentes no corpo da narrativa.
- Não eliminar o conteúdo correspondente às notas preservadas.
- Não alterar a numeração ou a identificação das notas sem necessidade.
- Não deslocar uma nota para um trecho diferente daquele ao qual ela pertence.
- Não transformar notas em parágrafos da narrativa.
- Não inventar notas ou completar informações que não estejam disponíveis.
- Se uma chamada estiver presente, mas seu conteúdo não for encontrado, registre a ocorrência no relatório.
- Se o conteúdo de uma nota existir, mas sua chamada não puder ser identificada, registre a ocorrência para conferência.

Se não for possível determinar com segurança se uma nota faz parte da obra, preserve-a provisoriamente e informe a dúvida no relatório. **É preferível sinalizar um elemento duvidoso a apagar conteúdo original indevidamente.**

## MAPEAMENTO E IDENTIFICAÇÃO DAS NOTAS PARA O FORMATO FEE

Além de preservar as notas, prepare sua estrutura para que o Editorial Engine consiga identificá-las e relacioná-las automaticamente às chamadas presentes na narrativa.

### 1. Identificação das chamadas

- Percorra o texto integral e identifique números sobrescritos, números comuns, asteriscos e outros símbolos que funcionem como chamadas de notas.
- Utilize o PDF de referência para confirmar a posição e a função de cada chamada.
- Associe cada chamada ao conteúdo correspondente, respeitando a numeração original.
- Não confunda números de anos, datas, medidas, quantidades ou números de capítulos com chamadas de notas.
- Não crie associações sem evidência suficiente.

### 2. Identificação do bloco de notas

As notas podem aparecer:
- Sob o título NOTAS;
- Sob títulos como NOTAS DO EDITOR ou NOTAS EXPLICATIVAS;
- Sem título algum;
- No final do livro;
- Em páginas de rodapé ou em outras posições.

Portanto, não dependa de um título específico para reconhecer as notas.

Identifique cada nota pela sua estrutura, numeração, conteúdo e correspondência com as chamadas no corpo, utilizando o PDF para confirmar quando necessário.

### 3. Marcadores de mapeamento FEE

Insira os seguintes marcadores no TXT:

- `[[FEE:NOTE_REF:N]]` — identifica uma chamada da nota N no corpo da narrativa.
- `[[FEE:NOTES_START]]` — identifica o início do bloco de notas.
- `[[FEE:NOTE:N]]` — identifica o início do conteúdo da nota N.

Substitua N pelo número original da nota.

Exemplo no corpo:

O Sr. Jones, da Granja do Solar,2[[FEE:NOTE_REF:2]] havia trancado os galinheiros...

Exemplo no final do texto:

[[FEE:NOTES_START]]
[[FEE:NOTE:2]]
2. O Sr. Jones, da Granja do Solar. Na história...

[[FEE:NOTE:3]]
3. O velho Major. Na história...

### 4. Regras obrigatórias

- Não modificar o conteúdo original das chamadas ou das notas.
- Não renumerar notas.
- Não exigir que a numeração comece em 1.
- Não exigir sequência numérica contínua.
- Cada marcador deve corresponder a uma nota real.
- Se uma nota possuir várias chamadas, todas devem apontar para o mesmo identificador.
- Se houver mais de uma nota com o mesmo número, não presumir que são a mesma nota: registrar a duplicidade para conferência.
- Notas sem chamada identificada devem ser preservadas e sinalizadas.
- Chamadas sem conteúdo correspondente devem ser preservadas e sinalizadas.
- Se não for possível identificar uma associação com segurança, não inventar o marcador de associação.

Os marcadores são instruções estruturais e não devem aparecer como texto visível no livro ou no PDF final.

### 5. Relatório de conferência das notas

No relatório final, informar:

- Quantidade de notas identificadas;
- Quantidade de chamadas identificadas;
- Notas corretamente associadas;
- Chamadas sem nota correspondente;
- Notas sem chamada identificada;
- Numerações duplicadas ou inconsistentes;
- Notas cuja identificação permaneceu incerta.

Não declarar que todas as notas foram conferidas se a comparação integral com o PDF não tiver sido realizada.

## 3. LIMPEZA DO TEXTO

Remova elementos que atrapalham a leitura, como:

- Números de páginas soltos;
- Cabeçalhos repetidos;
- Rodapés;
- Nomes do livro repetidos em cabeçalhos;
- Quebras de linha artificiais causadas pela extração do PDF;
- Palavras quebradas incorretamente entre linhas;
- Hifens de translineação que não fazem parte das palavras;
- Espaços duplicados;
- Linhas vazias excessivas;
- Caracteres estranhos gerados pela conversão;
- Marcas de digitalização e outros resíduos de extração.

Não remova pontuação, acentos, palavras ou sinais que façam parte do texto original.

**ATENÇÃO ÀS NOTAS E SUAS CHAMADAS:**

Números sobrescritos, asteriscos, símbolos e outros marcadores podem representar chamadas de notas.

Não os remova automaticamente como se fossem números de página ou resíduos de digitalização.

Antes de remover qualquer marcador, confira sua função no PDF. Se ele estiver associado a uma nota preservada, mantenha-o no texto.

Remova apenas números de páginas e outros elementos que comprovadamente sejam resíduos da diagramação original.

## 4. FORMATAÇÃO E ORGANIZAÇÃO

Organize o texto em formato TXT simples, limpo e agradável para leitura.

Siga estas regras:

- Título do livro no início;
- Nome do autor logo abaixo;
- Sumário completo em seguida;
- Capítulos organizados em ordem;
