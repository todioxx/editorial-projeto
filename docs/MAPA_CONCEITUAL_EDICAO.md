# Mapa conceitual — geração da edição em texto

**Projeto:** Editorial Engine  
**Status:** implementação incremental  
**Objetivo:** documentar a estrutura oficial das páginas iniciais e a origem dos dados usados na geração do PDF.

## 1. Ordem oficial das páginas iniciais

1. **Capa** — página 1.
2. **Folha de apresentação** — página 2.
3. **Folha de ficha técnica** — página 3.

Esses são os nomes oficiais usados nas conversas e no desenvolvimento.

## 2. Janela INFORMAÇÕES DO LIVRO

A janela possui somente duas abas:

### Aba Livro
Contém exclusivamente:
- **Subtítulo** — opcional.

### Aba Ficha técnica
Contém os dados bibliográficos e editoriais:
1. **Título do livro** — obrigatório.
2. **Nome do autor** — opcional.
3. **Ano de publicação** — opcional.
4. **Gênero literário** — editável.
5. **Esta edição** — sugestão automática e editável.
6. **Público-alvo** — preenchimento manual.
7. **Organização** — editável, com valor inicial configurado.
8. **Data da edição** — preenchida inicialmente pelo sistema e editável.

A aba Ficha técnica é independente visualmente da aba Livro: cada uma mostra apenas os seus próprios campos.

## 3. Página 1 — Capa

Página reservada à capa da edição. Enquanto não houver imagem de capa, o gerador mantém a página reservada.

## 4. Página 2 — Folha de apresentação

A Folha de apresentação utiliza os dados cadastrados na aba Ficha técnica:
- Título do livro;
- Nome do autor;
- Ano de publicação.

Também utiliza o **Subtítulo**, informado na aba Livro, e o crédito **“Organização de [nome]”**, preenchido manualmente no campo Organização da aba Ficha técnica. O crédito aparece abaixo do ornamento inferior e antes do nome do selo editorial.

Os dados bibliográficos são cadastrados uma única vez na aba Ficha técnica e reutilizados nesta página e na página seguinte.

## 5. Página 3 — Folha de ficha técnica

A página apresenta os campos na seguinte ordem, com o rótulo em cima e o conteúdo logo abaixo:

1. **TÍTULO** — título do livro.
2. **AUTOR** — nome do autor.
3. **ANO DE PUBLICAÇÃO** — ano original de publicação informado para a obra.
4. **GÊNERO LITERÁRIO** — classificação literária.
5. **ESTA EDIÇÃO** — resumo dos procedimentos e características desta edição.
6. **PÚBLICO** — público ao qual a edição se destina.
7. **ORGANIZAÇÃO** — identificação da organização editorial.
8. **EDIÇÃO** — data desta edição.

Campos sem conteúdo podem ser omitidos na composição, exceto título e autor, que são obrigatórios.

### Direção visual
- Título da ficha centralizado.
- Rótulos em letras maiúsculas, pequenos e em tom de destaque discreto.
- Conteúdo em fonte serifada e cor escura.
- Alinhamento à esquerda dos campos.
- Espaçamento consistente entre os blocos.
- Sem caixas ou tabelas separando os campos.

## 6. Origem e automação dos dados

| Campo | Origem |
|---|---|
| Título do livro | Preenchimento manual na aba Ficha técnica |
| Nome do autor | Preenchimento manual na aba Ficha técnica |
| Ano de publicação | Preenchimento manual na aba Ficha técnica |
| Subtítulo | Preenchimento manual na aba Livro |
| Gênero literário | Preenchimento/edição manual |
| Esta edição | Sugestão automática editável, baseada apenas em dados detectáveis e etapas confirmadas |
| Público-alvo | Preenchimento manual |
| Organização | Nome preenchido manualmente por edição; reutilizado na Folha de apresentação e na Folha de ficha técnica |
| Data da edição | Data sugerida pelo sistema, editável |

### Regra de integridade editorial

O sistema não pode declarar que realizou uma etapa que não executou. Expressões como “ortografia verificada”, “texto revisado”, “edição anotada” ou “tradução conferida” só podem aparecer quando a operação correspondente tiver sido realizada ou confirmada pelo responsável editorial.

A sugestão automática de “Esta edição” é um rascunho para revisão do usuário, não uma certificação de procedimentos editoriais.

## 7. Reutilização e persistência

- Título, autor e ano são cadastrados uma única vez na aba Ficha técnica.
- Os mesmos valores alimentam a Folha de apresentação e a Folha de ficha técnica.
- O subtítulo permanece exclusivo da aba Livro.
- Os dados continuam associados ao projeto no banco SQLite.
- A retirada da aba visual Prefácio não deve apagar silenciosamente dados de prefácio já existentes em projetos antigos.

## 8. Próximas etapas

- Refinar a sugestão automática de “Esta edição” com base nas operações que o programa realmente executar.
- Validar visualmente a Folha de apresentação e a Folha de ficha técnica em páginas A5.
- Definir a posição futura de prefácio, posfácio, imagem complementar e sumário.
- Implementar a paginação final e o sumário com números reais de página.

---

## 9. Histórico de implementação

A primeira versão da ficha técnica passou a existir como terceira página do PDF. Nesta atualização, a interface foi reorganizada para conter apenas as abas Livro e Ficha técnica, com o subtítulo isolado na aba Livro e os dados bibliográficos concentrados na aba Ficha técnica. O ano de publicação também passou a aparecer como campo próprio na Folha de ficha técnica.

A antiga informação de prefácio é preservada no armazenamento e no fluxo de geração para não apagar dados preexistentes, mas sua aba de edição foi retirada da janela INFORMAÇÕES DO LIVRO.


## 10. Crédito de organização na Folha de apresentação

O campo **Organização** da aba Ficha técnica é manual e específico de cada edição. Seu conteúdo é apresentado na Folha de apresentação no formato **“Organização de [nome]”**, abaixo do ornamento inferior. O mesmo nome também é exibido no campo ORGANIZAÇÃO da Folha de ficha técnica. O campo começa vazio; o nome do selo editorial continua sendo uma configuração separada.


## 11. Evolução da interface — versão 0.2

A interface passa a organizar o fluxo de produção em quatro momentos: importar, analisar, configurar e revisar/exportar.

### Biblioteca de projetos
- Exibe se o projeto já possui texto importado.
- Permite abrir a edição, substituir o TXT, analisar o texto, duplicar e excluir projetos.
- A duplicação cria um novo projeto com os dados bibliográficos e texto-base copiados.
- A exclusão remove o registro e a pasta de arquivos daquele projeto.

### Persistência dos dados
- As informações bibliográficas podem ser salvas sem gerar um PDF.
- O autor passa a ser opcional; o título permanece obrigatório. A data da edição continua recebendo uma sugestão de data local quando ainda não existe valor salvo.
- O texto-base continua armazenado por projeto.

### Diagnóstico do TXT
- A análise informa contagem de palavras, caracteres, parágrafos e capítulos reconhecidos.
- A análise não tenta inventar título, autor ou metadados ausentes.
- A codificação UTF-8 é preferida; Windows-1252 é usada como recuperação quando o arquivo não é UTF-8 válido.
- O diagnóstico de capítulos é indicativo e deve ser conferido pelo responsável editorial.

### Pré-visualização
- A geração de prova abre o PDF em um visualizador incorporado à interface.
- O usuário pode voltar às informações, revisar e gerar uma nova prévia.
- A exportação disponibiliza o mesmo PDF em modo de download.
- A prévia não certifica a qualidade editorial; a revisão humana continua necessária.

### Próximas evoluções
- Visualizador de páginas com navegação e miniaturas.
- Identificação assistida de títulos e autores com confirmação humana.
- Sumário automático baseado na paginação final.
- Cabeçalhos editoriais, margens espelhadas e controles de viúvas e órfãs.
- Upload e posicionamento da capa na primeira página.


## 12. Arquitetura de modelos editoriais independentes

A configuração visual foi organizada em dois níveis:

### Configuração global
O arquivo `config/editorial.json` concentra parâmetros compartilhados pela edição:
- formato e dimensões da página;
- margens;
- tipografia global e fontes;
- paleta de cores;
- ornamentos;
- regras gerais de paginação.

Esse arquivo não deve guardar decisões exclusivas de uma página específica.

### Modelos de página
Cada página possui um arquivo próprio em `config/templates/`:

| Arquivo | Responsabilidade |
|---|---|
| `presentation.json` | Folha de apresentação: elementos visíveis, tipografia e posições |
| `technical_sheet.json` | Folha de ficha técnica: título, rótulos, campos, tipografia e espaçamentos |
| `summary.json` | Sumário: níveis, recuos, pontilhado e números de página |
| `preface.json` | Prefácio: título e parâmetros de composição |
| `main_text.json` | Texto principal: corpo, parágrafos, capítulos e paginação |

Cada modelo tem identificação e versão próprias. O carregador `load_template_config()` aceita apenas modelos registrados, verifica a existência do arquivo e valida sua identificação antes de entregá-lo ao gerador.

### Regra de responsabilidade

- O banco SQLite guarda os dados dos projetos e dos livros.
- Os arquivos JSON dos modelos guardam parâmetros de apresentação, não dados bibliográficos de um livro.
- O arquivo `pdf_engine.py` continua sendo o orquestrador da geração; nesta etapa, a Folha de apresentação e a Folha de ficha técnica já leem seus parâmetros dos respectivos arquivos independentes.
- Os modelos de Sumário, Prefácio e Texto principal já possuem arquivos próprios de configuração, mas a extração completa de sua composição para módulos Python será feita em etapas posteriores. Criar o arquivo de configuração não significa que a página já esteja implementada ou ativa no PDF.

### Próxima etapa arquitetural

Extrair a composição de cada página para módulos Python independentes em `app/services/templates/`. O motor principal deverá apenas organizar a sequência dos módulos e fornecer os dados do projeto. Assim, alterar o desenho de uma página não exigirá editar a lógica das demais.
