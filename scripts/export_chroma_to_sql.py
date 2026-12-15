# scripts/export_chroma_to_sql.py
"""Khôi phục bảng `lessons` trong SQLite từ các chunk còn lưu trong ChromaDB.

Chỉ ĐỌC ChromaDB (không gọi API, không tốn quota, không sửa vector_db).
Mặc định chạy chế độ xem thử (dry-run). Thêm --write để ghi vào SQLite.
"""
import os
import sys
import argparse
import warnings

warnings.filterwarnings("ignore")
os.environ["ANONYMIZED_TELEMETRY"] = "False"
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(BASE_DIR, "src"))

import chromadb

VECTOR_DB_PATH = os.path.join(BASE_DIR, "data", "vector_db")
MAX_OVERLAP = 400


def merge_chunks(texts):
    if not texts:
        return "", 0
    out = texts[0]
    no_overlap = 0
    for nxt in texts[1:]:
        best = 0
        limit = min(MAX_OVERLAP, len(out), len(nxt))
        for k in range(limit, 9, -1):
            if out.endswith(nxt[:k]):
                best = k
                break
        if best == 0:
            no_overlap += 1
            out = out.rstrip() + "\n\n" + nxt
        else:
            out += nxt[best:]
    return out.strip(), no_overlap


def split_lesson_file(lesson_file):
    kind, _, no = lesson_file.rpartition("_")
    return kind, int(no)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="Ghi vào SQLite (mặc định chỉ xem thử)")
    args = ap.parse_args()

    client = chromadb.PersistentClient(VECTOR_DB_PATH)
    cols = client.list_collections()
    if not cols:
        print("Không có collection nào trong ChromaDB.")
        return
    col = client.get_collection(cols[0].name)
    data = col.get(include=["documents", "metadatas"])
    print(f"Collection '{cols[0].name}': {len(data['documents'])} chunk\n")

    groups = {}
    for doc, meta in zip(data["documents"], data["metadatas"]):
        lf = meta.get("lesson_file")
        if not lf:
            continue
        groups.setdefault(lf, {"title": meta.get("title", ""), "chunks": []})
        groups[lf]["chunks"].append((meta.get("chunk_index", 0), doc))

    results = []
    print(f"{'lesson_file':<16}{'so_chunk':>9}{'lien_tuc':>10}{'noi_k_chong':>13}{'so_ky_tu':>10}  title")
    for lf in sorted(groups, key=lambda x: (split_lesson_file(x)[0], split_lesson_file(x)[1])):
        g = groups[lf]
        chunks = sorted(g["chunks"], key=lambda c: c[0])
        idxs = [c[0] for c in chunks]
        contiguous = idxs == list(range(len(idxs)))
        text, no_ov = merge_chunks([c[1] for c in chunks])
        kind, no = split_lesson_file(lf)
        results.append((kind, no, g["title"], text, f"khoi phuc tu ChromaDB ({lf})"))
        print(f"{lf:<16}{len(chunks):>9}{str(contiguous):>10}{no_ov:>13}{len(text):>10}  {g['title']}")

    print("\nlien_tuc = False: thieu chunk o giua (bai co the bi khuyet doan).")
    print("noi_k_chong > 0: co cho noi khong tim thay phan chong lan (co the trung hoac thieu chu).")

    if not args.write:
        print("\n[DRY-RUN] Chua ghi gi. Chay lai voi --write de ghi vao data/app.db")
        return

    from lesson_db import init_lesson_db, upsert_lesson
    init_lesson_db()
    for kind, no, title, text, source in results:
        if text.strip():
            upsert_lesson(kind, no, title, text, source)
    print(f"\n[HOAN TAT] Da ghi {len(results)} muc vao bang lessons (data/app.db)")


if __name__ == "__main__":
    main()