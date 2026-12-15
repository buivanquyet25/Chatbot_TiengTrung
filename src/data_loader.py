# src/data_loader.py
"""Đọc nội dung bài học từ SQLite (thay cho file .txt). API giữ nguyên như cũ."""

from __future__ import annotations

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from lesson_db import get_all_documents, get_lesson_row, get_material, list_lessons

CHUNK_SIZE = 900
CHUNK_OVERLAP = 150
MAX_LESSON = 16


def _split_text(text: str, metadata: dict) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n## ", "\n### ", "\n\n", "\n", " ", ""],
    )
    chunks = splitter.split_documents([Document(page_content=text, metadata=metadata)])
    for i, chunk in enumerate(chunks):
        chunk.metadata["chunk_index"] = i
    return chunks


def load_all_documents(raw_data_path: str | None = None) -> list[Document]:
    """Nạp toàn bộ nội dung trong SQL để lập chỉ mục RAG.

    Tham số raw_data_path giữ lại cho tương thích với scripts/ingest.py, không dùng.
    """
    documents: list[Document] = []
    for row in get_all_documents():
        is_lesson = row["kind"] == "lesson"
        # Chroma chỉ nhận metadata kiểu str/int/float/bool -> không đưa None vào
        meta = {
            "document_type": "lesson" if is_lesson else "curriculum",
            "source": f"sql:{row['kind']}:{row['lesson_no']}",
            "lesson_file": f"{row['kind']}_{row['lesson_no']}",
            "title": row["title"],
        }
        if is_lesson:
            meta["lesson_number"] = int(row["lesson_no"])
        documents.extend(_split_text(row["content"], meta))
    return documents


def get_available_lesson_numbers(max_lesson: int = MAX_LESSON) -> list[int]:
    return [row["lesson_no"] for row in list_lessons() if 0 < row["lesson_no"] <= max_lesson]


def get_lesson_content(lesson_num: int) -> str:
    row = get_lesson_row(lesson_num)
    if not row:
        return (
            f"⚠️ Bài {lesson_num} chưa có trong cơ sở dữ liệu.\n\n"
            "👉 Chạy `python scripts/import_lessons_to_sql.py` hoặc thêm bài mới trong trang quản trị."
        )
    return row["content"]


def get_phonetics_content() -> str:
    return get_material("ngu_am") or (
        "### 🔤 NGỮ ÂM TIẾNG TRUNG\n\n(Chưa có dữ liệu — hãy chạy script import.)"
    )


def get_radicals_content() -> str:
    return get_material("bo_thu") or (
        "### ✍️ CHỮ HÁN & BỘ THỦ\n\n(Chưa có dữ liệu — hãy chạy script import.)"
    )


def get_lesson_file_path(lesson_num: int) -> str:
    """Giữ lại để app.py cũ không lỗi import. Không còn đọc file."""
    return f"sqlite://lessons/lesson/{lesson_num}"
