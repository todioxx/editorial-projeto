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

A identificação de capítulos, partes, prefácio, introdução e demais seções é exclusivamente manual. O sistema não tenta inferir títulos, classificar cabeçalhos ou sugerir a estrutura do texto.

Após importar ou substituir um TXT, o mapa estrutural fica vazio. O usuário cadastra cada seção no editor manual, informando título, tipo e posição no texto. Somente os registros confirmados são utilizados pelo gerador de PDF.

As estatísticas do arquivo (palavras, caracteres e parágrafos) são contagens objetivas e não representam análise ou classificação editorial. Consulte [a documentação da estrutura manual](docs/ESTRUTURA_MANUAL.md) para detalhes.


## Editor visual de páginas (versão 1.0)

Durante a edição inline, arraste as alças laterais/inferiores para redimensionar a caixa. Ao aumentar a altura, os blocos de texto seguintes são deslocados para baixo, preservando a distância entre eles. O sistema impede que o conteúdo ultrapasse o limite inferior da página.

O editor mantém as operações de composição e passa a permitir selecionar blocos de texto na página ampliada. O painel lateral permite alterar conteúdo, família tipográfica (serifada, sem serifa ou monoespaçada), tamanho, cor, alinhamento e posição/dimensões em milímetros. As alterações são persistidas por projeto e aplicadas à prévia e ao PDF exportado. A edição preserva o TXT original e trabalha sobre uma camada aplicada ao PDF-base. Consulte [a documentação do editor visual](docs/EDITOR_VISUAL_DE_PAGINAS.md).

**Limites desta primeira edição:** a seleção é feita por blocos de texto detectados no PDF; não é uma edição de cada caractere. A troca de texto usa a área do bloco original e exige que o novo conteúdo caiba nela. A família tipográfica usa fontes-base PDF (não substitui automaticamente EB Garamond por uma fonte incorporada). Alterações de geometria podem exigir ajustes de posição para evitar sobreposição. Ao gerar uma nova prévia a partir do conteúdo, as edições visuais anteriores são descartadas porque as coordenadas podem mudar.

## Leitor e editor do texto (versão 0.5)\n\nO leitor estrutural permite editar uma cópia de trabalho do TXT e cadastrar seções a partir da linha escolhida pelo usuário. O arquivo original é preservado separadamente. Quando o texto editado é salvo, o mapa estrutural anterior é limpo para evitar posições desatualizadas. Consulte [a documentação do leitor e editor](docs/LEITOR_E_EDITOR_DE_TEXTO.md).\n\n## Direção editorial

Identidade literária minimalista, com tipografia serifada, ornamentação discreta e preservação da ortografia original dos textos.

O projeto permanece em fase de prototipagem. Recursos como sumário automático, paginação romana/arábica, cabeçalhos alternados e capitulares serão implementados nas próximas etapas.
