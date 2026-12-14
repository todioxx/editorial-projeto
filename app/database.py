import json
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKSPACE = ROOT / "workspace"
DB_PATH = WORKSPACE / "editorial.db"


def init_db():
    WORKSPACE.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                source_text TEXT NOT NULL DEFAULT '',
                edited_text TEXT,
                subtitle TEXT NOT NULL DEFAULT '',
                year TEXT NOT NULL DEFAULT '',
                preface TEXT NOT NULL DEFAULT '',
                genre TEXT NOT NULL DEFAULT '',
                edition_note TEXT NOT NULL DEFAULT '',
                audience TEXT NOT NULL DEFAULT '',
                organization TEXT NOT NULL DEFAULT '',
                edition_date TEXT NOT NULL DEFAULT ''
            )
        """)
        columns = {row[1] for row in con.execute("PRAGMA table_info(projects)")}
        if "edited_text" not in columns:
            con.execute("ALTER TABLE projects ADD COLUMN edited_text TEXT")
        if "subtitle" not in columns:
            con.execute("ALTER TABLE projects ADD COLUMN subtitle TEXT NOT NULL DEFAULT ''")
        if "year" not in columns:
            con.execute("ALTER TABLE projects ADD COLUMN year TEXT NOT NULL DEFAULT ''")
        if "preface" not in columns:
            con.execute("ALTER TABLE projects ADD COLUMN preface TEXT NOT NULL DEFAULT ''")
        for column, definition in {
            "genre": "TEXT NOT NULL DEFAULT ''",
            "edition_note": "TEXT NOT NULL DEFAULT ''",
            "audience": "TEXT NOT NULL DEFAULT ''",
            "organization": "TEXT NOT NULL DEFAULT ''",
            "edition_date": "TEXT NOT NULL DEFAULT ''",
        }.items():
            if column not in columns:
                con.execute(f"ALTER TABLE projects ADD COLUMN {column} {definition}")
        con.execute("UPDATE projects SET organization = '' WHERE organization = 'Projeto Editorial'")
        con.execute("""
            CREATE TABLE IF NOT EXISTS project_page_layouts (
                project_id INTEGER PRIMARY KEY,
                layout_json TEXT NOT NULL DEFAULT '[]',
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS project_page_element_edits (
                project_id INTEGER PRIMARY KEY,
                edits_json TEXT NOT NULL DEFAULT '[]',
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS project_sections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                kind TEXT NOT NULL DEFAULT 'chapter',
                start_offset INTEGER NOT NULL,
                end_offset INTEGER NOT NULL,
                confidence REAL NOT NULL DEFAULT 1.0,
                origin TEXT NOT NULL DEFAULT 'manual',
                confirmed INTEGER NOT NULL DEFAULT 0,
                line_number INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
            )
        """)
        # Remove registros criados pelo detector automático da versão anterior.
        con.execute("DELETE FROM project_sections WHERE origin = 'automatic'")
        con.commit()


def list_projects():
    with sqlite3.connect(DB_PATH) as con:
        con.row_factory = sqlite3.Row
        rows = con.execute(
            """SELECT id, title, author, subtitle, year, preface, genre, edition_note,
                      audience, organization, edition_date, source_text, created_at
               FROM projects ORDER BY id DESC"""
        ).fetchall()
        return [dict(row) for row in rows]


def create_project(title: str, author: str = "") -> int:
    with sqlite3.connect(DB_PATH) as con:
        cur = con.execute(
            "INSERT INTO projects (title, author) VALUES (?, ?)",
            (title.strip(), author.strip())
        )
        con.commit()
        return int(cur.lastrowid)


def save_project_metadata(project_id: int, title: str, author: str,
                          subtitle: str = "", year: str = "", preface: str = "",
                          genre: str = "", edition_note: str = "", audience: str = "",
                          organization: str = "", edition_date: str = ""):
    with sqlite3.connect(DB_PATH) as con:
        cur = con.execute(
            """UPDATE projects
               SET title = ?, author = ?, subtitle = ?, year = ?, preface = ?,
                   genre = ?, edition_note = ?, audience = ?, organization = ?, edition_date = ?
               WHERE id = ?""",
            (title.strip(), author.strip(), subtitle.strip(), year.strip(), preface.strip(),
             genre.strip(), edition_note.strip(), audience.strip(), organization.strip(),
             edition_date.strip(), project_id)
        )
        con.commit()
        if cur.rowcount == 0:
            raise ValueError("Projeto não encontrado.")



def clear_project_preface(project_id: int) -> str:
    """Remove a legacy preface and its generated note without touching other metadata."""
    with sqlite3.connect(DB_PATH) as con:
        row = con.execute(
            "SELECT edition_note FROM projects WHERE id = ?", (project_id,)
        ).fetchone()
        if not row:
            raise ValueError("Projeto não encontrado.")
        edition_note = re.sub(
            r"\s*Inclui prefácio preparado para esta edição\.?",
            "",
            row[0] or "",
            flags=re.IGNORECASE,
        )
        edition_note = re.sub(r"\s{2,}", " ", edition_note).strip()
        con.execute(
            "UPDATE projects SET preface = '', edition_note = ? WHERE id = ?",
            (edition_note, project_id),
        )
        con.commit()
        return edition_note


def save_source(project_id: int, text: str):
    with sqlite3.connect(DB_PATH) as con:
        cur = con.execute(
            "UPDATE projects SET source_text = ?, edited_text = NULL WHERE id = ?",
            (text, project_id)
        )
        con.execute("DELETE FROM project_page_layouts WHERE project_id = ?", (project_id,))
        con.execute("DELETE FROM project_page_element_edits WHERE project_id = ?", (project_id,))
        con.commit()
        if cur.rowcount == 0:
            raise ValueError("Projeto não encontrado.")


def save_project_content(project_id: int, text: str):
    """Save the editable working copy without overwriting the imported original."""
    with sqlite3.connect(DB_PATH) as con:
        cur = con.execute(
            "UPDATE projects SET edited_text = ? WHERE id = ?",
            (text, project_id),
        )
        con.execute("DELETE FROM project_page_layouts WHERE project_id = ?", (project_id,))
        con.execute("DELETE FROM project_page_element_edits WHERE project_id = ?", (project_id,))
        con.commit()
        if cur.rowcount == 0:
            raise ValueError("Projeto não encontrado.")


def get_project_content(project: dict) -> str:
    """Return the working copy when present, otherwise the untouched imported TXT."""
    edited = project.get("edited_text")
    return edited if edited is not None else project.get("source_text", "")


def get_project(project_id: int):
    with sqlite3.connect(DB_PATH) as con:
        con.row_factory = sqlite3.Row
        row = con.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
        return dict(row) if row else None



def get_project_sections(project_id: int):
    with sqlite3.connect(DB_PATH) as con:
        con.row_factory = sqlite3.Row
        rows = con.execute(
            """SELECT id, title, kind, start_offset, end_offset, confidence,
                      origin, confirmed, line_number
               FROM project_sections WHERE project_id = ?
               ORDER BY start_offset, id""",
            (project_id,),
        ).fetchall()
        return [dict(row) for row in rows]


def replace_project_sections(project_id: int, sections: list[dict]) -> list[dict]:
    """Atomically replace a project's reviewed structural map."""
    with sqlite3.connect(DB_PATH) as con:
        exists = con.execute("SELECT 1 FROM projects WHERE id = ?", (project_id,)).fetchone()
        if not exists:
            raise ValueError("Projeto não encontrado.")
        con.execute("DELETE FROM project_sections WHERE project_id = ?", (project_id,))
        con.execute("DELETE FROM project_page_layouts WHERE project_id = ?", (project_id,))
        con.execute("DELETE FROM project_page_element_edits WHERE project_id = ?", (project_id,))
        for section in sections:
            con.execute(
                """INSERT INTO project_sections
                   (project_id, title, kind, start_offset, end_offset, confidence,
                    origin, confirmed, line_number)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    project_id, section["title"], section["kind"],
                    int(section["start_offset"]), int(section["end_offset"]),
                    float(section.get("confidence", 1.0)),
                    section.get("origin", "manual"),
                    int(bool(section.get("confirmed", True))),
                    int(section.get("line_number", 0)),
                ),
            )
        con.commit()
    return get_project_sections(project_id)


def duplicate_project(project_id: int) -> int:
    """Duplicate all editorial metadata, source text, and structural map."""
    with sqlite3.connect(DB_PATH) as con:
        con.row_factory = sqlite3.Row
        row = con.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
        if not row:
            raise ValueError("Projeto não encontrado.")
        data = dict(row)
        cur = con.execute(
            """INSERT INTO projects
               (title, author, source_text, edited_text, subtitle, year, preface, genre,
                edition_note, audience, organization, edition_date)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (f"{data['title']} — cópia", data["author"], data["source_text"], data.get("edited_text"),
             data["subtitle"], data["year"], data["preface"], data["genre"],
             data["edition_note"], data["audience"], data["organization"],
             data["edition_date"])
        )
        new_id = int(cur.lastrowid)
        sections = con.execute(
            """SELECT title, kind, start_offset, end_offset, confidence,
                      origin, confirmed, line_number
               FROM project_sections WHERE project_id = ? ORDER BY start_offset""",
            (project_id,),
        ).fetchall()
        for section in sections:
            con.execute(
                """INSERT INTO project_sections
                   (project_id, title, kind, start_offset, end_offset, confidence,
                    origin, confirmed, line_number)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (new_id, *section),
            )
        existing_edits = con.execute(
            "SELECT edits_json FROM project_page_element_edits WHERE project_id = ?",
            (project_id,),
        ).fetchone()
        if existing_edits:
            con.execute(
                "INSERT INTO project_page_element_edits (project_id, edits_json) VALUES (?, ?)",
                (new_id, existing_edits[0]),
            )
        con.commit()
        return new_id


def delete_project(project_id: int) -> bool:
    with sqlite3.connect(DB_PATH) as con:
        con.execute("DELETE FROM project_sections WHERE project_id = ?", (project_id,))
        con.execute("DELETE FROM project_page_element_edits WHERE project_id = ?", (project_id,))
        con.execute("DELETE FROM project_page_layouts WHERE project_id = ?", (project_id,))
        cur = con.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        con.commit()
        return cur.rowcount > 0


def get_project_page_layout(project_id: int):
    with sqlite3.connect(DB_PATH) as con:
        row = con.execute(
            "SELECT layout_json FROM project_page_layouts WHERE project_id = ?",
            (project_id,),
        ).fetchone()
        return json.loads(row[0]) if row else None


def save_project_page_layout(project_id: int, layout: list[dict]):
    with sqlite3.connect(DB_PATH) as con:
        exists = con.execute("SELECT 1 FROM projects WHERE id = ?", (project_id,)).fetchone()
        if not exists:
            raise ValueError("Projeto não encontrado.")
        con.execute(
            """INSERT INTO project_page_layouts (project_id, layout_json, updated_at)
               VALUES (?, ?, CURRENT_TIMESTAMP)
               ON CONFLICT(project_id) DO UPDATE SET
               layout_json = excluded.layout_json, updated_at = CURRENT_TIMESTAMP""",
            (project_id, json.dumps(layout, ensure_ascii=False)),
        )
        con.commit()



def get_project_page_element_edits(project_id: int) -> list[dict]:
    with sqlite3.connect(DB_PATH) as con:
        row = con.execute(
            "SELECT edits_json FROM project_page_element_edits WHERE project_id = ?",
            (project_id,),
        ).fetchone()
        return json.loads(row[0]) if row else []


def save_project_page_element_edits(project_id: int, edits: list[dict]):
    with sqlite3.connect(DB_PATH) as con:
        exists = con.execute("SELECT 1 FROM projects WHERE id = ?", (project_id,)).fetchone()
        if not exists:
            raise ValueError("Projeto não encontrado.")
        con.execute(
            """INSERT INTO project_page_element_edits (project_id, edits_json, updated_at)
               VALUES (?, ?, CURRENT_TIMESTAMP)
               ON CONFLICT(project_id) DO UPDATE SET
               edits_json = excluded.edits_json, updated_at = CURRENT_TIMESTAMP""",
            (project_id, json.dumps(edits, ensure_ascii=False)),
        )
        con.commit()


def clear_project_page_element_edits(project_id: int):
    with sqlite3.connect(DB_PATH) as con:
        con.execute(
            "DELETE FROM project_page_element_edits WHERE project_id = ?",
            (project_id,),
        )
        con.commit()


def get_technical_sheet_defaults():
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS technical_sheet_defaults (
            id INTEGER PRIMARY KEY CHECK (id = 1), values_json TEXT NOT NULL DEFAULT '{}',
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        row = con.execute(
            "SELECT values_json FROM technical_sheet_defaults WHERE id = 1"
        ).fetchone()
    return json.loads(row[0]) if row else {}


def save_technical_sheet_defaults(values):
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS technical_sheet_defaults (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                values_json TEXT NOT NULL DEFAULT '{}',
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        con.execute("""
            INSERT INTO technical_sheet_defaults (id, values_json, updated_at)
            VALUES (1, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(id) DO UPDATE SET
                values_json = excluded.values_json,
                updated_at = CURRENT_TIMESTAMP
        """, (json.dumps(values, ensure_ascii=False),))
        con.commit()
