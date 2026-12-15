# src/lesson_db.py
"""Truy cập SQLite cho nội dung bài học. SQL là nguồn dữ liệu duy nhất."""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Dict, Iterator, List, Optional

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "data", "app.db")

_SCHEMA_CORE = """
CREATE TABLE IF NOT EXISTS lessons (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    kind        TEXT    NOT NULL DEFAULT 'lesson',
    lesson_no   INTEGER NOT NULL DEFAULT 0,
    title       TEXT    NOT NULL DEFAULT '',
    content     TEXT    NOT NULL,
    source      TEXT,
    updated_at  TEXT    NOT NULL,
    UNIQUE (kind, lesson_no)
);
CREATE INDEX IF NOT EXISTS idx_lessons_kind ON lessons(kind, lesson_no);
"""

_SCHEMA_FTS = """
CREATE VIRTUAL TABLE IF NOT EXISTS lessons_fts USING fts5(
    title, content,
    content='lessons', content_rowid='id',
    tokenize="unicode61 remove_diacritics 2"
);
CREATE TRIGGER IF NOT EXISTS lessons_ai AFTER INSERT ON lessons BEGIN
    INSERT INTO lessons_fts(rowid, title, content) VALUES (new.id, new.title, new.content);
END;
CREATE TRIGGER IF NOT EXISTS lessons_ad AFTER DELETE ON lessons BEGIN
    INSERT INTO lessons_fts(lessons_fts, rowid, title, content)
    VALUES ('delete', old.id, old.title, old.content);
END;
CREATE TRIGGER IF NOT EXISTS lessons_au AFTER UPDATE ON lessons BEGIN
    INSERT INTO lessons_fts(lessons_fts, rowid, title, content)
    VALUES ('delete', old.id, old.title, old.content);
    INSERT INTO lessons_fts(rowid, title, content) VALUES (new.id, new.title, new.content);
END;
"""


@contextmanager
def _db() -> Iterator[sqlite3.Connection]:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_lesson_db() -> None:
    with _db() as conn:
        conn.executescript(_SCHEMA_CORE)
        try:
            conn.executescript(_SCHEMA_FTS)
        except sqlite3.OperationalError as exc:
            print(f"[CANH BAO] Khong tao duoc FTS5 ({exc}) - se dung LIKE de tim kiem.")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def upsert_lesson(kind: str, lesson_no: int, title: str, content: str, source: str = "") -> None:
    with _db() as conn:
        conn.execute(
            """
            INSERT INTO lessons (kind, lesson_no, title, content, source, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(kind, lesson_no) DO UPDATE SET
                title = excluded.title,
                content = excluded.content,
                source = excluded.source,
                updated_at = excluded.updated_at
            """,
            (kind, int(lesson_no), title, content, source, _now()),
        )


def get_lesson_row(lesson_no: int) -> Optional[Dict[str, Any]]:
    with _db() as conn:
        row = conn.execute(
            "SELECT * FROM lessons WHERE kind = 'lesson' AND lesson_no = ?",
            (int(lesson_no),),
        ).fetchone()
    return dict(row) if row else None


def get_material(kind: str) -> Optional[str]:
    with _db() as conn:
        row = conn.execute(
            "SELECT content FROM lessons WHERE kind = ? AND lesson_no = 0", (kind,)
        ).fetchone()
    return row["content"] if row else None


def list_lessons() -> List[Dict[str, Any]]:
    with _db() as conn:
        rows = conn.execute(
            "SELECT lesson_no, title, length(content) AS chars, source, updated_at "
            "FROM lessons WHERE kind = 'lesson' AND trim(content) <> '' ORDER BY lesson_no"
        ).fetchall()
    return [dict(r) for r in rows]


def get_all_documents() -> List[Dict[str, Any]]:
    with _db() as conn:
        rows = conn.execute(
            "SELECT kind, lesson_no, title, content FROM lessons "
            "WHERE trim(content) <> '' ORDER BY kind, lesson_no"
        ).fetchall()
    return [dict(r) for r in rows]


def search_lessons(query: str, limit: int = 10) -> List[Dict[str, Any]]:
    """Tìm từ khoá, không phân biệt dấu tiếng Việt (FTS5), fallback LIKE."""
    q = (query or "").strip()
    if not q:
        return []
    safe = " ".join(f'"{w}"' for w in q.split())
    with _db() as conn:
        try:
            rows = conn.execute(
                """
                SELECT l.lesson_no, l.title, l.kind,
                       snippet(lessons_fts, 1, '<b>', '</b>', ' ... ', 20) AS snippet
                FROM lessons_fts
                JOIN lessons l ON l.id = lessons_fts.rowid
                WHERE lessons_fts MATCH ?
                ORDER BY rank LIMIT ?
                """,
                (safe, limit),
            ).fetchall()
        except sqlite3.OperationalError:
            rows = conn.execute(
                "SELECT lesson_no, title, kind, substr(content, 1, 200) AS snippet "
                "FROM lessons WHERE content LIKE ? ORDER BY lesson_no LIMIT ?",
                (f"%{q}%", limit),
            ).fetchall()
    return [dict(r) for r in rows]


def get_data_version() -> str:
    """Dùng để biết dữ liệu đã đổi (cần reindex) hay chưa."""
    with _db() as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS n, COALESCE(MAX(updated_at), '') AS t FROM lessons"
        ).fetchone()
    return f"{row['n']}-{row['t']}"
