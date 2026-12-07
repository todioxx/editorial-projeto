# Modelo de elementos editoriais — proposta de arquitetura

## Objetivo

Preparar a evolução do editor de páginas para permitir selecionar e editar elementos individuais sem tratar o PDF final como se fosse o documento-fonte.

O PDF continuará sendo um artefato de saída. A fonte editável será um documento editorial estruturado, interpretado pelo motor de diagramação.

## Camadas propostas

1. **Conteúdo do projeto** — texto original, cópia de trabalho, metadados e seções cadastradas manualmente.
2. **Modelos editoriais** — regras reutilizáveis para folha de apresentação, ficha técnica, páginas de abertura, texto principal, sumário e outras páginas.
3. **Documento de diagramação** — instâncias dos elementos usados em cada página, com conteúdo vinculado e propriedades visuais.
4. **Motor de composição** — calcula tipografia, fluxo de texto, quebras de página, posições e paginação.
5. **Renderização e exportação** — gera a prévia e o PDF final a partir do mesmo modelo de diagramação.

## Estrutura conceitual de um elemento

Cada elemento editável deverá possuir:

- `id`: identificador estável.
- `type`: tipo semântico, por exemplo `text`, `heading`, `image`, `rule`, `ornament`, `header` ou `footer`.
- `content_ref`: referência ao conteúdo do projeto, quando aplicável.
- `content`: conteúdo local opcional, para elementos independentes.
- `geometry`: posição e dimensões em milímetros.
- `typography`: família, tamanho, peso, estilo, alinhamento, entrelinha e espaçamento de letras.
- `style`: cor, borda, preenchimento e demais atributos visuais.
- `constraints`: regras de fluxo, área permitida, comportamento de quebra e limites.

Exemplo conceitual:

```json
{
  "id": "element-001",
  "type": "heading",
  "content_ref": {
    "source": "project_metadata",
    "field": "title"
  },
  "geometry": {
    "x_mm": 20,
    "y_mm": 34,
    "width_mm": 108,
    "height_mm": 18
  },
  "typography": {
    "font_family": "EB Garamond",
    "font_size_pt": 18,
    "alignment": "center",
    "line_height": 1.2,
    "letter_spacing_pt": 0
  }
}
```

Este exemplo descreve o formato pretendido; não é ainda um formato persistido ou executado pela aplicação.

## Separação entre modelos e documentos

Os modelos devem ser armazenados separadamente do conteúdo dos projetos. Um modelo define a composição padrão; o documento de diagramação guarda as personalizações feitas em uma edição específica.

Estrutura futura sugerida:

```text
config/
  templates/
    presentation.json
    technical_sheet.json
    preface.json
    main_text.json
    contents.json

app/
  services/
    layout/
      document.py
      elements.py
      flow.py
      renderer.py
```

## Regras fundamentais

- Não editar o PDF final por sobreposição como mecanismo principal de edição.
- Manter vínculo entre elementos e conteúdo semântico sempre que possível.
- Usar milímetros para geometria e pontos tipográficos para fontes.
- Separar modelo padrão de personalização específica do projeto.
- Recalcular fluxo e paginação quando uma alteração afetar o conteúdo ou a geometria.
- Preservar o conteúdo original e registrar alterações na cópia de trabalho.
- Permitir desfazer e refazer por meio de operações reversíveis sobre o documento estruturado.

## Estado na versão 0.7

A versão 0.7 implementa a pré-visualização offline e documenta esta arquitetura. A edição de elementos, o painel de propriedades tipográficas e geométricas, o histórico de desfazer/refazer e o armazenamento dos modelos independentes ainda não estão implementados.
