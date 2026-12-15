# scripts/reindex.py
"""Chuyển index cũ sang backup rồi nạp lại toàn bộ từ SQLite (có chờ quota)."""

import os
import shutil
import sys
import warnings

warnings.filterwarnings("ignore")
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VECTOR_DIR = os.path.join(BASE_DIR, "data", "vector_db")
BACKUP_DIR = os.path.join(BASE_DIR, "data", "vector_db_backup")

if os.path.isdir(VECTOR_DIR):
    if os.path.isdir(BACKUP_DIR):
        shutil.rmtree(BACKUP_DIR)
    shutil.move(VECTOR_DIR, BACKUP_DIR)
    print(f"[BACKUP] Da chuyen index cu sang: {BACKUP_DIR}")

from ingest_sql import main as run_ingest

if __name__ == "__main__":
    run_ingest()
