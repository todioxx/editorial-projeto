"""PDF text extraction with optional local OCR and conservative cleanup."""
from __future__ import annotations

import re
import shutil
from collections import Counter
from io import BytesIO
from pathlib import Path

import pymupdf as fitz


MAX_PDF_BYTES = 50 * 1024 * 1024
MAX_PDF_PAGES = 500
OCR_RENDER_SCALE = 2.0


class PDFImportError(ValueError):
    pass


def _find_tesseract() -> str | None:
    executable = shutil.which("tesseract")
    if executable:
        return executable
    candidates = [
        Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
        Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
    ]
    return next((str(path) for path in candidates if path.exists()), None)


def _normalize_page_text(text: str) -> str:
    text = text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
    # Join words split by line-end hyphenation without changing ordinary hyphens.
    text = re.sub(r"(?<=\w)-\s*\n\s*(?=\w)", "", text)
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    output: list[str] = []
    blank_pending = False
    for line in lines:
        if not line:
            if output and not blank_pending:
                output.append("")
            blank_pending = True
            continue
        output.append(line)
        blank_pending = False
    return "\n".join(output).strip()


def clean_repeated_margins(page_texts: list[str]) -> str:
    """Remove only short lines repeated across most pages; preserve body text."""
    if not page_texts:
        return ""
    per_page = []
    counts: Counter[str] = Counter()
    for page_text in page_texts:
        lines = [line.strip() for line in page_text.splitlines() if line.strip()]
        per_page.append(lines)
        candidates = set(line for line in lines if len(line) <= 100)
        counts.update(candidates)
    threshold = max(3, int(len(page_texts) * 0.6 + 0.999))
    repeated = {line for line, count in counts.items() if count >= threshold}
    cleaned_pages = []
    for lines in per_page:
        kept = []
        for line in lines:
            if line in repeated:
                continue
            if re.fullmatch(r"(?:[-–—]?\s*)?\d{1,4}(?:\s*[-–—]?)?", line):
                continue
            if re.fullmatch(r"(?:https?://|www\.)\S+", line, flags=re.IGNORECASE):
                continue
            kept.append(line)
        cleaned_pages.append("\n".join(kept).strip())
    return "\n\n".join(part for part in cleaned_pages if part).strip()


def extract_pdf_text(pdf_bytes: bytes, *, use_ocr: bool = True, language: str = "por") -> dict:
    if not pdf_bytes:
        raise PDFImportError("O arquivo PDF está vazio.")
    if len(pdf_bytes) > MAX_PDF_BYTES:
        raise PDFImportError("O PDF ultrapassa o limite de 50 MB.")
    try:
        document = fitz.open(stream=pdf_bytes, filetype="pdf")
    except Exception as error:
        raise PDFImportError("Não foi possível abrir o PDF. Verifique se o arquivo está íntegro e protegido por senha.") from error

    if document.is_encrypted:
        document.close()
        raise PDFImportError("Este PDF está protegido por senha. Desbloqueie-o antes de importar.")
    if len(document) > MAX_PDF_PAGES:
        document.close()
        raise PDFImportError("O PDF ultrapassa o limite de 500 páginas por operação.")

    tesseract_path = _find_tesseract() if use_ocr else None
    pytesseract = None
    ocr_available = False
    ocr_setup_error = None
    if use_ocr and tesseract_path:
        try:
            import pytesseract
            pytesseract.pytesseract.tesseract_cmd = tesseract_path
            ocr_available = True
        except ImportError:
            ocr_setup_error = "Instale as dependências Python atualizadas para habilitar o OCR."
    elif use_ocr:
        ocr_setup_error = (
            "O OCR não está disponível porque o Tesseract não foi encontrado. "
            "Instale o Tesseract OCR e o pacote de idioma correspondente."
        )

    page_texts: list[str] = []
    page_reports: list[dict] = []
    try:
        for index, page in enumerate(document):
            extracted = _normalize_page_text(page.get_text("text", sort=True))
            used_ocr = False
            if len(re.sub(r"\s", "", extracted)) < 25 and use_ocr and ocr_available:
                try:
                    pixmap = page.get_pixmap(
                        matrix=fitz.Matrix(OCR_RENDER_SCALE, OCR_RENDER_SCALE),
                        colorspace=fitz.csRGB,
                        alpha=False,
                    )
                    from PIL import Image
                    image = Image.open(BytesIO(pixmap.tobytes("png")))
                    extracted = _normalize_page_text(
                        pytesseract.image_to_string(image, lang=language, config="--psm 3")
                    )
                    used_ocr = True
                except Exception as error:
                    page_reports.append({
                        "page": index + 1, "characters": len(extracted),
                        "method": "ocr_failed", "warning": str(error)[:240],
                    })
                    page_texts.append(extracted)
                    continue
            method = "ocr" if used_ocr else ("text" if extracted else "empty")
            page_texts.append(extracted)
            page_reports.append({
                "page": index + 1, "characters": len(extracted), "method": method,
            })
    finally:
        page_count = len(document)
        document.close()

    raw_text = "\n\n".join(text for text in page_texts if text).strip()
    clean_text = clean_repeated_margins(page_texts)
    ocr_pages = sum(1 for item in page_reports if item["method"] == "ocr")
    empty_pages = sum(1 for item in page_reports if item["method"] in ("empty", "ocr_failed"))
    return {
        "raw_text": raw_text,
        "clean_text": clean_text,
        "page_count": page_count,
        "characters": len(raw_text),
        "words": len(re.findall(r"\b[\wÀ-ÿ'-]+\b", raw_text)),
        "ocr_pages": ocr_pages,
        "empty_pages": empty_pages,
        "ocr_available": ocr_available,
        "ocr_setup_error": ocr_setup_error,
        "pages": page_reports,
    }
