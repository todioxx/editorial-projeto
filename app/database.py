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
            r"\\s*Inclui prefácio preparado para esta edição\\.?",
            "",
            row[0] or "",
            flags=re.IGNORECASE,
        )
        edition_note = re.sub(r"\\s{2,}", " ", edition_note).strip()
        con.execute(
            "UPDATE projects SET preface = '', edition_note = ? WHERE id = ?",
            (edition_note, project_id),
        )
        con.commit()
        return edition_note


def save_source(project_id: int, text: str):
    with sqlite3.connect(DB_PATH) as con:
        cur = con.execute(
            "UPDATE projects SET source_text = ? WHERE id = ?",
            (text, project_id)
        )
        con.commit()
        if cur.rowcount == 0:
            raise ValueError("Projeto não encontrado.")


def get_project(project_id: int):
    with sqlite3.connect(DB_PATH) as con:
        con.row_factory = sqlite3.Row
        row = con.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
        return dict(row) if row else None



def duplicate_project(project_id: int) -> int:
    """Duplicate all editorial metadata and source text into a new project."""
    with sqlite3.connect(DB_PATH) as con:
        con.row_factory = sqlite3.Row
        row = con.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
        if not row:
            raise ValueError("Projeto não encontrado.")
        data = dict(row)
        cur = con.execute(
            """INSERT INTO projects
               (title, author, source_text, subtitle, year, preface, genre,
                edition_note, audience, organization, edition_date)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (f"{data['title']} — cópia", data["author"], data["source_text"],
             data["subtitle"], data["year"], data["preface"], data["genre"],
             data["edition_note"], data["audience"], data["organization"],
             data["edition_date"])
        )
        con.commit()
        return int(cur.lastrowid)


def delete_project(project_id: int) -> bool:
    with sqlite3.connect(DB_PATH) as con:
        cur = con.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        con.commit()
        return cur.rowcount > 0
