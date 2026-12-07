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

## Estrutura automática do livro

Na versão 0.3, a importação de TXT detecta capítulos, partes e divisões editoriais conhecidas. A estrutura é salva separadamente dos metadados do livro, pode ser revisada na interface e é utilizada na composição dos títulos no PDF.

Consulte [Detecção e revisão da estrutura](docs/DETECCAO_E_REVISAO_DA_ESTRUTURA.md) para conhecer os padrões, os níveis de confiança e as limitações do detector.

Execute os testes com:

    python -m unittest discover -s tests -v

## Direção editorial

Identidade literária minimalista, com tipografia serifada, ornamentação discreta e preservação da ortografia original dos textos.

O projeto permanece em fase de prototipagem. Recursos como sumário automático, paginação romana/arábica, cabeçalhos alternados e capitulares serão implementados nas próximas etapas.
