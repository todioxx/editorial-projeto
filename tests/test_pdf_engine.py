from app.services.pdf_engine import _chapter_toc_title


def test_summary_uses_real_title_when_chapter_name_is_on_same_line():
    source = "CAPÍTULO I — A chegada de Bentinho\\nTexto do capítulo.\\n"
    section = {"start_offset": 0}

    assert _chapter_toc_title("CAPÍTULO I — A chegada de Bentinho", section, source) == "A chegada de Bentinho"


def test_summary_uses_next_non_empty_line_when_chapter_name_is_separate():
    source = "CAPÍTULO II\\n\\nA chegada de Bentinho\\nTexto do capítulo.\\n"
    section = {"start_offset": 0}

    assert _chapter_toc_title("CAPÍTULO II", section, source) == "A chegada de Bentinho"


def test_summary_keeps_nonstandard_chapter_heading_unchanged():
    source = "PRIMEIRO CAPÍTULO\\nTexto do capítulo.\\n"
    section = {"start_offset": 0}

    assert _chapter_toc_title("PRIMEIRO CAPÍTULO", section, source) == "PRIMEIRO CAPÍTULO"
