from app.services.pdf_engine import _build_body_blocks, _chapter_toc_title, _strip_leading_source_toc


def test_summary_uses_real_title_when_chapter_name_is_on_same_line():
    source = "CAPÍTULO I — A chegada de Bentinho\nTexto do capítulo.\n"
    section = {"start_offset": 0}

    assert _chapter_toc_title("CAPÍTULO I — A chegada de Bentinho", section, source) == "A chegada de Bentinho"


def test_summary_does_not_infer_next_line_as_chapter_title():
    source = "CAPÍTULO II\n\nA chegada de Bentinho\nTexto do capítulo.\n"
    section = {"start_offset": 0}

    assert _chapter_toc_title("CAPÍTULO II", section, source) == "CAPÍTULO II"


def test_body_renders_explicit_chapter_name_only_once_and_not_as_prose():
    source = "CAPÍTULO I\n\nPlanejando\nTexto do capítulo.\n"
    sections = {
        0: {
            "kind": "chapter",
            "title": "Planejando",
            "start_offset": 0,
        }
    }

    blocks = _build_body_blocks(source, sections)

    assert blocks == [
        ("chapter", "Planejando", sections[0]),
        ("body", "Texto do capítulo.", None),
    ]


def test_body_supports_older_saved_section_with_explicit_two_line_title():
    source = "CAPÍTULO I\nPlanejando\nTexto do capítulo.\n"
    section = {
        "kind": "chapter",
        "title": "Planejando",
        "start_offset": 0,
    }

    blocks = _build_body_blocks(source, {0: section})

    assert blocks == [
        ("chapter", "Planejando", section),
        ("body", "Texto do capítulo.", None),
    ]



def test_body_keeps_first_narrative_paragraph_when_chapter_has_no_title():
    source = "CAPÍTULO I\nO Sr. Jones entrou na granja.\nSegundo período.\n"
    section = {
        "kind": "chapter",
        "title": "CAPÍTULO I",
        "start_offset": 0,
    }

    blocks = _build_body_blocks(source, {0: section})

    assert blocks == [
        ("chapter", "CAPÍTULO I", section),
        ("body", "O Sr. Jones entrou na granja. Segundo período.", None),
    ]


def test_body_does_not_skip_next_section_when_chapter_has_no_separate_title():
    source = "CAPÍTULO I\nSeção A\nTexto da seção.\n"
    chapter = {
        "kind": "chapter",
        "title": "CAPÍTULO I",
        "start_offset": 0,
        "end_offset": len("CAPÍTULO I\n"),
    }
    subsection = {"kind": "section_1", "title": "Seção A", "start_offset": len("CAPÍTULO I\n")}

    blocks = _build_body_blocks(source, {0: chapter, subsection["start_offset"]: subsection})

    assert blocks == [
        ("chapter", "CAPÍTULO I", chapter),
        ("section_1", "Seção A", subsection),
        ("body", "Texto da seção.", None),
    ]



def test_pdf_generation_cleanup_also_handles_legacy_imported_projects():
    source = (
        "A Arte da Guerra\n"
        "Sun Tzu\n\n"
        "SUMÁRIO\n"
        "I — Planejando\n\n"
        "CAPÍTULO I\n"
        "Planejando\n"
        "Texto do capítulo.\n"
    )
    chapter_offset = source.index("CAPÍTULO I")
    sections = [{
        "kind": "chapter",
        "title": "CAPÍTULO I",
        "start_offset": chapter_offset,
        "end_offset": len(source),
    }]

    cleaned, adjusted = _strip_leading_source_toc(source, sections)

    assert cleaned.startswith("CAPÍTULO I\nPlanejando")
    assert adjusted[0]["start_offset"] == 0
    assert adjusted[0]["end_offset"] == len(cleaned)
    # The caller's stored section object is not mutated.
    assert sections[0]["start_offset"] == chapter_offset


def test_pdf_generation_cleanup_keeps_front_matter_before_dedication():
    source = "Título\nSUMÁRIO\nI — Capítulo\nDEDICATÓRIA\nTexto.\n"
    sections = [{
        "kind": "dedication",
        "title": "DEDICATÓRIA",
        "start_offset": source.index("DEDICATÓRIA"),
        "end_offset": len(source),
    }]

    cleaned, adjusted = _strip_leading_source_toc(source, sections)

    assert cleaned == source
    assert adjusted[0]["start_offset"] == sections[0]["start_offset"]


def test_body_keeps_notes_as_ordinary_paragraphs_in_their_original_position():
    source = (
        "A narrativa começa,² e continua normalmente.\\n"
        "\\n"
        "2. Esta é a explicação relacionada ao trecho da narrativa.\\n"
        "\\n"
        "A narrativa prossegue depois da nota.\\n"
    )

    blocks = _build_body_blocks(source, {})

    assert blocks == [
        ("body", "A narrativa começa,² e continua normalmente.", None),
        ("body", "2. Esta é a explicação relacionada ao trecho da narrativa.", None),
        ("body", "A narrativa prossegue depois da nota.", None),
    ]
