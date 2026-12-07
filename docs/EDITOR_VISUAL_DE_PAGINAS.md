# Editor visual de páginas — versão 0.8

## Organização das páginas

O editor mantém as operações existentes:

- Selecionar páginas por miniaturas.
- Reordenar, duplicar e excluir páginas.
- Inserir páginas em branco.
- Salvar a composição automaticamente.
- Exportar o PDF com a sequência definida.

## Seleção e edição de texto

Na página ampliada, os blocos de texto detectados são destacados ao passar o cursor. Clique em um bloco para selecioná-lo. O painel lateral oferece:

- Conteúdo textual.
- Família tipográfica-base: serifada, sem serifa ou monoespaçada.
- Tamanho em pontos.
- Cor hexadecimal.
- Alinhamento à esquerda, centralizado ou à direita.
- Posição X/Y e largura/altura em milímetros.

As alterações são salvas no banco SQLite por projeto e reaplicadas na prévia PNG e no PDF exportado. O TXT original não é alterado.

## Como a edição é aplicada

O PDF-base permanece preservado. Para cada elemento alterado, o backend identifica o bloco de texto original, remove visualmente sua área e escreve o conteúdo atualizado na área definida. O PDF final é recomposto com a ordem de páginas salva pelo editor.

As coordenadas são armazenadas em pontos no PDF; a interface apresenta os valores em milímetros.

## Limitações conhecidas desta primeira versão

- A unidade selecionável é um bloco de texto extraído do PDF, não cada caractere individual.
- A seleção depende de os textos estarem presentes como texto no PDF. Texto convertido em imagem não é editável por este painel.
- A substituição usa fontes-base PDF (serifada, sem serifa ou monoespaçada). Ela não preserva automaticamente todos os detalhes da fonte original incorporada, como EB Garamond, peso, itálico ou kerning.
- O conteúdo novo precisa caber na caixa definida. Se não couber, o servidor rejeita a alteração para evitar texto cortado.
- A remoção do texto original usa uma área branca. Em páginas com fundo colorido, textura ou elementos gráficos atrás do texto, a cobertura pode ficar visível.
- Alterar posição ou dimensões pode criar sobreposição com outros elementos. O editor não faz reflow automático do restante da página.
- Duplicatas de uma página de origem compartilham a mesma edição do bloco, pois ambas apontam para o mesmo conteúdo-base.
- Gerar uma nova prévia a partir do TXT e dos metadados limpa as edições visuais anteriores, porque os índices e as coordenadas dos blocos podem mudar.

## Persistência e integridade

A tabela `project_page_element_edits` guarda as alterações por projeto. O TXT original permanece intacto e a cópia de trabalho textual continua separada. Ao importar outro TXT, salvar mudanças no texto ou atualizar o mapa estrutural, as edições visuais são limpas para evitar aplicar coordenadas antigas a uma paginação diferente.

## Próxima evolução recomendada

A evolução estrutural deve migrar gradualmente os elementos especiais (folha de apresentação, ficha técnica, títulos de capítulos e parágrafos) para um modelo semântico editável antes da geração do PDF. Isso permitirá reflow de texto, fontes incorporadas, alinhamento preciso e estilos reutilizáveis sem depender da reconstrução de blocos já desenhados no PDF.
