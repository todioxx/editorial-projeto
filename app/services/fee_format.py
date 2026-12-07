"""Parser for the Editorial Engine's tagged plain-text interchange format (FEE v1)."""
from __future__ import annotations

import re
from dataclasses import dataclass


VERSION_MARKER = "[[FEE:VERSION:1]]"
SECTION_MARKER = re.compile(
    r"^\s*\[\[FEE:(PART|CHAPTER|SECTION_1|SECTION_2|SECTION_3|INTRODUCTION|PREFACE|AFTERWORD|DEDICATION|EPIGRAPH)\]\]\s*$"
)
CHAPTER_PREFIX = re.compile(
    r"^\s*cap[ií]tulo\s+(?:[ivxlcdm]+|\d+)(?:\s*º)?\s*(?:[—–:.)-]\s*)?(.*?)\s*$",
    re.IGNORECASE,
)
KIND_BY_MARKER = {
    "PART": "part",
    "CHAPTER": "chapter",
    "SECTION_1": "section_1",
    "SECTION_2": "section_2",
    "SECTION_3": "section_3",
    "INTRODUCTION": "introduction",
    "PREFACE": "preface",
    "AFTERWORD": "afterword",
    "DEDICATION": "dedication",
    "EPIGRAPH": "epigraph",
}


@dataclass
class FEEParseResult:
    detected: bool
    text: str
    sections: list[dict]
    warnings: list[str]
    version: int | None = None


def _chapter_display_title(title: str, source_lines: list[str], heading_line_number: int) -> str:
    """Resolve a chapter name from either a one-line or two-line heading."""
    match = CHAPTER_PREFIX.match(title)
    if not match:
        return title.strip()

    inline_title = match.group(1).strip(" \t—–-:.)")
    if inline_title:
        return inline_title

    # A following FEE marker means the chapter has no separate display-title
    # line; do not mistake the next section's heading for the chapter title.
    for raw_line in source_lines[heading_line_number:]:
        stripped = raw_line.strip()
        if SECTION_MARKER.match(stripped):
            break
        if stripped:
            return stripped
    return title.strip()


def _remove_leading_metadata_and_source_toc(
    clean_text: str, sections: list[dict], warnings: list[str]
) -> tuple[str, list[dict]]:
    """Drop a leading title/author/source-TOC block when it precedes the first chapter.

    This is deliberately narrow: it runs only when the first FEE section is a
    chapter and the unmarked prefix contains a standalone SUMÁRIO heading.
    """
    if not sections or sections[0].get("kind") not in {"part", "chapter"}:
        return clean_text, sections

    first_chapter_offset = int(sections[0]["start_offset"])
    prefix = clean_text[:first_chapter_offset]
    has_source_toc = any(
        line.strip().casefold() in {"sumário", "sumario"}
        for line in prefix.splitlines()
    )
    if not has_source_toc:
        return clean_text, sections

    clean_text = clean_text[first_chapter_offset:]
    for section in sections:
        section["start_offset"] = int(section["start_offset"]) - first_chapter_offset
        section["end_offset"] = int(section["end_offset"]) - first_chapter_offset
    warnings.append(
        "O bloco inicial com título, autor e sumário original foi retirado do texto de composição; "
        "o Editorial Engine usará os dados do projeto e gerará um novo sumário."
    )
    return clean_text, sections


def parse_fee_text(source_text: str) -> FEEParseResult:
    """Remove FEE control lines and convert them to confirmed structural offsets.

    CHAPTER_TITLE explicitly identifies a separate chapter display title.
    Without it, a bare chapter heading remains the chapter's display title.
    """
    lines = source_text.splitlines(keepends=True)
    first_content = next((line.strip() for line in lines if line.strip()), "")
    if first_content != VERSION_MARKER:
        return FEEParseResult(False, source_text, [], [])

    output: list[str] = []
    sections: list[dict] = []
    warnings: list[str] = []
    pending_kind: str | None = None
    line_number = 0
    output_length = 0

    for raw_line in lines:
        line_number += 1
        stripped = raw_line.strip()

        if stripped == VERSION_MARKER:
            continue

        marker = SECTION_MARKER.match(stripped)
        if marker:
            if pending_kind:
                warnings.append(
                    f"Marcador {pending_kind} sem título antes da linha {line_number}."
                )
            pending_kind = KIND_BY_MARKER[marker.group(1)]
            continue

        if pending_kind and stripped:
            heading = stripped
            start_offset = output_length + len(raw_line) - len(raw_line.lstrip())
            sections.append({
                "title": heading,
                "kind": pending_kind,
                "start_offset": start_offset,
                "end_offset": start_offset,
                "confidence": 1.0,
                "origin": "fee",
                "confirmed": True,
                "line_number": line_number,
            })
            pending_kind = None

        output.append(raw_line)
        output_length += len(raw_line)

    if pending_kind:
        warnings.append(f"Marcador {pending_kind} no fim do arquivo sem título.")

    clean_text = "".join(output)
    for index, section in enumerate(sections):
        section["end_offset"] = (
            sections[index + 1]["start_offset"]
            if index + 1 < len(sections)
            else len(clean_text)
        )

    clean_text, sections = _remove_leading_metadata_and_source_toc(
        clean_text, sections, warnings
    )

    for section in sections:
        if section["kind"] == "chapter":
            section["title"] = _chapter_display_title(
                section["title"], lines, section["line_number"]
            )

    if not sections:
        warnings.append("O arquivo contém o cabeçalho FEE, mas nenhuma marcação estrutural válida.")

    return FEEParseResult(True, clean_text, sections, warnings, version=1)
