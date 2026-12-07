from app.services.fee_notes import extract_fee_notes, render_note_reference_markup
from app.services.fee_format import VERSION_MARKER, parse_fee_text


def test_extracts_endnotes_and_keeps_inline_reference_markers_in_body():
    source = (
        "O Sr. Jones, da Granja do Solar,2[[FEE:NOTE_REF:2]] havia saído.\n"
        "\n[[FEE:NOTES_START]]\n"
        "NOTAS\n"
        "[[FEE:NOTE:2]]\n"
        "2. O Sr. Jones, da Granja do Solar. Na história, Jones é Nicolau II.\n"
    )

    result = extract_fee_notes(source)

    assert "O Sr. Jones" in result["body_text"]
    assert "[[FEE:NOTE_REF:2]]" in result["body_text"]
    assert "[[FEE:NOTES_START]]" not in result["body_text"]
    assert result["preamble"] == "NOTAS"
    assert result["notes"] == [{
        "id": "2",
        "text": "2. O Sr. Jones, da Granja do Solar. Na história, Jones é Nicolau II."
    }]
    assert result["warnings"] == []


def test_multiple_calls_share_one_note_and_note_without_call_is_reported():
    source = (
        "Primeira chamada 2[[FEE:NOTE_REF:2]]. Segunda chamada 2[[FEE:NOTE_REF:2]].\n"
        "[[FEE:NOTES_START]]\n"
        "[[FEE:NOTE:2]]\n"
        "Nota dois.\n"
        "[[FEE:NOTE:8]]\n"
        "Nota oito.\n"
    )

    result = extract_fee_notes(source)

    assert result["reference_counts"] == {"2": 2}
    assert any("nota 8 não possui chamada" in item for item in result["warnings"])
    assert not any("nota 2 não possui chamada" in item for item in result["warnings"])


def test_orphaned_reference_and_duplicate_note_ids_are_reported():
    source = (
        "Chamada 9[[FEE:NOTE_REF:9]].\n"
        "[[FEE:NOTES_START]]\n"
        "[[FEE:NOTE:2]]\nNota A.\n"
        "[[FEE:NOTE:2]]\nNota B.\n"
    )

    result = extract_fee_notes(source)

    assert any("chamada da nota 9 não possui nota correspondente" in item for item in result["warnings"])
    assert any("numeração da nota 2 está duplicada" in item for item in result["warnings"])
    assert len(result["notes"]) == 2


def test_reference_markup_creates_small_superscript_internal_link_and_anchor():
    markup = render_note_reference_markup(
        "Texto,2[[FEE:NOTE_REF:2]] restante.",
        {"2"},
        {},
        {},
    )

    assert '<a name="note-ref-2-1"/>' in markup
    assert '<link href="#note-2"><super>2</super></link>' in markup
    assert "[[FEE:" not in markup


def test_unmatched_reference_marker_is_removed_without_creating_broken_link():
    markup = render_note_reference_markup(
        "Texto,9[[FEE:NOTE_REF:9]] restante.",
        set(),
        {},
        {},
    )

    assert "<super>9</super>" in markup
    assert "href=" not in markup
    assert "[[FEE:" not in markup


def test_malformed_empty_note_block_preserves_unclassified_text():
    source = "Narrativa.\n[[FEE:NOTES_START]]\nTexto sem marcador de nota.\n"

    result = extract_fee_notes(source)

    assert "Texto sem marcador de nota." in result["body_text"]
    assert result["notes"] == []
    assert any("nenhuma nota válida" in item for item in result["warnings"])


def test_fee_import_keeps_note_control_markers_for_pdf_generation():
    source = (
        VERSION_MARKER + "\n"
        "[[FEE:CHAPTER]]\nCAPÍTULO I\n"
        "Texto,2[[FEE:NOTE_REF:2]].\n"
        "[[FEE:NOTES_START]]\n"
        "[[FEE:NOTE:2]]\n2. Nota explicativa.\n"
    )

    result = parse_fee_text(source)

    assert result.detected is True
    assert "[[FEE:CHAPTER]]" not in result.text
    assert "[[FEE:NOTE_REF:2]]" in result.text
    assert "[[FEE:NOTES_START]]" in result.text
    assert "[[FEE:NOTE:2]]" in result.text



def test_inline_note_marker_and_note_block_between_chapters_are_supported():
    source = (
        VERSION_MARKER + "\\n"
        "[[FEE:CHAPTER]]\\nCAPÍTULO I\\n"
        "Texto do primeiro capítulo,1[[FEE:NOTE_REF:1]].\\n"
        "[[FEE:NOTES_START]]\\n"
        "NOTAS DO TRADUTOR\\n"
        "[[FEE:NOTE:1]] 1. Nota explicativa em linha com o marcador.\\n"
        "[[FEE:CHAPTER]]\\nCAPÍTULO II\\n"
        "[[FEE:CHAPTER_TITLE]]\\nConduzindo a guerra\\n"
        "Texto do segundo capítulo.\\n"
    )
    parsed = parse_fee_text(source)
    result = extract_fee_notes(
        parsed.text,
        section_offsets=[item["start_offset"] for item in parsed.sections],
    )

    assert result["notes"] == [{
        "id": "1",
        "text": "1. Nota explicativa em linha com o marcador."
    }]
    assert result["preamble"] == "NOTAS DO TRADUTOR"
    assert "CAPÍTULO II" in result["body_text"]
    assert "Conduzindo a guerra" in result["body_text"]
    assert "[[FEE:NOTE:1]]" not in result["body_text"]
    assert result["removed_ranges"]
    assert result["warnings"] == []
