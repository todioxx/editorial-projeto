# Editor visual de páginas — versão 0.6

## Objetivo

A pré-visualização deixou de ser apenas um PDF embutido e passou a oferecer uma área de trabalho com miniaturas, página selecionada em tamanho ampliado e propriedades da página.

## Operações disponíveis

- Selecionar uma página pela miniatura.
- Reordenar por arrastar e soltar ou pelos controles de mover para cima/baixo.
- Duplicar uma página.
- Excluir uma página, mantendo ao menos uma no documento.
- Inserir uma página manual em branco.
- Abrir o editor do texto do livro a partir do estúdio.
- Exportar o PDF já com a composição alterada.

As alterações de composição são salvas automaticamente e aplicadas ao PDF de prova e à exportação.

## Preservação

O gerador cria uma versão-base do PDF e mantém a composição visual separada. A tabela `project_page_layouts` guarda a sequência de páginas e suas referências à versão-base. Isso permite reordenar, duplicar ou remover páginas sem modificar o conteúdo-base gerado.

Quando o texto ou a estrutura editorial muda, a composição de páginas é reiniciada para evitar que uma ordem antiga seja aplicada a um PDF cuja paginação mudou.

## Edição de texto

Nesta etapa, o texto é editado no leitor de conteúdo do livro, acessível pelo botão **Editar texto do livro**. A alteração recalcula a composição ao gerar novamente o PDF. A edição diretamente sobre palavras ou caixas de texto desenhadas no canvas da página ainda não está implementada; isso exige um modelo de blocos de texto com coordenadas e vínculo com o conteúdo semântico.

## Visualizador

As miniaturas e a página ampliada são renderizadas com PDF.js 3.11.174, carregado pelo CDN da Cloudflare. É necessária conexão com a internet para carregar a biblioteca de visualização. A manipulação e gravação das páginas é feita localmente no backend com pypdf.
