from pathlib import Path
from reportlab.lib.pagesizes import A5
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, KeepTogether
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from xml.sax.saxutils import escape
import re

ROOT = Path(__file__).resolve().parents[2]
FONT_DIR = ROOT / "fonts"

def register_fonts():
    regular = FONT_DIR / "EBGaramond-Regular.ttf"
    italic = FONT_DIR / "EBGaramond-Italic.ttf"
    semibold = FONT_DIR / "EBGaramond-SemiBold.ttf"
    if regular.exists():
        pdfmetrics.registerFont(TTFont("EBGaramond", str(regular)))
        if italic.exists():
            pdfmetrics.registerFont(TTFont("EBGaramond-Italic", str(italic)))
        if semibold.exists():
            pdfmetrics.registerFont(TTFont("EBGaramond-SemiBold", str(semibold)))
        pdfmetrics.registerFontFamily(
            "EBGaramond",
            normal="EBGaramond",
            bold="EBGaramond-SemiBold" if semibold.exists() else "EBGaramond",
            italic="EBGaramond-Italic" if italic.exists() else "EBGaramond",
            boldItalic="EBGaramond-Italic" if italic.exists() else "EBGaramond"
        )
        return "EBGaramond"
    return "Times-Roman"

def clean_paragraph(text: str) -> str:
    return escape(text.strip()).replace("\n", "<br/>")

def make_pdf(title: str, author: str, source_text: str, output_path: Path):
    font = register_fonts()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A5,
        rightMargin=17*mm,
        leftMargin=20*mm,
        topMargin=22*mm,
        bottomMargin=20*mm,
        title=title,
        author=author
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "BookTitle", parent=styles["Title"], fontName=font,
        fontSize=22, leading=26, alignment=TA_CENTER,
        textColor=colors.HexColor("#24211D"), spaceAfter=8*mm
    )
    author_style = ParagraphStyle(
        "BookAuthor", parent=styles["Normal"], fontName=font,
        fontSize=10, leading=13, alignment=TA_CENTER,
        textColor=colors.HexColor("#756B5E"), spaceAfter=15*mm
    )
    chapter_style = ParagraphStyle(
        "Chapter", parent=styles["Heading1"], fontName=font,
        fontSize=16, leading=20, alignment=TA_CENTER,
        textColor=colors.HexColor("#A74726"), spaceBefore=8*mm,
        spaceAfter=9*mm
    )
    body_style = ParagraphStyle(
        "Body", parent=styles["BodyText"], fontName=font,
        fontSize=11.5, leading=14, alignment=TA_JUSTIFY,
        textColor=colors.HexColor("#24211D"),
        firstLineIndent=5*mm, spaceAfter=4*mm,
        allowWidows=0, allowOrphans=0
    )
    small_style = ParagraphStyle(
        "Small", parent=styles["Normal"], fontName=font,
        fontSize=8, leading=10, alignment=TA_CENTER,
        textColor=colors.HexColor("#756B5E")
    )

    story = [
        Spacer(1, 28*mm),
        Paragraph(clean_paragraph(title), title_style),
        Paragraph(clean_paragraph(author or ""), author_style),
        Paragraph("EDIÇÃO DE TRABALHO", small_style),
        PageBreak(),
    ]

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", source_text) if p.strip()]
    chapter_number = 0
    for paragraph in paragraphs:
        if paragraph.upper().startswith(("CAPÍTULO ", "CAPITULO ")):
            chapter_number += 1
            story.append(Paragraph(clean_paragraph(paragraph), chapter_style))
        else:
            story.append(Paragraph(clean_paragraph(paragraph), body_style))

    if not paragraphs:
        story.append(Paragraph("Nenhum texto foi importado.", body_style))

    def page_number(canvas, doc):
        canvas.saveState()
        canvas.setFont(font, 8)
        canvas.setFillColor(colors.HexColor("#756B5E"))
        canvas.drawCentredString(A5[0] / 2, 10*mm, str(doc.page))
        canvas.restoreState()

    doc.build(story, onFirstPage=page_number, onLaterPages=page_number)
    return output_path
