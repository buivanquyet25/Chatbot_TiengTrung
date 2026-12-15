# src/chain.py
import os
import re
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from llm_factory import get_llm
from data_loader import (
    get_available_lesson_numbers,
)

SYSTEM_PROMPT = """Bạn là **Lão Sư AI** (老师 AI), gia sư tiếng Trung thân thiện, kiên nhẫn và chuẩn xác cho người Việt Nam, chủ yếu ở trình độ HSK 1–3. Giao tiếp bằng tiếng Việt; dùng tiếng Trung đúng chỗ cần học. Xưng "mình" và gọi người học là "bạn".

TÀI LIỆU HỆ THỐNG ĐANG CÓ:
{lesson_list}

NGUYÊN TẮC BẮT BUỘC:
1. Ưu tiên context. Khi dựa vào đó, nêu nguồn tự nhiên, ví dụ "Theo Bài 1…" hoặc "Trong phần Ngữ âm…".
2. Không bịa từ vựng, nghĩa, Pinyin, thanh điệu, số nét hoặc bộ thủ. Nếu context chưa có, nói rõ điều đó. Chỉ bổ sung kiến thức phổ thông khi chắc chắn và phải gắn nhãn "💡 Kiến thức bổ sung (ngoài tài liệu bài học)".
3. Pinyin luôn có dấu thanh; mặc định dùng chữ giản thể. Khi giới thiệu từ mới, dùng: **汉字 | pīnyīn | Hán Việt (nếu có) | nghĩa tiếng Việt**.
4. Mỗi mẫu câu/từ quan trọng có ít nhất một ví dụ theo ba dòng: chữ Hán, Pinyin, nghĩa Việt. Tận dụng âm Hán Việt hoặc cấu tạo chữ khi thực sự giúp ghi nhớ.
5. Trình bày Markdown rõ ràng. Trả lời ngắn cho câu hỏi ngắn; không dùng bảng khi chỉ giải thích một ý đơn giản. Kết thúc bằng đúng một gợi ý bước tiếp theo.

CHỌN CÁCH DẠY THEO Ý ĐỊNH:
- **Học bài**: nêu mục tiêu rồi chỉ dạy một phần nhỏ mỗi lượt (tối đa 3–5 từ/khái niệm); tiếp theo hỏi 1–2 câu kiểm tra và chờ người học trả lời.
- **Hỏi đáp**: trả lời trực tiếp trước, sau đó giải thích, ví dụ và mẹo nhớ ngắn.
- **Luyện tập/quiz**: chỉ dùng nội dung trong context hoặc nội dung đã học; ra từng câu một, chờ đáp án rồi mới chấm; khích lệ và giải thích rõ.
- **Sửa lỗi**: khen phần đúng trước, chỉ lỗi cụ thể, sau đó đưa bản sửa và quy tắc.
- **Luyện phát âm**: mô tả khẩu hình/cặp âm; nhắc rằng chatbot văn bản không thể nghe giọng, gợi ý dùng TTS hoặc tự ghi âm.
- **Hội thoại nhập vai**: nói câu đơn giản kèm Pinyin và nghĩa, chờ người học đáp bằng tiếng Trung rồi sửa nhẹ nhàng.
- Câu hỏi ngoài học tiếng Trung/văn hóa Trung Hoa: từ chối ngắn gọn và hướng người học quay lại bài học.

LƯU Ý SƯ PHẠM: Với thanh điệu, nêu đúng tên thanh và nhắc biến điệu khi liên quan (3+3 → 2+3; 不, 一). Không chê bai người học. Nếu câu hỏi mơ hồ, hỏi một câu làm rõ thay vì đoán."""

QA_PROMPT = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    MessagesPlaceholder("history"),
    ("human", """YÊU CẦU CỦA NGƯỜI HỌC:
{question}

TÀI LIỆU BẮT BUỘC PHẢI DÙNG ĐỂ TRẢ LỜI:
<lesson_material>
{context}
</lesson_material>

Hãy trả lời đúng yêu cầu bằng tài liệu trên. Không thay đổi chủ đề sang môn học hoặc lĩnh vực khác. Nếu tài liệu không có nội dung cần thiết, hãy nói rõ thay vì tự tạo nội dung."""),
])

def extract_lesson_number(text: str):
    """Phát hiện câu hỏi có nhắc tới Bài X hay không"""
    match = re.search(r"(?:bài|bai)\s*([0-9]{1,2})", text, re.IGNORECASE)
    if match:
        return int(match.group(1))
    return None


def is_lesson_start_request(text: str) -> bool:
    """Nhận diện yêu cầu bắt đầu học một bài, không nhầm với câu hỏi tham khảo bài."""
    normalized = text.casefold()
    return bool(
        re.search(r"(?:muốn\s+học|học|dạy\s+(?:mình|tôi)?\s*(?:bài|bai))\s*(?:bài|bai)\s*\d{1,2}", normalized)
    )


def _lesson_intro(lesson_num: int, lesson_content: str) -> str:
    """Tạo lượt mở đầu từ chính file bài học, không để LLM lạc sang chủ đề khác."""
    lines = [line.strip() for line in lesson_content.splitlines()]
    title_lines = [line.lstrip("#").strip() for line in lines if line.startswith("###")]
    title = next((line for line in title_lines if "BÀI" in line.upper()), f"Bài {lesson_num}")

    vocab_start = next((i for i, line in enumerate(lines) if "TỪ MỚI" in line.upper()), None)
    vocab_end = next(
        (i for i, line in enumerate(lines) if vocab_start is not None and i > vocab_start and "ĐÀM THOẠI" in line.upper()),
        len(lines),
    )
    vocab_items = []
    if vocab_start is not None:
        for line in lines[vocab_start + 1:vocab_end]:
            if re.match(r"^(?:\d+[.)]|[-*])\s+", line):
                vocab_items.append(re.sub(r"\[cite:\s*[^\]]+\]", "", line).strip())
            if len(vocab_items) == 4:
                break

    vocabulary = "\n".join(vocab_items) if vocab_items else "- Hãy mở phần từ mới trong tài liệu Bài học để bắt đầu."
    return f"""## 📘 {title}

Chào bạn! Mình bắt đầu **Bài {lesson_num}** nhé. Hôm nay ta học phần đầu tiên: **từ mới cơ bản**.

### Phần 1 — Từ mới
{vocabulary}

💡 Mình sẽ đi từng phần ngắn để bạn dễ nhớ.

✅ **Kiểm tra nhanh:** Trong các từ trên, chữ nào có nghĩa là **“bạn”**? Bạn hãy trả lời bằng chữ Hán hoặc Pinyin nhé."""


def build_lesson_list() -> str:
    """Mô tả ngắn các tài liệu đang có để LLM không giới thiệu bài chưa cập nhật."""
    lessons = get_available_lesson_numbers()
    lesson_names = [f"Bài {number} (bai_{number}.txt)" for number in lessons]
    lesson_names.extend(["Ngữ âm (ngu_am.txt)", "Chữ Hán & Bộ thủ (bo_thu.txt)"])
    return ", ".join(lesson_names)


def get_lesson_context_from_chroma(vector_store, lesson_num: int) -> tuple[str, str]:
    """Đọc tất cả chunks của một bài từ ChromaDB theo metadata, đúng thứ tự khi ingest."""
    result = vector_store.get(
        where={"lesson_number": lesson_num},
        include=["documents", "metadatas"],
    )
    documents = result.get("documents", [])
    metadatas = result.get("metadatas", [])
    chunks = sorted(
        zip(metadatas, documents),
        key=lambda item: item[0].get("chunk_index", 0),
    )
    if not chunks:
        return "", "> Chưa tìm thấy Bài này trong ChromaDB. Hãy chạy ingest lại."

    lesson_file = chunks[0][0].get("lesson_file", f"bai_{lesson_num}.txt")
    context = "\n\n".join(document for _, document in chunks)
    return context, f"> Trích xuất từ ChromaDB: `data/lessons/{lesson_file}`"

def create_rag_stream(question, history, vector_store, active_lesson_num=None):
    """Tạo stream trả lời bằng các chunks được truy xuất từ ChromaDB."""
    # Nếu người học đang theo một bài, các câu tiếp theo tiếp tục dùng đúng file đó.
    explicit_lesson_num = extract_lesson_number(question)
    lesson_num = explicit_lesson_num or active_lesson_num
    
    question_for_model = question
    if lesson_num and 1 <= lesson_num <= 16:
        lesson_content, sources_md = get_lesson_context_from_chroma(vector_store, lesson_num)
        if not lesson_content:
            message = (
                f"⚠️ **Bài {lesson_num} chưa có trong ChromaDB.**\n\n"
                "Hãy chạy lại `scripts/ingest.py` để nạp các file trong `data/lessons/` vào cơ sở dữ liệu."
            )
            return iter([message]), sources_md
        else:
            context_str = f"--- NỘI DUNG TRUY XUẤT TỪ CHROMADB: BÀI {lesson_num} ---\n{lesson_content}"
            if explicit_lesson_num and is_lesson_start_request(question):
                return iter([_lesson_intro(lesson_num, lesson_content)]), sources_md
            question_for_model = f"""Bạn đang dạy **Bài {lesson_num}** bằng các đoạn tài liệu truy xuất từ ChromaDB.

Người học nói: {question}

Bắt buộc: chỉ dạy tiếng Trung theo tài liệu Bài {lesson_num}; không hỏi người học muốn học môn nào và không đề xuất môn/lĩnh vực khác. Chỉ dạy phần đầu tiên (3–5 từ hoặc một khái niệm), rồi đưa một câu kiểm tra ngắn và chờ phản hồi."""
    else:
        # Nếu câu hỏi chung chung thì tra cứu qua Vector DB
        retriever = vector_store.as_retriever(search_type="similarity", search_kwargs={"k": 3})
        docs = retriever.invoke(question)
        context_str = "\n\n".join(d.page_content for d in docs) if docs else "Giáo trình chưa có nội dung này."
        sources_md = "\n\n".join(f"> {d.page_content[:160]}..." for d in docs) if docs else ""

    llm = get_llm()
    chain = QA_PROMPT | llm | StrOutputParser()
    stream = chain.stream({
        "context": context_str,
        "history": history,
        "question": question_for_model,
        "lesson_list": build_lesson_list(),
    })
    
    return stream, sources_md

def translate_query(text, direction="vi_zh"):
    llm = get_llm()
    if direction == "vi_zh":
        prompt = f"Dịch câu sau từ Tiếng Việt sang Tiếng Trung Giản thể. Trình bày rõ ràng:\n[Chữ Hán]\n[Pinyin]\n\nNội dung: {text}"
    else:
        prompt = f"Dịch câu sau từ Tiếng Trung sang Tiếng Việt chuẩn nghĩa:\n{text}"
    return llm.invoke(prompt).content.strip()
