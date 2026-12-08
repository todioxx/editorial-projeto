import pymupdf as fitz
import pytest

from app.main import remove_selected_pdf_pages


def make_pdf_with_labeled_pages(count=4):
    document = fitz.open()
    for index in range(count):
        page = document.new_page()
        page.insert_text((72, 72), f"PAGE-{index + 1}")
    result = document.tobytes()
    document.close()
    return result


def test_remove_selected_pdf_pages_removes_only_requested_pages():
    source = make_pdf_with_labeled_pages()
    output, removed, remaining = remove_selected_pdf_pages(source, [1, 3])

    with fitz.open(stream=output, filetype="pdf") as document:
        assert len(document) == 2
        texts = [page.get_text() for page in document]

    assert removed == 2
    assert remaining == 2
    assert "PAGE-1" in texts[0]
    assert "PAGE-3" not in "\n".join(texts)
    assert "PAGE-2" not in "\n".join(texts)
    assert "PAGE-4" in texts[1]


def test_remove_selected_pdf_pages_accepts_one_page():
    output, removed, remaining = remove_selected_pdf_pages(make_pdf_with_labeled_pages(3), [1])

    with fitz.open(stream=output, filetype="pdf") as document:
        assert len(document) == 2
        assert "PAGE-1" in document[0].get_text()
        assert "PAGE-3" in document[1].get_text()

    assert (removed, remaining) == (1, 2)


@pytest.mark.parametrize(
    ("selected", "message"),
    [
        ([], "Marque pelo menos uma página"),
        ([0, 1, 2, 3], "precisa manter pelo menos uma página"),
        ([-1], "não existe neste PDF"),
        ([4], "não existe neste PDF"),
        (["1"], "seleção de páginas é inválida"),
        ([True], "seleção de páginas é inválida"),
    ],
)
def test_remove_selected_pdf_pages_rejects_invalid_selection(selected, message):
    with pytest.raises(ValueError, match=message):
        remove_selected_pdf_pages(make_pdf_with_labeled_pages(), selected)
