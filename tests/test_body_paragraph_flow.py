from app.services.pdf_engine import _build_body_blocks


def test_blank_line_inside_unfinished_sentence_does_not_create_paragraph():
    source = (
        "o coração simples e amoroso da infância; e como\n\n"
        "reuniria ao seu redor outras criancinhas."
    )

    blocks = _build_body_blocks(source, {})

    assert blocks == [
        ("body", "o coração simples e amoroso da infância; e como reuniria ao seu redor outras criancinhas.", None)
    ]


def test_sentence_ending_keeps_real_paragraph_boundary():
    source = "Primeiro parágrafo termina aqui.\n\nSegundo parágrafo começa aqui."

    blocks = _build_body_blocks(source, {})

    assert blocks == [
        ("body", "Primeiro parágrafo termina aqui.", None),
        ("body", "Segundo parágrafo começa aqui.", None),
    ]


def test_wrapped_pdf_lines_are_reflowed_with_spaces():
    source = "Uma linha visual do PDF\ncontinua na linha seguinte\nsem criar quebra forçada."

    blocks = _build_body_blocks(source, {})

    assert blocks == [
        ("body", "Uma linha visual do PDF continua na linha seguinte sem criar quebra forçada.", None)
    ]


def test_sentence_ending_before_closing_quote_starts_new_paragraph():
    source = '“A frase termina aqui.”\n\nA próxima começa.'

    blocks = _build_body_blocks(source, {})

    assert len(blocks) == 2
