from app.services.pdf_import import clean_repeated_margins, _normalize_page_text


def test_normalize_joins_hyphenated_line_breaks_and_keeps_paragraphs():
    assert _normalize_page_text("litera-\ntura\n\nSegundo parágrafo") == "literatura\n\nSegundo parágrafo"


def test_cleanup_removes_only_repeated_short_lines_and_page_numbers():
    pages = [
        "Título do site\nCapítulo I\nTexto da primeira página\n1",
        "Título do site\nContinuação do texto\n2",
        "Título do site\nOutro trecho\n3",
    ]
    result = clean_repeated_margins(pages)
    assert "Título do site" not in result
    assert "Texto da primeira página" in result
    assert "Continuação do texto" in result
    assert "Outro trecho" in result


def test_cleanup_preserves_non_repeated_body_lines():
    result = clean_repeated_margins(["Uma frase importante\nOutra frase"])
    assert "Uma frase importante" in result
    assert "Outra frase" in result
