"""Local ebook conversion through an installed Calibre executable."""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
import pymupdf as fitz
from fastapi import APIRouter, File, UploadFile, HTTPException, Query
from fastapi.responses import Response
from starlette.concurrency import run_in_threadpool

router = APIRouter(prefix="/api/ebooks")
FORMATS = {".epub", ".mobi", ".azw3", ".fb2"}
MAX_BYTES = 100 * 1024 * 1024
SIZES = {"A5": "148x210", "A4": "210x297", "14x21": "140x210", "16x23": "160x230"}

def executable():
    candidates = [shutil.which("ebook-convert")]
    for root in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)")):
        if root:
            candidates.append(str(Path(root) / "Calibre2" / "ebook-convert.exe"))
    candidates.append("/Applications/calibre.app/Contents/MacOS/ebook-convert")
    return next((p for p in candidates if p and Path(p).is_file()), None)

@router.get("/status")
def status():
    return {"available": bool(executable()), "formats": sorted(FORMATS)}

def command(exe, source, output, mode, size, font, points, margin, numbering, cover, toc):
    args = [exe, str(source), str(output), "--custom-size", SIZES[size], "--unit", "millimeter"]
    for side in ("top", "bottom", "left", "right"):
        args += ["--pdf-page-margin-" + side, str(round(margin * 72 / 25.4, 2))]
    if mode == "editorial":
        args += ["--pdf-serif-family", font, "--pdf-default-font-size", str(points),
                 "--base-font-size", str(points), "--extra-css",
                 "body { font-family: serif; text-align: justify; } p { orphans: 2; widows: 2; }"]
    if numbering:
        args.append("--pdf-page-numbers")
    if not cover:
        args.append("--no-default-epub-cover")
        args.append("--remove-first-image")
    if toc:
        args.append("--pdf-add-toc")
    return args

def convert(raw, suffix, mode, size, font, points, margin, numbering, cover, toc):
    exe = executable()
    if not exe:
        raise HTTPException(503, "Instale o Calibre (calibre-ebook.com/download) para converter eBooks.")
    with tempfile.TemporaryDirectory(prefix="todiox-ebook-") as directory:
        source = Path(directory) / ("source" + suffix)
        output = Path(directory) / "output.pdf"
        source.write_bytes(raw)
        try:
            result = subprocess.run(command(exe, source, output, mode, size, font, points, margin, numbering, cover, toc),
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=300, check=False)
        except subprocess.TimeoutExpired:
            raise HTTPException(504, "A conversão excedeu cinco minutos.")
        except OSError:
            raise HTTPException(503, "Não foi possível executar o Calibre.")
        if result.returncode or not output.is_file():
            log = result.stdout.decode("utf-8", errors="replace").lower()
            if "drm" in log:
                raise HTTPException(422, "Arquivo protegido por DRM. Utilize uma cópia autorizada sem DRM.")
            raise HTTPException(422, "Falha na conversão. Confira o formato e a integridade do eBook.")
        if output.stat().st_size > MAX_BYTES:
            raise HTTPException(413, "O PDF gerado ultrapassa 100 MB.")
        try:
            with fitz.open(output) as doc:
                if not len(doc) or doc.needs_pass:
                    raise ValueError("invalid PDF")
                pages = len(doc)
        except Exception:
            raise HTTPException(422, "O PDF gerado não pôde ser validado.")
        return output.read_bytes(), pages

@router.post("/convert")
async def convert_endpoint(file: UploadFile = File(...), mode: str = Query("editorial"),
                           size: str = Query("A5"), font: str = Query("Georgia"),
                           points: int = Query(12, ge=9, le=18), margin: int = Query(20, ge=10, le=35),
                           numbering: bool = True, cover: bool = True, toc: bool = True):
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in FORMATS or size not in SIZES or mode not in {"editorial", "faithful"} or font not in {"Georgia", "Times New Roman", "EB Garamond", "Palatino"}:
        raise HTTPException(422, "Formato ou configuração inválida.")
    raw = await file.read(MAX_BYTES + 1)
    if not raw or len(raw) > MAX_BYTES:
        raise HTTPException(413, "Selecione um eBook de até 100 MB.")
    pdf, pages = await run_in_threadpool(convert, raw, suffix, mode, size, font, points, margin, numbering, cover, toc)
    return Response(pdf, media_type="application/pdf", headers={"X-Page-Count": str(pages), "Cache-Control": "no-store"})
