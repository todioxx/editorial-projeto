import fitz

from app.services.pdf_engine import make_pdf


def test_generated_pdf_has_clickable_note_and_return_links(tmp_path):
    source = (
        "A narrativa começa,2[[FEE:NOTE_REF:2]] e continua normalmente.\n"
        "\n[[FEE:NOTES_START]]\n"
        "[[FEE:NOTE:2]]\n"
        "2. Esta é a explicação relacionada ao trecho da narrativa.\n"
    )
    output = tmp_path / "notas-clicaveis.pdf"

    make_pdf("Livro de teste", "Autor de teste", source, output)

    with fitz.open(output) as document:
        page_texts = [page.get_text() for page in document]
        all_text = "\n".join(page_texts)
        goto_links = [
            link
            for page in document
            for link in page.get_links()
            if link.get("kind") == fitz.LINK_GOTO
        ]

    assert "Esta é a explicação relacionada" in all_text
    assert "[[FEE:" not in all_text
    assert len(goto_links) >= 2
    assert len({link.get("page") for link in goto_links}) >= 2
