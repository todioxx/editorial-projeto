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


## Editor visual de páginas (versão 0.7)

O editor possui miniaturas, visualização ampliada, seleção, reordenação, duplicação, exclusão e inserção de páginas em branco. A prévia das páginas é renderizada localmente pelo PyMuPDF no backend; PDF.js foi removido. As fontes da interface usam famílias instaladas no sistema, sem Google Fonts. Depois de instalar as dependências, a aplicação não precisa acessar a internet para abrir a interface, visualizar páginas ou gerar PDFs. Consulte [a documentação do editor visual](docs/EDITOR_VISUAL_DE_PAGINAS.md) e a [proposta do modelo de elementos editoriais](docs/MODELO_DE_ELEMENTOS_EDITORIAIS.md). A edição direta de elementos no canvas ainda é uma etapa futura.

## Leitor e editor do texto (versão 0.5)\n\nO leitor estrutural permite editar uma cópia de trabalho do TXT e cadastrar seções a partir da linha escolhida pelo usuário. O arquivo original é preservado separadamente. Quando o texto editado é salvo, o mapa estrutural anterior é limpo para evitar posições desatualizadas. Consulte [a documentação do leitor e editor](docs/LEITOR_E_EDITOR_DE_TEXTO.md).\n\n## Direção editorial

Identidade literária minimalista, com tipografia serifada, ornamentação discreta e preservação da ortografia original dos textos.

O projeto permanece em fase de prototipagem. Recursos como sumário automático, paginação romana/arábica, cabeçalhos alternados e capitulares serão implementados nas próximas etapas.
