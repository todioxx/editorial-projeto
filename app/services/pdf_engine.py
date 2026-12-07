from pathlib import Path
import re
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    PageBreak,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

from app.services.editorial_config import ROOT, load_editorial_config

FONT_DIR = ROOT / "fonts"


def register_fonts(config: dict) -> str:
    """Register configured EB Garamond files, falling back safely to Times."""
    font_files = config.get("fonts", {})
    regular_path = FONT_DIR / font_files.get("regular", "EBGaramond-Regular.ttf")
    italic_path = FONT_DIR / font_files.get("italic", "EBGaramond-Italic.ttf")
    semibold_path = FONT_DIR / font_files.get("semibold", "EBGaramond-SemiBold.ttf")

    if not regular_path.is_file():
        return "Times-Roman"

    regular_name = "EditorialGaramond"
    italic_name = "EditorialGaramond-Italic"
    semibold_name = "EditorialGaramond-SemiBold"

    registered = set(pdfmetrics.getRegisteredFontNames())
    if regular_name not in registered:
        pdfmetrics.registerFont(TTFont(regular_name, str(regular_path)))
    if italic_path.is_file() and italic_name not in registered:
        pdfmetrics.registerFont(TTFont(italic_name, str(italic_path)))
    if semibold_path.is_file() and semibold_name not in registered:
        pdfmetrics.registerFont(TTFont(semibold_name, str(semibold_path)))

    pdfmetrics.registerFontFamily(
        regular_name,
        normal=regular_name,
        bold=semibold_name if semibold_path.is_file() else regular_name,
        italic=italic_name if italic_path.is_file() else regular_name,
        boldItalic=italic_name if italic_path.is_file() else regular_name,
    )
    return regular_name


def clean_paragraph(text: str) -> str:
    """Escape user text before passing it to ReportLab's paragraph parser."""
    return escape(text.strip()).replace("\n", "<br/>")


def make_pdf(title: str, author: str, source_text: str, output_path: Path):
    """Generate the current proof PDF using config/editorial.json."""
    config = load_editorial_config()
    page = config["page"]
    margins = page["margins_mm"]
    typography = config["typography"]
    palette = config["colors"]

    font = register_fonts(config)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=(page["width_mm"] * mm, page["height_mm"] * mm),
        rightMargin=margins["outer"] * mm,
        leftMargin=margins["inner"] * mm,
        topMargin=margins["top"] * mm,
        bottomMargin=margins["bottom"] * mm,
        title=title,
        author=author or "",
    )

    styles = getSampleStyleSheet()
    ink = colors.HexColor(palette["ink"])
    accent = colors.HexColor(palette["accent"])
    secondary = colors.HexColor(palette["secondary"])

    title_style = ParagraphStyle(
        "BookTitle",
        parent=styles["Title"],
        fontName=font,
        fontSize=typography["title_size_pt"],
        leading=typography["title_size_pt"] * 1.18,
        alignment=TA_CENTER,
        textColor=ink,
        spaceAfter=8 * mm,
    )
    author_style = ParagraphStyle(
        "BookAuthor",
        parent=styles["Normal"],
        fontName=font,
        fontSize=typography["author_size_pt"],
        leading=typography["author_size_pt"] * 1.3,
        alignment=TA_CENTER,
        textColor=secondary,
        spaceAfter=15 * mm,
    )
    chapter_style = ParagraphStyle(
        "Chapter",
        parent=styles["Heading1"],
        fontName=font,
        fontSize=typography["chapter_size_pt"],
        leading=typography["chapter_size_pt"] * 1.25,
        alignment=TA_CENTER,
        textColor=accent,
        spaceBefore=8 * mm,
        spaceAfter=9 * mm,
        keepWithNext=True,
    )
    body_style = ParagraphStyle(
        "Body",
        parent=styles["BodyText"],
        fontName=font,
        fontSize=typography["body_size_pt"],
        leading=typography["body_leading_pt"],
        alignment=TA_JUSTIFY,
        textColor=ink,
        firstLineIndent=typography["paragraph_indent_mm"] * mm,
        spaceAfter=typography["paragraph_space_after_mm"] * mm,
        allowWidows=0,
        allowOrphans=0,
    )
    small_style = ParagraphStyle(
        "Small",
        parent=styles["Normal"],
        fontName=font,
        fontSize=typography["small_size_pt"],
        leading=typography["small_size_pt"] * 1.25,
        alignment=TA_CENTER,
        textColor=secondary,
    )

    edition_label = config.get("edition_label", "EDIÇÃO DE TRABALHO")
    story = [
        Spacer(1, 28 * mm),
        Paragraph(clean_paragraph(title), title_style),
        Paragraph(clean_paragraph(author or ""), author_style),
        Paragraph(clean_paragraph(edition_label), small_style),
        PageBreak(),
    ]

    paragraphs = [
        paragraph.strip()
        for paragraph in re.split(r"\n\s*\n", source_text)
        if paragraph.strip()
    ]
    for paragraph in paragraphs:
        if paragraph.upper().startswith(("CAPÍTULO ", "CAPITULO ")):
            story.append(Paragraph(clean_paragraph(paragraph), chapter_style))
        else:
            story.append(Paragraph(clean_paragraph(paragraph), body_style))

    if not paragraphs:
        story.append(Paragraph("Nenhum texto foi importado.", body_style))

    def page_number(canvas, document):
        canvas.saveState()
        canvas.setFont(font, typography["small_size_pt"])
        canvas.setFillColor(secondary)
        canvas.drawCentredString(
            doc.pagesize[0] / 2,
            10 * mm,
            str(document.page),
        )
        canvas.restoreState()

    doc.build(story, onFirstPage=page_number, onLaterPages=page_number)
    return output_path
