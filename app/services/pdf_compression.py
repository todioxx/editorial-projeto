import pymupdf as fitz

def compress_pdf(data: bytes, quality: int) -> bytes:
    if not 10 <= quality <= 100:
        raise ValueError("Qualidade inválida.")
    with fitz.open(stream=data, filetype="pdf") as doc:
        if doc.needs_pass or not doc.page_count:
            raise ValueError("PDF protegido ou vazio.")
        if quality < 100:
            # Native image rewriting preserves text and page geometry.
            dpi = round(72 + 228 * (quality - 10) / 90)
            doc.rewrite_images(dpi_threshold=round(dpi * 1.25), dpi_target=dpi,
                               quality=quality, lossy=True, lossless=True,
                               bitonal=False, color=True, gray=True)
        result = doc.tobytes(garbage=4, deflate=True, use_objstms=1)
    return result if len(result) < len(data) else data
