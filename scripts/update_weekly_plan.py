from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt


SOURCE = Path(r"C:\DALT2\DoAn2TiengTrung\Nhom22_BuiVanQuyet.docx")
OUTPUT = Path(r"C:\DALT2\DoAn2TiengTrung\Chatbot_TiengTrung\Nhom22_BuiVanQuyet_updated.docx")


PLAN = {
    "3-4": (
        "Thu thập tài liệu PDF phục vụ chatbot: giáo trình, nội dung Bài 1, ngữ âm và bộ thủ. Kiểm tra chất lượng file, phạm vi sử dụng và phân loại theo chủ đề; lập danh mục các PDF sẽ chuyển đổi.",
        "Tổ chức thư mục data/raw_pdf/. Dùng PyPDF hoặc pdfplumber để đọc thử PDF; với PDF scan, đánh giá nhu cầu OCR. Lưu metadata: tên tài liệu, số trang, chủ đề và nguồn.",
        "Nộp danh mục PDF, cấu trúc thư mục dữ liệu và kết quả trích xuất thử 1-2 trang. Báo cáo các lỗi font/encoding hoặc trang scan cần xử lý.",
    ),
    "5-6": (
        "Chuyển văn bản từ PDF thành dữ liệu text chuẩn hóa; chia đoạn và tạo embedding vector. Tìm hiểu API: hàm gọi, tham số, model, API key và cách cấu hình an toàn.",
        "PDF -> text UTF-8 -> RecursiveCharacterTextSplitter -> embedding. Dùng GoogleGenerativeAIEmbeddings hoặc OpenAIEmbeddings; API key đặt trong .env, đọc qua dotenv; xây dựng hàm get_embedding_model() và kiểm thử một câu hỏi từ code.",
        "Demo terminal: trích xuất text, chia chunk, tạo vector thử và in kết quả. Nộp sơ đồ luồng dữ liệu, mẫu .env.example và log gọi API không lộ key.",
    ),
    "7-8": (
        "Cài đặt và chạy ChromaDB local; nạp vector từ dữ liệu text; truy vấn theo ngữ nghĩa và kiểm tra nguồn trả về. Hoàn thiện quy trình ingest dữ liệu.",
        "Cài chromadb và langchain-chroma bằng pip; tạo persist_directory=data/vector_db. Dùng Chroma.from_documents(), similarity_search()/retriever và metadata (source, document_type, lesson_number, chunk_index). Thực hiện scripts/ingest.py và test_retrieval.py.",
        "Báo cáo hướng dẫn cài ChromaDB local, ảnh/log DB được tạo, số chunks đã nạp và 3 câu truy vấn mẫu kèm đoạn nguồn phù hợp.",
    ),
    "9-10": (
        "Xây dựng đăng nhập và quản lý dữ liệu: tài khoản người dùng, bài học, lịch sử chat và phân quyền cơ bản. Thiết kế dữ liệu để có thể theo dõi người học theo tài khoản.",
        "Dùng SQLite local với các bảng users, lessons, conversations, messages. Mật khẩu được băm bằng bcrypt; dùng session_state cho phiên đăng nhập. Xây dựng các hàm tạo tài khoản, đăng nhập, tạo cuộc trò chuyện và lưu/đọc lịch sử chat.",
        "Demo đăng ký/đăng nhập bằng tài khoản thử nghiệm; trình bày lược đồ database, dữ liệu mẫu và các chức năng thêm/sửa/xem dữ liệu hợp lệ.",
    ),
    "11-12": (
        "Kiểm thử chatbot theo 3 mức. Kiểm tra câu hỏi có trong text phải trả lời có nguồn; nếu không có trong tài liệu, chatbot phải nói rõ chưa có thông tin và không tự bịa.",
        "L1: gọi hàm API trong code với một câu hỏi mẫu và kiểm tra context/response. L2: nhập cùng câu hỏi từ UI Streamlit và so sánh kết quả. L3: thử hội thoại nhiều lượt, lưu messages vào database rồi mở lại lịch sử để kiểm tra tính liên tục.",
        "Nộp test case L1-L3: input, context truy xuất, output mong đợi và kết quả thực tế. Có ít nhất 1 câu có trong txt, 1 câu không có trong txt và 1 hội thoại lưu lịch sử DB.",
    ),
    "13-14": (
        "Bổ sung và tích hợp các chức năng web app có dùng database: trang đăng nhập, quản lý lịch sử chat, quản lý dữ liệu bài học, tìm kiếm lịch sử và hiển thị tiến độ học. Rà soát giao diện và luồng sử dụng.",
        "Streamlit multipage/view routing; SQLite CRUD; session_state; truy vấn lịch sử theo user_id/conversation_id. Kết hợp ChromaDB cho kiến thức bài học và database quan hệ cho người dùng, lịch sử, tiến độ.",
        "Demo end-to-end: đăng nhập -> hỏi chatbot -> lưu DB -> mở lại lịch sử -> tìm kiếm hoặc tiếp tục hội thoại. Nộp ảnh giao diện, test case tích hợp và danh sách lỗi đã sửa.",
    ),
}


def set_font(run, size=9):
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
    run._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    run.font.size = Pt(size)


def fill_cell(cell, text):
    cell.text = ""
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    paragraph = cell.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = 1.05
    run = paragraph.add_run(text)
    set_font(run)


def main():
    document = Document(SOURCE)
    table = document.tables[0]
    for row in table.rows[1:]:
        week = row.cells[0].text.strip()
        if week not in PLAN:
            continue
        for cell, text in zip(row.cells[1:], PLAN[week]):
            fill_cell(cell, text)
    document.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
