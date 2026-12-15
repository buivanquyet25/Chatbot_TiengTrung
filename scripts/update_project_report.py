from copy import deepcopy
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


SOURCE = Path(r"C:\DALT2\DoAn2TiengTrung\Nhom22_Chatbots for learning Chinese.docx")
OUTPUT = Path(r"C:\DALT2\DoAn2TiengTrung\Chatbot_TiengTrung\Nhom22_Chatbots for learning Chinese_completed.docx")


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shading = tc_pr.find(qn("w:shd"))
    if shading is None:
        shading = OxmlElement("w:shd")
        tc_pr.append(shading)
    shading.set(qn("w:fill"), fill)


def set_cell_margins(cell, top=100, start=100, bottom=100, end=100):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for margin_name, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{margin_name}"))
        if node is None:
            node = OxmlElement(f"w:{margin_name}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_cell_border(cell, color="D9D9D9", size="6"):
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = tc_pr.first_child_found_in("w:tcBorders")
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tc_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        tag = qn(f"w:{edge}")
        edge_node = borders.find(tag)
        if edge_node is None:
            edge_node = OxmlElement(f"w:{edge}")
            borders.append(edge_node)
        edge_node.set(qn("w:val"), "single")
        edge_node.set(qn("w:sz"), size)
        edge_node.set(qn("w:space"), "0")
        edge_node.set(qn("w:color"), color)


def set_font(run, size=10.5, bold=False, color="000000"):
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
    run._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    run.font.size = Pt(size)
    run.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)


def replace_paragraph_text(paragraph, text):
    paragraph.clear()
    run = paragraph.add_run(text)
    set_font(run, size=11)


def make_heading(document, text, level=1):
    paragraph = document.add_paragraph()
    paragraph.style = f"Heading {level}"
    paragraph.paragraph_format.space_before = Pt(10 if level == 1 else 6)
    paragraph.paragraph_format.space_after = Pt(5)
    run = paragraph.add_run(text)
    set_font(run, size=14 if level == 1 else 12, bold=True)
    return paragraph


def fill_cell(cell, text, *, bold=False, align=WD_ALIGN_PARAGRAPH.LEFT, fill=None, font_size=9):
    cell.text = ""
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    set_cell_margins(cell)
    set_cell_border(cell)
    if fill:
        set_cell_shading(cell, fill)
    paragraph = cell.paragraphs[0]
    paragraph.alignment = align
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = 1.1
    run = paragraph.add_run(text)
    set_font(run, size=font_size, bold=bold, color="FFFFFF" if fill == "1F4E78" else "000000")


def set_column_widths(table, widths_cm):
    for row in table.rows:
        for cell, width in zip(row.cells, widths_cm):
            cell.width = Cm(width)


def repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    tr_pr.append(header)


def add_plan_table(document):
    plan = [
        ("1-2", "Làm việc với giảng viên hướng dẫn: chốt tên đề tài, mục tiêu, phạm vi HSK 1-2, chức năng lõi và tiêu chí đánh giá. Khảo sát tài liệu học tiếng Trung; phân công vai trò nhóm.", "Họp và ghi nhận yêu cầu; lập sơ đồ use case, kiến trúc dự kiến và danh mục dữ liệu cần số hóa.", "Nộp đề cương, danh sách thành viên, phạm vi đề tài và biên bản góp ý của giảng viên."),
        ("3-4", "Xây dựng bản chạy trên Terminal: tạo môi trường Python, cấu trúc mã nguồn, đọc dữ liệu giáo trình; thử hỏi đáp một câu từ dòng lệnh.", "Python; dotenv; LangChain; lớp llm_factory; TextLoader và RecursiveCharacterTextSplitter. Kiểm tra API và encoding UTF-8.", "Demo terminal: nạp dữ liệu, gửi câu hỏi mẫu, ghi nhận lỗi và ảnh/log chạy thử."),
        ("5-6", "Xây dựng bản chạy trên Web: giao diện Streamlit, chat cơ bản, xem Bài 1, ngữ âm và bộ thủ; hiển thị câu trả lời dạng streaming.", "Streamlit; st.chat_input, st.chat_message, session_state; CSS; tách app.py, chain.py, data_loader.py.", "Demo web nội bộ: chat được, chuyển màn hình được, hiển thị nội dung Bài 1 và ảnh chụp giao diện."),
        ("7-8", "Hoàn thiện cơ sở tri thức và ChromaDB: chuẩn hóa tệp data/lessons, chia đoạn, nạp embedding; truy xuất đúng bài theo metadata; kiểm thử chất lượng truy xuất.", "ChromaDB; Google/OpenAI embeddings; metadata document_type, lesson_number, lesson_file, chunk_index; scripts/ingest.py và test_retrieval.py.", "Báo cáo số lượng chunks, kết quả truy vấn Bài 1 và minh chứng nguồn ChromaDB hiển thị trên chatbot."),
        ("9-10", "Hoàn thiện tương tác học tập: system prompt Lão Sư AI, học bài từng phần, hỏi đáp, luyện tập/quiz, sửa lỗi; bổ sung dịch Việt-Trung và nghe phát âm.", "Prompt engineering; lịch sử 12 tin nhắn; RAG context; Gemini/OpenAI API; gTTS; xử lý trạng thái chiều dịch.", "Demo ít nhất 3 tình huống: học Bài 1, hỏi bộ thủ/ngữ âm, dịch hai chiều hoặc luyện tập."),
        ("11-12", "Tích hợp và kiểm thử toàn hệ thống: rà soát UI, responsive, thông báo lỗi, luồng tạo chat mới/tìm kiếm; kiểm thử các câu hỏi ngoài phạm vi và dữ liệu chưa có.", "Streamlit testing; kiểm thử thủ công theo kịch bản; compileall; kiểm tra ingest, metadata ChromaDB, cache_resource và session_state.", "Nộp bảng test case, danh sách lỗi đã sửa, ảnh/video demo ngắn và kết quả kiểm thử truy xuất."),
        ("13-14", "Đánh giá, tối ưu và hoàn thiện tài liệu: đo thời gian nạp DB/truy xuất/sinh câu trả lời; rà soát độ chính xác; cập nhật báo cáo, kiến trúc, hướng dẫn cài đặt và kịch bản demo.", "Log timing; tinh chỉnh chunk size/top-k/prompt; chuẩn hóa requirements.txt, .env.example, .gitignore; viết README và hướng dẫn ingest.", "Báo cáo đánh giá, phiên bản ổn định, tài liệu hướng dẫn chạy và slide/kịch bản bảo vệ."),
        ("15", "Báo cáo cuối kỳ và bảo vệ: tổng hợp sản phẩm, kết quả đạt được, hạn chế và hướng phát triển (tài khoản, theo dõi tiến độ, ASR/chấm phát âm).", "Đóng gói source code, dữ liệu mẫu, cấu hình và cơ sở dữ liệu vector; chuẩn bị demo theo kịch bản dự phòng.", "Nộp báo cáo cuối kỳ, mã nguồn, slide và thực hiện demo/bảo vệ."),
    ]

    table = document.add_table(rows=1, cols=4)
    table.style = "Table Grid"
    table.autofit = False
    headers = ["Tuần", "Nội dung thực hiện", "Giải pháp kỹ thuật", "Tiến độ và minh chứng báo cáo"]
    for cell, text in zip(table.rows[0].cells, headers):
        fill_cell(cell, text, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, fill="1F4E78", font_size=9.5)
    repeat_table_header(table.rows[0])
    set_column_widths(table, [1.2, 6.0, 4.6, 4.3])

    for index, row in enumerate(plan):
        cells = table.add_row().cells
        row_fill = "EDF3F8" if index % 2 else None
        fill_cell(cells[0], row[0], bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, fill=row_fill)
        fill_cell(cells[1], row[1], fill=row_fill)
        fill_cell(cells[2], row[2], fill=row_fill)
        fill_cell(cells[3], row[3], fill=row_fill)
    return table


def main():
    document = Document(SOURCE)
    for section in document.sections:
        section.top_margin = Cm(2.0)
        section.bottom_margin = Cm(2.0)
        section.left_margin = Cm(2.2)
        section.right_margin = Cm(2.0)

    replacements = {
        "Xem nội dung từng bài, phần Ngữ âm (23 thanh mẫu, vận mẫu, 4 thanh điệu, biến điệu) và phần Chữ Hán & Bộ thủ (214 bộ, quy tắc bút thuận).":
            "Xem nội dung từng bài, phần Ngữ âm (23 thanh mẫu, 32 vận mẫu, 4 thanh điệu, biến điệu) và phần Chữ Hán & Bộ thủ (214 bộ thủ, quy tắc bút thuận).",
        "Nguồn: Giáo Trình Tiếng Hoa Giao Tiếp Thực Dụng (Thạc sĩ Trần Hoài Hân), được nhóm số hóa thủ công thành tệp văn bản, gồm: Bài 1; Ngữ âm (23 thanh mẫu, 34 vận mẫu, 4 thanh điệu, quy tắc biến điệu); Bộ thủ (214 bộ thủ, 50 bộ thường dùng, quy tắc bút thuận).":
            "Nguồn: Giáo Trình Tiếng Hoa Giao Tiếp Thực Dụng (Thạc sĩ Trần Hoài Hân), được nhóm số hóa thủ công thành tệp văn bản, gồm: Bài 1; Ngữ âm (23 thanh mẫu, 32 vận mẫu, 4 thanh điệu, quy tắc biến điệu); Bộ thủ (214 bộ thủ, 50 bộ thường dùng, quy tắc bút thuận).",
        "Độ tin cậy: đặt nhiệt độ (temperature) thấp để hạn chế bịa; xử lý lỗi, giới hạn thời gian chờ và hiển thị thông báo lỗi dễ hiểu; có thể chuyển sang model dự phòng khi model chính quá tải.":
            "Độ tin cậy: đặt nhiệt độ (temperature) thấp để hạn chế bịa; yêu cầu mô hình bám ngữ cảnh truy xuất, hiển thị nguồn tham chiếu và thông báo lỗi dễ hiểu khi API hoặc cơ sở dữ liệu không khả dụng.",
        "Tìm top-k đoạn liên quan trong vector DB; với yêu cầu rõ ràng như “Bài 1” có thể đọc trực tiếp tệp bài tương ứng.":
            "Tìm top-k đoạn liên quan trong vector DB; với yêu cầu rõ ràng như “Bài 1”, lọc các chunks ChromaDB theo metadata lesson_number để lấy đúng nội dung bài học.",
    }
    for paragraph in document.paragraphs:
        if paragraph.text in replacements:
            replace_paragraph_text(paragraph, replacements[paragraph.text])

    # Add a verified ChromaDB explanation after the existing database table.
    document.add_page_break()
    make_heading(document, "D Kế hoạch thực hiện và theo dõi tiến độ", 1)
    intro = document.add_paragraph()
    intro.paragraph_format.space_after = Pt(7)
    intro.add_run(
        "Kế hoạch dưới đây bám theo tiến độ báo cáo trên lớp. Nhóm có thể hoàn thành các chức năng cốt lõi sớm hơn, "
        "nhưng ở mỗi mốc chỉ báo cáo phần đã kiểm thử, có minh chứng và đã được giảng viên góp ý."
    )
    for run in intro.runs:
        set_font(run, size=11)

    make_heading(document, "1 Cơ sở dữ liệu và quy trình ChromaDB", 2)
    chroma = document.add_paragraph()
    chroma.paragraph_format.space_after = Pt(6)
    chroma.add_run(
        "ChromaDB là cơ sở dữ liệu vector cục bộ của hệ thống. Khi chạy scripts/ingest.py, giáo trình tổng và các tệp trong data/lessons/ "
        "được chia thành chunks, tạo embedding và lưu cùng metadata. Với Bài 1, metadata gồm document_type=lesson, lesson_number=1, "
        "lesson_file=bai_1.txt và chunk_index. Khi người học yêu cầu Bài 1, chatbot lọc ChromaDB theo lesson_number=1, ghép các chunks theo chunk_index "
        "và đưa ngữ cảnh đó vào prompt. Cách này bảo đảm truy xuất đúng bài, dễ thêm bài mới và có thể hiển thị nguồn tham chiếu."
    )
    for run in chroma.runs:
        set_font(run, size=11)

    make_heading(document, "2 Kế hoạch từ tuần 1 đến tuần 15", 2)
    add_plan_table(document)

    note = document.add_paragraph()
    note.paragraph_format.space_before = Pt(7)
    note.add_run("Lưu ý tiến độ: ").bold = True
    note.add_run(
        "Nếu nhóm hoàn thành sớm, không nên báo cáo dồn toàn bộ tính năng vào một tuần. Mỗi tuần giữ một mốc có thể kiểm chứng: "
        "mã nguồn, ảnh giao diện, log ingest/truy xuất, test case, phản hồi giảng viên hoặc tài liệu cập nhật."
    )
    for run in note.runs:
        set_font(run, size=10.5, bold=run.bold)

    document.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
