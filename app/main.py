from pathlib import Path
import json
import re
import shutil
import uuid
from fastapi import FastAPI, HTTPException, UploadFile, File, Query, Body
from fastapi.responses import HTMLResponse, FileResponse, Response
from pypdf import PdfReader, PdfWriter
import pymupdf as fitz
from fastapi.staticfiles import StaticFiles
from app.database import (
    init_db, list_projects, create_project, save_source,
    save_project_metadata, get_project, WORKSPACE, duplicate_project, delete_project,
    clear_project_preface, get_project_sections, replace_project_sections,
    get_project_content, save_project_content,
    get_project_page_layout, save_project_page_layout,
    get_project_page_element_edits, save_project_page_element_edits,
    clear_project_page_element_edits, get_technical_sheet_defaults, save_technical_sheet_defaults,
)
from app.schemas import ProjectCreate, BookMetadata, StructureUpdate, EditorContentUpdate
from app.services.book_search import router as book_search_router
from app.services.pdf_engine import make_pdf

ROOT = Path(__file__).resolve().parent
app = FastAPI(title="Editorial Engine", version="1.4.0")
from app.services.library_locator import router as library_router
app.include_router(book_search_router)
app.include_router(library_router)
from app.services.ebook_conversion import router as ebook_router
app.include_router(ebook_router)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


@app.on_event("startup")
def startup():
    init_db()


@app.get("/", response_class=HTMLResponse)
def home():
    return (ROOT / "static" / "index.html").read_text(encoding="utf-8")


@app.get("/api/health")
def health():
    return {"status": "ok", "version": "1.4.0"}


@app.get("/api/projects")
def projects():
    items = list_projects()
    for item in items:
        item["has_source"] = bool(item.get("source_text", "").strip())
        item.pop("source_text", None)
    return items


@app.post("/api/projects")
def new_project(payload: ProjectCreate):
    project_id = create_project(payload.title, payload.author)
    project_dir = WORKSPACE / f"project_{project_id}"
    project_dir.mkdir(parents=True, exist_ok=True)
    return {"id": project_id, "title": payload.title, "author": payload.author}


@app.get("/api/projects/{project_id}/content")
def get_editor_content(project_id: int):
    project = get_project(project_id)
    if not project:
        raise HTTPException(404, "Projeto não encontrado.")
    working_text = get_project_content(project)
    return {
        "original_text": project.get("source_text", ""),
        "text": working_text,
        "is_edited": project.get("edited_text") is not None,
        "characters": len(working_text),
    }


@app.put("/api/projects/{project_id}/content")
def update_editor_content(project_id: int, payload: EditorContentUpdate):
    project = get_project(project_id)
    if not project:
        raise HTTPException(404, "Projeto não encontrado.")
    previous_text = get_project_content(project)
    if payload.text != previous_text:
        try:
            save_project_content(project_id, payload.text)
            # Offsets point into the old text. Never silently reuse a stale structure.
            replace_project_sections(project_id, [])
        except ValueError as error:
            raise HTTPException(404, str(error))
    return {
        "message": "Texto de trabalho salvo. O TXT original foi preservado.",
        "characters": len(payload.text),
        "structure_reset": payload.text != previous_text,
    }


@app.get("/api/projects/{project_id}/structure")
def get_project_structure(project_id: int):
    project = get_project(project_id)
    if not project:
        raise HTTPException(404, "Projeto não encontrado.")
    working_text = get_project_content(project)
    return {"sections": get_project_sections(project_id), "characters": len(working_text)}


@app.put("/api/projects/{project_id}/structure")
def update_project_structure(project_id: int, payload: StructureUpdate):
    project = get_project(project_id)
    if not project:
        raise HTTPException(404, "Projeto não encontrado.")
    working_text = get_project_content(project)
    source_length = len(working_text)
    sections = sorted([item.dict() for item in payload.sections], key=lambda item: item["start_offset"])
    previous_start = -1
    allowed_kinds = {
        "chapter", "part", "introduction", "preface", "afterword",
        "dedication", "epigraph", "summary",
        "section_1", "section_2", "section_3"
    }
    source_text = working_text
    for section in sections:
        if section["start_offset"] >= source_length or section["end_offset"] > source_length:
            raise HTTPException(422, "A posição de uma seção está fora do texto importado.")
        if section["end_offset"] < section["start_offset"]:
            raise HTTPException(422, "O fim de uma seção não pode anteceder seu início.")
        if section["start_offset"] <= previous_start:
            raise HTTPException(422, "Existem duas seções na mesma posição.")
        if section["start_offset"] > 0 and source_text[section["start_offset"] - 1] not in " \t\r\n":
            raise HTTPException(422, "A posição precisa apontar para o início de uma linha.")
        if section["kind"] not in allowed_kinds:
            raise HTTPException(422, "Tipo de seção inválido.")
        if not section["title"].strip():
            raise HTTPException(422, "Toda seção precisa ter um título.")
        previous_start = section["start_offset"]
    for index, section in enumerate(sections):
        section["end_offset"] = sections[index + 1]["start_offset"] if index + 1 < len(sections) else source_length
        section["confirmed"] = True
        section["origin"] = "manual"
    saved = replace_project_sections(project_id, sections)
    return {"sections": saved, "message": "Estrutura editorial salva."}


@app.put("/api/projects/{project_id}/metadata")
def update_metadata(project_id: int, metadata: BookMetadata):
    project = get_project(project_id)
    if not project:
        raise HTTPException(404, "Projeto não encontrado.")
    title = metadata.title.strip()
    author = metadata.author.strip()
    if not title:
        raise HTTPException(422, "Informe o título do livro.")
    save_project_metadata(
        project_id, title, author, metadata.subtitle, metadata.year, metadata.preface,
        metadata.genre, metadata.edition_note, metadata.audience,
        metadata.organization, metadata.edition_date
    )
    return {"message": "Informações salvas.", "id": project_id}


@app.delete("/api/projects/{project_id}/preface")
def clear_legacy_preface(project_id: int):
    project = get_project(project_id)
    if not project:
        raise HTTPException(404, "Projeto não encontrado.")
    try:
        edition_note = clear_project_preface(project_id)
    except ValueError as error:
        raise HTTPException(404, str(error))
    return {"message": "Prefácio armazenado removido.", "edition_note": edition_note}


@app.post("/api/projects/{project_id}/duplicate")
def duplicate_project_endpoint(project_id: int):
    project = get_project(project_id)
    if not project:
        raise HTTPException(404, "Projeto não encontrado.")
    new_id = duplicate_project(project_id)
    source_dir = WORKSPACE / f"project_{project_id}"
    target_dir = WORKSPACE / f"project_{new_id}"
    target_dir.mkdir(parents=True, exist_ok=True)
    if (source_dir / "source.txt").exists():
        shutil.copy2(source_dir / "source.txt", target_dir / "source.txt")
    return {"id": new_id, "message": "Projeto duplicado."}


@app.delete("/api/projects/{project_id}")
def delete_project_endpoint(project_id: int):
    if not delete_project(project_id):
        raise HTTPException(404, "Projeto não encontrado.")
    shutil.rmtree(WORKSPACE / f"project_{project_id}", ignore_errors=True)
    return {"message": "Projeto excluído."}




PDF_TOOL_MAX_BYTES = 50 * 1024 * 1024
PDF_TOOL_DIR = WORKSPACE / "pdf_tools"


def _pdf_tool_path(token: str) -> Path:
    try:
        safe_token = str(uuid.UUID(token))
    except (ValueError, TypeError, AttributeError):
        raise HTTPException(404, "Sessão de PDF não encontrada.")
    path = PDF_TOOL_DIR / f"{safe_token}.pdf"
    if not path.is_file():
        raise HTTPException(404, "O PDF importado não está mais disponível. Importe-o novamente.")
    return path


def _pdf_tool_working_path(token: str) -> Path:
    """Return the current working copy, falling back to the untouched upload."""
    original_path = _pdf_tool_path(token)
    working_path = PDF_TOOL_DIR / f"{Path(token).name}.working.pdf"
    return working_path if working_path.is_file() else original_path


def _pdf_tool_undo_paths(token: str) -> list[Path]:
    safe_token = Path(token).name
    return sorted(PDF_TOOL_DIR.glob(f"{safe_token}.undo.*.pdf"), key=lambda path: int(path.stem.rsplit(".", 1)[-1]))


@app.post("/api/pdf-tools/upload")
async def upload_pdf_for_page_editing(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Selecione um arquivo PDF.")
    raw = await file.read(PDF_TOOL_MAX_BYTES + 1)
    if len(raw) > PDF_TOOL_MAX_BYTES:
        raise HTTPException(413, "O PDF ultrapassa o limite de 50 MB.")
    try:
        with fitz.open(stream=raw, filetype="pdf") as document:
            if document.needs_pass:
                raise HTTPException(422, "Este PDF está protegido por senha. Remova a proteção antes de importar.")
            page_count = len(document)
            if page_count < 1:
                raise HTTPException(422, "O PDF não contém páginas.")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(422, "Não foi possível abrir este arquivo. Verifique se é um PDF válido.")
    token = str(uuid.uuid4())
    PDF_TOOL_DIR.mkdir(parents=True, exist_ok=True)
    (PDF_TOOL_DIR / f"{token}.pdf").write_bytes(raw)
    return {
        "token": token,
        "page_count": page_count,
        "filename": Path(file.filename).name,
        "message": "PDF carregado. Selecione as páginas que deseja excluir.",
    }




@app.post("/api/pdf-tools/{token}/merge")
async def merge_pdf_into_session(token: str, file: UploadFile = File(...)):
    """Prepend a newly uploaded PDF to the current working document."""
    path = _pdf_tool_working_path(token)
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Selecione um arquivo PDF.")
    raw = await file.read(PDF_TOOL_MAX_BYTES + 1)
    if len(raw) > PDF_TOOL_MAX_BYTES:
        raise HTTPException(413, "O PDF ultrapassa o limite de 50 MB.")
    try:
        with fitz.open(stream=raw, filetype="pdf") as incoming:
            if incoming.needs_pass:
                raise HTTPException(422, "Este PDF está protegido por senha. Remova a proteção antes de juntar.")
            added_pages = len(incoming)
            if added_pages < 1:
                raise HTTPException(422, "O PDF não contém páginas.")
            with fitz.open(path) as current:
                current_pages = len(current)
                output = fitz.open()
                output.insert_pdf(incoming)
                output.insert_pdf(current)
                result = output.tobytes(garbage=4, deflate=True)
                output.close()
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(422, "Não foi possível abrir este arquivo. Verifique se é um PDF válido.")
    undo_paths = _pdf_tool_undo_paths(token)
    undo_path = PDF_TOOL_DIR / f"{Path(token).name}.undo.{len(undo_paths) + 1}.pdf"
    undo_path.write_bytes(path.read_bytes())
    working_path = PDF_TOOL_DIR / f"{Path(token).name}.working.pdf"
    working_path.write_bytes(result)
    with fitz.open(stream=result, filetype="pdf") as updated:
        return {
            "page_count": len(updated),
            "added_pages": added_pages,
            "filename": Path(file.filename).name,
            "undo_available": True,
        }


@app.get("/api/pdf-tools/{token}/pages/{page_index}/thumbnail")
def pdf_page_thumbnail(token: str, page_index: int, full: bool = False):
    path = _pdf_tool_working_path(token)
    try:
        with fitz.open(path) as document:
            if page_index < 0 or page_index >= len(document):
                raise HTTPException(404, "Página não encontrada.")
            page = document.load_page(page_index)
            longest_side = max(float(page.rect.width), float(page.rect.height), 1.0)
            scale = min(2.0, 1440.0 / longest_side) if full else min(0.42, 240.0 / longest_side)
            pixmap = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
            image_bytes = pixmap.tobytes("jpeg", jpg_quality=68)
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(422, f"Não foi possível visualizar a página: {error}")
    return Response(content=image_bytes, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


def remove_selected_pdf_pages(pdf_bytes: bytes, selected_pages: list[int]) -> tuple[bytes, int, int]:
    if not isinstance(selected_pages, list) or not selected_pages:
        raise ValueError("Marque pelo menos uma página para excluir.")
    if any(type(index) is not int for index in selected_pages):
        raise ValueError("A seleção de páginas é inválida.")
    page_indexes = sorted(set(selected_pages), reverse=True)
    with fitz.open(stream=pdf_bytes, filetype="pdf") as document:
        page_count = len(document)
        if any(index < 0 or index >= page_count for index in page_indexes):
            raise ValueError("Uma das páginas selecionadas não existe neste PDF.")
        if len(page_indexes) >= page_count:
            raise ValueError("O PDF precisa manter pelo menos uma página.")
        for index in page_indexes:
            document.delete_page(index)
        output = document.tobytes(garbage=4, deflate=True)
    return output, len(page_indexes), page_count - len(page_indexes)


@app.post("/api/pdf-tools/{token}/delete-pages")
def delete_pdf_pages(token: str, payload: dict = Body(...)):
    path = _pdf_tool_working_path(token)
    selected = payload.get("selected_pages") if isinstance(payload, dict) else None
    try:
        output, removed_count, remaining_count = remove_selected_pdf_pages(path.read_bytes(), selected)
    except ValueError as error:
        raise HTTPException(422, str(error))
    except Exception as error:
        raise HTTPException(422, f"Não foi possível remover as páginas: {error}")
    undo_paths = _pdf_tool_undo_paths(token)
    undo_path = PDF_TOOL_DIR / f"{Path(token).name}.undo.{len(undo_paths) + 1}.pdf"
    undo_path.write_bytes(path.read_bytes())
    working_path = PDF_TOOL_DIR / f"{Path(token).name}.working.pdf"
    working_path.write_bytes(output)
    return Response(
        content=json.dumps({"removed_pages": removed_count, "remaining_pages": remaining_count}),
        media_type="application/json",
        headers={
            "X-Removed-Pages": str(removed_count),
            "X-Remaining-Pages": str(remaining_count),
        },
    )


@app.post("/api/pdf-tools/{token}/organize-pages")
def organize_pdf_pages(token: str, payload: dict = Body(...)):
    """Apply one page operation to the working copy; the uploaded PDF stays untouched."""
    path = _pdf_tool_working_path(token)
    action = payload.get("action") if isinstance(payload, dict) else None
    try:
        with fitz.open(path) as document:
            count = len(document)
            if action == "reorder":
                order = payload.get("order")
                if (not isinstance(order, list) or len(order) != count
                        or any(type(index) is not int for index in order)
                        or sorted(order) != list(range(count))):
                    raise HTTPException(422, "A nova ordem das páginas é inválida.")
                # Reorder by moving current pages, tracking their original indexes.
                # This avoids Document.index_of, which is unavailable in some PyMuPDF versions.
                current_order = list(range(count))
                for target_index, original_index in enumerate(order):
                    current_index = current_order.index(original_index)
                    if current_index != target_index:
                        document.move_page(current_index, target_index)
                        moved = current_order.pop(current_index)
                        current_order.insert(target_index, moved)
            elif action in {"rotate", "duplicate", "blank"}:
                index = payload.get("index")
                if action != "blank" and (type(index) is not int or index < 0 or index >= count):
                    raise HTTPException(422, "A página selecionada não existe.")
                if action == "rotate":
                    page = document[index]
                    page.set_rotation((page.rotation + 90) % 360)
                elif action == "duplicate":
                    document.fullcopy_page(index, to= index + 1)
                else:
                    page = document[-1] if index is None else document[index]
                    insert_at = len(document) if index is None else index + 1
                    document.new_page(pno=insert_at, width=page.rect.width, height=page.rect.height)
            else:
                raise HTTPException(422, "Operação de página desconhecida.")

            if len(document) < 1:
                raise HTTPException(422, "O documento precisa ter pelo menos uma página.")
            result = document.tobytes(garbage=1, deflate=False)

        undo_paths = _pdf_tool_undo_paths(token)
        undo_path = PDF_TOOL_DIR / f"{Path(token).name}.undo.{len(undo_paths) + 1}.pdf"
        undo_path.write_bytes(path.read_bytes())
        working_path = PDF_TOOL_DIR / f"{Path(token).name}.working.pdf"
        working_path.write_bytes(result)
        with fitz.open(stream=result, filetype="pdf") as updated:
            return {"page_count": len(updated), "undo_available": True, "action": action}
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(422, f"Não foi possível organizar as páginas: {error}")

@app.post("/api/pdf-tools/{token}/image-pages")
async def insert_pdf_image_pages(token: str, files: list[UploadFile] = File(...)):
    """Prepend image pages with lossless image data and reliable PDF embedding."""
    import io
    from PIL import Image, ImageOps, UnidentifiedImageError

    path = _pdf_tool_working_path(token)
    if not files or len(files) > 50:
        raise HTTPException(422, "Selecione entre 1 e 50 imagens por vez.")

    images = []
    for file in files:
        if file.content_type not in {"image/jpeg", "image/png", "image/webp"}:
            raise HTTPException(422, "Selecione imagens JPG, PNG ou WebP.")
        raw = await file.read(20 * 1024 * 1024 + 1)
        if len(raw) > 20 * 1024 * 1024:
            raise HTTPException(413, "Cada imagem deve ter até 20 MB.")
        try:
            with Image.open(io.BytesIO(raw)) as source:
                if source.width * source.height > 40000000:
                    raise HTTPException(422, "Cada imagem deve ter até 40 megapixels.")
                orientation = source.getexif().get(274, 1)
                image = ImageOps.exif_transpose(source)
                # Keep JPEG bytes untouched when no EXIF rotation is needed.
                # PNG is a lossless fallback for formats/orientations requiring decoding.
                if source.format == "JPEG" and orientation == 1:
                    images.append((raw, "jpeg"))
                else:
                    image = image.convert("RGBA" if "A" in image.getbands() else "RGB")
                    buffer = io.BytesIO()
                    image.save(buffer, format="PNG", compress_level=1)
                    images.append((buffer.getvalue(), "png"))
        except HTTPException:
            raise
        except (UnidentifiedImageError, OSError, ValueError):
            raise HTTPException(422, "Não foi possível abrir uma das imagens.")

    try:
        with fitz.open(path) as source:
            current_count = len(source)
            page_rect = source[0].rect
            # Insert into the open document at index zero, reverse order to preserve selection order.
            for image_bytes, image_type in reversed(images):
                page = source.new_page(pno=0, width=page_rect.width, height=page_rect.height)
                page.insert_image(page.rect, stream=image_bytes, keep_proportion=False)
            result = source.tobytes(garbage=1, deflate=False)
            count = len(source)

        undo_paths = _pdf_tool_undo_paths(token)
        undo_path = PDF_TOOL_DIR / f"{Path(token).name}.undo.{len(undo_paths) + 1}.pdf"
        undo_path.write_bytes(path.read_bytes())
        (PDF_TOOL_DIR / f"{Path(token).name}.working.pdf").write_bytes(result)
        return {"page_count": count, "added_pages": len(images), "undo_available": True}
    except HTTPException:
        raise
    except Exception as error:
        # Log the underlying exception locally while keeping the API response safe.
        import logging
        logging.exception("Falha ao adicionar páginas de imagem ao PDF")
        raise HTTPException(422, "Não foi possível adicionar as imagens ao PDF. Confira o terminal para ver o erro detalhado.") from error

@app.post("/api/pdf-tools/{token}/undo")
def undo_pdf_page_deletion(token: str):
    _pdf_tool_path(token)
    undo_paths = _pdf_tool_undo_paths(token)
    if not undo_paths:
        raise HTTPException(409, "Não há exclusões para desfazer.")
    undo_path = undo_paths[-1]
    working_path = PDF_TOOL_DIR / f"{Path(token).name}.working.pdf"
    restored = undo_path.read_bytes()
    undo_path.unlink()
    original_path = PDF_TOOL_DIR / f"{Path(token).name}.pdf"
    if restored == original_path.read_bytes():
        working_path.unlink(missing_ok=True)
    else:
        working_path.write_bytes(restored)
    with fitz.open(stream=restored, filetype="pdf") as document:
        page_count = len(document)
    return {"page_count": page_count, "undo_available": bool(_pdf_tool_undo_paths(token))}


@app.get("/api/pdf-tools/{token}/export")
def export_pdf_page_editing_session(token: str):
    path = _pdf_tool_working_path(token)
    try:
        with fitz.open(path) as document:
            if len(document) < 1:
                raise HTTPException(422, "O PDF precisa manter pelo menos uma página.")
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(422, f"Não foi possível exportar o PDF: {error}")
    return FileResponse(path, media_type="application/pdf", filename="pdf-organizado.pdf")


@app.delete("/api/pdf-tools/{token}")
def discard_pdf_page_editing_session(token: str):
    path = _pdf_tool_path(token)
    path.unlink(missing_ok=True)
    for related_path in [PDF_TOOL_DIR / f"{Path(token).name}.working.pdf", *_pdf_tool_undo_paths(token)]:
        related_path.unlink(missing_ok=True)
    return {"message": "Arquivo temporário descartado."}




EDITABLE_PDF_FONTS = {"helv", "hebo", "heit", "hebi", "tiro", "tibo", "tiit", "tibi", "cour", "cobo", "coit", "cobi"}
EDITABLE_TEXT_ALIGNMENTS = {"left": fitz.TEXT_ALIGN_LEFT, "center": fitz.TEXT_ALIGN_CENTER, "right": fitz.TEXT_ALIGN_RIGHT}


def _page_text_blocks(page) -> list[dict]:
    """Extract editable text blocks and their geometry from a source PDF page."""
    result = []
    for block_index, block in enumerate(page.get_text("dict").get("blocks", [])):
        if block.get("type") != 0:
            continue
        lines = block.get("lines", [])
        text_lines = []
        spans = []
        for line in lines:
            line_text = "".join(span.get("text", "") for span in line.get("spans", []))
            if line_text:
                text_lines.append(line_text)
            spans.extend(line.get("spans", []))
        text = "\n".join(text_lines).strip()
        if not text or not spans:
            continue
        first = spans[0]
        color_value = int(first.get("color", 0))
        color = "#{:02x}{:02x}{:02x}".format(
            (color_value >> 16) & 255, (color_value >> 8) & 255, color_value & 255
        )
        source_font = str(first.get("font", "")).lower()
        font = "helv" if any(token in source_font for token in ("sans", "arial", "helvetica")) else "tiro"
        bbox = [round(float(value), 2) for value in block["bbox"]]
        centered = abs(((bbox[0] + bbox[2]) / 2) - (float(page.rect.width) / 2)) < 12
        result.append({
            "block_index": block_index,
            "text": text,
            "bbox": bbox,
            "page_size": [float(page.rect.width), float(page.rect.height)],
            "font_size": round(float(first.get("size", 11)), 1),
            "font": font,
            "color": color,
            "align": "center" if centered else "left",
        })
    return result


def _validated_element_edit(raw: dict, valid_blocks: dict[int, dict]) -> dict:
    if not isinstance(raw, dict):
        raise ValueError("Elemento de texto inválido.")
    block_index = raw.get("block_index")
    if not isinstance(block_index, int) or block_index not in valid_blocks:
        raise ValueError("O bloco selecionado não existe mais nesta página. Atualize a prévia.")
    text = raw.get("text", "")
    if not isinstance(text, str) or len(text) > 12000:
        raise ValueError("O texto do elemento deve ter até 12.000 caracteres.")
    try:
        font_size = float(raw.get("font_size", valid_blocks[block_index]["font_size"]))
    except (TypeError, ValueError):
        raise ValueError("Tamanho de fonte inválido.")
    if not 5 <= font_size <= 48:
        raise ValueError("O tamanho da fonte deve ficar entre 5 e 48 pontos.")
    font = str(raw.get("font", "tiro"))
    if font not in EDITABLE_PDF_FONTS:
        raise ValueError("Família tipográfica não permitida.")
    color = str(raw.get("color", "#24211d"))
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
        raise ValueError("Cor inválida. Use o formato hexadecimal #RRGGBB.")
    align = str(raw.get("align", "left"))
    if align not in EDITABLE_TEXT_ALIGNMENTS:
        raise ValueError("Alinhamento inválido.")
    bbox = raw.get("bbox", valid_blocks[block_index]["bbox"])
    if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
        raise ValueError("Posição ou dimensões do bloco inválidas.")
    try:
        bbox = [float(value) for value in bbox]
    except (TypeError, ValueError):
        raise ValueError("Posição ou dimensões do bloco inválidas.")
    page_width, page_height = valid_blocks[block_index]["page_size"]
    if (bbox[0] < 0 or bbox[1] < 0 or bbox[2] > page_width or bbox[3] > page_height
            or bbox[2] - bbox[0] < 15 or bbox[3] - bbox[1] < 8):
        raise ValueError("O elemento precisa permanecer dentro da página e ter dimensões válidas.")
    return {
        "source_page": int(raw.get("source_page", 0)),
        "block_index": block_index,
        "bbox": [round(value, 2) for value in bbox],
        "text": text,
        "font_size": font_size,
        "font": font,
        "color": color.lower(),
        "align": align,
    }


def _fit_text_frame(page, edit: dict) -> dict:
    """Expand an edited text frame automatically; reduce type size only as a last resort."""
    if not edit.get("text", "").strip():
        return edit

    x0, y0, x1, y1 = [float(value) for value in edit["bbox"]]
    page_height = float(page.rect.height)
    max_bottom = page_height - 8.0
    font_size = float(edit["font_size"])

    def measure(bottom: float, size: float) -> float:
        probe = fitz.open()
        try:
            probe_page = probe.new_page(width=float(page.rect.width), height=page_height)
            return probe_page.insert_textbox(
                fitz.Rect(x0, y0, x1, bottom),
                edit["text"],
                fontname=edit["font"],
                fontsize=size,
                align=EDITABLE_TEXT_ALIGNMENTS[edit["align"]],
                lineheight=1.15,
            )
        finally:
            probe.close()

    bottom = min(max_bottom, max(y1, y0 + 8.0))
    spare = measure(bottom, font_size)
    while spare < 0 and bottom < max_bottom:
        bottom = min(max_bottom, bottom + max(3.0, -spare + 2.0))
        spare = measure(bottom, font_size)

    if spare < 0:
        # Preserve the user's chosen size whenever possible. Shrinking is a
        # fallback for text that cannot fit in the remaining page height.
        while font_size > 5.0 and spare < 0:
            font_size = max(5.0, font_size - 0.5)
            spare = measure(max_bottom, font_size)
        bottom = max_bottom

    if spare < 0:
        raise ValueError(
            "Este texto é maior do que o espaço restante da página, mesmo após "
            "ajustar a caixa. Divida o conteúdo pelo Editor do texto do livro "
            "para que o motor editorial o distribua entre páginas."
        )

    edit["bbox"] = [round(x0, 2), round(y0, 2), round(x1, 2), round(bottom, 2)]
    edit["font_size"] = round(font_size, 1)
    return edit


def _apply_page_element_edits(document, page_index: int, edits: list[dict]):
    """Redact selected original text blocks and write their edited replacements."""
    if not edits:
        return
    if page_index < 0 or page_index >= len(document):
        raise ValueError("Página de origem não encontrada.")
    page = document.load_page(page_index)
    blocks = {item["block_index"]: item for item in _page_text_blocks(page)}
    normalized = []
    for edit in edits:
        block_index = int(edit["block_index"])
        if block_index not in blocks:
            raise ValueError("Um bloco de texto não existe mais na página. Gere uma nova prévia.")
        original_rect = fitz.Rect(blocks[block_index]["bbox"])
        target_rect = fitz.Rect(edit.get("bbox", blocks[block_index]["bbox"]))
        normalized.append((edit, original_rect, target_rect))
    for _, original_rect, _ in normalized:
        page.add_redact_annot(original_rect, fill=(1, 1, 1), cross_out=False)
    page.apply_redactions(images=0, graphics=0)
    for edit, _, rect in normalized:
        if not edit["text"]:
            continue
        color = edit["color"].lstrip("#")
        rgb = tuple(int(color[index:index + 2], 16) / 255 for index in (0, 2, 4))
        spare = page.insert_textbox(
            rect,
            edit["text"],
            fontname=edit["font"],
            fontsize=float(edit["font_size"]),
            color=rgb,
            align=EDITABLE_TEXT_ALIGNMENTS[edit["align"]],
            lineheight=1.15,
        )
        if spare < 0:
            raise ValueError(
                "O novo texto não cabe na área original. Reduza o texto ou o tamanho da fonte."
            )


def _reflow_blocks_below(document, page_index: int, edits: list[dict], changed_block_index: int, prior_edits: dict[int, dict]) -> list[dict]:
    """Flow following text blocks downward only when the expanded frame collides with them."""
    page = document.load_page(page_index)
    blocks = {item["block_index"]: item for item in _page_text_blocks(page)}
    changed = next((item for item in edits if int(item["block_index"]) == changed_block_index), None)
    original = blocks.get(changed_block_index)
    if changed is None or original is None:
        return edits
    previous = prior_edits.get(changed_block_index, original)
    old_bbox = previous.get("bbox", original["bbox"])
    delta = float(changed["bbox"][3]) - float(old_bbox[3])
    if delta <= 0.5:
        return edits
    page_height = float(page.rect.height)
    by_index = {int(item["block_index"]): item for item in edits}
    cursor = float(changed["bbox"][3])
    following = sorted(
        (block for index, block in blocks.items()
         if index != changed_block_index and float(block["bbox"][1]) >= float(old_bbox[3]) - 1.0),
        key=lambda block: float(block["bbox"][1]),
    )
    for block in following:
        block_index = int(block["block_index"])
        existing = by_index.get(block_index)
        current_bbox = list(existing["bbox"] if existing else block["bbox"])
        if current_bbox[1] < cursor:
            shift = cursor - float(current_bbox[1])
            moved = [current_bbox[0], current_bbox[1] + shift,
                     current_bbox[2], current_bbox[3] + shift]
            if moved[3] > page_height - 2:
                raise ValueError("Não há espaço livre até o fim da página para acomodar o texto. Reduza a caixa ou mova parte do conteúdo para outra página.")
            if existing:
                existing["bbox"] = [round(value, 2) for value in moved]
            else:
                by_index[block_index] = {
                    "source_page": page_index, "block_index": block_index,
                    "bbox": [round(value, 2) for value in moved], "text": block["text"],
                    "font_size": block["font_size"], "font": block["font"],
                    "color": block["color"], "align": block["align"],
                }
            current_bbox = moved
        cursor = max(cursor, float(current_bbox[3]))
    return list(by_index.values())


def _apply_all_page_element_edits(document, edits: list[dict]):
    grouped = {}
    for edit in edits:
        grouped.setdefault(int(edit["source_page"]), []).append(edit)
    for page_index, page_edits in grouped.items():
        _apply_page_element_edits(document, page_index, page_edits)


def _write_edited_base_pdf(base_path: Path, output_path: Path, edits: list[dict]):
    with fitz.open(base_path) as document:
        _apply_all_page_element_edits(document, edits)
        document.save(output_path, garbage=4, deflate=True)


def _default_page_layout(page_count: int) -> list[dict]:
    return [{"source": index, "blank": False} for index in range(page_count)]


def _apply_page_layout(base_path: Path, output_path: Path, layout: list[dict]):
    reader = PdfReader(str(base_path))
    writer = PdfWriter()
    for item in layout:
        if item.get("blank"):
            first = reader.pages[0]
            writer.add_blank_page(width=float(first.mediabox.width), height=float(first.mediabox.height))
        else:
            writer.add_page(reader.pages[int(item["source"])])
    with output_path.open("wb") as target:
        writer.write(target)


@app.post("/api/projects/{project_id}/generate")
def generate_pdf(project_id: int, metadata: BookMetadata):
    project = get_project(project_id)
    if not project:
        raise HTTPException(404, "Projeto não encontrado.")
    working_text = get_project_content(project)
    if not working_text.strip():
        raise HTTPException(400, "Importe um arquivo TXT antes de gerar o PDF.")

    title = metadata.title.strip()
    author = metadata.author.strip()
    if not title:
        raise HTTPException(422, "Preencha o título do livro.")

    save_project_metadata(
        project_id, title, author, metadata.subtitle, metadata.year, metadata.preface,
        metadata.genre, metadata.edition_note, metadata.audience,
        metadata.organization, metadata.edition_date
    )
    # A regenerated source PDF invalidates element coordinates from the previous proof.
    clear_project_page_element_edits(project_id)
    project_dir = WORKSPACE / f"project_{project_id}"
    project_dir.mkdir(parents=True, exist_ok=True)
    base_output = project_dir / "prova_editorial_base.pdf"
    output = project_dir / "prova_editorial.pdf"
    structure = get_project_sections(project_id)
    make_pdf(
        title, author, working_text, base_output,
        subtitle=metadata.subtitle, year=metadata.year, preface=metadata.preface,
        genre=metadata.genre, edition_note=metadata.edition_note,
        audience=metadata.audience, organization=metadata.organization,
        edition_date=metadata.edition_date,
        sections=structure
    )
    base_reader = PdfReader(str(base_output))
    layout = get_project_page_layout(project_id)
    if not layout or any(
        not item.get("blank") and (
            not isinstance(item.get("source"), int)
            or item["source"] < 0
            or item["source"] >= len(base_reader.pages)
        )
        for item in layout
    ):
        layout = _default_page_layout(len(base_reader.pages))
        save_project_page_layout(project_id, layout)
    _apply_page_layout(base_output, output, layout)
    return {
        "message": "PDF gerado.",
        "download": f"/api/projects/{project_id}/pdf",
        "pages": len(layout),
    }



@app.get("/api/projects/{project_id}/pages")
def get_pdf_pages(project_id: int):
    project_dir = WORKSPACE / f"project_{project_id}"
    base_path = project_dir / "prova_editorial_base.pdf"
    if not base_path.exists():
        raise HTTPException(404, "Gere a prévia do PDF antes de editar as páginas.")
    reader = PdfReader(str(base_path))
    layout = get_project_page_layout(project_id) or _default_page_layout(len(reader.pages))
    return {"pages": layout, "page_count": len(layout), "source_page_count": len(reader.pages)}


@app.put("/api/projects/{project_id}/pages")
def update_pdf_pages(project_id: int, payload: dict):
    project = get_project(project_id)
    if not project:
        raise HTTPException(404, "Projeto não encontrado.")
    project_dir = WORKSPACE / f"project_{project_id}"
    base_path = project_dir / "prova_editorial_base.pdf"
    output_path = project_dir / "prova_editorial.pdf"
    if not base_path.exists():
        raise HTTPException(404, "Gere a prévia do PDF antes de editar as páginas.")
    try:
        reader = PdfReader(str(base_path))
        pages = payload.get("pages")
        if not isinstance(pages, list) or not pages:
            raise HTTPException(422, "O documento precisa ter pelo menos uma página.")
        for item in pages:
            if not isinstance(item, dict):
                raise HTTPException(422, "Composição de página inválida.")
            if item.get("blank"):
                continue
            source = item.get("source")
            if not isinstance(source, int) or source < 0 or source >= len(reader.pages):
                raise HTTPException(422, "Uma página selecionada não existe mais na versão-base.")
        save_project_page_layout(project_id, pages)
        _apply_page_layout(base_path, output_path, pages)
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(400, f"Não foi possível aplicar a composição: {error}")
    return {"message": "Composição de páginas salva.", "page_count": len(pages)}



@app.get("/api/projects/{project_id}/pages/{source_page}/elements")
def get_page_text_elements(project_id: int, source_page: int):
    project = get_project(project_id)
    if not project:
        raise HTTPException(404, "Projeto não encontrado.")
    base_path = WORKSPACE / f"project_{project_id}" / "prova_editorial_base.pdf"
    if not base_path.exists():
        raise HTTPException(404, "Gere a prévia do PDF antes de editar os elementos.")
    try:
        with fitz.open(base_path) as document:
            if source_page < 0 or source_page >= len(document):
                raise HTTPException(404, "Página não encontrada.")
            page = document.load_page(source_page)
            elements = _page_text_blocks(page)
            width, height = float(page.rect.width), float(page.rect.height)
        saved = {
            int(item["block_index"]): item
            for item in get_project_page_element_edits(project_id)
            if int(item.get("source_page", -1)) == source_page
        }
        for element in elements:
            original_text = element["text"]
            original_bbox = element["bbox"]
            element.update(saved.get(element["block_index"], {}))
            element["source_page"] = source_page
            element["original_text"] = original_text
            element["original_bbox"] = original_bbox
        return {"source_page": source_page, "width": width, "height": height, "elements": elements}
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(500, f"Não foi possível identificar os textos da página: {error}")


@app.put("/api/projects/{project_id}/pages/{source_page}/elements")
def update_page_text_elements(project_id: int, source_page: int, payload: dict):
    project = get_project(project_id)
    if not project:
        raise HTTPException(404, "Projeto não encontrado.")
    base_path = WORKSPACE / f"project_{project_id}" / "prova_editorial_base.pdf"
    if not base_path.exists():
        raise HTTPException(404, "Gere a prévia do PDF antes de editar os elementos.")
    submitted = payload.get("elements")
    if not isinstance(submitted, list) or len(submitted) > 300:
        raise HTTPException(422, "Lista de elementos inválida.")
    try:
        with fitz.open(base_path) as document:
            if source_page < 0 or source_page >= len(document):
                raise HTTPException(404, "Página não encontrada.")
            valid_blocks = {item["block_index"]: item for item in _page_text_blocks(document.load_page(source_page))}
            page_edits = []
            for raw in submitted:
                normalized = _validated_element_edit({**raw, "source_page": source_page}, valid_blocks)
                normalized = _fit_text_frame(document.load_page(source_page), normalized)
                page_edits.append(normalized)
            # Validate geometry and fit before persisting anything.
            _apply_page_element_edits(document, source_page, page_edits)
        all_edits = get_project_page_element_edits(project_id)
        prior_page_edits = {
            int(item["block_index"]): item for item in all_edits
            if int(item.get("source_page", -1)) == source_page
        }
        by_key = {
            (int(item.get("source_page", -1)), int(item.get("block_index", -1))): item
            for item in all_edits
        }
        for item in page_edits:
            by_key[(source_page, int(item["block_index"]))] = item
        all_edits = list(by_key.values())
        with fitz.open(base_path) as document:
            for item in page_edits:
                all_edits = _reflow_blocks_below(
                    document, source_page, all_edits, int(item["block_index"]), prior_page_edits
                )
            # Validate the complete resulting page before persisting the edit set.
            resulting_page_edits = [
                item for item in all_edits if int(item.get("source_page", -1)) == source_page
            ]
            _apply_page_element_edits(document, source_page, resulting_page_edits)
        save_project_page_element_edits(project_id, all_edits)
        project_dir = WORKSPACE / f"project_{project_id}"
        edited_base = project_dir / "prova_editorial_editada.pdf"
        output_path = project_dir / "prova_editorial.pdf"
        _write_edited_base_pdf(base_path, edited_base, all_edits)
        layout = get_project_page_layout(project_id) or _default_page_layout(len(PdfReader(str(base_path)).pages))
        _apply_page_layout(edited_base, output_path, layout)
        edited_base.unlink(missing_ok=True)
        return {"message": "Elementos da página salvos.", "count": len(page_edits)}
    except HTTPException:
        raise
    except ValueError as error:
        raise HTTPException(422, str(error))
    except Exception as error:
        raise HTTPException(500, f"Não foi possível salvar os elementos: {error}")


@app.get("/api/projects/{project_id}/pages/{page_index}/preview")
def preview_pdf_page(
    project_id: int,
    page_index: int,
    scale: float = Query(default=1.0, ge=0.1, le=2.5),
):
    """Render a source PDF page as PNG locally, without browser-side PDF libraries."""
    base_path = WORKSPACE / f"project_{project_id}" / "prova_editorial_base.pdf"
    if not base_path.exists():
        raise HTTPException(404, "Gere a prévia do PDF antes de visualizar as páginas.")
    try:
        with fitz.open(base_path) as document:
            if page_index < 0 or page_index >= len(document):
                raise HTTPException(404, "Página não encontrada.")
            page = document.load_page(page_index)
            edits = [
                item for item in get_project_page_element_edits(project_id)
                if int(item.get("source_page", -1)) == page_index
            ]
            _apply_page_element_edits(document, page_index, edits)
            page = document.load_page(page_index)
            pixmap = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
            image_bytes = pixmap.tobytes("png")
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(500, f"Não foi possível renderizar a página: {error}")
    return Response(
        content=image_bytes,
        media_type="image/png",
        headers={"Cache-Control": "no-store"},
    )


@app.get("/api/projects/{project_id}/pdf")
def download_pdf(project_id: int, download: bool = Query(default=False)):
    path = WORKSPACE / f"project_{project_id}" / "prova_editorial.pdf"
    if not path.exists():
        raise HTTPException(404, "PDF ainda não foi gerado.")
    return FileResponse(path, media_type="application/pdf", filename=f"projeto_{project_id}_prova.pdf", content_disposition_type="attachment" if download else "inline")


TECHNICAL_SHEET_TEMPLATES_DIR = WORKSPACE / "technical-sheet-templates"


def _technical_sheet_template_path(template_id: str) -> Path:
    try:
        safe_id = str(uuid.UUID(template_id))
    except (ValueError, TypeError, AttributeError):
        raise HTTPException(404, "Modelo não encontrado.")
    return TECHNICAL_SHEET_TEMPLATES_DIR / f"{safe_id}.json"


@app.get("/api/technical-sheet/templates")
def list_technical_sheet_templates():
    TECHNICAL_SHEET_TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
    templates = []
    for path in TECHNICAL_SHEET_TEMPLATES_DIR.glob("*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            templates.append({
                "id": path.stem,
                "name": str(data.get("name", "Modelo sem nome")),
                "updated_at": data.get("updated_at", ""),
            })
        except (OSError, ValueError, TypeError):
            continue
    templates.sort(key=lambda item: item.get("updated_at", ""), reverse=True)
    return {"templates": templates}


@app.get("/api/technical-sheet/templates/{template_id}")
def get_technical_sheet_template(template_id: str):
    path = _technical_sheet_template_path(template_id)
    if not path.is_file():
        raise HTTPException(404, "Modelo não encontrado.")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise HTTPException(500, "Não foi possível abrir este modelo.")


@app.post("/api/technical-sheet/templates")
def save_technical_sheet_template(payload: dict = Body(...)):
    from datetime import datetime, timezone

    if not isinstance(payload, dict):
        raise HTTPException(422, "Dados do modelo inválidos.")
    name = str(payload.get("name", "")).strip()
    if not name or len(name) > 80:
        raise HTTPException(422, "Informe um nome de até 80 caracteres para o modelo.")
    composition = payload.get("composition")
    if not isinstance(composition, dict):
        raise HTTPException(422, "A composição do modelo é inválida.")
    images = composition.get("images", [])
    if not isinstance(images, list) or len(images) > 12:
        raise HTTPException(422, "O modelo pode conter até 12 imagens.")
    template_id = payload.get("id")
    path = _technical_sheet_template_path(template_id) if template_id else _technical_sheet_template_path(str(uuid.uuid4()))
    if template_id and not path.is_file():
        raise HTTPException(404, "O modelo selecionado não existe mais.")
    record = {
        "id": path.stem,
        "name": name,
        "composition": {
            "images": images,
            "typography": composition.get("typography", {}),
            "guides": bool(composition.get("guides", True)),
            "pages": composition.get("pages", {}),
            "currentPage": composition.get("currentPage", "technical"),
        },
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    TECHNICAL_SHEET_TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
    temporary.replace(path)
    return {"id": record["id"], "name": name, "updated_at": record["updated_at"], "message": "Modelo salvo."}


@app.delete("/api/technical-sheet/templates/{template_id}")
def delete_technical_sheet_template(template_id: str):
    path = _technical_sheet_template_path(template_id)
    if not path.is_file():
        raise HTTPException(404, "Modelo não encontrado.")
    path.unlink()
    return {"message": "Modelo excluído."}


@app.get("/api/technical-sheet/defaults")
def read_technical_sheet_defaults():
    return {"defaults": get_technical_sheet_defaults()}


@app.put("/api/technical-sheet/defaults")
def update_technical_sheet_defaults(payload: dict = Body(...)):
    if not isinstance(payload, dict) or not isinstance(payload.get("defaults"), dict):
        raise HTTPException(422, "Padrões inválidos.")
    allowed = {"genero_literario", "registro", "edicao", "presentation_editora", "presentation_subtitulo", "presentation_organizacao", "presentation_ano"}
    values = payload["defaults"]
    if set(values) - allowed or any(not isinstance(value, str) or len(value) > 2000 for value in values.values()):
        raise HTTPException(422, "Confira os campos manuais.")
    save_technical_sheet_defaults(values)
    return {"defaults": values, "message": "Padrões salvos no banco local."}


@app.post("/api/technical-sheet/export")
def export_technical_sheet(payload: dict = Body(...)):
    """Create a printable A5 technical sheet from manually entered fields and placed images."""
    import base64
    import io
    import math
    from reportlab.lib.pagesizes import A5
    from reportlab.pdfgen import canvas
    from reportlab.lib.utils import ImageReader
    from reportlab.lib.colors import HexColor

    if not isinstance(payload, dict):
        raise HTTPException(422, "Dados da ficha técnica inválidos.")
    # Multi-page export: render each active page with the existing single-page renderer,
    # then combine the resulting A5 pages in the requested order.
    pages = payload.get("pages")
    if pages is not None:
        if not isinstance(pages, list) or not pages or len(pages) > 3:
            raise HTTPException(422, "Ative pelo menos uma página válida para exportar.")
        from pypdf import PdfReader, PdfWriter
        writer = PdfWriter()
        for page_data in pages:
            if not isinstance(page_data, dict):
                raise HTTPException(422, "A composição de uma das páginas é inválida.")
            page_id = page_data.get("id")
            if page_id not in {"cover", "presentation", "technical"}:
                raise HTTPException(422, "Tipo de página inválido na exportação.")
            # A capa é opcional: sem imagem selecionada, não gera uma folha
            # vazia nem interrompe a exportação das demais páginas.
            if page_id == "cover" and not str(page_data.get("coverImage", "") or "").strip():
                continue
            page_values = page_data.get("values", page_data.get("fields", {}))
            if not isinstance(page_values, dict):
                raise HTTPException(422, "Os campos de uma página estão em formato inválido.")
            page_payload = {
                "fields": page_values,
                "page_type": page_id,
                "typography": page_data.get("typography", {}),
                "centered": bool(page_data.get("centered", False)),
                "images": page_data.get("images", []),
                "cover_image": page_data.get("coverImage", ""),
            }
            rendered = export_technical_sheet(page_payload)
            reader = PdfReader(io.BytesIO(rendered.body))
            for rendered_page in reader.pages:
                writer.add_page(rendered_page)
        if len(writer.pages) == 0:
            raise HTTPException(422, "Não há páginas com conteúdo para exportar. Adicione uma imagem à capa ou ative outra página.")
        combined = io.BytesIO()
        writer.write(combined)
        combined.seek(0)
        return Response(combined.getvalue(), media_type="application/pdf",
                        headers={"Content-Disposition": 'attachment; filename="documento-editorial-a5.pdf"'})
    # Accept both current and legacy browser payloads.
    fields = payload.get("fields", payload.get("values", {}))
    if not isinstance(fields, dict):
        raise HTTPException(422, "Os campos enviados para exportação estão inválidos.")
    centered = bool(payload.get("centered", False))
    page_type = payload.get("page_type", "technical")
    images = payload.get("images", [])
    cover_image = payload.get("cover_image", "")
    typography = payload.get("typography")
    if not isinstance(typography, dict):
        typography = {}
    font_map = {
        "Times-Roman": "Times-Roman",
        "Helvetica": "Helvetica",
        "Courier": "Courier",
        "Times-Bold": "Times-Bold",
        "Times-Italic": "Times-Italic",
        "Helvetica-Bold": "Helvetica-Bold",
        "Helvetica-Oblique": "Helvetica-Oblique",
        "Courier-Bold": "Courier-Bold",
        "EBGaramond-Regular": "EBGaramond-Regular",
        "EBGaramond-Italic": "EBGaramond-Italic",
        "EBGaramond-SemiBold": "EBGaramond-SemiBold",
        # Accept readable labels too, in case an older cached UI sends them.
        "EB Garamond Regular": "EBGaramond-Regular",
        "EB Garamond Italic": "EBGaramond-Italic",
        "EB Garamond SemiBold": "EBGaramond-SemiBold",
    }
    label_font = font_map.get(typography.get("label_font"), "Times-Roman")
    value_font = font_map.get(typography.get("value_font"), "Times-Roman")
    # Fontes PDF padrão não cobrem o alfabeto cirílico. Use uma fonte
    # incorporada que já acompanha o programa para esses textos.
    contains_cyrillic = any(
        isinstance(value, str) and any("\u0400" <= char <= "\u052f" for char in value)
        for value in fields.values()
    )
    if contains_cyrillic:
        def unicode_font(font):
            if font.startswith("EBGaramond-"):
                return font
            if "Bold" in font and ("Italic" in font or "Oblique" in font):
                return "EBGaramond-SemiBoldItalic"
            if "Bold" in font:
                return "EBGaramond-SemiBold"
            if "Italic" in font or "Oblique" in font:
                return "EBGaramond-Italic"
            return "EBGaramond-Regular"
        label_font = unicode_font(label_font)
        value_font = unicode_font(value_font)
    if label_font and label_font.startswith("EBGaramond-") or value_font and value_font.startswith("EBGaramond-"):
        from fontTools.ttLib import TTFont as VariableFont
        from fontTools.varLib.instancer import instantiateVariableFont
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont as ReportLabFont
        font_sources = {
            "EBGaramond-Regular": (ROOT / "static" / "fonts" / "EBGaramond[wght].ttf", 400),
            "EBGaramond-Italic": (ROOT / "static" / "fonts" / "EBGaramond-Italic[wght].ttf", 400),
            "EBGaramond-SemiBold": (ROOT / "static" / "fonts" / "EBGaramond[wght].ttf", 600),
            "EBGaramond-SemiBoldItalic": (ROOT / "static" / "fonts" / "EBGaramond-Italic[wght].ttf", 600),
        }
        font_cache = WORKSPACE / "font-cache"
        font_cache.mkdir(parents=True, exist_ok=True)
        for font_name in font_sources:
            if not font_name or not font_name.startswith("EBGaramond-") or font_name in pdfmetrics.getRegisteredFontNames():
                continue
            source_path, weight = font_sources[font_name]
            cache_path = font_cache / (font_name + ".ttf")
            if not cache_path.exists():
                variable_font = VariableFont(str(source_path))
                instance = instantiateVariableFont(variable_font, {"wght": weight}, inplace=False)
                instance.save(str(cache_path))
            pdfmetrics.registerFont(ReportLabFont(font_name, str(cache_path)))
    label_letter_spacing = float(typography.get("label_letter_spacing", 2)) if isinstance(typography, dict) else 2
    if not math.isfinite(label_letter_spacing) or not 0 <= label_letter_spacing <= 8:
        raise HTTPException(422, "O espaçamento entre letras deve ficar entre 0 e 8 pontos.")
    if not label_font or not value_font:
        raise HTTPException(422, "Seleção de fonte inválida.")
    field_styles = typography.get("field_styles", {})
    if not isinstance(field_styles, dict):
        field_styles = {}
    def field_style(key, default_size, base_font=None):
        style = field_styles.get(key, {})
        if not isinstance(style, dict):
            style = {}
        try:
            size = float(style.get("size", default_size))
        except (TypeError, ValueError):
            size = default_size
        size = max(6, min(30, size))
        selected_font = base_font or value_font
        # As opções de fonte podem incluir negrito/itálico; os controles individuais
        # acrescentam esses estilos sem apagar a variante escolhida.
        base_bold = selected_font in {"Times-Bold", "Helvetica-Bold", "Courier-Bold", "EBGaramond-SemiBold"}
        base_italic = selected_font in {"Times-Italic", "Helvetica-Oblique", "EBGaramond-Italic"}
        bold = base_bold or bool(style.get("bold", False))
        italic = base_italic or bool(style.get("italic", key == "subtitulo"))
        underline = bool(style.get("underline", False))
        if selected_font.startswith("EBGaramond-"):
            font = "EBGaramond-SemiBoldItalic" if bold and italic else "EBGaramond-SemiBold" if bold else "EBGaramond-Italic" if italic else "EBGaramond-Regular"
        elif selected_font.startswith("Times-"):
            font = "Times-BoldItalic" if bold and italic else "Times-Bold" if bold else "Times-Italic" if italic else "Times-Roman"
        elif selected_font.startswith("Helvetica"):
            font = "Helvetica-BoldOblique" if bold and italic else "Helvetica-Bold" if bold else "Helvetica-Oblique" if italic else "Helvetica"
        elif selected_font.startswith("Courier"):
            font = "Courier-BoldOblique" if bold and italic else "Courier-Bold" if bold else "Courier-Oblique" if italic else "Courier"
        else:
            font = selected_font
        return font, size, underline
    if not isinstance(fields, dict) or not isinstance(images, list) or len(images) > 12:
        raise HTTPException(422, "Confira os campos e as imagens da ficha técnica.")
    width, height = A5
    output = io.BytesIO()
    pdf = canvas.Canvas(output, pagesize=A5)
    pdf.setTitle("Página editorial")
    def wrap_field_text(value, font, size, max_width, spacing=0):
        def measure(text):
            return pdf.stringWidth(text, font, size) + max(0, len(text) - 1) * spacing
        lines = []
        for paragraph in str(value).split("\n"):
            line = ""
            for word in paragraph.split():
                candidate = (line + " " + word).strip()
                if measure(candidate) <= max_width:
                    line = candidate
                    continue
                if line:
                    lines.append(line)
                    line = ""
                for char in word:
                    if line and measure(line + char) > max_width:
                        lines.append(line)
                        line = ""
                    line += char
            lines.append(line)
        return lines or [""]
    if page_type == "cover":
        match = re.fullmatch(r"data:image/(png|jpeg|jpg|webp);base64,([A-Za-z0-9+/=]+)", cover_image if isinstance(cover_image, str) else "")
        if not match:
            raise HTTPException(422, "Selecione uma imagem para a capa.")
        try:
            raw = base64.b64decode(match.group(2), validate=True)
            if len(raw) > 8 * 1024 * 1024:
                raise ValueError()
            # Normalize EXIF orientation before measuring so the PDF uses the
            # same effective dimensions as the image shown by the browser.
            from PIL import Image, ImageOps
            normalized = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGBA")
            normalized_buffer = io.BytesIO()
            normalized.save(normalized_buffer, format="PNG")
            normalized_buffer.seek(0)
            cover_reader = ImageReader(normalized_buffer)
            image_width, image_height = cover_reader.getSize()

            # Fill the complete A5 sheet edge-to-edge. Scale each axis to
            # the page dimensions so no side or edge is left outside/cropped.
            pdf.drawImage(cover_reader, 0, 0, width=width, height=height,
                          mask="auto", preserveAspectRatio=False)
        except Exception:
            raise HTTPException(422, "Não foi possível processar a imagem da capa.")
    pdf.setFillColor(HexColor("#9a8756"))
    pdf.setFont("Times-Roman", 8)
    if page_type == "cover":
        title = str(fields.get("titulo", "")).strip()
        subtitle = str(fields.get("subtitulo", "")).strip()
        author = str(fields.get("autor", "")).strip()
        if title:
            pdf.setFillColor(HexColor("#25231f"))
            pdf.setFont(value_font, 25)
            pdf.drawCentredString(width / 2, height * 0.56, title[:100])
        if subtitle:
            pdf.setFont(value_font, 11)
            pdf.drawCentredString(width / 2, height * 0.56 - 34, subtitle[:180])
        if author:
            pdf.setFont(value_font, 12)
            pdf.drawCentredString(width / 2, height * 0.34, author[:120])
        labels = []
    elif page_type == "presentation":
        title = str(fields.get("titulo", "")).strip()
        subtitle = str(fields.get("subtitulo", "")).strip() or "Edição anotada, com prefácio e posfácio"
        author = str(fields.get("autor", "")).strip()
        organization = str(fields.get("organizacao", "")).strip()
        pdf.setFillColor(HexColor("#25231f"))
        presentation_bottom = None
        presentation_previous_y = None
        def draw_styled_centered(key, text, default_size, y, color="#25231f", uppercase=False, base_font=None, letter_spacing=0):
            nonlocal presentation_bottom, presentation_previous_y
            if not text:
                return
            if len(text) > 2000:
                raise HTTPException(422, "Um dos campos ultrapassa 2.000 caracteres.")
            font, size, underline = field_style(key, default_size, base_font)
            value = text.upper() if uppercase else text
            lines = wrap_field_text(value, font, size, width - 100, letter_spacing)
            original_y = y
            line_step = size * 1.3
            if key == "titulo":
                y = min(height - 50, y + (len(lines) - 1) * line_step / 2)
            elif presentation_bottom is not None:
                y = min(y, presentation_bottom - max(18, presentation_previous_y - original_y))
            if y - (len(lines) - 1) * line_step < 40:
                raise HTTPException(422, "O conteúdo ultrapassou o espaço da folha de apresentação. Reduza o tamanho da fonte ou o texto.")
            pdf.setFillColor(HexColor(color))
            for index, line in enumerate(lines):
                baseline = y - index * line_step
                text_width = pdf.stringWidth(line, font, size) + max(0, len(line)-1) * letter_spacing
                text_obj = pdf.beginText((width-text_width)/2, baseline)
                text_obj.setFont(font, size)
                text_obj.setCharSpace(letter_spacing)
                text_obj.textLine(line)
                text_obj.setCharSpace(0)
                pdf.drawText(text_obj)
                if underline:
                    pdf.setLineWidth(0.5)
                    pdf.line((width-text_width)/2, baseline-2, (width+text_width)/2, baseline-2)
            presentation_bottom = y - (len(lines) - 1) * line_step
            presentation_previous_y = original_y
        # Na folha de apresentação, o título usa a fonte global de títulos;
        # os demais campos usam a fonte global dos textos preenchidos.
        draw_styled_centered("titulo", title, 22, height * 0.60, "#171713", base_font=label_font, letter_spacing=label_letter_spacing)
        draw_styled_centered("subtitulo", subtitle, 10, height * 0.53, "#68645c", base_font=value_font)
        draw_styled_centered("autor", author, 11, height * 0.47, "#9a8756", base_font=value_font, letter_spacing=3)
        draw_styled_centered("organizacao", organization, 9, height - 340, "#24231f", base_font=value_font)
        credit = str(fields.get("credito_ilustracao", "")).strip()
        draw_styled_centered("credito_ilustracao", credit, 9, height - 362, "#24231f", base_font=value_font)
        publisher = str(fields.get("editora", "")).strip()
        year = str(fields.get("ano", "")).strip()
        draw_styled_centered("editora", publisher, 10, height - 465, "#9a8756", True, value_font, 3)
        draw_styled_centered("ano", year, 10, height - 486, "#24231f", base_font=value_font)
        labels = []
    else:
        pdf.setFillColor(HexColor("#9a8756"))
        heading = "FICHA TÉCNICA"
        heading_size = 8
        heading_spacing = label_letter_spacing * 0.75
        heading_width = pdf.stringWidth(heading, "Times-Roman", heading_size) + max(0, len(heading) - 1) * heading_spacing
        heading_text = pdf.beginText((width - heading_width) / 2, height - 70)
        heading_text.setFont("Times-Roman", heading_size)
        heading_text.setCharSpace(heading_spacing)
        heading_text.textLine(heading)
        heading_text.setCharSpace(0)
        pdf.drawText(heading_text)
        labels = [
            ("titulo", "TÍTULO"), ("autor", "AUTOR"), ("titulo_original", "TÍTULO ORIGINAL"),
            ("traducao", "PUBLICAÇÃO ORIGINAL"), ("revisao", "PAÍS DE ORIGEM"), ("capa", "GÊNERO LITERÁRIO"),
            ("esta_edicao", "SUBGÊNERO LITERÁRIO"), ("genero_literario", "ESTA EDIÇÃO"), ("publico", "PÚBLICO"),
            ("registro", "REGISTRO"), ("edicao", "EDIÇÃO")
        ]
    y = height - 82
    left = 50
    max_width = width - 100
    for key, label in labels:
        value = fields.get(key, "")
        if not isinstance(value, str) or not value.strip():
            continue
        if len(value) > 2000:
            raise HTTPException(422, "Um dos campos ultrapassa 2.000 caracteres.")
        pdf.setFillColor(HexColor("#9a8756"))
        pdf.setFont(label_font, 7)
        label_spacing = label_letter_spacing * 0.75
        label_width = pdf.stringWidth(label, label_font, 7) + max(0, len(label) - 1) * label_spacing
        label_x = (width - label_width) / 2 if centered else left
        label_text = pdf.beginText(label_x, y)
        label_text.setFont(label_font, 7)
        label_text.setCharSpace(label_spacing)
        label_text.textLine(label)
        # Reset character spacing before the following field value.
        label_text.setCharSpace(0)
        pdf.drawText(label_text)
        label_y = y
        y -= 17
        pdf.setFillColor(HexColor("#25231f"))
        field_font, field_size, field_underline = field_style(key, 10)
        pdf.setFont(field_font, field_size)
        line_step = field_size * 1.25
        def draw_field_line(text_line, baseline):
            text_width = pdf.stringWidth(text_line, field_font, field_size)
            x = (width-text_width)/2 if centered else left
            if centered:
                pdf.drawCentredString(width/2, baseline, text_line)
            else:
                pdf.drawString(left, baseline, text_line)
            if field_underline:
                pdf.setLineWidth(0.5)
                pdf.line(x, baseline-2, x+text_width, baseline-2)
        lines = wrap_field_text(value, field_font, field_size, max_width)
        # Confira a última linha desenhada, sem contar o espaço reservado ao
        # próximo campo. A geometria acompanha a prévia SVG (82/17/42).
        from reportlab.pdfbase import pdfmetrics
        last_baseline = y - (len(lines) - 1) * line_step
        if last_baseline + pdfmetrics.getDescent(field_font, field_size) < 40:
            raise HTTPException(422, "O conteúdo ultrapassou a margem inferior da folha A5. Reduza a fonte ou o texto dos campos.")
        for index, text_line in enumerate(lines):
            draw_field_line(text_line, y - index * line_step)
        y = label_y - max(42, 17 + field_size * 0.3 + 13) - max(0, len(lines) - 1) * line_step
    for item in images:
        if not isinstance(item, dict):
            continue
        src = item.get("src", "")
        match = re.fullmatch(r"data:image/(png|jpeg|jpg|webp);base64,([A-Za-z0-9+/=]+)", src if isinstance(src, str) else "")
        if not match:
            raise HTTPException(422, "Uma imagem possui formato inválido.")
        try:
            raw = base64.b64decode(match.group(2), validate=True)
            if len(raw) > 8 * 1024 * 1024:
                raise ValueError()
            x, top, w, h = [float(item[k]) for k in ("x", "y", "w", "h")]
            rotation = float(item.get("rotation", 0))
            if not all(math.isfinite(v) for v in (x, top, w, h, rotation)) or w <= 0 or h <= 0:
                raise ValueError()
            # Elementos podem ultrapassar livremente os limites da folha A5; o PDF recorta no limite físico.
            img = ImageReader(io.BytesIO(raw))
            pdf.saveState()
            pdf.translate((x + w / 2) * width / 420, height - (top + h / 2) * height / 594)
            pdf.rotate(rotation)
            pdf.drawImage(img, -w * width / 840, -h * height / 1188,
                          width=w * width / 420, height=h * height / 594,
                          preserveAspectRatio=True, anchor="c", mask="auto")
            pdf.restoreState()
        except Exception:
            raise HTTPException(422, "Não foi possível processar uma das imagens inseridas.")
    pdf.showPage()
    pdf.save()
    output.seek(0)
    return Response(output.getvalue(), media_type="application/pdf",
                    headers={"Content-Disposition": 'attachment; filename="ficha-tecnica-a5.pdf"'})


@app.post("/api/pdf/compress")
def compress_pdf_upload(file: UploadFile = File(...), quality: int = Query(84, ge=10, le=100)):
    from app.services.pdf_compression import compress_pdf
    data = file.file.read(100 * 1024 * 1024 + 1)
    if len(data) > 100 * 1024 * 1024:
        raise HTTPException(413, "Limite de 100 MB.")
    try:
        result = compress_pdf(data, quality)
    except Exception as error:
        raise HTTPException(422, "Não foi possível comprimir o PDF.") from error
    return Response(result, media_type="application/pdf", headers={"Cache-Control": "no-store"})
