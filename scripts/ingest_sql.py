# scripts/ingest_sql.py
"""Nạp dữ liệu từ SQLite vào Chroma theo từng lô nhỏ, có chờ khi bị giới hạn
quota (429) và có thể chạy tiếp nếu lần trước bị dừng giữa đường."""

import os
import re
import sys
import time
import warnings

warnings.filterwarnings("ignore")
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from langchain_chroma import Chroma

from config import VECTOR_DB_PATH
from data_loader import load_all_documents
from vectorstore import _make_ids, get_embedding_model

BATCH_SIZE = 20          # số chunk mỗi lô
SLEEP_BETWEEN = 20       # giây chờ giữa hai lô (free tier: 30.000 token/phút)
MAX_RETRY = 8


def _existing_ids(store) -> set:
    try:
        return set(store.get(include=[]).get("ids", []))
    except Exception:
        return set()


def _wait_seconds(exc: Exception, attempt: int) -> float:
    msg = str(exc)
    m = re.search(r"retry in ([\d.]+)s", msg)
    if not m:
        m = re.search(r"seconds:\s*(\d+)", msg)
    if m:
        return min(float(m.group(1)) + 3, 120)
    return min(SLEEP_BETWEEN * attempt, 120)


def main() -> None:
    print("Dang doc du lieu tu SQLite...")
    docs = load_all_documents()
    ids, docs = _make_ids(docs)
    print(f"Tong so chunk: {len(docs)}")

    embeddings = get_embedding_model()
    store = Chroma(persist_directory=VECTOR_DB_PATH, embedding_function=embeddings)

    done = _existing_ids(store)
    todo = [(i, d) for i, d in zip(ids, docs) if i not in done]
    print(f"Da co san: {len(done)} | Can nap them: {len(todo)}")

    total = len(todo)
    for start in range(0, total, BATCH_SIZE):
        batch = todo[start:start + BATCH_SIZE]

        for attempt in range(1, MAX_RETRY + 1):
            done = _existing_ids(store)
            pending = [(i, d) for i, d in batch if i not in done]
            if not pending:
                break
            try:
                store.add_documents(
                    documents=[d for _, d in pending],
                    ids=[i for i, _ in pending],
                )
                break
            except Exception as exc:
                msg = str(exc).replace("\n", " ")
                transient = any(
                    k in msg.lower()
                    for k in ("429", "quota", "rate limit", "deadline", "unavailable", "timeout", "503")
                )
                if not transient:
                    print(f"  [loi] {msg[:300]}")
                    print("  -> Loi khong phai do quota, dung lai de kiem tra code.")
                    return
                wait = _wait_seconds(exc, attempt)
                print(f"  [loi lan {attempt}] {msg[:140]}")
                if attempt == MAX_RETRY:
                    print("  -> That bai, dung lai. Chay lai script de tiep tuc.")
                    return
                print(f"  -> Cho {wait:.0f}s roi thu lai...")
                time.sleep(wait)

        print(f"  +{len(batch)} chunk  ({min(start + BATCH_SIZE, total)}/{total})")
        if start + BATCH_SIZE < total:
            time.sleep(SLEEP_BETWEEN)

    print(f"\n[HOAN TAT] Tong vector trong ChromaDB: {store._collection.count()}")


if __name__ == "__main__":
    main()
