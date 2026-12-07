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
                preface TEXT NOT NULL DEFAULT ''
            )
        """)
        columns = {row[1] for row in con.execute("PRAGMA table_info(projects)")}
        if "subtitle" not in columns:
            con.execute("ALTER TABLE projects ADD COLUMN subtitle TEXT NOT NULL DEFAULT ''")
        if "year" not in columns:
            con.execute("ALTER TABLE projects ADD COLUMN year TEXT NOT NULL DEFAULT ''")
        if "preface" not in columns:
            con.execute("ALTER TABLE projects ADD COLUMN preface TEXT NOT NULL DEFAULT ''")
        con.commit()


def list_projects():
    with sqlite3.connect(DB_PATH) as con:
        con.row_factory = sqlite3.Row
        rows = con.execute(
            "SELECT id, title, author, subtitle, year, preface, created_at FROM projects ORDER BY id DESC"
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
                          subtitle: str = "", year: str = "", preface: str = ""):
    with sqlite3.connect(DB_PATH) as con:
        cur = con.execute(
            """UPDATE projects
               SET title = ?, author = ?, subtitle = ?, year = ?, preface = ?
               WHERE id = ?""",
            (title.strip(), author.strip(), subtitle.strip(), year.strip(), preface.strip(), project_id)
        )
        con.commit()
        if cur.rowcount == 0:
            raise ValueError("Projeto não encontrado.")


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
