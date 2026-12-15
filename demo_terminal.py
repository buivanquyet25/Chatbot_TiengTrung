
import os
import sys

os.environ["ANONYMIZED_TELEMETRY"] = "False"
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

# Tránh lỗi hiển thị tiếng Việt / chữ Hán trên terminal Windows
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stdin.reconfigure(encoding="utf-8")
except Exception:
    pass

from langchain_core.messages import AIMessage, HumanMessage

from vectorstore import get_vector_store
from chain import (
    create_rag_stream,
    extract_lesson_number,
    is_lesson_start_request,
    translate_query,
)
from data_loader import (
    get_phonetics_content,
    get_radicals_content,
    get_lesson_content,
    get_available_lesson_numbers,
)

HELP_TEXT = """
Lệnh hỗ trợ:
  /ds                 Xem danh sách bài học có sẵn
  /bai <số>           Xem nội dung gốc của một bài (vd: /bai 1)
  /nguam              Xem tài liệu Ngữ âm
  /bothu              Xem tài liệu Chữ Hán & Bộ thủ
  /dich <nội dung>    Dịch Việt -> Trung   (vd: /dich xin chào)
  /dichvi <nội dung>  Dịch Trung -> Việt   (vd: /dichvi 你好)
  /nguon              Bật/tắt hiển thị nguồn tài liệu
  /moi                Bắt đầu cuộc trò chuyện mới
  /help               Xem lại bảng lệnh này
  /exit               Thoát

Chat bình thường: cứ gõ câu hỏi, ví dụ
  Tôi muốn học Bài 1
  Giải thích ngữ pháp bài 1
  Hãy cho tôi bài kiểm tra nhanh
"""


def to_lc_history(messages):
    """Chuyển lịch sử sang định dạng LangChain (giữ 12 tin gần nhất như app.py)."""
    out = []
    for m in messages[-12:]:
        if m["role"] == "user":
            out.append(HumanMessage(content=m["content"]))
        else:
            out.append(AIMessage(content=m["content"]))
    return out


def handle_command(cmd, state):
    """Xử lý lệnh bắt đầu bằng '/'. Trả về False nếu cần thoát."""
    parts = cmd.strip().split(maxsplit=1)
    name = parts[0].lower()
    arg = parts[1].strip() if len(parts) > 1 else ""

    if name in ("/exit", "/quit", "/thoat"):
        return False

    if name == "/help":
        print(HELP_TEXT)

    elif name == "/ds":
        nums = get_available_lesson_numbers()
        print("Bài học có sẵn:", ", ".join(f"Bài {n}" for n in nums) or "(chưa có)")

    elif name == "/bai":
        if not arg.isdigit():
            print("Dùng: /bai <số>   ví dụ: /bai 1")
        else:
            print(get_lesson_content(int(arg)))

    elif name == "/nguam":
        print(get_phonetics_content())

    elif name == "/bothu":
        print(get_radicals_content())

    elif name in ("/dich", "/dichvi"):
        if not arg:
            print(f"Dùng: {name} <nội dung cần dịch>")
        else:
            direction = "vi_zh" if name == "/dich" else "zh_vi"
            try:
                print("\n" + translate_query(arg, direction))
            except Exception as e:
                print(f"Lỗi dịch: {e}")

    elif name == "/nguon":
        state["show_sources"] = not state["show_sources"]
        print("Hiển thị nguồn:", "BẬT" if state["show_sources"] else "TẮT")

    elif name == "/moi":
        state["messages"] = []
        state["active_lesson_num"] = None
        print("Đã bắt đầu cuộc trò chuyện mới.")

    else:
        print("Lệnh không hợp lệ. Gõ /help để xem danh sách lệnh.")

    return True


def chat_turn(question, db, state):
    """Một lượt chat: gọi RAG, in stream từng chunk, lưu lịch sử."""
    history = to_lc_history(state["messages"])

    # Giống app.py: nếu là yêu cầu "học Bài X" thì ghi nhớ bài đang học
    requested = extract_lesson_number(question)
    if requested and is_lesson_start_request(question):
        state["active_lesson_num"] = requested

    state["messages"].append({"role": "user", "content": question})

    stream, sources_md = create_rag_stream(
        question,
        history,
        db,
        active_lesson_num=state["active_lesson_num"],
    )

    print("\nLão Sư AI: ", end="", flush=True)
    answer = ""
    for chunk in stream:
        print(chunk, end="", flush=True)
        answer += chunk
    print()

    if state["show_sources"] and sources_md:
        print("\n--- Nguồn tài liệu ---")
        print(sources_md.replace("> ", ""))

    state["messages"].append({"role": "assistant", "content": answer})


def main():
    print("=" * 60)
    print("  师  LÃO SƯ AI - Gia sư tiếng Trung (demo terminal)")
    print("=" * 60)
    print("Đang khởi động dữ liệu bài học...")

    try:
        db = get_vector_store()
    except Exception as e:
        print(f"Lỗi khởi tạo vector store: {e}")
        print("Kiểm tra file .env (API key) và thư mục data/vector_db.")
        return

    print(HELP_TEXT)

    state = {"messages": [], "active_lesson_num": None, "show_sources": False}

    while True:
        try:
            user_text = input("\nBạn: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nTạm biệt! 再见!")
            break

        if not user_text:
            continue

        if user_text.startswith("/"):
            if not handle_command(user_text, state):
                print("Tạm biệt! 再见!")
                break
            continue

        try:
            chat_turn(user_text, db, state)
        except KeyboardInterrupt:
            print("\n[Đã dừng câu trả lời]")
        except Exception as e:
            print(f"\nLỗi kết nối API: {e}")


if __name__ == "__main__":
    main()