# Mapa conceitual — geração da edição em texto

**Projeto:** Editorial automatizado  
**Documento:** referência funcional e editorial  
**Status:** planejamento em evolução  
**Objetivo:** registrar a ordem das páginas iniciais, os conteúdos de cada seção e a lógica prevista para geração automática do PDF.

---

## 1. Visão geral da edição

A edição é montada a partir de um arquivo de texto (TXT), dos metadados informados no projeto e dos elementos editoriais preparados pelo sistema.

### Fluxo conceitual

```text
ARQUIVO TXT + DADOS EDITORIAIS + ELEMENTOS VISUAIS
                         |
                         v
              PREPARAÇÃO DO CONTEÚDO
                         |
                         v
                 GERAÇÃO DO PDF
                         |
                         v
  1. CAPA
  2. APRESENTAÇÃO
  3. FICHA TÉCNICA
  4. SOBRE ESTA EDIÇÃO
  5. IMAGEM COMPLEMENTAR
  6. SUMÁRIO DETALHADO
  7. PREFÁCIO (quando houver)
  8. TEXTO PRINCIPAL / CAPÍTULOS
  9. POSFÁCIO (quando houver)
  10. FONTES E CRÉDITOS EDITORIAIS
```

A sequência acima registra a estrutura editorial desejada neste planejamento. A posição definitiva de prefácio, posfácio, fontes e créditos ainda poderá ser ajustada durante a definição do sumário e da ordem completa do livro.

---

## 2. Situação atual e próxima etapa

### Já existente na implementação

- **Página 1 — Capa:** etapa inicial do PDF.
- **Página 2 — Apresentação:** página de título com os dados principais da obra e a identificação editorial.
- **Prefácio:** existe um campo próprio na interface e o texto é armazenado por projeto. Na implementação atual, ele é inserido depois da página de apresentação e antes do texto principal.

### Planejado, mas ainda precisa ser implementado ou consolidado

- **Página 3 — Ficha técnica:** próxima seção a ser definida e desenvolvida.
- **Página 4 — Sobre esta edição:** texto editorial detalhado, com uma ou mais páginas.
- **Página 5 — Imagem complementar:** imagem relacionada ao autor ou a uma característica notável do livro.
- **Sumário detalhado:** com capítulos, seções editoriais e páginas correspondentes.
- **Posfácio, fontes e créditos:** estruturação e inclusão conforme os materiais disponíveis.

> Importante: a existência de um campo ou de uma regra neste documento não significa que a função já esteja implementada no gerador. Este mapa diferencia o que já existe do que está planejado.

---

## 3. Página 1 — Capa

A primeira página é destinada à capa da edição.

A origem da imagem poderá ser uma capa enviada pelo usuário ou uma capa gerada para o projeto, conforme o fluxo de capas definido no sistema.

---

## 4. Página 2 — Apresentação

### Conteúdo e ordem visual

Todos os elementos devem ficar centralizados. A ordem de cima para baixo, conforme o mapa editorial, é:

1. Título do livro.
2. Nota da edição — exemplo: “Edição anotada, com prefácio e posfácio”.
3. Direção técnica e organização editorial.
4. Nome do site ou selo editorial.
5. Ano da edição.

### Direção visual

- Nome do livro em preto.
- Nota da edição em um subtom de cinza.
- Nome do autor, nome do site e demais elementos com fontes e cores a definir.
- Tipografia e espaçamentos deverão seguir a identidade visual minimalista do projeto.

A apresentação é uma página de abertura visual. A ficha técnica, na página seguinte, terá função informativa e organizada por campos.

---

## 5. Página 3 — Ficha técnica

### Objetivo

Apresentar de maneira clara os dados bibliográficos e editoriais da edição.

### Ordem dos campos

A ordem-base definida é:

1. **TÍTULO** — título da obra em português.
2. **AUTOR** — nome completo do autor, quando conhecido.
3. **GÊNERO LITERÁRIO** — classificação literária da obra.
4. **SOBRE ESTA EDIÇÃO** — resumo objetivo dos procedimentos e características desta edição.
5. **PÚBLICO-ALVO** — público ao qual a edição se destina.
6. **ORGANIZAÇÃO** — identificação de quem organizou a edição, como o site ou selo editorial.
7. **DATA DA EDIÇÃO** — data ou ano de produção da edição.

Outros campos previstos no mapa original poderão ser incluídos, conforme a obra e a disponibilidade de informação:

- Edição.
- Tradução / tradutor.
- Revisão / revisor.
- Direção técnica.
- Preparação ou organização do texto.
- Licença de uso.
- Fontes e créditos, quando couber.

### Regra de apresentação

Cada campo será exibido com o rótulo em cima e seu conteúdo logo abaixo. Exemplo:

**TÍTULO**  
Dom Casmurro

**AUTOR**  
Machado de Assis

O padrão se repete para os demais campos. A ficha deve manter hierarquia tipográfica, alinhamento e espaçamento consistentes.

### Proposta de origem automática dos dados

Para evitar informações inventadas ou incorretas, cada campo deverá ter uma origem definida:

| Campo | Origem recomendada |
|---|---|
| Título | Metadado informado pelo usuário; não depender de cabeçalho do TXT |
| Autor | Metadado informado pelo usuário; preservar o nome completo |
| Gênero literário | Seleção manual ou sugestão revisável; não inferir como fato definitivo |
| Sobre esta edição | Texto gerado a partir de operações realmente executadas e informações confirmadas |
| Público-alvo | Definição editorial manual ou seleção revisável |
| Organização | Configuração fixa do projeto / selo editorial |
| Data da edição | Data de geração ou data editorial definida pelo usuário, conforme regra a estabelecer |
| Tradução | Informada quando aplicável; não presumir tradutor |
| Revisão | Informada ou marcada somente se a revisão tiver sido realizada |
| Licença de uso | Informada e validada conforme a origem e os direitos da obra |

A automação poderá sugerir valores, mas não deverá declarar como realizado um procedimento que o sistema não executou. Por exemplo, “ortografia verificada” só poderá aparecer se houver uma etapa real de verificação ortográfica.

---

## 6. Página 4 — Sobre esta edição

Seção editorial própria, com uma ou mais páginas, destinada a explicar detalhadamente como a edição foi preparada.

Poderá registrar, quando houver confirmação:

- origem do texto utilizado;
- critérios de organização e estruturação;
- normalização ou atualização ortográfica, se realizada;
- revisão e conferência, se realizadas;
- inclusão de notas, prefácio ou posfácio;
- tratamento de capítulos e divisões;
- características específicas desta edição.

A seção não deve repetir apenas os campos da ficha técnica. A ficha resume; esta seção explica.

---

## 7. Página 5 — Imagem complementar

Imagem relacionada ao autor ou a uma característica notável da obra.

A imagem poderá ter legenda ou crédito quando necessário. A origem e os direitos de uso da imagem deverão ser considerados antes da publicação.

---

## 8. Sumário detalhado

O sumário deverá mapear os elementos editoriais e o conteúdo principal, incluindo, quando existirem:

- prefácio;
- capítulos e respectivas divisões;
- posfácio;
- fontes;
- créditos editoriais.

### Regras visuais já anotadas

- A palavra “SUMÁRIO” ficará centralizada.
- Os números romanos identificarão os capítulos, conforme a regra visual definida.
- O número da página correspondente ficará alinhado à direita.
- Nomes de seções editoriais, como “Prefácio desta edição”, “Posfácio” e “Edição anotada”, ficarão em preto.
- Fonte, cor e detalhes dos números ainda serão definidos.

O sumário deverá ser montado a partir da estrutura final do documento, e não por estimativas de páginas. A paginação precisa estar calculada depois que todos os elementos forem inseridos e diagramados.

---

## 9. Estruturação dos capítulos

Regras registradas no mapa editorial:

1. O início de cada capítulo apresentará “CAPÍTULO” e o número correspondente.
2. Abaixo ficará o nome do capítulo, em preto.
3. No alto das páginas, o nome do capítulo aparecerá em subtom de cinza na página de abertura do capítulo; nas páginas seguintes, haverá alternância com o nome do autor.
4. A alternância deverá respeitar o capítulo ao qual a página pertence.
5. A primeira letra do texto no início de cada capítulo será destacada em tamanho ampliado (capitular).

A aplicação dessas regras depende de o sistema identificar corretamente os limites dos capítulos e suas páginas.

---

## 10. Princípios para a geração automática

- **Não presumir metadados:** arquivos TXT podem não conter título, autor ou outros dados estruturados.
- **Preservar nomes completos:** não reduzir nomes de autores a sobrenomes ou partes do nome.
- **Separar dado confirmado de sugestão:** informações inferidas precisam de confirmação antes de serem impressas como fatos.
- **Não declarar trabalho não realizado:** revisão, tradução, conferência e atualização ortográfica só podem constar se forem verdadeiras.
- **Permitir campos opcionais:** quando uma informação não se aplicar ou não estiver disponível, o sistema deve omiti-la ou sinalizá-la para preenchimento, conforme regra editorial aprovada.
- **Calcular a paginação no PDF final:** sumário e referências de páginas devem refletir a diagramação real.
- **Manter consistência visual:** as páginas iniciais e o corpo do livro devem compartilhar a identidade editorial.

---

## 11. Decisões ainda em aberto

Os pontos abaixo precisam ser definidos antes de implementar a ficha técnica:

1. Quais campos serão obrigatórios e quais serão opcionais?
2. O gênero literário e o público-alvo serão escolhidos manualmente, sugeridos pelo sistema ou ambos?
3. A data da edição será a data automática de geração do PDF ou uma data editorial que o usuário poderá editar?
4. Como será apresentada a licença de uso e de onde virá essa informação?
5. A ficha técnica terá sempre uma única página ou poderá continuar em outra página quando necessário?
6. Quais procedimentos o sistema realmente executará para poder informar, com segurança, que houve revisão, conferência ou verificação ortográfica?

**Próxima etapa de trabalho:** definir a lógica de preenchimento automático e manual de cada campo da ficha técnica antes de alterar o código do gerador.


---

## 12. Implementação inicial da ficha técnica — dezembro de 2026

A ficha técnica começou a ser implementada como a terceira página do PDF.

### Campos apresentados na página

1. TÍTULO — aproveita o título informado na aba Livro.
2. AUTOR — aproveita o nome informado na aba Livro.
3. GÊNERO LITERÁRIO — campo editável, com preenchimento manual.
4. ESTA EDIÇÃO — sugestão gerada a partir de características identificáveis no TXT e da presença de prefácio; o usuário pode editar o texto antes da geração.
5. PÚBLICO — preenchimento manual.
6. ORGANIZAÇÃO — campo editável, inicialmente preenchido com “Projeto Editorial”.
7. DATA DA EDIÇÃO — preenchida inicialmente com a data local do navegador, podendo ser alterada.

### Interface

A janela de informações do projeto possui agora três abas:

- Livro;
- Ficha técnica;
- Prefácio.

Os dados da ficha técnica são persistidos no banco SQLite do projeto quando o PDF é gerado. A migração acrescenta as colunas necessárias sem apagar os dados dos projetos existentes.

### Limites da sugestão automática

A sugestão inicial pode identificar títulos de capítulos em formatos textuais comuns e informar a quantidade encontrada. Ela não declara automaticamente que houve revisão ortográfica, tradução ou anotação, pois essas operações ainda precisam existir e ser comprovadas pelo sistema.

A sugestão é um ponto de partida editável, não uma certificação editorial.

### Ordem atual do PDF

1. Capa reservada (página em branco enquanto não houver imagem de capa).
2. Apresentação.
3. Ficha técnica.
4. Prefácio, quando preenchido.
5. Texto principal.

A seção “Sobre esta edição” em página própria, imagem complementar e sumário detalhado continuam como etapas planejadas.
