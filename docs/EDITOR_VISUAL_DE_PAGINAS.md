# Editor visual de páginas — versão 0.7

## Objetivo

O editor oferece uma área de trabalho local para revisar e organizar a composição das páginas do PDF, sem depender de bibliotecas de visualização carregadas por CDN.

## Operações disponíveis

- Selecionar uma página pela miniatura.
- Reordenar por arrastar e soltar ou pelos controles de mover para cima/baixo.
- Duplicar uma página.
- Excluir uma página, mantendo ao menos uma no documento.
- Inserir uma página manual em branco.
- Abrir o editor do texto do livro.
- Exportar o PDF com a composição alterada.

As alterações de composição são salvas automaticamente e aplicadas ao PDF exportado.

## Pré-visualização local

O backend utiliza PyMuPDF para abrir o PDF-base e renderizar cada página como PNG por meio da rota local:

`GET /api/projects/{project_id}/pages/{page_index}/preview?scale=1.0`

O navegador recebe uma imagem gerada pelo próprio servidor local. Não há download de PDF.js, worker externo ou requisição a CDN para exibir as páginas.

A interface também deixou de importar fontes do Google Fonts. Ela utiliza famílias tipográficas disponíveis no sistema operacional, evitando requisições externas para renderizar a interface.

## Requisitos e funcionamento offline

A nova dependência é `PyMuPDF`, declarada em `requirements.txt`. A instalação inicial das dependências pode exigir internet, caso os pacotes ainda não estejam disponíveis no computador. Depois de instaladas, a interface, a pré-visualização e a geração do PDF funcionam localmente, sem conexão externa.

## Preservação da composição

O gerador cria uma versão-base do PDF e mantém a composição visual separada. A tabela `project_page_layouts` guarda a sequência de páginas e suas referências à versão-base. Isso permite reordenar, duplicar ou remover páginas sem modificar o conteúdo-base gerado.

Quando o texto ou a estrutura editorial muda, a composição de páginas é reiniciada para evitar que uma ordem antiga seja aplicada a um PDF cuja paginação mudou.

## Edição de texto e próximos passos

Nesta versão, o texto continua sendo editado no leitor de conteúdo do livro, acessível pelo botão **Editar texto do livro**. A edição direta sobre palavras ou caixas de texto no canvas ainda não está implementada.

A próxima etapa deverá introduzir um modelo semântico de elementos editoriais — texto, título, imagem, linha, ornamento, cabeçalho e rodapé — ligado ao conteúdo do livro e aos modelos de página. Consulte [Modelo de elementos editoriais](MODELO_DE_ELEMENTOS_EDITORIAIS.md).
