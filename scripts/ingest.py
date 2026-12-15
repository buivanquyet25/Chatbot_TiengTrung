# scripts/ingest.py
import sys
import os
import warnings

warnings.filterwarnings("ignore")
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from config import RAW_DATA_PATH
from data_loader import load_all_documents
from vectorstore import get_vector_store

def run_ingestion():
    os.makedirs(os.path.join(os.path.dirname(__file__), '..', 'data', 'vector_db'), exist_ok=True)
    print("🚀 Bắt đầu quá trình nạp dữ liệu giáo trình vào Vector Database...", flush=True)
    try:
        chunks = load_all_documents(RAW_DATA_PATH)
        lesson_chunks = sum(1 for chunk in chunks if chunk.metadata.get("document_type") == "lesson")
        print(f"📄 Đã cắt {len(chunks)} chunks, gồm {lesson_chunks} chunks từ các file bài học.", flush=True)

        db = get_vector_store(documents=chunks)
        print(f"🎉 Nạp dữ liệu thành công! Vector Database đã được lưu tại thư mục data/vector_db.", flush=True)
    except Exception as e:
        print(f"❌ Lỗi trong quá trình ingest dữ liệu: {e}", flush=True)

# Khối lệnh này BẮT BUỘC phải có ở cuối file (không lùi lề) để script chạy
if __name__ == "__main__":
    run_ingestion()
