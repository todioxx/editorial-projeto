from pathlib import Path
import re
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_RIGHT
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    PageBreak,
    Spacer,
    KeepTogether,
    Flowable,
)
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

from app.services.editorial_config import ROOT, load_editorial_config, load_template_config
from app.services.fee_notes import extract_fee_notes, render_note_reference_markup

FONT_DIR = ROOT / "fonts"


def _chapter_toc_title(
    title: str,
    section: dict | None = None,
    source_text: str = "",
) -> str:
    """Resolve the chapter's real name from the original TXT for TOC display.

    The database stores the structural heading and offsets, not transient parser
    metadata. Therefore the title is resolved again from the untouched source
    at PDF-generation time.
    """
    match = re.match(
        r"^\s*cap[ií]tulo\s+(?:[ivxlcdm]+|\d+)(?:\s*º)?\s*(?:[—–:.)-]\s*)?(.*?)\s*$",
        title,
        re.IGNORECASE,
    )
    if not match:
        return title.strip()

    inline_title = match.group(1).strip(" \t—–-:.)")
    if inline_title:
        return inline_title

    # A bare chapter identifier is the fallback. The parser has already
    # supplied any explicitly marked CHAPTER_TITLE in the section title.
    return title.strip()


def _strip_leading_source_toc(
    source_text: str, sections: list[dict] | None
) -> tuple[str, list[dict]]:
    """Remove an unmarked title/author/source-TOC prefix for legacy projects too."""
    normalized_sections = [dict(item) for item in (sections or [])]
    if not normalized_sections:
        return source_text, normalized_sections

    first = min(normalized_sections, key=lambda item: int(item["start_offset"]))
    if first.get("kind") not in {"part", "chapter"}:
        return source_text, normalized_sections

    cut = int(first["start_offset"])
    prefix = source_text[:cut]
    if not any(
        line.strip().casefold() in {"sumário", "sumario"}
        for line in prefix.splitlines()
    ):
        return source_text, normalized_sections

    for item in normalized_sections:
        item["start_offset"] = int(item["start_offset"]) - cut
        item["end_offset"] = int(item["end_offset"]) - cut
    return source_text[cut:], normalized_sections


def _roman_numeral(number: int) -> str:
    """Convert a positive integer to an uppercase Roman numeral."""
    if number < 1:
        raise ValueError("A numeração romana começa em I.")
    values = (
        (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"),
        (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
        (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
    )
    result = []
    remainder = number
    for value, symbol in values:
        count, remainder = divmod(remainder, value)
        result.extend([symbol] * count)
    return "".join(result)


class EditorialDocTemplate(SimpleDocTemplate):
    """Simple document template that registers chapter headings for the TOC."""

    def afterFlowable(self, flowable):
        if getattr(flowable, "_summary_end_marker", False):
            flowable._page = self.page
            self._summary_end_page = self.page
        level = getattr(flowable, "_toc_level", None)
        if level is None:
            return
        key = getattr(flowable, "_toc_key", "")
        if key:
            self.canv.bookmarkPage(key)
        self.notify(
            "TOCEntry",
            (level, getattr(flowable, "_toc_label", flowable.getPlainText()),
             max(1, self.page - 2), key),
        )


class SummaryEndMarker(Flowable):
    """Zero-height marker used to identify the final automatically generated TOC page."""

    _summary_end_marker = True

    def __init__(self):
        super().__init__()
        self._page = 0
        self._last_page = -1

    def isIndexing(self):
        return 1

    def beforeBuild(self):
        self._last_page = self._page

    def afterBuild(self):
        return

    def isSatisfied(self):
        return self._page == self._last_page

    def notify(self, kind, stuff):
        return

    def wrap(self, available_width, available_height):
        return 0, 0

    def draw(self):
        return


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


def _format_editorial_name(value: str) -> str:
    """Apply title case while keeping Portuguese prepositions and conjunctions lowercase."""
    particles = {
        "a", "as", "o", "os", "da", "das", "de", "do", "dos", "e",
        "em", "na", "nas", "no", "nos", "por", "com", "del", "della",
        "di", "du", "van", "von",
    }
    words = value.strip().split()
    formatted_words = []
    for word_index, word in enumerate(words):
        hyphen_parts = word.split("-")
        formatted_parts = []
        for part_index, part in enumerate(hyphen_parts):
            lower = part.lower()
            if (word_index > 0 or part_index > 0) and lower in particles:
                formatted_parts.append(lower)
            else:
                formatted_parts.append(lower[:1].upper() + lower[1:])
        formatted_words.append("-".join(formatted_parts))
    return " ".join(formatted_words)


def format_book_title(title: str) -> str:
    """Format a book title in editorial title case, preserving lowercase particles."""
    return _format_editorial_name(title)


def format_author_name(author: str) -> str:
    """Format an author's name using the same editorial capitalization as book titles."""
    return _format_editorial_name(author)


def clean_paragraph(text: str) -> str:
    """Escape user text before passing it to ReportLab's paragraph parser."""
    return escape(text.strip()).replace("\n", "<br/>")


def _draw_centered(canvas, text: str, y: float, font: str, size: float,
                   color, page_width: float, char_space: float = 0):
    if not text:
        return
    text_obj = canvas.beginText()
    text_obj.setFont(font, size)
    text_obj.setFillColor(color)
    text_obj.setCharSpace(char_space)
    width = pdfmetrics.stringWidth(text, font, size) + max(0, len(text) - 1) * char_space
    text_obj.setTextOrigin((page_width - width) / 2, y)
    text_obj.textLine(text)
    canvas.drawText(text_obj)


class LetterSpacedLabel(Flowable):
    """Draw a single-line technical-sheet label with controlled character spacing."""

    def __init__(self, text: str, font: str, font_size: float, leading: float, color, char_space: float = 1.5, centered: bool = False, space_after: float = 0):
        super().__init__()
        self.text = text
        self.font = font
        self.font_size = font_size
        self.leading = leading
        self.color = color
        self.char_space = char_space
        self.centered = centered
        self.space_after = space_after

    def wrap(self, avail_width, avail_height):
        self.width = avail_width
        self.height = self.leading + self.space_after
        return self.width, self.height

    def draw(self):
        text_width = pdfmetrics.stringWidth(self.text, self.font, self.font_size) + max(0, len(self.text) - 1) * self.char_space
        x = (self.width - text_width) / 2 if self.centered else 0
        text_obj = self.canv.beginText(x, (self.leading - self.font_size) / 2 + self.space_after)
        text_obj.setFont(self.font, self.font_size)
        text_obj.setFillColor(self.color)
        text_obj.setCharSpace(self.char_space)
        text_obj.textLine(self.text)
        self.canv.drawText(text_obj)


def _draw_minimal_ornament(canvas, page_width: float, y: float, accent,
                           line_weight: float):
    """Thin centered rule with a small diamond; no floral decoration."""
    center = page_width / 2
    half = 22 * mm
    canvas.saveState()
    canvas.setStrokeColor(accent)
    canvas.setLineWidth(line_weight)
    canvas.line(center - half, y, center - 2.2 * mm, y)
    canvas.line(center + 2.2 * mm, y, center + half, y)
    canvas.setFillColor(accent)
    canvas.saveState()
    path = canvas.beginPath()
    path.moveTo(center, y + 1.6 * mm)
    path.lineTo(center + 1.6 * mm, y)
    path.lineTo(center, y - 1.6 * mm)
    path.lineTo(center - 1.6 * mm, y)
    path.close()
    canvas.drawPath(path, fill=1, stroke=0)
    canvas.restoreState()
    canvas.restoreState()


def _build_body_blocks(source_text: str, section_by_offset: dict[int, dict]) -> list[tuple[str, str, dict | None]]:
    """Rebuild prose paragraphs and retain metadata for each structural heading."""
    paragraphs: list[tuple[str, str, dict | None]] = []
    current_lines: list[str] = []
    offset = 0

    def flush_body_paragraph():
        if current_lines:
            # Reflow visual lines from PDF extraction into a normal prose paragraph.
            paragraph_text = " ".join(part.strip() for part in current_lines if part.strip())
            paragraph_text = re.sub(r"\s+", " ", paragraph_text).strip()
            if paragraph_text:
                paragraphs.append(("body", paragraph_text, None))
            current_lines.clear()

    def ends_sentence(lines: list[str]) -> bool:
        text = " ".join(part.strip() for part in lines if part.strip()).rstrip()
        while text and text[-1] in "\"'’”»)]}":
            text = text[:-1].rstrip()
        return text.endswith((".", "!", "?", "…"))

    skip_next_chapter_title = False
    for raw_line in source_text.splitlines(keepends=True):
        line = raw_line.rstrip("\r\n")
        heading_offset = offset + len(line) - len(line.lstrip())
        section = section_by_offset.get(heading_offset)
        if section:
            # If another marked section begins before a separate chapter-title
            # line, there is no extra chapter-title line to suppress.
            if skip_next_chapter_title:
                skip_next_chapter_title = False
            flush_body_paragraph()
            kind = section.get("kind", "chapter")
            heading_title = section["title"]
            if kind == "chapter":
                # Resolve older saved projects too: their stored title may still
                # be "CAPÍTULO I", while the actual title is on the next line.
                heading_title = _chapter_toc_title(
                    heading_title, section, source_text
                )
                chapter_match = re.match(
                    r"^\s*cap[ií]tulo\s+(?:[ivxlcdm]+|\d+)(?:\s*º)?\s*(?:[—–:.)-]\s*)?(.*?)\s*$",
                    line,
                    re.IGNORECASE,
                )
                inline_chapter_title = (
                    chapter_match.group(1).strip(" \t—–-:.)")
                    if chapter_match else ""
                )
                has_explicit_separate_title = (
                    section.get("title", "").strip().casefold() != line.strip().casefold()
                )
                skip_next_chapter_title = bool(
                    chapter_match
                    and not inline_chapter_title
                    and has_explicit_separate_title
                )
            paragraphs.append((kind, heading_title, section))
        elif skip_next_chapter_title and line.strip():
            # The line immediately following a bare "CAPÍTULO I" is the real
            # chapter title, already used as the rendered heading above.
            skip_next_chapter_title = False
        elif line.strip():
            current_lines.append(line)
        elif current_lines and ends_sentence(current_lines):
            flush_body_paragraph()
        # A blank line without sentence-ending punctuation is treated as an
        # extraction/page-wrap artifact and stays inside the current paragraph.
        offset += len(raw_line)

    flush_body_paragraph()
    return paragraphs


def make_pdf(title: str, author: str, source_text: str, output_path: Path, subtitle: str = "", year: str = "", preface: str = "", genre: str = "", edition_note: str = "", audience: str = "", organization: str = "Projeto Editorial", edition_date: str = "", sections: list[dict] | None = None):
    """Generate a proof PDF with presentation, technical sheet and automatic multi-page summary."""
    # Apply the same narrow legacy cleanup at generation time so existing
    # projects imported before FEE 1.4 do not need to be re-imported.
    source_text, sections = _strip_leading_source_toc(source_text, sections)
    structural_offsets = {
        int(item["start_offset"])
        for item in (sections or [])
        if item.get("confirmed") and item.get("kind") in {
            "chapter", "part", "introduction", "preface", "afterword",
            "dedication", "epigraph", "section_1", "section_2", "section_3",
        }
    }
    note_data = extract_fee_notes(source_text, section_offsets=structural_offsets)
    # Removing an endnote block changes the offsets of every later heading.
    # Shift the saved structure with the exact removed source ranges so chapter
    # headings, body rendering and the automatic TOC remain aligned.
    for removed_start, removed_end in note_data.get("removed_ranges", []):
        removed_length = removed_end - removed_start
        for section in (sections or []):
            for offset_key in ("start_offset", "end_offset"):
                value = int(section[offset_key])
                if value >= removed_end:
                    section[offset_key] = value - removed_length
                elif value > removed_start:
                    section[offset_key] = removed_start
    source_text = note_data["body_text"]
    config = load_editorial_config()
    page = config["page"]
    margins = page["margins_mm"]
    typography = config["typography"]
    palette = config["colors"]
    title_page = load_template_config("presentation")
    technical_sheet = load_template_config("technical_sheet")
    summary_template = load_template_config("summary")
    layout = title_page.get("layout", {})

    font = register_fonts(config)
    italic_font = (
        "EditorialGaramond-Italic"
        if "EditorialGaramond-Italic" in pdfmetrics.getRegisteredFontNames()
        else font
    )
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    page_width = page["width_mm"] * mm
    page_height = page["height_mm"] * mm
    doc = EditorialDocTemplate(
        str(output_path),
        pagesize=(page_width, page_height),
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
        splitLongWords=1,
    )

    def draw_title_page(canvas, document):
        canvas.saveState()
        canvas.setFillColor(colors.HexColor(palette.get("paper", "#FFFFFF")))
        canvas.rect(0, 0, page_width, page_height, fill=1, stroke=0)

        def y_position(key, default):
            fraction = float(layout.get(key, default))
            return page_height * fraction

        ornament = config.get("ornament", {})
        if ornament.get("style", "minimal") != "none":
            _draw_minimal_ornament(
                canvas, page_width, y_position("ornament_top_y", 0.805),
                accent, float(ornament.get("line_weight_pt", 0.5))
            )

        _draw_centered(
            canvas, format_book_title(title), y_position("title_y", 0.715), font,
            float(typography.get("title_size_pt", 24)), ink, page_width
        )

        subtitle_text = subtitle.strip() or title_page.get("subtitle", "").strip()
        if title_page.get("show", {}).get("subtitle", True) and subtitle_text:
            _draw_centered(
                canvas, subtitle_text, y_position("subtitle_y", 0.665),
                italic_font, float(title_page.get("typography", {}).get("subtitle_size_pt", 9)),
                secondary, page_width
            )

        _draw_centered(
            canvas, format_author_name(author), y_position("author_y", 0.625), font,
            float(typography.get("author_size_pt", 10)), accent, page_width,
            char_space=float(title_page.get("typography", {}).get("author_char_space", 2.2))
        )

        if ornament.get("style", "minimal") != "none":
            _draw_minimal_ornament(
                canvas, page_width, y_position("ornament_bottom_y", 0.575),
                accent, float(ornament.get("line_weight_pt", 0.5))
            )

        organization_name = organization.strip()
        if title_page.get("show", {}).get("organization", True) and organization_name:
            organization_line = f"Organização de {organization_name}"
            _draw_centered(
                canvas, organization_line, y_position("organization_y", 0.535),
                font, float(title_page.get("typography", {}).get("organization_size_pt", 9)),
                ink, page_width
            )

        publisher = title_page.get("publisher", "").strip()
        if title_page.get("show", {}).get("publisher", True) and publisher:
            _draw_centered(
                canvas, publisher, y_position("publisher_y", 0.425),
                font, float(title_page.get("typography", {}).get("publisher_size_pt", 8)),
                accent, page_width,
                char_space=float(title_page.get("typography", {}).get("publisher_char_space", 2.5))
            )

        year_text = str(year).strip()
        if title_page.get("show", {}).get("year", True) and year_text:
            _draw_centered(
                canvas, year_text, y_position("year_y", 0.395), font,
                float(title_page.get("typography", {}).get("year_size_pt", 9)), secondary, page_width
            )
        canvas.restoreState()

    # Page 1: cover placeholder. Page 2: presentation. Page 3: technical sheet.
    # Page 4 onward: the summary, which grows automatically when its entries overflow.
    story = [PageBreak(), PageBreak()]

    ficha_title = technical_sheet.get("title", {})
    ficha_label = technical_sheet.get("label", {})
    ficha_value = technical_sheet.get("value", {})
    ficha_title_style = ParagraphStyle(
        "TechnicalSheetTitle", parent=styles["Normal"], fontName=font,
        fontSize=float(ficha_title.get("font_size_pt", 10)),
        leading=float(ficha_title.get("leading_pt", 14)),
        alignment=TA_CENTER, textColor=accent,
        spaceAfter=float(ficha_title.get("space_after_mm", 12)) * mm
    )
    ficha_label_style = ParagraphStyle(
        "TechnicalSheetLabel", parent=styles["Normal"], fontName=font,
        fontSize=float(ficha_label.get("font_size_pt", 7.5)),
        leading=float(ficha_label.get("leading_pt", 9)),
        textColor=accent, spaceBefore=0,
        spaceAfter=float(ficha_label.get("space_after_mm", 1.2)) * mm
    )
    ficha_value_style = ParagraphStyle(
        "TechnicalSheetValue", parent=styles["Normal"], fontName=font,
        fontSize=float(ficha_value.get("font_size_pt", 10.5)),
        leading=float(ficha_value.get("leading_pt", 13)),
        textColor=ink,
        spaceAfter=float(ficha_value.get("space_after_mm", 4.2)) * mm
    )
    ficha_values = {
        "title": format_book_title(title),
        "author": format_author_name(author),
        "year": str(year).strip(),
        "genre": genre,
        "edition_note": edition_note,
        "audience": audience,
        "organization": organization,
        "edition_date": edition_date or str(year).strip(),
    }
    story.append(LetterSpacedLabel(
        ficha_title.get("text", "FICHA TÉCNICA"), font,
        ficha_title_style.fontSize, ficha_title_style.leading, accent,
        char_space=float(ficha_title.get("char_space_pt", 1.5)),
        centered=True, space_after=ficha_title_style.spaceAfter
    ))
    for field in technical_sheet.get("fields", []):
        value = ficha_values.get(field.get("key", ""), "")
        if value and str(value).strip():
            story.append(KeepTogether([
                LetterSpacedLabel(
                    field.get("label", "").upper(), font,
                    ficha_label_style.fontSize, ficha_label_style.leading,
                    accent, char_space=float(ficha_label.get("char_space_pt", 1.5))
                ),
                Paragraph(clean_paragraph(str(value)), ficha_value_style),
            ]))
    story.append(PageBreak())

    summary_typography = summary_template.get("typography", {})
    summary_title_size = float(summary_typography.get("title_size_pt", 16))
    summary_entry_size = float(summary_typography.get("entry_size_pt", 10.5))
    summary_leading = float(summary_typography.get("leading_pt", 14))
    summary_space_after = float(summary_typography.get("space_after_mm", 2)) * mm
    summary_levels = summary_template.get("levels", [])
    configured_levels = {
        int(item.get("level", 1)): item for item in summary_levels
    }
    chapter_level = 1
    part_level = 0
    subsection_levels = {
        "section_1": 2,
        "section_2": 3,
        "section_3": 4,
    }
    summary_title = str(summary_template.get("title", "SUMÁRIO")).upper()
    summary_entry_style = ParagraphStyle(
        "SummaryEntry", parent=styles["Normal"], fontName=font,
        fontSize=summary_entry_size, leading=summary_leading,
        textColor=ink, leftIndent=float(summary_template.get("indent_mm", 0)) * mm,
        spaceAfter=summary_space_after,
    )
    summary_part_style = ParagraphStyle(
        "SummaryPart", parent=summary_entry_style,
        fontSize=summary_entry_size, leading=summary_leading,
        textColor=accent, spaceBefore=summary_space_after,
    )
    summary_level_styles = [summary_part_style, summary_entry_style]
    for level in range(2, 5):
        level_config = configured_levels.get(level, {})
        summary_level_styles.append(ParagraphStyle(
            f"SummaryLevel{level}", parent=summary_entry_style,
            leftIndent=float(level_config.get("indent_mm", (level - 1) * 5)) * mm,
            fontSize=float(level_config.get("font_size_pt", max(8.5, summary_entry_size - (level - 1) * 0.3))),
            leading=summary_leading,
            textColor=ink,
        ))
    toc = TableOfContents()
    toc.dotsMinLevel = 0
    toc.levelStyles = summary_level_styles
    story.append(Spacer(1, float(summary_template.get("entries_top_gap_mm", 9)) * mm))
    summary_entry_kinds = {"part", "chapter", "section_1", "section_2", "section_3"}
    confirmed_summary_entries = [
        item for item in (sections or [])
        if item.get("kind") in summary_entry_kinds and bool(item.get("confirmed"))
    ]
    if confirmed_summary_entries:
        story.append(toc)
    else:
        empty_style = ParagraphStyle(
            "EmptySummary", parent=summary_entry_style,
            textColor=secondary, alignment=TA_CENTER,
        )
        story.append(Paragraph(
            escape(str(summary_template.get(
                "empty_message", "Nenhum capítulo foi cadastrado para esta obra."
            ))),
            empty_style,
        ))
    story.append(SummaryEndMarker())
    story.append(PageBreak())

    preface_paragraphs = [
        paragraph.strip()
        for paragraph in re.split(r"\n\s*\n", preface)
        if paragraph.strip()
    ]
    if preface_paragraphs:
        preface_style = ParagraphStyle(
            "PrefaceHeading", parent=chapter_style, fontSize=16,
            leading=20, spaceBefore=4 * mm, spaceAfter=12 * mm
        )
        story.append(Paragraph("PREFÁCIO", preface_style))
        for paragraph in preface_paragraphs:
            story.append(Paragraph(clean_paragraph(paragraph), body_style))
        story.append(PageBreak())

    # Compose paragraphs while replacing manually registered source headings with the
    # reviewed editorial titles. Offsets always refer to the untouched TXT.
    section_by_offset = {
        int(item["start_offset"]): item
        for item in (sections or [])
        if item.get("kind") in {
            "chapter", "part", "preface", "afterword", "introduction",
            "dedication", "epigraph", "summary",
            "section_1", "section_2", "section_3"
        } and bool(item.get("confirmed"))
    }
    paragraphs = _build_body_blocks(source_text, section_by_offset)

    note_reference_counts: dict[str, int] = {}
    first_note_reference_anchors: dict[str, str] = {}
    chapter_seen = False
    chapter_number = 0
    part_number = 0
    for kind, paragraph, section in paragraphs:
        if kind == "body":
            linked_markup = render_note_reference_markup(
                paragraph, {item["id"] for item in note_data["notes"]},
                note_reference_counts, first_note_reference_anchors
            )
            story.append(Paragraph(linked_markup, body_style))
        else:
            if kind == "chapter" and chapter_seen:
                story.append(PageBreak())
            if kind == "chapter":
                chapter_seen = True
                chapter_number += 1
            heading = Paragraph(clean_paragraph(paragraph), chapter_style)
            if kind == "chapter":
                roman = _roman_numeral(chapter_number)
                heading._toc_level = chapter_level
                heading._toc_label = escape(f"{roman}. {_chapter_toc_title(paragraph, section, source_text)}")
                heading._toc_key = f"editorial-chapter-{chapter_number}"
            elif kind == "part":
                part_number += 1
                heading._toc_level = part_level
                heading._toc_label = escape(paragraph)
                heading._toc_key = f"editorial-part-{part_number}"
            elif kind in subsection_levels:
                heading._toc_level = subsection_levels[kind]
                heading._toc_label = escape(paragraph)
                heading._toc_key = f"editorial-{kind}-{len(story)}"
            story.append(heading)

    if not paragraphs:
        story.append(Paragraph("Nenhum texto foi importado.", body_style))

    if note_data["notes"]:
        story.append(PageBreak())
        note_preamble = note_data.get("preamble", "").strip()
        note_heading = "NOTAS"
        if note_preamble and len(note_preamble.splitlines()) == 1 and re.fullmatch(
            r"(?i)NOTAS(?:\s+(?:DO AUTOR|DO TRADUTOR|DO EDITOR|EXPLICATIVAS))?",
            note_preamble.strip(),
        ):
            note_heading = note_preamble.strip().upper()
            note_preamble = ""
        notes_heading_style = ParagraphStyle(
            "EndnotesHeading", parent=chapter_style,
            fontSize=max(12, chapter_style.fontSize - 2),
            leading=max(15, chapter_style.leading - 2),
            spaceBefore=4 * mm, spaceAfter=8 * mm,
        )
        notes_body_style = ParagraphStyle(
            "EndnoteBody", parent=body_style,
            fontSize=max(7.5, body_style.fontSize - 1.2),
            leading=max(9.5, body_style.leading - 1.5),
            firstLineIndent=0, leftIndent=0,
            spaceAfter=2.5 * mm,
        )
        notes_backlink_style = ParagraphStyle(
            "EndnoteBacklink", parent=notes_body_style,
            alignment=TA_RIGHT, fontSize=max(7, notes_body_style.fontSize - 0.5),
            leading=max(8.5, notes_body_style.leading - 1),
            textColor=accent, spaceAfter=4 * mm,
        )
        story.append(Paragraph(escape(note_heading), notes_heading_style))
        if note_preamble:
            for preamble_paragraph in re.split(r"\n\s*\n", note_preamble):
                if preamble_paragraph.strip():
                    story.append(Paragraph(clean_paragraph(preamble_paragraph), notes_body_style))
        rendered_note_ids: set[str] = set()
        duplicate_note_counts: dict[str, int] = {}
        for note in note_data["notes"]:
            note_id = note["id"]
            duplicate_note_counts[note_id] = duplicate_note_counts.get(note_id, 0) + 1
            first_occurrence = duplicate_note_counts[note_id] == 1
            anchor_id = (
                f"note-{note_id}" if first_occurrence
                else f"note-{note_id}-duplicate-{duplicate_note_counts[note_id]}"
            )
            rendered_note_ids.add(note_id)
            note_paragraphs = [
                " ".join(line.strip() for line in block.splitlines() if line.strip())
                for block in re.split(r"\n\s*\n", note["text"])
                if block.strip()
            ]
            if not note_paragraphs:
                continue
            first_markup = f'<a name="{anchor_id}"/>' + clean_paragraph(note_paragraphs[0])
            story.append(Paragraph(first_markup, notes_body_style))
            for note_paragraph in note_paragraphs[1:]:
                story.append(Paragraph(clean_paragraph(note_paragraph), notes_body_style))
            reference_anchor = first_note_reference_anchors.get(note_id)
            if first_occurrence and reference_anchor:
                story.append(Paragraph(
                    f'<link href="#{reference_anchor}">↩ voltar ao texto</link>',
                    notes_backlink_style,
                ))

    def draw_page(canvas, document):
        if document.page == 2:
            draw_title_page(canvas, document)
            return
        canvas.saveState()
        if 4 <= document.page <= getattr(document, "_summary_end_page", 0):
            canvas.setFont(font, summary_title_size)
            canvas.setFillColor(accent)
            canvas.drawCentredString(
                page_width / 2,
                page_height - float(summary_template.get("title_top_mm", 14)) * mm,
                summary_title,
            )
        if document.page >= 3:
            canvas.setFont(font, typography["small_size_pt"])
            canvas.setFillColor(secondary)
            canvas.drawCentredString(
                page_width / 2, 10 * mm, str(document.page - 2)
            )
        canvas.restoreState()

    def blank_cover_page(canvas, document):
        # Reserved for a cover image; intentionally blank until cover upload exists.
        canvas.saveState()
        canvas.setFillColor(colors.HexColor(palette.get("paper", "#FFFFFF")))
        canvas.rect(0, 0, page_width, page_height, fill=1, stroke=0)
        canvas.restoreState()

    doc.multiBuild(story, onFirstPage=blank_cover_page, onLaterPages=draw_page, maxPasses=6)
    return output_path
