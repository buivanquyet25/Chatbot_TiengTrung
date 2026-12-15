# src/vectorstore.py
import os
os.environ["ANONYMIZED_TELEMETRY"] = "False"  # tắt telemetry, phải đặt trước khi import chromadb

import hashlib
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma
from config import VECTOR_DB_PATH, LLM_PROVIDER, GOOGLE_API_KEY, OPENAI_API_KEY


def get_embedding_model():
    if LLM_PROVIDER == "gemini":
        if not GOOGLE_API_KEY:
            raise ValueError("Chưa cấu hình GOOGLE_API_KEY trong file .env")
        model_name = os.getenv("GEMINI_EMBEDDING_MODEL", "models/gemini-embedding-001")
        if not model_name.startswith("models/"):
            model_name = "models/" + model_name  # thư viện yêu cầu tiền tố models/
        return GoogleGenerativeAIEmbeddings(
            model=model_name,
            google_api_key=GOOGLE_API_KEY,
        )
    elif LLM_PROVIDER == "openai":
        if not OPENAI_API_KEY:
            raise ValueError("Chưa cấu hình OPENAI_API_KEY trong file .env")
        return OpenAIEmbeddings(
            model="text-embedding-3-small",
            openai_api_key=OPENAI_API_KEY,
        )
    else:
        raise ValueError(f"LLM_PROVIDER không hợp lệ: {LLM_PROVIDER}")


def _make_ids(documents):
    """Tạo ID ổn định từ nội dung, chạy ingest nhiều lần không bị trùng."""
    unique = {}
    for doc in documents:
        key = hashlib.md5(
            (str(doc.metadata.get("source", "")) + doc.page_content).encode("utf-8")
        ).hexdigest()
        unique[key] = doc
    return list(unique.keys()), list(unique.values())


def get_vector_store(documents=None):
    """Khởi tạo hoặc tải ChromaDB từ thư mục cục bộ."""
    embeddings = get_embedding_model()

    if documents is not None:
        ids, docs = _make_ids(documents)
        vector_store = Chroma.from_documents(
            documents=docs,
            ids=ids,
            embedding=embeddings,
            persist_directory=VECTOR_DB_PATH,
        )
        print(f"✅ Đã nạp thành công {len(docs)} chunks vào ChromaDB tại: {VECTOR_DB_PATH}")
        return vector_store

    return Chroma(
        persist_directory=VECTOR_DB_PATH,
        embedding_function=embeddings,
    )


if __name__ == "__main__":
    from data_loader import load_all_documents
    from config import RAW_DATA_PATH
    try:
        docs = load_all_documents(RAW_DATA_PATH)
        db = get_vector_store(documents=docs)
        print(f"✅ Tổng số vector hiện có trong ChromaDB: {db._collection.count()}")
    except Exception as e:
        print(f"Lỗi khởi tạo VectorStore: {e}")
