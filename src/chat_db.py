"""Lịch sử chat, tìm kiếm và tiến độ học (SQLite). Mọi hàm đều lọc theo user_id."""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Dict, Iterator, List, Optional

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "data", "app.db")
DEFAULT_TITLE = "Cuộc trò chuyện mới"


@contextmanager
def _db() -> Iterator[sqlite3.Connection]:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def init_chat_db() -> None:
    with _db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS conversations (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL,
            title       TEXT    NOT NULL,
            created_at  TEXT    NOT NULL,
            updated_at  TEXT    NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_conv_user ON conversations(user_id, updated_at);
        CREATE TABLE IF NOT EXISTS messages (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id  INTEGER NOT NULL,
            role             TEXT    NOT NULL CHECK (role IN ('user', 'assistant')),
            content          TEXT    NOT NULL,
            sources          TEXT,
            created_at       TEXT    NOT NULL,
            FOREIGN KEY(conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_msg_conv ON messages(conversation_id, id);
        CREATE TABLE IF NOT EXISTS lesson_progress (
            user_id          INTEGER NOT NULL,
            lesson_no        INTEGER NOT NULL,
            first_opened_at  TEXT    NOT NULL,
            last_opened_at   TEXT    NOT NULL,
            PRIMARY KEY (user_id, lesson_no),
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS response_times (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id      INTEGER,
            created_at   TEXT NOT NULL,
            mode         TEXT,
            retrieval_s  REAL,
            total_s      REAL
        );
        """)


# ----------------------------------------------------------------------
# CUỘC TRÒ CHUYỆN VÀ TIN NHẮN
# ----------------------------------------------------------------------
def create_conversation(user_id: int, title: str = "") -> int:
    title = (title or "").strip().replace("\n", " ")[:60] or DEFAULT_TITLE
    now = _now()
    with _db() as conn:
        cur = conn.execute(
            "INSERT INTO conversations (user_id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
            (int(user_id), title, now, now),
        )
        return int(cur.lastrowid)


def add_message(conversation_id: int, user_id: int, role: str, content: str, sources: str = "") -> None:
    """Chỉ chủ của cuộc trò chuyện mới được thêm tin nhắn, ngược lại ném PermissionError."""
    now = _now()
    with _db() as conn:
        owned = conn.execute(
            "SELECT 1 FROM conversations WHERE id = ? AND user_id = ?",
            (int(conversation_id), int(user_id)),
        ).fetchone()
        if not owned:
            raise PermissionError("Cuộc trò chuyện không thuộc về người dùng này.")
        conn.execute(
            "INSERT INTO messages (conversation_id, role, content, sources, created_at) VALUES (?, ?, ?, ?, ?)",
            (int(conversation_id), role, content, sources or "", now),
        )
        conn.execute("UPDATE conversations SET updated_at = ? WHERE id = ?", (now, int(conversation_id)))


def list_conversations(user_id: int, limit: int = 50) -> List[Dict[str, Any]]:
    with _db() as conn:
        rows = conn.execute(
            """
            SELECT c.id, c.title, c.created_at, c.updated_at, COUNT(m.id) AS msg_count
            FROM conversations c LEFT JOIN messages m ON m.conversation_id = c.id
            WHERE c.user_id = ?
            GROUP BY c.id ORDER BY c.updated_at DESC, c.id DESC LIMIT ?
            """,
            (int(user_id), int(limit)),
        ).fetchall()
    return [dict(r) for r in rows]


def get_messages(conversation_id: int, user_id: int) -> Optional[List[Dict[str, str]]]:
    """Trả về None nếu cuộc trò chuyện không tồn tại hoặc không thuộc user_id."""
    with _db() as conn:
        owned = conn.execute(
            "SELECT 1 FROM conversations WHERE id = ? AND user_id = ?",
            (int(conversation_id), int(user_id)),
        ).fetchone()
        if not owned:
            return None
        rows = conn.execute(
            "SELECT role, content, sources FROM messages WHERE conversation_id = ? ORDER BY id",
            (int(conversation_id),),
        ).fetchall()
    return [{"role": r["role"], "content": r["content"], "sources": r["sources"] or ""} for r in rows]


def rename_conversation(conversation_id: int, user_id: int, title: str) -> bool:
    title = (title or "").strip().replace("\n", " ")[:60]
    if not title:
        return False
    with _db() as conn:
        cur = conn.execute(
            "UPDATE conversations SET title = ? WHERE id = ? AND user_id = ?",
            (title, int(conversation_id), int(user_id)),
        )
        return cur.rowcount > 0


def delete_conversation(conversation_id: int, user_id: int) -> bool:
    with _db() as conn:
        cur = conn.execute(
            "DELETE FROM conversations WHERE id = ? AND user_id = ?",
            (int(conversation_id), int(user_id)),
        )
        return cur.rowcount > 0


def search_messages(user_id: int, keyword: str, limit: int = 50) -> List[Dict[str, Any]]:
    """Tìm từ khóa (không phân biệt hoa thường, đúng với tiếng Việt và chữ Hán)
    chỉ trong tin nhắn của user_id. So khớp bằng casefold trong Python."""
    kw = (keyword or "").strip().casefold()
    if not kw:
        return []
    with _db() as conn:
        rows = conn.execute(
            """
            SELECT c.id AS conversation_id, c.title AS conversation_title,
                   m.role, m.content, m.created_at
            FROM messages m JOIN conversations c ON c.id = m.conversation_id
            WHERE c.user_id = ? ORDER BY m.id DESC
            """,
            (int(user_id),),
        ).fetchall()
    out: List[Dict[str, Any]] = []
    for r in rows:
        text = r["content"]
        pos = text.casefold().find(kw)
        if pos < 0:
            continue
        start = max(0, pos - 60)
        end = min(len(text), pos + len(kw) + 60)
        snippet = ("…" if start > 0 else "") + text[start:end].replace("\n", " ") + ("…" if end < len(text) else "")
        out.append({
            "conversation_id": r["conversation_id"],
            "conversation_title": r["conversation_title"],
            "role": r["role"],
            "snippet": snippet,
            "created_at": r["created_at"],
        })
        if len(out) >= limit:
            break
    return out


# ----------------------------------------------------------------------
# TIẾN ĐỘ HỌC
# ----------------------------------------------------------------------
def mark_lesson_opened(user_id: int, lesson_no: int) -> None:
    """Ghi nhận người dùng đã mở/bắt đầu học bài. Gọi nhiều lần không đổi first_opened_at."""
    now = _now()
    with _db() as conn:
        conn.execute(
            """
            INSERT INTO lesson_progress (user_id, lesson_no, first_opened_at, last_opened_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id, lesson_no) DO UPDATE SET last_opened_at = excluded.last_opened_at
            """,
            (int(user_id), int(lesson_no), now, now),
        )


def get_progress(user_id: int, available_lessons: List[int]) -> Dict[str, Any]:
    """Tiến độ = số bài (trong danh sách bài hiện có) mà người dùng đã mở / tổng số bài hiện có."""
    available = set(int(n) for n in available_lessons)
    with _db() as conn:
        rows = conn.execute(
            "SELECT lesson_no, first_opened_at, last_opened_at FROM lesson_progress "
            "WHERE user_id = ? ORDER BY lesson_no",
            (int(user_id),),
        ).fetchall()
        n_conv = conn.execute(
            "SELECT COUNT(*) FROM conversations WHERE user_id = ?", (int(user_id),)
        ).fetchone()[0]
        n_msg = conn.execute(
            "SELECT COUNT(*) FROM messages m JOIN conversations c ON c.id = m.conversation_id "
            "WHERE c.user_id = ? AND m.role = 'user'",
            (int(user_id),),
        ).fetchone()[0]
    opened = [dict(r) for r in rows if r["lesson_no"] in available]
    total = len(available)
    percent = round(100 * len(opened) / total) if total else 0
    not_opened = sorted(available - {o["lesson_no"] for o in opened})
    return {
        "total_lessons": total,
        "opened": opened,
        "not_opened": not_opened,
        "percent": percent,
        "conversations": n_conv,
        "user_messages": n_msg,
    }


# ----------------------------------------------------------------------
# THỜI GIAN PHẢN HỒI
# ----------------------------------------------------------------------
def log_response_time(user_id: Optional[int], mode: str, retrieval_s: float, total_s: float) -> None:
    with _db() as conn:
        conn.execute(
            "INSERT INTO response_times (user_id, created_at, mode, retrieval_s, total_s) VALUES (?, ?, ?, ?, ?)",
            (user_id, _now(), mode, float(retrieval_s), float(total_s)),
        )


def get_response_time_stats() -> Optional[Dict[str, Any]]:
    with _db() as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS n, AVG(total_s) AS avg_total, MIN(total_s) AS min_total, "
            "MAX(total_s) AS max_total, AVG(retrieval_s) AS avg_retrieval FROM response_times"
        ).fetchone()
    if not row or row["n"] == 0:
        return None
    return dict(row)