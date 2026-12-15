from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


SOURCE = Path(r"C:\DALT2\DoAn2TiengTrung\Nhom22_BuiVanQuyet.docx")
OUTPUT = Path(r"C:\DALT2\DoAn2TiengTrung\Chatbot_TiengTrung\Nhom22_BuiVanQuyet_concise_plan.docx")


ROWS = [
    ("1-2", "Làm việc với giảng viên hướng dẫn; xác định đề tài, mục tiêu và phạm vi thực hiện.", "Thống nhất yêu cầu, khảo sát tài liệu và lập kế hoạch ban đầu.", "Hoàn thành", False),
    ("3-4", "Thu thập PDF.", "Phân loại PDF giáo trình, kiểm tra chất lượng file và lưu theo thư mục dữ liệu.", "Hoàn thành", False),
    ("5-6", "Chuyển đổi text (PDF) to Embedding (vector).", "Python, PyPDF/pdfplumber, LangChain, Gemini Embedding API; hàm, tham số và API key cấu hình trong .env.", "Hoàn thành", False),
    ("7-8", "ChromaDB.", "Cài local: pip install chromadb langchain-chroma; nạp vector, lưu metadata và truy vấn RAG.", "Hoàn thành", False),
    ("9-10", "Xây dựng đăng nhập và quản lý dữ liệu.", "SQLite; bảng users, conversations, messages; đăng ký, đăng nhập và quản lý dữ liệu người dùng.", "Đang thực hiện", True),
    ("11-12", "Kiểm thử câu hỏi: có trong PDF/text thì trả lời kèm nguồn; không có thì báo chưa có thông tin. L1: câu hỏi đặt trong code/API. L2: câu hỏi nhập từ UI. L3: chatbot nhiều lượt, lưu lịch sử chat vào database.", "RAG và LangChain; test case cho L1-L3; kiểm tra context, câu trả lời, nguồn và lịch sử chat trong database.", "Chưa thực hiện", True),
    ("13-14", "Thêm các chức năng nâng cao cho web app có dùng database.", "CRUD dữ liệu bài học; lịch sử chat, tìm kiếm lịch sử, tiến độ học và giao diện Streamlit.", "Chưa thực hiện", True),
    ("15", "Báo cáo cuối kỳ và bảo vệ.", "Đóng gói source code, dữ liệu mẫu, cấu hình, hướng dẫn chạy và kịch bản demo.", "Chưa thực hiện", False),
]


def set_font(run, *, size=9.5, bold=False, color="000000"):
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
    run._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    run.font.size = Pt(size)
    run.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)


def set_shading(cell, color):
    tc_pr = cell._tc.get_or_add_tcPr()
    shade = tc_pr.find(qn("w:shd"))
    if shade is None:
        shade = OxmlElement("w:shd")
        tc_pr.append(shade)
    shade.set(qn("w:fill"), color)


def set_cell_margins(cell, top=90, start=100, bottom=90, end=100):
    tc_pr = cell._tc.get_or_add_tcPr()
    margins = tc_pr.first_child_found_in("w:tcMar")
    if margins is None:
        margins = OxmlElement("w:tcMar")
        tc_pr.append(margins)
    for name, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = margins.find(qn(f"w:{name}"))
        if node is None:
            node = OxmlElement(f"w:{name}")
            margins.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_border(cell):
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = tc_pr.first_child_found_in("w:tcBorders")
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tc_pr.append(borders)
    for edge in ("top", "left", "bottom", "right"):
        node = borders.find(qn(f"w:{edge}"))
        if node is None:
            node = OxmlElement(f"w:{edge}")
            borders.append(node)
        node.set(qn("w:val"), "single")
        node.set(qn("w:sz"), "6")
        node.set(qn("w:color"), "808080")


def repeat_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    node = OxmlElement("w:tblHeader")
    node.set(qn("w:val"), "true")
    tr_pr.append(node)


def set_cell(cell, text, *, color="000000", bold=False, centered=False, fill=None):
    cell.text = ""
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    set_cell_margins(cell)
    set_border(cell)
    if fill:
        set_shading(cell, fill)
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if centered else WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    run = p.add_run(text)
    set_font(run, size=9.5, bold=bold, color=color)


def main():
    document = Document(SOURCE)
    section = document.sections[0]
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width, section.page_height = section.page_height, section.page_width
    section.top_margin = Cm(1.4)
    section.bottom_margin = Cm(1.4)
    section.left_margin = Cm(1.4)
    section.right_margin = Cm(1.4)

    table = document.tables[0]
    table.autofit = False
    widths = [Cm(1.8), Cm(9.5), Cm(9.6), Cm(3.2)]
    headers = ["Tuần", "Nội dung thực hiện", "Giải pháp kỹ thuật", "Tiến độ"]
    for cell, text in zip(table.rows[0].cells, headers):
        set_cell(cell, text, color="FFFFFF", bold=True, centered=True, fill="1F4E78")
    repeat_header(table.rows[0])

    for row, values in zip(table.rows[1:], ROWS):
        week, task, technique, status, red_task = values
        items = ((week, "000000", True, True), (task, "C00000" if red_task else "000000", red_task, False), (technique, "000000", False, False), (status, "000000", False, True))
        for cell, (text, color, bold, centered) in zip(row.cells, items):
            set_cell(cell, text, color=color, bold=bold, centered=centered)
        for cell, width in zip(row.cells, widths):
            cell.width = width

    for row in table.rows:
        for cell, width in zip(row.cells, widths):
            cell.width = width

    document.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
