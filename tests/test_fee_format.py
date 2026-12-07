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
    for section in result.sections:
        heading = result.text[section["start_offset"]:].splitlines()[0]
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
    assert result.warnings == []


def test_orphaned_fee_marker_returns_warning_without_fabricating_a_section():
    source = VERSION_MARKER + "\n[[FEE:CHAPTER]]\n"
    result = parse_fee_text(source)
    assert result.detected is True
    assert result.sections == []
    assert any("sem título" in warning for warning in result.warnings)



def test_chapter_summary_title_removes_chapter_prefix_from_inline_heading():
    source = (
        VERSION_MARKER + "\\n"
        "[[FEE:CHAPTER]]\\n"
        "CAPÍTULO I — A chegada de Bentinho\\n"
        "Texto do capítulo.\\n"
    )
    result = parse_fee_text(source)
    chapter = result.sections[0]
    assert chapter["title"] == "CAPÍTULO I — A chegada de Bentinho"
    assert chapter["summary_title"] == "A chegada de Bentinho"
    assert "CAPÍTULO I — A chegada de Bentinho" in result.text


def test_chapter_summary_title_uses_following_line_when_chapter_label_is_separate():
    source = (
        VERSION_MARKER + "\\n"
        "[[FEE:CHAPTER]]\\n"
        "CAPÍTULO II\\n"
        "\\n"
        "A chegada de Bentinho\\n"
        "Texto do capítulo.\\n"
    )
    result = parse_fee_text(source)
    chapter = result.sections[0]
    assert chapter["title"] == "CAPÍTULO II"
    assert chapter["summary_title"] == "A chegada de Bentinho"
    assert result.text.startswith("CAPÍTULO II\\n\\nA chegada de Bentinho")
