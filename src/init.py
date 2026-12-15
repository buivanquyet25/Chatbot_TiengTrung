# src/__init__.py
"""
Package nguồn của chatbot học tiếng Trung.

Các module:
- config.py       : đọc cấu hình từ .env
- data_loader.py  : đọc và cắt giáo trình thành chunks
- vectorstore.py  : embeddings và ChromaDB
- llm_factory.py  : khởi tạo LLM (Gemini/OpenAI)
- chain.py        : RAG chain
"""

__version__ = "0.1.0"