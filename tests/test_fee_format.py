from app.services.fee_format import VERSION_MARKER, parse_fee_text


def test_plain_text_is_returned_unchanged_without_fee_header():
    source = "Título do livro\n\nTexto corrido.\n"
    result = parse_fee_text(source)
    assert result.detected is False
    assert result.text == source
    assert result.sections == []


def test_fee_markers_are_removed_and_offsets_point_to_original_heading_lines():
    source = (
        VERSION_MARKER + "\n"
        "Texto de abertura.\n\n"
        "[[FEE:PART]]\n"
        "PARTE PRIMEIRA\n\n"
        "[[FEE:CHAPTER]]\n"
        "CAPÍTULO I — O começo\n"
        "Primeiro parágrafo.\n\n"
        "[[FEE:SECTION_1]]\n"
        "A primeira subdivisão\n"
        "Texto da subdivisão.\n"
    )
    result = parse_fee_text(source)

    assert result.detected is True
    assert result.version == 1
    assert "[[FEE:" not in result.text
    assert result.text.startswith("Texto de abertura.\n\nPARTE PRIMEIRA")
    assert [item["kind"] for item in result.sections] == [
        "part", "chapter", "section_1"
    ]
    assert result.sections[1]["title"] == "O começo"
    for section in result.sections:
        heading = result.text[section["start_offset"]:].splitlines()[0]
        if section["kind"] != "chapter" or "CAPÍTULO" not in heading:
            assert heading == section["title"]
        assert section["origin"] == "fee"
        assert section["confirmed"] is True
    assert result.sections[0]["end_offset"] == result.sections[1]["start_offset"]


def test_fee_supports_nested_subsection_levels_and_special_sections():
    source = (
        VERSION_MARKER + "\n"
        "[[FEE:CHAPTER]]\nCapítulo I\n"
        "[[FEE:SECTION_1]]\nSeção A\n"
        "[[FEE:SECTION_2]]\nSeção A.1\n"
        "[[FEE:SECTION_3]]\nSeção A.1.a\n"
        "[[FEE:INTRODUCTION]]\nIntrodução\n"
        "[[FEE:AFTERWORD]]\nPosfácio\n"
    )
    result = parse_fee_text(source)
    assert [item["kind"] for item in result.sections] == [
        "chapter", "section_1", "section_2", "section_3",
        "introduction", "afterword",
    ]
    assert result.sections[0]["title"] == "Capítulo I"
    assert result.warnings == []


def test_orphaned_fee_marker_returns_warning_without_fabricating_a_section():
    source = VERSION_MARKER + "\n[[FEE:CHAPTER]]\n"
    result = parse_fee_text(source)
    assert result.detected is True
    assert result.sections == []
    assert any("sem título" in warning for warning in result.warnings)


def test_unmarked_line_after_bare_chapter_is_not_inferred_as_its_title():
    source = (
        VERSION_MARKER + "\n"
        "[[FEE:CHAPTER]]\n"
        "CAPÍTULO II\n"
        "\n"
        "A chegada de Bentinho\n"
        "Texto do capítulo.\n"
    )
    result = parse_fee_text(source)
    chapter = result.sections[0]
    assert chapter["title"] == "CAPÍTULO II"
    assert result.text.startswith("CAPÍTULO II\n\nA chegada de Bentinho")
    assert result.text[chapter["start_offset"]:].startswith("CAPÍTULO II")




def test_explicit_chapter_title_marker_sets_title_without_removing_source_text():
    source = (
        VERSION_MARKER + "\n"
        "[[FEE:CHAPTER]]\n"
        "CAPÍTULO I\n"
        "[[FEE:CHAPTER_TITLE]]\n"
        "O começo da jornada\n"
        "Primeiro parágrafo da narrativa.\n"
    )
    result = parse_fee_text(source)
    assert result.sections[0]["title"] == "O começo da jornada"
    assert "O começo da jornada\n" in result.text
    assert result.text.endswith("Primeiro parágrafo da narrativa.\n")


def test_chapter_without_explicit_title_keeps_chapter_identifier_as_title():
    source = (
        VERSION_MARKER + "\n"
        "[[FEE:CHAPTER]]\n"
        "CAPÍTULO I\n"
        "O Sr. Jones entrou na granja.\n"
    )
    result = parse_fee_text(source)
    assert result.sections[0]["title"] == "CAPÍTULO I"


def test_inline_chapter_title_becomes_saved_section_title():
    source = (
        VERSION_MARKER + "\n"
        "[[FEE:CHAPTER]]\n"
        "CAPÍTULO I — A chegada de Bentinho\n"
        "Texto do capítulo.\n"
    )
    result = parse_fee_text(source)
    assert result.sections[0]["title"] == "A chegada de Bentinho"


def test_leading_title_author_and_source_summary_are_removed_from_composition_text():
    source = (
        VERSION_MARKER + "\n"
        "A Arte da Guerra\n"
        "Sun Tzu\n\n"
        "SUMÁRIO\n"
        "I — Planejando\n"
        "II — Conduzindo a guerra\n\n"
        "[[FEE:CHAPTER]]\n"
        "CAPÍTULO I\n"
        "[[FEE:CHAPTER_TITLE]]\n"
        "Planejando\n"
        "Texto do primeiro capítulo.\n\n"
        "[[FEE:CHAPTER]]\n"
        "CAPÍTULO II\n"
        "[[FEE:CHAPTER_TITLE]]\n"
        "Conduzindo a guerra\n"
        "Texto do segundo capítulo.\n"
    )
    result = parse_fee_text(source)

    assert result.text.startswith("CAPÍTULO I\nPlanejando")
    assert "A Arte da Guerra" not in result.text
    assert "Sun Tzu" not in result.text
    assert "SUMÁRIO" not in result.text
    assert "I — Planejando" not in result.text
    assert [section["title"] for section in result.sections] == [
        "Planejando", "Conduzindo a guerra"
    ]
    assert [section["start_offset"] for section in result.sections] == [
        0, result.text.index("CAPÍTULO II")
    ]
    assert any("sumário original" in warning for warning in result.warnings)


def test_leading_summary_is_not_removed_when_first_marked_section_is_front_matter():
    source = (
        VERSION_MARKER + "\n"
        "Título e dados da obra\n"
        "SUMÁRIO\n"
        "I — Capítulo\n\n"
        "[[FEE:DEDICATION]]\n"
        "DEDICATÓRIA\n"
        "Texto da dedicatória.\n"
        "[[FEE:CHAPTER]]\n"
        "CAPÍTULO I\n"
        "Capítulo\n"
    )
    result = parse_fee_text(source)
    assert result.text.startswith("Título e dados da obra\nSUMÁRIO")



def test_inline_section_marker_with_heading_on_same_line_is_recognized():
    source = (
        VERSION_MARKER + "\n"
        "[[FEE:CHAPTER]] CAPÍTULO I\n"
        "Texto do capítulo.\n"
    )

    result = parse_fee_text(source)

    assert result.detected is True
    assert len(result.sections) == 1
    assert result.sections[0]["kind"] == "chapter"
    assert result.sections[0]["title"] == "CAPÍTULO I"
    assert result.text.startswith("CAPÍTULO I\n")
    assert "[[FEE:CHAPTER]]" not in result.text
    assert result.text[result.sections[0]["start_offset"]:].startswith("CAPÍTULO I")


def test_inline_chapter_marker_keeps_chapter_title_and_following_note_reference():
    source = (
        VERSION_MARKER + "\n"
        "[[FEE:CHAPTER]] CAPÍTULO I\n"
        "O Sr. Jones, da Granja do Solar,2[[FEE:NOTE_REF:2]] havia saído.\n"
    )

    result = parse_fee_text(source)

    assert len(result.sections) == 1
    assert result.sections[0]["title"] == "CAPÍTULO I"
    assert "2[[FEE:NOTE_REF:2]]" in result.text
    assert "[[FEE:CHAPTER]]" not in result.text
