from pathlib import Path
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from app.database import init_db, list_projects, create_project, save_source, get_project, WORKSPACE
from app.schemas import ProjectCreate
from app.services.pdf_engine import make_pdf

ROOT = Path(__file__).resolve().parent
app = FastAPI(title="Editorial Engine", version="0.1.0")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")

@app.on_event("startup")
def startup():
    init_db()

@app.get("/", response_class=HTMLResponse)
def home():
    return (ROOT / "static" / "index.html").read_text(encoding="utf-8")

@app.get("/api/health")
def health():
    return {"status": "ok", "version": "0.1.0"}

@app.get("/api/projects")
def projects():
    return list_projects()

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
    text = raw.decode("utf-8-sig", errors="replace")
    save_source(project_id, text)
    project_dir = WORKSPACE / f"project_{project_id}"
    project_dir.mkdir(parents=True, exist_ok=True)
    (project_dir / "source.txt").write_text(text, encoding="utf-8")
    return {"message": "Texto importado.", "characters": len(text)}

def extract_txt_metadata(source_text: str) -> dict:
    """Read simple Gutenberg-style metadata fields from the beginning of a TXT."""
    metadata = {}
    for line in source_text.splitlines()[:40]:
        match = __import__("re").match(r"^\\s*(Title|Author|Language|Release Date)\\s*:\\s*(.*?)\\s*$", line, __import__("re").IGNORECASE)
        if match:
            metadata[match.group(1).lower()] = match.group(2)
    return metadata


@app.post("/api/projects/{project_id}/generate")
def generate_pdf(project_id: int):
    project = get_project(project_id)
    if not project:
        raise HTTPException(404, "Projeto não encontrado.")
    if not project["source_text"].strip():
        raise HTTPException(400, "Importe um arquivo TXT antes de gerar o PDF.")
    project_dir = WORKSPACE / f"project_{project_id}"
    project_dir.mkdir(parents=True, exist_ok=True)
    output = project_dir / "prova_editorial.pdf"
    metadata = extract_txt_metadata(project["source_text"])
    # Prefer the complete author metadata embedded in the TXT; use the form value as fallback.
    author = metadata.get("author") or project["author"]
    title = metadata.get("title") or project["title"]
    make_pdf(title, author, project["source_text"], output)
    return {"message": "PDF gerado.", "download": f"/api/projects/{project_id}/pdf"}

@app.get("/api/projects/{project_id}/pdf")
def download_pdf(project_id: int):
    path = WORKSPACE / f"project_{project_id}" / "prova_editorial.pdf"
    if not path.exists():
        raise HTTPException(404, "PDF ainda não foi gerado.")
    return FileResponse(path, media_type="application/pdf", filename=f"projeto_{project_id}_prova.pdf")
