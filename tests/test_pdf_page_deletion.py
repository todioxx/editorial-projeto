import pymupdf as fitz
import pytest
from fastapi.testclient import TestClient

from app import main
from app.main import app, remove_selected_pdf_pages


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
    assert "PAGE-3" in texts[1]
    assert "PAGE-2" not in "\n".join(texts)
    assert "PAGE-4" not in "\n".join(texts)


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


def test_pdf_page_editing_accumulates_deletions_and_exports_only_on_request(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "PDF_TOOL_DIR", tmp_path)
    source = make_pdf_with_labeled_pages(5)
    client = TestClient(app)
    upload = client.post("/api/pdf-tools/upload", files={"file": ("original.pdf", source, "application/pdf")})
    assert upload.status_code == 200
    token = upload.json()["token"]
    original_path = tmp_path / f"{token}.pdf"

    first = client.post(f"/api/pdf-tools/{token}/delete-pages", json={"selected_pages": [1]})
    assert first.status_code == 200
    assert first.json() == {"removed_pages": 1, "remaining_pages": 4}
    assert first.headers["content-type"].startswith("application/json")
    assert original_path.read_bytes() == source

    second = client.post(f"/api/pdf-tools/{token}/delete-pages", json={"selected_pages": [1, 2]})
    assert second.status_code == 200
    assert second.json()["remaining_pages"] == 2
    preview = client.get(f"/api/pdf-tools/{token}/pages/1/thumbnail")
    assert preview.status_code == 200

    exported = client.get(f"/api/pdf-tools/{token}/export")
    assert exported.status_code == 200
    with fitz.open(stream=exported.content, filetype="pdf") as document:
        assert len(document) == 2
        assert [page.get_text().strip() for page in document] == ["PAGE-1", "PAGE-5"]
    assert original_path.read_bytes() == source


def test_pdf_page_editing_can_undo_and_rejects_empty_selection_or_export(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "PDF_TOOL_DIR", tmp_path)
    client = TestClient(app)
    source = make_pdf_with_labeled_pages(3)
    upload = client.post("/api/pdf-tools/upload", files={"file": ("original.pdf", source, "application/pdf")})
    token = upload.json()["token"]

    empty = client.post(f"/api/pdf-tools/{token}/delete-pages", json={"selected_pages": []})
    assert empty.status_code == 422
    removed = client.post(f"/api/pdf-tools/{token}/delete-pages", json={"selected_pages": [1]})
    assert removed.status_code == 200
    undone = client.post(f"/api/pdf-tools/{token}/undo")
    assert undone.status_code == 200
    assert undone.json() == {"page_count": 3, "undo_available": False}
    with fitz.open(stream=client.get(f"/api/pdf-tools/{token}/export").content, filetype="pdf") as document:
        assert len(document) == 3

    no_undo = client.post(f"/api/pdf-tools/{token}/undo")
    assert no_undo.status_code == 409


def test_export_endpoint_rejects_a_missing_session(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "PDF_TOOL_DIR", tmp_path)
    response = TestClient(app).get("/api/pdf-tools/missing/export")
    assert response.status_code == 404
