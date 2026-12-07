# Editor visual de páginas — versão 1.0

## Organização das páginas

O editor mantém seleção por miniaturas, reordenação, duplicação, exclusão, inserção de páginas em branco, salvamento da composição e exportação do PDF.

## Edição direta sobre a folha

- Ao passar o cursor sobre um bloco de texto, sua área fica destacada.
- Ao clicar, o texto abre em um campo editável sobre a própria página.
- A edição não exige abrir um campo de conteúdo no painel lateral.
- Use **Salvar** ou **Ctrl+Enter** para aplicar.
- Use **Cancelar** ou **Esc** para descartar.
- O painel lateral permanece disponível para tipografia, cor, alinhamento e geometria.
- A alteração é persistida no SQLite do projeto e reaplicada na prévia e no PDF exportado.

## Como funciona

A página visual continua sendo renderizada a partir do PDF local. Uma camada HTML posicionada sobre o canvas reproduz a caixa do bloco selecionado e oferece edição inline. Ao salvar, o navegador envia o texto e as propriedades ao endpoint de elementos; o backend valida o bloco e o espaço disponível, atualiza a camada editada e recompõe o PDF.

O TXT original não é sobrescrito. As coordenadas continuam em pontos no PDF e são apresentadas em milímetros no painel lateral.

## Limitações

- A edição é por bloco de texto detectado no PDF, não por caractere ou seleção parcial de palavras.
- Texto convertido em imagem não pode ser editado como texto.
- Durante a edição inline, arraste as alças à direita, embaixo ou no canto inferior direito para redimensionar a caixa.
- Ao aumentar a altura, o motor desloca os blocos de texto posteriores para baixo, preservando o espaçamento relativo entre eles.
- Se o deslocamento ultrapassar o limite inferior da página, a operação é rejeitada sem salvar parcialmente.
- A largura alterada recalcula a quebra de linhas dentro da caixa. A altura precisa ser suficiente para acomodar o texto; o motor não cria páginas novas nem transfere conteúdo entre páginas.
- Reduzir a altura não puxa automaticamente os blocos posteriores para cima, evitando movimentos inesperados.
- A substituição usa fontes-base PDF (serifada, sem serifa ou monoespaçada), sem preservar todos os detalhes da fonte incorporada original.
- O fundo da área editada é branco; em páginas com textura ou arte por trás do texto, a cobertura pode ficar visível.
- A geração de uma nova prévia a partir do conteúdo original invalida coordenadas e remove edições visuais anteriores.

## Persistência

As edições ficam na tabela `project_page_element_edits`, separadas do TXT importado e da cópia de trabalho. Importar outro TXT, alterar o conteúdo de trabalho, modificar a estrutura ou gerar uma nova prévia limpa as edições que dependem das coordenadas antigas.
