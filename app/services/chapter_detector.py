"""Conservative structural heading detection for imported plain-text books."""

from __future__ import annotations

import re
from typing import Any

ROMAN = r"[IVXLCDM]+"
NUMBER = r"\d{1,4}"
_HEADING_PATTERNS = (
    ("chapter", re.compile(rf"^\s*(?:CAP[IÍ]TULO|CHAPTER)\s+({ROMAN}|{NUMBER})\b\s*[:.\-–—]?\s*(.*?)\s*$", re.I)),
    ("part", re.compile(rf"^\s*(?:PARTE|PART)\s+({ROMAN}|{NUMBER})\b\s*[:.\-–—]?\s*(.*?)\s*$", re.I)),
    ("chapter", re.compile(rf"^\s*({ROMAN})\s*[.\-–—:]\s*(\S.*?)\s*$", re.I)),
    ("chapter", re.compile(rf"^\s*({NUMBER})\s*[.)\-–—:]\s*(\S.*?)\s*$", re.I)),
    ("chapter", re.compile(rf"^\s*({ROMAN})\s*$", re.I)),
    ("chapter", re.compile(rf"^\s*({NUMBER})\s*$", re.I)),
)
_FRONT_MATTER = {
    "PREFÁCIO": "preface", "PREFACIO": "preface", "FOREWORD": "preface",
    "POSFÁCIO": "afterword", "POSFACIO": "afterword", "AFTERWORD": "afterword",
    "INTRODUÇÃO": "introduction", "INTRODUCAO": "introduction",
    "DEDICATÓRIA": "dedication", "DEDICATORIA": "dedication",
    "EPÍGRAFE": "epigraph", "EPIGRAFE": "epigraph",
    "SUMÁRIO": "summary", "SUMARIO": "summary", "CONTENTS": "summary",
}
_ORDINAL_PARTS = {
    "PRIMEIRA PARTE": "Parte I", "SEGUNDA PARTE": "Parte II",
    "TERCEIRA PARTE": "Parte III", "QUARTA PARTE": "Parte IV",
}
_COMMON_UPPER_LINES = {
    "FIM", "FIM DO LIVRO", "THE END", "NOTAS", "BIBLIOGRAFIA",
    "REFERÊNCIAS", "REFERENCIAS", "ÍNDICE", "INDICE",
}


def _is_roman(value: str) -> bool:
    return bool(value) and bool(re.fullmatch(ROMAN, value, re.I))


def _line_records(source_text: str) -> list[dict[str, Any]]:
    records = []
    offset = 0
    lines = source_text.splitlines(keepends=True)
    for number, raw in enumerate(lines, start=1):
        text = raw.rstrip("\r\n")
        records.append({
            "line": number,
            "text": text.strip(),
            "start": offset + len(text) - len(text.lstrip()),
            "end": offset + len(text.rstrip()),
            "raw_start": offset,
            "raw_end": offset + len(raw),
            "blank_before": number == 1 or not lines[number - 2].strip(),
            "blank_after": number == len(lines) or not lines[number].strip(),
        })
        offset += len(raw)
    return records


def detect_sections(source_text: str) -> list[dict[str, Any]]:
    """Find likely structural headings; uncertain typographic guesses are flagged for review."""
    records = _line_records(source_text)
    found: list[dict[str, Any]] = []
    seen: set[int] = set()

    for index, record in enumerate(records):
        line = record["text"]
        if not line or len(line) > 140:
            continue

        kind = ""
        title = line
        confidence = 0.0

        upper = re.sub(r"\s+", " ", line).strip().upper().rstrip(" .:")
        if upper in _FRONT_MATTER:
            kind = _FRONT_MATTER[upper]
            confidence = 0.98
        elif upper in _ORDINAL_PARTS:
            kind = "part"
            title = _ORDINAL_PARTS[upper]
            confidence = 0.96
        else:
            for pattern_kind, pattern in _HEADING_PATTERNS:
                match = pattern.match(line)
                if match:
                    groups = match.groups()
                    number = groups[0]
                    heading = groups[1] if len(groups) > 1 else ""
                    kind = pattern_kind
                    prefix = "Parte" if kind == "part" else "Capítulo"
                    title = f"{prefix} {number.upper()}" + (f" — {heading.strip()}" if heading.strip() else "")
                    explicit_label = line.upper().startswith(("CAPÍTULO", "CAPITULO", "CHAPTER", "PARTE", "PART"))
                    if explicit_label:
                        confidence = 0.99
                    elif not heading.strip():
                        confidence = 0.78
                    else:
                        confidence = 0.86
                    break

        if not kind and record["blank_before"] and record["blank_after"] and len(line) <= 90:
            words = line.split()
            if line.upper() == line and re.search(r"[A-ZÁÉÍÓÚÂÊÔÃÕÇ]", line):
                if upper not in _COMMON_UPPER_LINES and len(words) <= 12:
                    kind, title, confidence = "chapter", line, 0.58
            elif (line[0].isupper() and 1 < len(words) <= 10
                  and not re.search(r"[.!?;:]$", line)):
                kind, title, confidence = "chapter", line, 0.42

        if not kind:
            continue

        # A heading should be a standalone line. Explicit numbered headings are accepted
        # even when the source has no blank line around them.
        explicit = confidence >= 0.8
        if not explicit and not (record["blank_before"] and record["blank_after"]):
            continue
        if record["start"] in seen:
            continue
        seen.add(record["start"])
        found.append({
            "title": title,
            "kind": kind,
            "start_offset": record["start"],
            "end_offset": record["end"],
            "line_number": record["line"],
            "confidence": round(confidence, 2),
            "origin": "automatic",
            "confirmed": False,
        })

    found.sort(key=lambda item: item["start_offset"])
    for index, section in enumerate(found):
        next_start = found[index + 1]["start_offset"] if index + 1 < len(found) else len(source_text)
        section["end_position"] = next_start
    return found
