# scripts/import_lessons_to_sql.py
"""Chuyển các file .txt hiện có vào SQLite. Chạy lại nhiều lần không bị trùng."""

import os
import re
import sys
import warnings

warnings.filterwarnings("ignore")
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from lesson_db import init_lesson_db, upsert_lesson

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LESSONS_DIR = os.path.join(BASE_DIR, "data", "lessons")
RAW_PATH = os.path.join(BASE_DIR, "data", "raw", "giao_trinh.txt")

LESSON_HEADING = re.compile(r"^##\s*BÀI\s*(\d+)\s*[:：]\s*(.+)$", re.IGNORECASE)


def read_text(path: str):
    if not os.path.isfile(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        text = f.read().strip()
    return text or None


def parse_lessons(text: str):
    """Tách các mục '## BÀI n: Tiêu đề' trong giao_trinh.txt thành từng bài."""
    lessons, no, title, buf = {}, None, "", []

    def flush():
        if no is not None and buf:
            lessons[no] = (title, "\n".join(buf).strip())

    for line in text.splitlines():
        m = LESSON_HEADING.match(line.strip())
        if m:
            flush()
            no = int(m.group(1))
            title = re.sub(r"\s*\[.*?\]\s*$", "", m.group(2)).strip()
            buf = [line.strip()]
        elif line.startswith("## ") or line.startswith("***"):
            flush()
            no, title, buf = None, "", []
        elif no is not None:
            buf.append(line)
    flush()
    return lessons


def main() -> None:
    init_lesson_db()
    count = 0

    raw = read_text(RAW_PATH)
    if raw:
        upsert_lesson("giao_trinh", 0, "Giáo trình tổng HSK 1-2", raw, "data/raw/giao_trinh.txt")
        count += 1
        print(f"[OK] giao_trinh.txt -> {len(raw)} ky tu")

        parsed = parse_lessons(raw)
        for no, (title, body) in sorted(parsed.items()):
            upsert_lesson("lesson", no, title, body, "data/raw/giao_trinh.txt")
            count += 1
        print(f"[OK] Tach {len(parsed)} bai tu giao trinh tong")

    if os.path.isdir(LESSONS_DIR):
        for name in sorted(os.listdir(LESSONS_DIR)):
            m = re.fullmatch(r"bai_?(\d+)\.txt", name, re.IGNORECASE)
            if not m:
                continue
            text = read_text(os.path.join(LESSONS_DIR, name))
            if not text:
                continue
            no = int(m.group(1))
            title = next(
                (l.strip("# ").strip() for l in text.splitlines() if l.strip()),
                f"Bài {no}",
            )
            upsert_lesson("lesson", no, title, text, f"data/lessons/{name}")
            count += 1
            print(f"[OK] {name} -> Bai {no} (ghi de ban tach tu giao trinh)")

    for kind, filename, title in [
        ("ngu_am", "ngu_am.txt", "Ngữ âm tiếng Trung"),
        ("bo_thu", "bo_thu.txt", "Bộ thủ và chữ Hán"),
    ]:
        text = read_text(os.path.join(LESSONS_DIR, filename))
        if text:
            upsert_lesson(kind, 0, title, text, f"data/lessons/{filename}")
            count += 1
            print(f"[OK] {filename} -> {kind}")

    print(f"\n[HOAN TAT] Da ghi {count} muc vao SQLite: data/app.db")


if __name__ == "__main__":
    main()
