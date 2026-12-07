from pathlib import Path
import re
import shutil
from fastapi import FastAPI, HTTPException, UploadFile, File, Query
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from app.database import (
    init_db, list_projects, create_project, save_source,
    save_project_metadata, get_project, WORKSPACE, duplicate_project, delete_project,
    clear_project_preface, get_project_sections, replace_project_sections,
)
from app.schemas import ProjectCreate, BookMetadata, StructureUpdate
from app.services.chapter_detector import detect_sections
from app.services.pdf_engine import make_pdf

ROOT = Path(__file__).resolve().parent
app = FastAPI(title="Editorial Engine", version="0.2.0")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


@app.on_event("startup")
def startup():
    init_db()


@app.get("/", response_class=HTMLResponse)
def home():
    return (ROOT / "static" / "index.html").read_text(encoding="utf-8")


@app.get("/api/health")
def health():
    return {"status": "ok", "version": "0.2.0"}


def suggest_edition_note(source_text: str, preface: str = "") -> str:
    """Create a cautious, editable description from facts detectable in the source."""
    chapter_matches = re.findall(
        r"(?im)^\s*(?:CAP[IÍ]TULO|CHAPTER)\s+(?:[IVXLCDM]+|\d+)\b",
        source_text
    )
    parts = ["Texto-base integral preparado para composição editorial."]
    if chapter_matches:
        count = len(chapter_matches)
        parts.append(f"Conteúdo organizado em {count} capítulos identificados.")
    else:
        parts.append("A estrutura de capítulos deverá ser conferida editorialmente.")
    if preface.strip():
        parts.append("Inclui prefácio preparado para esta edição.")
    parts.append("Revisão ortográfica, tradução e notas editoriais somente serão mencionadas quando essas etapas forem efetivamente realizadas.")
    return " ".join(parts)


@app.get("/api/projects")
def projects():
    items = list_projects()
    for item in items:
        item["has_source"] = bool(item.get("source_text", "").strip())
        item["edition_note_suggestion"] = (
            item.get("edition_note", "").strip()
            or suggest_edition_note(item.get("source_text", ""), item.get("preface", ""))
        )
        item.pop("source_text", None)
    return items


@app.post("/api/projects")
def new_project(payload: ProjectCreate):
    project_id = create_project(payload.title, payload.author)
    project_dir = WORKSPACE / f"project_{project_id}"
    project_dir.mkdir(parents=True, exist_ok=True)
    return {"id": project_id, "title": payload.title, "author": payload.author}


@app.post("/api/projects/{project_id}/upload")
async def upload_text(project_id: int, file: UploadFile = File(...)):
    project = get_project(project_id)
    if not project:
        raise HTTPException(404, "Projeto não encontrado.")
    if not file.filename.lower().endswith(".txt"):
        raise HTTPException(400, "Na versão 0.1, importe arquivos .txt.")
    raw = await file.read()
    if len(raw) > 5 * 1024 * 1024:
        raise HTTPException(413, "Arquivo maior que 5 MB.")
    try:
        source_text = raw.decode("utf-8-sig")
        encoding = "UTF-8"
    except UnicodeDecodeError:
        source_text = raw.decode("cp1252", errors="replace")
        encoding = "Windows-1252 (recuperação automática)"
    save_source(project_id, source_text)
    detected_sections = detect_sections(source_text)
    replace_project_sections(project_id, detected_sections)
    project_dir = WORKSPACE / f"project_{project_id}"
    project_dir.mkdir(parents=True, exist_ok=True)
    (project_dir / "source.txt").write_text(source_text, encoding="utf-8")
    return {"message": "Texto importado.", "characters": len(source_text), "encoding": encoding, "analysis": analyze_text_content(source_text, detected_sections)}



def analyze_text_content(source_text: str) -> dict:
    """Return structural facts without guessing bibliographic metadata."""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", source_text) if p.strip()]
    lines = [line.strip() for line in source_text.splitlines() if line.strip()]
    chapter_pattern = re.compile(
        r"(?im)^\s*(?:CAP[IÍ]TULO|CHAPTER|PARTE|PART)\s+(?:[IVXLCDM]+|\d+)\b.*$"
    )
    chapters = chapter_pattern.findall(source_text)
    return {
        "characters": len(source_text),
        "words": len(re.findall(r"\b[\wÀ-ÿ'-]+\b", source_text)),
        "paragraphs": len(paragraphs),
        "nonempty_lines": len(lines),
        "chapters": len(chapters),
        "chapter_samples": [item.strip() for item in chapters[:8]],
        "has_text": bool(source_text.strip()),
        "metadata_detected": False,
        "notice": "O arquivo é tratado como texto-base. Título e autoria devem ser confirmados na ficha técnica."
    }



def analyze_text_content(source_text: str, sections: list[dict] | None = None) -> dict:
    """Return text statistics and conservative structural detection results."""
    paragraphs = [p.strip() for p in re.split(r"\\n\\s*\\n", source_text) if p.strip()]
    lines = [line.strip() for line in source_text.splitlines() if line.strip()]
    detected = sections if sections is not None else detect_sections(source_text)
    chapters = [item for item in detected if item.get("kind") == "chapter"]
    return {
        "characters": len(source_text),
        "words": len(re.findall(r"\\b[\\wÀ-ÿ'-]+\\b", source_text)),
        "paragraphs": len(paragraphs),
        "nonempty_lines": len(lines),
        "chapters": len(chapters),
        "chapter_samples": [item["title"] for item in chapters[:8]],
        "sections": detected,
        "section_count": len(detected),
        "review_count": sum(1 for item in detected if float(item.get("confidence", 0)) < 0.8),
        "has_text": bool(source_text.strip()),
        "metadata_detected": False,
        "notice": "A estrutura foi detectada automaticamente. Confira os itens com menor confiança antes de gerar o PDF.",
    }


@app.get("/api/projects/{project_id}/structure")
def get_project_structure(project_id: int):
    project = get_project(project_id)
    if not project:
        raise HTTPException(404, "Projeto não encontrado.")
    return {"sections": get_project_sections(project_id), "characters": len(project.get("source_text", ""))}


@app.post("/api/projects/{project_id}/structure/analyze")
def reanalyze_project_structure(project_id: int):
    project = get_project(project_id)
    if not project:
        raise HTTPException(404, "Projeto não encontrado.")
    detected = detect_sections(project.get("source_text", ""))
    saved = replace_project_sections(project_id, detected)
    return {"sections": saved, "message": "Estrutura reanalisada. As revisões anteriores foram substituídas."}


@app.put("/api/projects/{project_id}/structure")
def update_project_structure(project_id: int, payload: StructureUpdate):
    project = get_project(project_id)
    if not project:
        raise HTTPException(404, "Projeto não encontrado.")
    source_length = len(project.get("source_text", ""))
    sections = sorted([item.dict() for item in payload.sections], key=lambda item: item["start_offset"])
    previous_start = -1
    for section in sections:
        if section["start_offset"] >= source_length or section["end_offset"] > source_length:
            raise HTTPException(422, "A posição de uma seção está fora do texto importado.")
        if section["end_offset"] < section["start_offset"]:
            raise HTTPException(422, "O fim de uma seção não pode anteceder seu início.")
        if section["start_offset"] <= previous_start:
            raise HTTPException(422, "Existem duas seções na mesma posição.")
        if not section["title"].strip():
            raise HTTPException(422, "Toda seção precisa ter um título.")
        previous_start = section["start_offset"]
    for index, section in enumerate(sections):
        section["end_offset"] = sections[index + 1]["start_offset"] if index + 1 < len(sections) else source_length
        section["confirmed"] = True
        if section.get("origin") != "automatic":
            section["origin"] = "manual"
    saved = replace_project_sections(project_id, sections)
    return {"sections": saved, "message": "Estrutura editorial salva."}


@app.get("/api/projects/{project_id}/analysis")
def project_analysis(project_id: int):
    project = get_project(project_id)
    if not project:
        raise HTTPException(404, "Projeto não encontrado.")
    sections = get_project_sections(project_id)
    if not sections and project.get("source_text", "").strip():
        sections = detect_sections(project["source_text"])
        replace_project_sections(project_id, sections)
        sections = get_project_sections(project_id)
    return analyze_text_content(project.get("source_text", ""), sections)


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

@app.post("/api/projects/{project_id}/generate")
def generate_pdf(project_id: int, metadata: BookMetadata):
    project = get_project(project_id)
    if not project:
        raise HTTPException(404, "Projeto não encontrado.")
    if not project["source_text"].strip():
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
    project_dir = WORKSPACE / f"project_{project_id}"
    project_dir.mkdir(parents=True, exist_ok=True)
    output = project_dir / "prova_editorial.pdf"
    make_pdf(
        title, author, project["source_text"], output,
        subtitle=metadata.subtitle, year=metadata.year, preface=metadata.preface,
        genre=metadata.genre, edition_note=metadata.edition_note,
        audience=metadata.audience, organization=metadata.organization,
        edition_date=metadata.edition_date,
        sections=get_project_sections(project_id)
    )
    return {"message": "PDF gerado.", "download": f"/api/projects/{project_id}/pdf"}


@app.get("/api/projects/{project_id}/pdf")
def download_pdf(project_id: int, download: bool = Query(default=False)):
    path = WORKSPACE / f"project_{project_id}" / "prova_editorial.pdf"
    if not path.exists():
        raise HTTPException(404, "PDF ainda não foi gerado.")
    return FileResponse(path, media_type="application/pdf", filename=f"projeto_{project_id}_prova.pdf", content_disposition_type="attachment" if download else "inline")
