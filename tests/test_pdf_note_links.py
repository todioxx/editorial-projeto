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



def test_notes_between_chapters_keep_later_chapter_in_toc_and_pdf(tmp_path):
    from app.services.fee_format import VERSION_MARKER, parse_fee_text

    source = (
        VERSION_MARKER + "\\n"
        "[[FEE:CHAPTER]]\\nCAPÍTULO I\\n"
        "[[FEE:CHAPTER_TITLE]]\\nPlanejando\\n"
        "A narrativa começa,1[[FEE:NOTE_REF:1]] e continua.\\n"
        "[[FEE:NOTES_START]]\\n"
        "NOTAS DO TRADUTOR\\n"
        "[[FEE:NOTE:1]] 1. Esta nota explica o trecho citado.\\n"
        "[[FEE:CHAPTER]]\\nCAPÍTULO II\\n"
        "[[FEE:CHAPTER_TITLE]]\\nConduzindo a guerra\\n"
        "O segundo capítulo continua normalmente.\\n"
    )
    parsed = parse_fee_text(source)
    output = tmp_path / "notas-entre-capitulos.pdf"

    make_pdf(
        "A Arte da Guerra",
        "Sun Tzu",
        parsed.text,
        output,
        sections=parsed.sections,
    )

    with fitz.open(output) as document:
        all_text = "\\n".join(page.get_text() for page in document)
        links = [
            link
            for page in document
            for link in page.get_links()
            if link.get("kind") == fitz.LINK_GOTO
        ]

    assert "II. Conduzindo a guerra" in all_text
    assert "O segundo capítulo continua normalmente." in all_text
    assert "Esta nota explica o trecho citado." in all_text
    assert "[[FEE:" not in all_text
    assert len(links) >= 2
