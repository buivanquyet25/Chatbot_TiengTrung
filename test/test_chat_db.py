"""Kiểm thử lớp dữ liệu chat/tiến độ trên một DB tạm (không đụng data/app.db)."""
import os, sys, sqlite3, tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import chat_db

tmp = os.path.join(tempfile.mkdtemp(), "test.db")
chat_db.DB_PATH = tmp
c = sqlite3.connect(tmp)
c.execute("CREATE TABLE users (id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT)")
c.execute("INSERT INTO users (email) VALUES ('a@x.com'), ('b@x.com')")
c.commit(); c.close()
chat_db.init_chat_db()
A, B = 1, 2

results = []
def check(name, cond):
    results.append(cond)
    print(("PASS" if cond else "FAIL"), "-", name)

# A2: tách lịch sử theo người dùng
cid = chat_db.create_conversation(A, "Hỏi về ngữ pháp bài 1")
chat_db.add_message(cid, A, "user", "Giải thích ngữ pháp bài 1")
chat_db.add_message(cid, A, "assistant", "Theo Bài 1, 你好 nghĩa là xin chào.", "> Bài 1")
check("A thấy 1 cuộc trò chuyện", len(chat_db.list_conversations(A)) == 1)
check("B không thấy cuộc trò chuyện của A", chat_db.list_conversations(B) == [])
check("B không đọc được tin nhắn của A", chat_db.get_messages(cid, B) is None)
try:
    chat_db.add_message(cid, B, "user", "xâm nhập"); ok = False
except PermissionError:
    ok = True
check("B không thêm được tin nhắn vào cuộc trò chuyện của A", ok)
check("A đọc lại đúng 2 tin nhắn theo thứ tự",
      [m["role"] for m in chat_db.get_messages(cid, A)] == ["user", "assistant"])
check("Nguồn được lưu cùng tin nhắn", chat_db.get_messages(cid, A)[1]["sources"] == "> Bài 1")

# A3: đổi tên, xóa
check("B không đổi tên được cuộc trò chuyện của A", chat_db.rename_conversation(cid, B, "hack") is False)
check("A đổi tên được", chat_db.rename_conversation(cid, A, "Tên mới") is True)
check("Tên mới được lưu", chat_db.list_conversations(A)[0]["title"] == "Tên mới")
cid2 = chat_db.create_conversation(A, "")
check("Tiêu đề rỗng dùng tiêu đề mặc định", chat_db.list_conversations(A)[0]["title"] in ("Tên mới", chat_db.DEFAULT_TITLE))
check("B không xóa được của A", chat_db.delete_conversation(cid, B) is False)
check("A xóa được cuộc trò chuyện rỗng", chat_db.delete_conversation(cid2, A) is True)

# A4: tìm kiếm
check("Tìm 'NGỮ PHÁP' (không phân biệt hoa thường)", len(chat_db.search_messages(A, "NGỮ PHÁP")) == 1)
check("Tìm chữ Hán '你好'", len(chat_db.search_messages(A, "你好")) == 1)
check("B tìm cùng từ khóa không thấy gì", chat_db.search_messages(B, "ngữ pháp") == [])
check("Từ khóa không có trong dữ liệu trả về rỗng", chat_db.search_messages(A, "zzzkhongco") == [])
check("Từ khóa rỗng trả về rỗng", chat_db.search_messages(A, "   ") == [])

# A5: tiến độ
chat_db.mark_lesson_opened(A, 1)
first = chat_db.get_progress(A, [1, 2, 3, 4, 5])["opened"][0]["first_opened_at"]
chat_db.mark_lesson_opened(A, 1)
chat_db.mark_lesson_opened(A, 3)
chat_db.mark_lesson_opened(A, 99)  # bài không còn trong danh sách thì không tính
p = chat_db.get_progress(A, [1, 2, 3, 4, 5])
check("Mở bài 1, 3 trên 5 bài: tiến độ 40%", p["percent"] == 40 and len(p["opened"]) == 2)
check("Mở lại bài 1 không đổi first_opened_at", p["opened"][0]["first_opened_at"] == first)
check("Bài chưa mở là 2, 4, 5", p["not_opened"] == [2, 4, 5])
check("B có tiến độ 0%", chat_db.get_progress(B, [1, 2, 3, 4, 5])["percent"] == 0)
check("Không có bài nào thì tiến độ 0%, không lỗi", chat_db.get_progress(A, [])["percent"] == 0)

# Xóa cuộc trò chuyện kéo theo xóa tin nhắn
chat_db.delete_conversation(cid, A)
c = sqlite3.connect(tmp)
check("Xóa cuộc trò chuyện xóa luôn tin nhắn", c.execute("SELECT COUNT(*) FROM messages").fetchone()[0] == 0)
c.close()

# A8: thống kê thời gian
check("Chưa có số đo thì trả về None", chat_db.get_response_time_stats() is None)
for t in (1.0, 2.0, 3.0):
    chat_db.log_response_time(A, "retrieval", 0.5, t)
s = chat_db.get_response_time_stats()
check("Thống kê thời gian: n=3, tb=2.0, min=1.0, max=3.0",
      s["n"] == 3 and abs(s["avg_total"] - 2.0) < 1e-9 and s["min_total"] == 1.0 and s["max_total"] == 3.0)

print(f"\nKết quả: {sum(results)}/{len(results)} ca đạt")
sys.exit(0 if all(results) else 1)