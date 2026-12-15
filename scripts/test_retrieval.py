# scripts/test_retrieval.py
import os, sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from vectorstore import get_vector_store

db = get_vector_store()
print("Số vector trong DB:", db._collection.count())

questions = [
    "Thanh 3 biến điệu như thế nào khi hai thanh 3 đi liền nhau?",
    "zh và ch khác nhau thế nào?",
    "Bộ thủ 水 nghĩa là gì?",
    "Bài 7 học về chủ đề gì?",
]
for q in questions:
    print("\n❓", q)
    for doc in db.similarity_search(q, k=2):
        print("  →", doc.page_content[:120].replace("\n", " "), "...")