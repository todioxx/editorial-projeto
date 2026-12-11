# Editorial Engine · PDF Studio

Aplicação local dedicada à edição e organização de documentos PDF.

## Direção do projeto

O foco desta fase é construir um editor de PDF confiável, com processamento no próprio computador e preservação do arquivo original. A interface deixa de priorizar preparação editorial de livros por TXT, estruturação FEE e extração de texto de PDFs.

O desenvolvimento será incremental: primeiro organização de páginas; depois edição direta de texto; em seguida imagens, objetos, revisão e exportação.

## Recursos disponíveis

- Importar um PDF local e visualizar miniaturas de todas as páginas.
- Selecionar páginas individualmente ou em conjunto.
- Excluir páginas selecionadas, inclusive páginas não consecutivas.
- Baixar uma nova cópia sem alterar o arquivo original.
- Processamento local, sem envio do documento a serviços externos.

Limites atuais: 50 MB e 500 páginas por arquivo. PDFs protegidos por senha não são aceitos.

## Próximas etapas

1. Criar um fluxo persistente de documentos PDF e documentos recentes.
2. Fazer o editor visual abrir diretamente PDFs importados.
3. Permitir selecionar e editar blocos de texto na própria página.
4. Adicionar ferramentas para imagens, formas e outros objetos.
5. Consolidar revisão, salvamento e exportação.

A edição direta de texto ainda está em desenvolvimento e não é apresentada como recurso disponível nesta etapa.

## Requisitos e instalação no Windows

- Python 3.10 ou superior
- pip

No CMD, dentro da pasta do projeto:

    py -m venv .venv
    .venv\Scripts\activate.bat
    pip install -r requirements.txt
    python run.py

Acesse: http://127.0.0.1:8000

## Testes

    python -m unittest discover -s tests -v

## Tecnologias

- Python e FastAPI: aplicação e API local.
- PyMuPDF: leitura, renderização e manipulação de PDFs.
- HTML, CSS e JavaScript: interface.
- SQLite: armazenamento local do núcleo atual.

## Estrutura

- `app/`: aplicação e serviços.
- `app/static/`: interface e ferramentas PDF.
- `config/` e `fonts/`: componentes de composição mantidos temporariamente durante a transição.
- `tests/`: testes automatizados.
- `workspace/`: dados locais.

Componentes internos da antiga composição editorial ainda permanecem temporariamente no repositório para não quebrar projetos existentes. Eles não fazem mais parte da interface principal e serão retirados quando o novo fluxo de edição de PDFs os substituir.

## Conversão de eBooks

Instale o Calibre em https://calibre-ebook.com/download (não é uma dependência pip). O programa procura ebook-convert no PATH e nos locais padrão do Windows/macOS. Em Ferramentas PDF, abra Converter eBooks. Aceita EPUB, MOBI, AZW3 e FB2 sem DRM, até 100 MB por arquivo, em fila sequencial. O modo editorial aplica tipografia e margens; o modo fiel tenta preservar estilos. A conversão é local, com limite de cinco minutos por arquivo. PDFs acima de 50 MB ou 500 páginas podem ser baixados, mas não abertos no organizador. Fontes precisam estar instaladas no sistema.
