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


def _chapter_summary_title(title: str, clean_text: str, start_offset: int) -> str:
    """Return only the chapter's actual name, excluding labels such as 'CAPÍTULO I'.

    Supports both 'CAPÍTULO I — O título' and a two-line heading where
    'CAPÍTULO I' is followed by the actual title on the next non-empty line.
    The source text and body heading are never modified.
    """
    match = CHAPTER_PREFIX.match(title)
    if not match:
        return title.strip()

    inline_title = match.group(1).strip(" \t—–-:.)")
    if inline_title:
        return inline_title

    remainder = clean_text[start_offset + len(title):]
    next_title = next((line.strip() for line in remainder.splitlines() if line.strip()), "")
    if next_title and not SECTION_MARKER.match(next_title):
        return next_title
    return title.strip()


def parse_fee_text(source_text: str) -> FEEParseResult:
    """Remove FEE control lines and convert them to confirmed structural offsets.

    A structural marker applies to the next non-empty line. That heading line
    remains untouched in the resulting text and its exact start offset is stored.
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
            title = stripped
            start_offset = output_length + len(raw_line) - len(raw_line.lstrip())
            sections.append({
                "title": title,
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
        if section["kind"] == "chapter":
            section["summary_title"] = _chapter_summary_title(
                section["title"], clean_text, section["start_offset"]
            )

    if not sections:
        warnings.append("O arquivo contém o cabeçalho FEE, mas nenhuma marcação estrutural válida.")

    return FEEParseResult(True, clean_text, sections, warnings, version=1)
