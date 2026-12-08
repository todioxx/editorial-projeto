# Projeto Editorial

Aplicação local para organizar projetos editoriais e gerar PDFs a partir de textos.

## Estado do projeto

Protótipo em evolução incremental. O commit original da versão 0.1.0 está documentado em [docs/BASELINE_v0.1.0.md](docs/BASELINE_v0.1.0.md).

## Requisitos

- Python 3.10 ou superior
- pip

## Instalação no Windows

No CMD, dentro da pasta do projeto:

    py -m venv .venv
    .venv\Scripts\activate.bat
    pip install -r requirements.txt
    python run.py

Acesse: http://127.0.0.1:8000

## Testes

Com o ambiente virtual ativado:

    python -m unittest discover -s tests -v

## Configuração editorial

As definições do projeto gráfico ficam centralizadas em `config/editorial.json`. O motor PDF lê esse arquivo para aplicar:

- Formato e dimensões da página.
- Margens.
- Família tipográfica e tamanhos.
- Recuo e espaçamento dos parágrafos.
- Cores editoriais.
- Identidade minimalista e opções iniciais de paginação.

O carregador em `app/services/editorial_config.py` valida os campos necessários e apresenta mensagens claras quando a configuração estiver inválida.

As fontes EB Garamond devem ser colocadas em `fonts/` conforme os nomes configurados no JSON. Se a fonte regular não estiver instalada no projeto, o motor utiliza Times como alternativa.

## Estrutura

- `app/`: aplicação, interface e serviços.
- `config/`: configurações editoriais.
- `fonts/`: arquivos de fontes e orientações.
- `tests/`: testes automatizados.
- `workspace/`: arquivos locais e PDFs gerados.

## Cadastro manual da estrutura do livro

A estrutura do livro pode ser importada automaticamente quando o TXT segue o **Formato Editorial Estruturado (FEE v1)**. O importador remove apenas as linhas de controle, preserva o texto e registra partes, capítulos e subdivisões no mapa estrutural. Arquivos TXT comuns continuam usando cadastro manual; o sistema não tenta adivinhar capítulos.

Consulte a [especificação FEE v1](docs/FORMATO_EDITORIAL_ESTRUTURADO_FEE_V1.md), o [prompt de estruturação para a IA externa](docs/PROMPT_ESTRUTURACAO_FEE.md) e a [documentação do mapa estrutural](docs/ESTRUTURA_MANUAL.md).


## Editor visual de páginas (versão 1.1)

Durante a edição inline, o texto pode crescer além da caixa original: o sistema calcula o espaço necessário, expande a caixa automaticamente e desloca os blocos seguintes apenas quando há colisão. Se a página estiver perto do limite inferior, tenta um ajuste tipográfico moderado antes de orientar a redistribuição do conteúdo. Arraste as alças laterais/inferiores para ajustes manuais.

O editor mantém as operações de composição e permite editar blocos de texto diretamente na página ampliada. Durante a edição, alças laterais e inferiores permitem redimensionar a caixa. A largura recalcula as quebras de linha; ao aumentar a altura, os blocos seguintes são deslocados para baixo mantendo o espaçamento relativo. O painel lateral oferece tipografia, cor, alinhamento e geometria. As alterações são persistidas por projeto e aplicadas à prévia e ao PDF exportado. Consulte [a documentação do editor visual](docs/EDITOR_VISUAL_DE_PAGINAS.md).

**Limites:** a seleção é feita por blocos de texto detectados no PDF; não é uma edição semântica de cada caractere. A edição visual expande a caixa dentro da página e reposiciona blocos em colisão, mas não transporta automaticamente esse bloco editado para outra página. Para texto que precisa fluir por várias páginas, edite o conteúdo no leitor do livro e gere uma nova prévia: o motor ReportLab distribui os parágrafos entre páginas, preserva títulos junto ao parágrafo seguinte e evita palavras longas fora da mancha. A família tipográfica do editor visual usa fontes-base PDF. Ao gerar uma nova prévia, as edições visuais anteriores são descartadas porque as coordenadas podem mudar.

## Leitor e editor do texto (versão 0.5)\n\nO leitor estrutural permite editar uma cópia de trabalho do TXT e cadastrar seções a partir da linha escolhida pelo usuário. O arquivo original é preservado separadamente. Quando o texto editado é salvo, o mapa estrutural anterior é limpo para evitar posições desatualizadas. Consulte [a documentação do leitor e editor](docs/LEITOR_E_EDITOR_DE_TEXTO.md).\n\n## Direção editorial

Identidade literária minimalista, com tipografia serifada, ornamentação discreta e preservação da ortografia original dos textos.

O projeto permanece em fase de prototipagem. Recursos como paginação romana/arábica, cabeçalhos alternados e capitulares serão implementados nas próximas etapas.

## Sumário automático (versão em desenvolvimento)

A quarta folha do PDF é reservada ao sumário. Os capítulos confirmados recebem numeração romana e suas páginas de início são calculadas durante a composição. Quando as entradas ultrapassam o espaço de uma folha, novas páginas de sumário são geradas automaticamente, repetindo o título e o mesmo padrão visual. Consulte [a documentação do sumário automático](docs/SUMARIO_AUTOMATICO.md).


## Importador de PDF e OCR (versão 1.2)

O módulo **Importar PDF** extrai texto de PDFs digitais com PyMuPDF e pode recorrer ao OCR local para páginas digitalizadas. A extração é apresentada em uma área editável antes de baixar o TXT ou criar um projeto. A limpeza conservadora remove linhas curtas repetidas entre páginas, números isolados e URLs em linhas próprias; revise o resultado antes de utilizá-lo.

O OCR utiliza Tesseract instalado no computador e o pacote Python `pytesseract`. O Tesseract é um programa externo: instalar as dependências Python não instala automaticamente o executável nem os dados de idioma. Para português, instale o idioma `por`; para outros idiomas, selecione o código correspondente na interface. Se o Tesseract não estiver instalado, a extração convencional continua funcionando e o sistema informa como habilitar o OCR.

Limites atuais: PDF de até 50 MB e 500 páginas por operação. Páginas que permanecerem sem texto reconhecido são sinalizadas para revisão. A extração não remove automaticamente prefácios, notas, créditos ou conteúdo protegido que possa fazer parte da obra.


## Exclusão manual de páginas de PDF

A ferramenta **Excluir páginas de PDF** permite importar um PDF existente, visualizar miniaturas de todas as páginas e marcar manualmente uma ou várias páginas para remoção. A seleção aceita qualquer combinação de páginas, inclusive páginas não consecutivas. Ao confirmar, o Editorial Engine gera e baixa uma nova cópia sem as páginas marcadas; o arquivo original no computador não é alterado. Para evitar PDFs inválidos, pelo menos uma página precisa ser mantida. A ferramenta funciona localmente, sem serviço externo, e aceita arquivos de até 50 MB e 500 páginas.
