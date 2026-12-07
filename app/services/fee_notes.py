"""Extraction and validation of FEE endnote markers."""
from __future__ import annotations

import re
from collections import Counter

NOTES_START = "[[FEE:NOTES_START]]"
NOTE_MARKER = re.compile(r"^\s*\[\[FEE:NOTE:(\d+)\]\](?:[ \t]+(.*?))?\s*$")
NOTE_REF_MARKER = re.compile(r"\[\[FEE:NOTE_REF:(\d+)\]\]")


def extract_fee_notes(
    source_text: str,
    section_offsets: set[int] | list[int] | tuple[int, ...] | None = None,
) -> dict:
    """Separate endnotes, allowing the note block to sit between chapters.

    Confirmed structural offsets mark the end of an endnote block when the
    source has no explicit NOTES_END marker. NOTE markers may be standalone or
    followed by note text on the same line.
    """
    body_lines: list[str] = []
    preamble_lines: list[str] = []
    notes: list[dict] = []
    current_id: str | None = None
    current_lines: list[str] = []
    in_notes = False
    saw_start = False
    warnings: list[str] = []
    structural_offsets = {int(value) for value in (section_offsets or [])}
    offset = 0
    notes_start_offset: int | None = None
    removed_ranges: list[tuple[int, int]] = []

    def flush_note():
        nonlocal current_id, current_lines
        if current_id is not None:
            content = "".join(current_lines).strip()
            if content:
                notes.append({"id": current_id, "text": content})
            else:
                warnings.append(f"A nota {current_id} foi marcada, mas está vazia.")
        current_id = None
        current_lines = []

    for raw_line in source_text.splitlines(keepends=True):
        stripped = raw_line.strip()
        line_start = offset

        # A confirmed heading after NOTES_START closes the note block. The
        # heading itself remains in the narrative and keeps its saved offset.
        if in_notes and notes_start_offset is not None and line_start in structural_offsets:
            flush_note()
            if notes:
                removed_ranges.append((notes_start_offset, line_start))
            in_notes = False
            notes_start_offset = None

        if stripped == NOTES_START:
            if in_notes:
                warnings.append("Foi encontrado um segundo marcador NOTES_START.")
            else:
                in_notes = True
                saw_start = True
                notes_start_offset = line_start
            offset += len(raw_line)
            continue

        note_match = NOTE_MARKER.match(stripped)
        if note_match:
            if not in_notes:
                in_notes = True
                warnings.append(
                    "Foi encontrado um marcador NOTE antes de NOTES_START; "
                    "o bloco de notas foi reconhecido a partir dele."
                )
            flush_note()
            current_id = note_match.group(1)
            inline_content = (note_match.group(2) or "").strip()
            if inline_content:
                current_lines.append(inline_content)
            offset += len(raw_line)
            continue

        if in_notes:
            if current_id is None:
                preamble_lines.append(raw_line)
            else:
                current_lines.append(raw_line)
        else:
            body_lines.append(raw_line)
        offset += len(raw_line)

    flush_note()
    if in_notes and notes_start_offset is not None and notes:
        removed_ranges.append((notes_start_offset, offset))
    body_text = "".join(body_lines)
    preamble = "".join(preamble_lines).strip()
    if not notes and preamble:
        body_text += preamble + ("\n" if not preamble.endswith("\n") else "")
        preamble = ""

    if saw_start and not notes:
        warnings.append("NOTES_START foi encontrado, mas nenhuma nota válida foi identificada.")

    note_ids = [item["id"] for item in notes]
    duplicates = [key for key, count in Counter(note_ids).items() if count > 1]
    for note_id in duplicates:
        warnings.append(
            f"A numeração da nota {note_id} está duplicada; os destinos podem ser ambíguos."
        )

    references = [match.group(1) for match in NOTE_REF_MARKER.finditer(body_text)]
    reference_counts = Counter(references)
    known_ids = set(note_ids)
    for note_id in sorted(set(references) - known_ids, key=int):
        warnings.append(f"A chamada da nota {note_id} não possui nota correspondente.")
    for note_id in sorted(known_ids - set(references), key=int):
        warnings.append(f"A nota {note_id} não possui chamada identificada.")

    if not saw_start and notes and not any("NOTE antes" in item for item in warnings):
        warnings.append("O bloco de notas não contém NOTES_START.")

    return {
        "body_text": body_text,
        "notes": notes,
        "preamble": preamble,
        "reference_counts": dict(reference_counts),
        "warnings": warnings,
        "has_notes": bool(notes),
        "removed_ranges": removed_ranges,
    }


def render_note_reference_markup(
    text: str,
    note_ids: set[str],
    occurrence_counts: dict[str, int],
    first_reference_anchors: dict[str, str],
) -> str:
    """Escape paragraph text and turn FEE note calls into small internal links."""
    from xml.sax.saxutils import escape

    pattern = re.compile(
        r"(?P<label>(?:\d+|[*†‡§]+))?\[\[FEE:NOTE_REF:(?P<id>\d+)\]\]"
    )
    pieces: list[str] = []
    cursor = 0
    for match in pattern.finditer(text):
        pieces.append(escape(text[cursor:match.start()]))
        note_id = match.group("id")
        label = match.group("label") or note_id
        if note_id in note_ids:
            occurrence_counts[note_id] = occurrence_counts.get(note_id, 0) + 1
            anchor = f"note-ref-{note_id}-{occurrence_counts[note_id]}"
            first_reference_anchors.setdefault(note_id, anchor)
            pieces.append(
                f'<a name="{anchor}"/><link href="#note-{note_id}">'
                f'<super>{escape(label)}</super></link>'
            )
        else:
            pieces.append(f"<super>{escape(label)}</super>")
        cursor = match.end()
    pieces.append(escape(text[cursor:]))
    return "".join(pieces)
