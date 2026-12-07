"""Parser for the Editorial Engine's tagged plain-text interchange format (FEE v1)."""
from __future__ import annotations

import re
from dataclasses import dataclass


VERSION_MARKER = "[[FEE:VERSION:1]]"
CHAPTER_TITLE_MARKER = "[[FEE:CHAPTER_TITLE]]"
SECTION_MARKER = re.compile(
    r"^\s*\[\[FEE:(PART|CHAPTER|SECTION_1|SECTION_2|SECTION_3|INTRODUCTION|PREFACE|AFTERWORD|DEDICATION|EPIGRAPH)\]\](?:[ \t]+(.*?))?\s*$"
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


def _chapter_display_title(title: str) -> str:
    """Use only a title written on the chapter heading itself; never infer prose."""
    match = CHAPTER_PREFIX.match(title)
    if not match:
        return title.strip()
    inline_title = match.group(1).strip(" \t—–-:.)")
    return inline_title or title.strip()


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
    pending_chapter_title = False
    line_number = 0
    output_length = 0

    for raw_line in lines:
        line_number += 1
        stripped = raw_line.strip()

        if stripped == VERSION_MARKER:
            continue

        if stripped == CHAPTER_TITLE_MARKER:
            if pending_chapter_title:
                warnings.append(
                    f"Marcador CHAPTER_TITLE sem título antes da linha {line_number}."
                )
            if pending_kind:
                warnings.append(
                    f"Marcador CHAPTER_TITLE encontrado antes de um capítulo ser identificado (linha {line_number})."
                )
                pending_chapter_title = False
            elif not sections or sections[-1].get("kind") != "chapter":
                warnings.append(
                    f"Marcador CHAPTER_TITLE sem capítulo anterior na linha {line_number}."
                )
                pending_chapter_title = False
            else:
                pending_chapter_title = True
            continue

        marker = SECTION_MARKER.match(stripped)
        if marker:
            if pending_chapter_title:
                warnings.append(
                    f"Marcador CHAPTER_TITLE sem título antes da linha {line_number}."
                )
                pending_chapter_title = False
            if pending_kind:
                warnings.append(
                    f"Marcador {pending_kind} sem título antes da linha {line_number}."
                )

            kind = KIND_BY_MARKER[marker.group(1)]
            inline_heading = (marker.group(2) or "").strip()
            if inline_heading:
                # Support both standalone markers and markers followed by
                # their heading on the same physical line.
                leading_spaces = len(raw_line) - len(raw_line.lstrip())
                marker_end = raw_line.find("]]", leading_spaces) + 2
                heading_start_in_line = marker_end
                while (
                    heading_start_in_line < len(raw_line)
                    and raw_line[heading_start_in_line] in " \\t"
                ):
                    heading_start_in_line += 1
                # The marker is removed from the output, so the heading begins
                # immediately after the retained indentation in the cleaned line.
                heading_start = output_length + leading_spaces
                sections.append({
                    "title": inline_heading,
                    "kind": kind,
                    "start_offset": heading_start,
                    "end_offset": heading_start,
                    "confidence": 1.0,
                    "origin": "fee",
                    "confirmed": True,
                    "line_number": line_number,
                })
                cleaned_line = raw_line[:leading_spaces] + raw_line[heading_start_in_line:]
                output.append(cleaned_line)
                output_length += len(cleaned_line)
            else:
                pending_kind = kind
            continue

        if pending_chapter_title and stripped:
            sections[-1]["title"] = stripped
            pending_chapter_title = False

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
    if pending_chapter_title:
        warnings.append("Marcador CHAPTER_TITLE no fim do arquivo sem título.")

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
            section["title"] = _chapter_display_title(section["title"])

    if not sections:
        warnings.append("O arquivo contém o cabeçalho FEE, mas nenhuma marcação estrutural válida.")

    return FEEParseResult(True, clean_text, sections, warnings, version=1)
