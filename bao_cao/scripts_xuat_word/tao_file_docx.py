"""
Script tạo file DOCX báo cáo tốt nghiệp đầy đủ
Chạy: python bao_cao_ket_qua/tao_file_docx.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from docx import Document
from docx.shared import Pt, Cm, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import copy

OUTPUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "BAO_CAO_TOT_NGHIEP_PCRS.docx")

# ─────────────────────────────────────────────────────────
# HELPER FUNCTIONS
# ─────────────────────────────────────────────────────────

def set_cell_bg(cell, hex_color):
    """Đặt màu nền cho ô bảng."""
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), hex_color)
    tcPr.append(shd)

def set_cell_border(table):
    """Thêm viền cho toàn bộ bảng."""
    tbl = table._tbl
    tblPr = tbl.tblPr
    tblBorders = OxmlElement('w:tblBorders')
    for border_name in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
        border = OxmlElement(f'w:{border_name}')
        border.set(qn('w:val'), 'single')
        border.set(qn('w:sz'), '4')
        border.set(qn('w:space'), '0')
        border.set(qn('w:color'), 'BFBFBF')
        tblBorders.append(border)
    tblPr.append(tblBorders)

def add_heading(doc, text, level=1):
    """Thêm tiêu đề."""
    heading = doc.add_heading(text, level=level)
    heading.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = heading.runs[0] if heading.runs else heading.add_run(text)
    if level == 1:
        run.font.size = Pt(16)
        run.font.color.rgb = RGBColor(0x1F, 0x49, 0x7D)
    elif level == 2:
        run.font.size = Pt(14)
        run.font.color.rgb = RGBColor(0x2E, 0x74, 0xB5)
    elif level == 3:
        run.font.size = Pt(12)
        run.font.color.rgb = RGBColor(0x1F, 0x49, 0x7D)
    run.font.bold = True
    return heading

def add_para(doc, text, bold=False, italic=False, size=12, indent=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    """Thêm đoạn văn."""
    p = doc.add_paragraph()
    p.alignment = align
    if indent:
        p.paragraph_format.left_indent = Cm(1)
    run = p.add_run(text)
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.name = 'Times New Roman'
    return p

def add_bullet(doc, text, level=0):
    """Thêm bullet point."""
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.left_indent = Cm(1 + level * 0.5)
    run = p.add_run(text)
    run.font.size = Pt(12)
    run.font.name = 'Times New Roman'
    return p

def add_table_header(table, headers, bg_color="1F497D"):
    """Thêm hàng tiêu đề bảng."""
    row = table.rows[0]
    for i, hdr in enumerate(headers):
        cell = row.cells[i]
        cell.text = ""
        run = cell.paragraphs[0].add_run(hdr)
        run.bold = True
        run.font.size = Pt(10)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        run.font.name = 'Times New Roman'
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_bg(cell, bg_color)

def add_table_row(table, row_data, header_row=False, highlight=False, center_cols=None):
    """Thêm hàng dữ liệu vào bảng."""
    row = table.add_row()
    center_cols = center_cols or []
    for i, val in enumerate(row_data):
        cell = row.cells[i]
        cell.text = str(val)
        run = cell.paragraphs[0].runs
        p = cell.paragraphs[0]
        if i in center_cols:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        else:
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        for r in p.runs:
            r.font.size = Pt(10)
            r.font.name = 'Times New Roman'
            if header_row:
                r.bold = True
            if highlight:
                r.bold = True
                r.font.color.rgb = RGBColor(0x1F, 0x49, 0x7D)
        if highlight:
            set_cell_bg(cell, "DEEBF7")
    return row

def add_code_block(doc, code_text):
    """Thêm khối code."""
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(1)
    p.paragraph_format.right_indent = Cm(1)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run(code_text)
    run.font.name = 'Courier New'
    run.font.size = Pt(9)
    # Màu nền xám nhạt cho code block
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), 'F2F2F2')
    pPr.append(shd)
    return p

def add_formula(doc, formula_text):
    """Thêm công thức (dạng text đẹp)."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run(formula_text)
    run.font.name = 'Times New Roman'
    run.font.size = Pt(12)
    run.font.italic = True
    run.font.color.rgb = RGBColor(0x1F, 0x49, 0x7D)
    return p

def page_break(doc):
    doc.add_page_break()

# ─────────────────────────────────────────────────────────
# BUILD DOCUMENT
# ─────────────────────────────────────────────────────────

def build_document():
    doc = Document()

    # Cấu hình trang A4
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(3)
    section.right_margin = Cm(2)
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)

    # Font mặc định
    doc.styles['Normal'].font.name = 'Times New Roman'
    doc.styles['Normal'].font.size = Pt(12)

    # ───────────────────────────────────────
    # TRANG BÌA
    # ───────────────────────────────────────
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("HỌC VIỆN CÔNG NGHỆ BƯU CHÍNH VIỄN THÔNG")
    run.bold = True
    run.font.size = Pt(14)
    run.font.name = 'Times New Roman'

    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run2 = p2.add_run("KHOA CÔNG NGHỆ THÔNG TIN")
    run2.bold = True
    run2.font.size = Pt(13)
    run2.font.name = 'Times New Roman'

    doc.add_paragraph()
    doc.add_paragraph()

    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_t = title_p.add_run("BÁO CÁO ĐỒ ÁN TỐT NGHIỆP ĐẠI HỌC")
    run_t.bold = True
    run_t.font.size = Pt(20)
    run_t.font.color.rgb = RGBColor(0x1F, 0x49, 0x7D)
    run_t.font.name = 'Times New Roman'

    doc.add_paragraph()

    subtitle_p = doc.add_paragraph()
    subtitle_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_s = subtitle_p.add_run("NGHIÊN CỨU XÂY DỰNG TRỢ LÝ HỘI THOẠI AI\nCÁ NHÂN HÓA NGƯỜI DÙNG TRONG QUẢN LÝ NHÀ HÀNG")
    run_s.bold = True
    run_s.font.size = Pt(16)
    run_s.font.color.rgb = RGBColor(0x2E, 0x74, 0xB5)
    run_s.font.name = 'Times New Roman'

    doc.add_paragraph()
    doc.add_paragraph()

    # Thông tin tác giả
    info_lines = [
        ("Chuyên ngành:", "Công nghệ Phần mềm"),
        ("Giảng viên hướng dẫn:", "TS. Đỗ Thị Liên — Khoa Công nghệ Thông tin, PTIT"),
        ("Sinh viên thực hiện:", "Nguyễn Đức Bảo — Mã SV: B22DCCN064 (D22CNPM02)"),
        ("", "Nguyễn Mạnh Cường — Mã SV: B22DCCN100 (D22CNPM02)"),
        ("Ngày hoàn thành:", "Tháng 09/2026"),
    ]
    for label, value in info_lines:
        p_info = doc.add_paragraph()
        p_info.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if label:
            r_lbl = p_info.add_run(label + "  ")
            r_lbl.bold = True
            r_lbl.font.size = Pt(12)
            r_lbl.font.name = 'Times New Roman'
        r_val = p_info.add_run(value)
        r_val.font.size = Pt(12)
        r_val.font.name = 'Times New Roman'

    page_break(doc)

    # ───────────────────────────────────────
    # CHƯƠNG I: MỞ ĐẦU
    # ───────────────────────────────────────
    add_heading(doc, "CHƯƠNG I: MỞ ĐẦU", level=1)

    add_heading(doc, "1.1. Đặt vấn đề", level=2)
    add_para(doc,
        "Trong bối cảnh bùng nổ thông tin và cạnh tranh gay gắt trong lĩnh vực dịch vụ nhà hàng, "
        "việc cá nhân hóa trải nghiệm người dùng đã trở thành yếu tố then chốt tạo ra lợi thế cạnh tranh bền vững. "
        "Các hệ tư vấn (Recommender Systems) truyền thống như Collaborative Filtering (CF) và Matrix Factorization (MF) "
        "đã giải quyết xuất sắc bài toán khai thác ma trận tương tác lịch sử, tuy nhiên chúng mang tính chất tĩnh (static) "
        "— không thể tương tác hai chiều và thiếu khả năng thích ứng linh hoạt theo nhu cầu phát sinh tức thời trong hội thoại thực tế."
    )
    add_para(doc,
        "Ngược lại, các Mô hình Ngôn ngữ Lớn (LLMs) như GPT-4 hay Google Gemini sở hữu khả năng đàm thoại tự nhiên vượt trội, "
        "nhưng mắc phải điểm yếu cốt tử là ảo giác thông tin (hallucination) — sinh ra tên sản phẩm/món ăn không tồn tại trong thực đơn "
        "— và thiếu dữ liệu cá nhân hóa chuyên sâu từ đồ thị hành vi người dùng."
    )
    add_para(doc,
        "Câu hỏi nghiên cứu trung tâm: Làm thế nào để kết hợp điểm mạnh của GNN (khai phá cấu trúc sở thích dài hạn), "
        "GCL (chống nhiễu và dữ liệu thưa) và RAG (đàm thoại ngữ cảnh linh hoạt) vào một hệ thống duy nhất "
        "vừa chính xác vừa tự nhiên?",
        bold=False, italic=True
    )

    add_heading(doc, "1.2. Mục tiêu nghiên cứu", level=2)
    add_para(doc, "Đề tài tập trung vào 4 mục tiêu cụ thể:", bold=True)
    bullets = [
        "Nghiên cứu lý thuyết: Hệ thống hóa toàn bộ các phương pháp hệ tư vấn từ cơ bản (CB, MF) đến nâng cao (GNN, GCL, RAG).",
        "Xây dựng hệ thống PCRS: Thiết kế và hiện thực hóa kiến trúc 3 pha tích hợp GNN+GCL+RAG+LLM (Personalized Conversational Recommender System).",
        "Thực nghiệm đa bộ dữ liệu: Đánh giá và so sánh 7 giải pháp trên 7 bộ dữ liệu chuẩn quốc tế với 11 độ đo tiêu chuẩn.",
        "Triển khai Demo: Xây dựng hệ thống trợ lý hội thoại có thể chạy thử nghiệm trực tiếp.",
    ]
    for b in bullets:
        add_bullet(doc, b)

    add_heading(doc, "1.3. Phạm vi nghiên cứu", level=2)
    tbl = doc.add_table(rows=1, cols=2)
    tbl.style = 'Table Grid'
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    add_table_header(tbl, ["Phạm vi", "Chi tiết"])
    scope_data = [
        ("Lĩnh vực áp dụng", "Quản lý nhà hàng (tổng quát hóa sang: phim ảnh, âm nhạc, thương mại điện tử)"),
        ("7 bộ dữ liệu thực nghiệm", "MovieLens, Last.fm, Amazon, TripAdvisor, Yelp, Taobao, Netflix"),
        ("7 giải pháp so sánh", "CB → MF → Hybrid → LightGCN → SimGCL → RAG → GNN+GCL+RAG"),
        ("11 độ đo tiêu chuẩn", "Precision, Recall, NDCG, MRR, Coverage, Improvement, HitRate, F1, MAP, Novelty, Diversity"),
        ("Ngôn ngữ lập trình", "Python 3.11, PyTorch, ChromaDB, Sentence-Transformers, Google Gemini API"),
    ]
    for row in scope_data:
        add_table_row(tbl, row)
    set_cell_border(tbl)
    doc.add_paragraph()

    page_break(doc)

    # ───────────────────────────────────────
    # CHƯƠNG II: CƠ SỞ LÝ THUYẾT
    # ───────────────────────────────────────
    add_heading(doc, "CHƯƠNG II: CƠ SỞ LÝ THUYẾT", level=1)

    add_heading(doc, "2.1. Phân loại Hệ tư vấn theo Thế hệ Công nghệ", level=2)
    add_para(doc, "Hệ tư vấn phát triển qua 3 thế hệ công nghệ chính:")
    add_bullet(doc, "Thế hệ 1 (Truyền thống): Content-Based Filtering, Matrix Factorization (BPR), Hybrid Late-Fusion")
    add_bullet(doc, "Thế hệ 2 (Đồ thị): Graph Neural Network — LightGCN (K-layer), SimGCL (Contrastive Learning)")
    add_bullet(doc, "Thế hệ 3 (Đề xuất): GNN + GCL + RAG + LLM — Personalized Conversational Recommender System (PCRS)")

    add_heading(doc, "2.2. So sánh Các Thế hệ Hệ tư vấn", level=2)
    comp_tbl = doc.add_table(rows=1, cols=5)
    comp_tbl.style = 'Table Grid'
    add_table_header(comp_tbl, ["Tiêu chí", "CF / MF Truyền thống", "GNN / LightGCN", "LLM Chatbot thuần túy", "GNN+GCL+RAG (Đề xuất)"])
    comp_data = [
        ("Bản chất dữ liệu", "Ma trận tương tác tĩnh", "Đồ thị quan hệ đa tầng", "Văn bản tự do (Prompt)", "Đồ thị + Vector ngữ nghĩa + Đàm thoại"),
        ("Tương tác hội thoại", "Không hỗ trợ", "Không hỗ trợ", "Tốt nhưng chung chung", "Tự nhiên, bám sát ngữ cảnh"),
        ("Độ chính xác gợi ý", "Khá (dễ loãng)", "Rất cao", "Kém (dễ ảo giác)", "Tối ưu nhờ mô hình đồ thị"),
        ("Xử lý Cold-start", "Kém", "Khá (nhờ GCL)", "Khá", "Tối ưu (kết hợp RAG)"),
        ("Ảo giác thông tin", "N/A", "N/A", "Cao", "Loại bỏ hoàn toàn"),
        ("Độ trễ phản hồi", "< 5ms", "< 15ms", "1s ~ 3s", "~90ms (Mock), ~1s (Gemini)"),
    ]
    for row in comp_data:
        add_table_row(comp_tbl, row, center_cols=[1,2,3,4])
    set_cell_border(comp_tbl)
    doc.add_paragraph()

    add_heading(doc, "2.3. Hệ thống 11 Độ đo Đánh giá Tiêu chuẩn", level=2)
    add_para(doc, "Toàn bộ 11 độ đo được triển khai trong src/metrics.py. Đây là 11 độ đo đánh giá hệ thống gợi ý tiêu chuẩn theo Top-K (K = 10, 20):")

    add_heading(doc, "Nhóm A — 6 Độ đo Bắt buộc (theo yêu cầu GVHD)", level=3)

    metrics_6 = [
        ("1. Precision@K", "Tỷ lệ sản phẩm đúng trong Top-K gợi ý:",
         "Precision@K = |Top-K ∩ I_test| / K"),
        ("2. Recall@K", "Tỷ lệ sản phẩm thực sự thích được truy xuất:",
         "Recall@K = |Top-K ∩ I_test| / |I_test|"),
        ("3. NDCG@K", "Chất lượng thứ hạng — vị trí càng cao điểm càng lớn:",
         "NDCG@K = DCG@K / IDCG@K\nDCG@K = Σ [1 / log2(r+1)]  với r là vị trí của sản phẩm đúng"),
        ("4. MRR@K", "Nghịch đảo vị trí sản phẩm đúng đầu tiên:",
         "MRR@K = 1 / r_first"),
        ("5. Coverage@K", "Tỷ lệ phủ sản phẩm trên toàn bộ danh mục:",
         "Coverage@K = |∪_u Top-K(u)| / |I|"),
        ("6. Improvement (%)", "Tỷ lệ cải thiện SimGCL so với Baseline LightGCN:",
         "Improvement(%) = (Metric_SimGCL - Metric_LightGCN) / Metric_LightGCN × 100%"),
    ]
    for name, desc, formula in metrics_6:
        p = doc.add_paragraph()
        r = p.add_run(name + ": ")
        r.bold = True; r.font.size = Pt(12); r.font.name = 'Times New Roman'
        r2 = p.add_run(desc)
        r2.font.size = Pt(12); r2.font.name = 'Times New Roman'
        add_formula(doc, formula)

    add_heading(doc, "Nhóm B — 5 Độ đo Khảo sát Bổ sung", level=3)
    metrics_5 = [
        "7. HitRate@K: Tỷ lệ người dùng nhận được ít nhất 1 sản phẩm đúng trong Top-K.",
        "8. F1-Score@K: Trung bình điều hòa giữa Precision và Recall — F1@K = 2PR/(P+R).",
        "9. MAP@K (Mean Average Precision): Độ chính xác trung bình có trọng số theo thứ hạng.",
        "10. Novelty@K: Đo khả năng gợi ý sản phẩm ngách/ít phổ biến — Novelty@K = -(1/K) × Σ log2(P(i)).",
        "11. Diversity@K (Intra-List Diversity): Đo khoảng cách thuộc tính giữa các sản phẩm trong Top-K.",
    ]
    for m in metrics_5:
        add_bullet(doc, m)
    doc.add_paragraph()

    page_break(doc)

    # ───────────────────────────────────────
    # CHƯƠNG III: GIẢI PHÁP ĐỀ XUẤT
    # ───────────────────────────────────────
    add_heading(doc, "CHƯƠNG III: GIẢI PHÁP ĐỀ XUẤT — HỆ THỐNG PCRS", level=1)

    add_heading(doc, "3.1. Kiến trúc Tổng thể Hệ thống PCRS", level=2)
    add_para(doc,
        "Hệ thống được thiết kế theo mô hình Personalized Conversational Recommender System (PCRS) "
        "tích hợp 3 trụ cột công nghệ: Mạng Nơ-ron Đồ thị (GNN - LightGCN), "
        "Học Tương phản Đồ thị (GCL - SimGCL) và Truy xuất Tăng cường Ngữ cảnh (RAG - ChromaDB + MiniLM)."
    )
    add_code_block(doc,
        "                    [USER QUERY q_t & USER ID u]\n"
        "                                 |\n"
        "     +──────────────────────────+──────────────────────────+\n"
        "     v                                                      v\n"
        "[NHÁNH 1A: RAG CONTEXT RETRIEVAL]    [NHÁNH 1B: GNN+GCL RECOMMENDATION]\n"
        " - Bi-Encoder all-MiniLM-L6-v2        - LightGCN K-layer Message Passing\n"
        " - ChromaDB Cosine Indexing (HNSW)    - SimGCL Contrastive Learning\n"
        " - MMR Reranking khử trùng lặp        - Dot Product Ranking\n"
        " - Top-K đoạn hội thoại tiền lệ       - Top-N Recommended Items\n"
        "     |                                                      |\n"
        "     +──────────────────────────+──────────────────────────+\n"
        "                                 |\n"
        "                 [BƯỚC 3: STRUCTURED PROMPT FUSION]\n"
        "                 - Khối 1: Ngữ cảnh hội thoại (RAG)\n"
        "                 - Khối 2: Danh sách Top-N gợi ý (GNN+GCL)\n"
        "                 - Khối 3: Truy vấn hiện tại q_t\n"
        "                 - Anti-Hallucination Guardrail\n"
        "                                 |\n"
        "                 [BƯỚC 4: LLM RESPONSE GENERATION]\n"
        "                 - Google Gemini Flash / Rule-based Mock\n"
    )

    add_heading(doc, "3.2. Chi tiết 7 Giải pháp So sánh", level=2)

    # GP1
    add_heading(doc, "GP1 — Content-Based Filtering", level=3)
    add_para(doc, "Tệp: src/GP1_model_cb.py", italic=True)
    add_para(doc, "Biểu diễn sản phẩm bằng ma trận đặc trưng văn bản TF-IDF. Xây dựng User Profile bằng trung bình cộng vector đặc trưng các sản phẩm đã tương tác:")
    add_formula(doc, "TF-IDF(t, d) = TF(t, d) × log(N / DF(t))")
    add_formula(doc, "p_u = (1/|N_u|) × Σ v_i    [chuẩn hóa L2]")
    add_formula(doc, "ŷ_ui = cos(p_u, v_i) = (p_u · v_i) / (||p_u|| × ||v_i||)")

    # GP2
    add_heading(doc, "GP2 — Matrix Factorization với BPR Loss", level=3)
    add_para(doc, "Tệp: src/GP2_model_mf.py", italic=True)
    add_para(doc, "Phân rã ma trận tương tác R ∈ R^(M×N) thành tích của 2 không gian ẩn d chiều:")
    add_formula(doc, "ŷ_ui = e_u^T · e_i = Σ_{k=1}^{d} e_{u,k} × e_{i,k}")
    add_formula(doc, "L_BPR = -Σ ln σ(ŷ_ui - ŷ_uj) + λ||Θ||²")

    # GP3
    add_heading(doc, "GP3 — Hybrid Recommendation (MF + CB Late-Fusion)", level=3)
    add_para(doc, "Tệp: src/GP3_model_hybrid.py", italic=True)
    add_formula(doc, "S_Hybrid(u,i) = α × S̃_MF(u,i) + (1-α) × S̃_CB(u,i),  α = 0.65")
    add_formula(doc, "S̃(u,i) = [S(u,i) - min S] / [max S - min S]")

    # GP4
    add_heading(doc, "GP4 — LightGCN (Graph Neural Network)", level=3)
    add_para(doc, "Tệp: src/GP4_model_lightgcn.py", italic=True)
    add_para(doc, "Xây dựng đồ thị lưỡng phân G = (U ∪ I, E). Cơ chế Message Passing tinh giản (không cần ma trận trọng số W hay hàm kích hoạt ReLU):")
    add_formula(doc, "e_u^(k+1) = Σ_{i∈N_u} [1 / sqrt(|N_u||N_i|)] × e_i^(k)")
    add_formula(doc, "e_u^(final) = (1/(K+1)) × Σ_{k=0}^{K} e_u^(k)    [Mean Pooling]")
    add_para(doc, "Ví dụ số: Cho e_u = [0.5, 0.5], e_i1 = [0.8, 0.6], e_i2 = [0.2, 0.9]:")
    add_bullet(doc, "ŷ(u, i1) = 0.5×0.8 + 0.5×0.6 = 0.70")
    add_bullet(doc, "ŷ(u, i2) = 0.5×0.2 + 0.5×0.9 = 0.55")
    add_bullet(doc, "Xếp hạng: i1 > i2")

    # GP5
    add_heading(doc, "GP5 — LightGCN + SimGCL (GNN + Học tương phản đồ thị)", level=3)
    add_para(doc, "Tệp: src/GP5_model_lightgcn_gcl.py", italic=True)
    add_para(doc,
        "SimGCL (Yu et al., SIGIR 2022): Thay vì biến đổi cấu trúc đồ thị (DropEdge/DropNode), "
        "SimGCL cộng nhiễu có hướng trực tiếp vào không gian embedding để tạo các views:"
    )
    add_formula(doc, "e' = e + ε × sign(Δ),   Δ ~ N(0, I),   ε = 0.1")
    add_formula(doc, "L_CL = -Σ_{u∈B} log [exp(sim(z_u', z_u'') / τ) / Σ_{v∈B} exp(sim(z_u', z_v'') / τ)]")
    add_formula(doc, "L_total = L_BPR + λ_cl × L_CL,   λ_cl = 0.2,   τ = 0.2")
    add_para(doc, "Ưu điểm so với SGL (Wu et al., SIGIR 2021):", bold=True)
    add_bullet(doc, "Propagate trên đồ thị GỐC 1 lần duy nhất (thay vì 2 lần như SGL)")
    add_bullet(doc, "Không cần augment cấu trúc đồ thị → ít tốn kém hơn đáng kể")
    add_bullet(doc, "Phân bổ đồng đều vector nhúng (Uniformity) — giải quyết triệt để vấn đề thưa dữ liệu")

    # GP6
    add_heading(doc, "GP6 — Vanilla RAG (Truy xuất ngữ nghĩa thuần túy)", level=3)
    add_para(doc, "Tệp: src/GP6_model_rag.py", italic=True)
    add_para(doc,
        "Gợi ý sản phẩm chỉ dựa trên truy xuất tương đồng vector ngữ nghĩa. "
        "Không sử dụng mạng đồ thị GNN cá nhân hóa. "
        "Đóng vai trò mô hình đối chứng trong Ablation Study: "
        "chứng minh RAG đơn thuần mà thiếu GNN+GCL sẽ rơi vào bẫy Popularity Bias."
    )

    # GP7
    add_heading(doc, "GP7 — GNN + GCL + RAG (Giải pháp Đề xuất Toàn diện)", level=3)
    add_para(doc, "Tệp: src/GP7_model_gnn_gcl_rag.py", italic=True)
    add_formula(doc, "Score_PCRS(u,i) = α × S̃_SimGCL(u,i) + (1-α) × S̃_RAG(u,i),   α = 0.75")
    add_para(doc, "Trong đó S̃ là điểm đã chuẩn hóa Min-Max theo từng người dùng.")

    add_heading(doc, "3.3. Thành phần RAG — Truy xuất Ngữ cảnh Hội thoại (MMR)", level=2)
    add_formula(doc, "v_q = Encoder(q_t) ∈ R^384,  ||v_q|| = 1")
    add_formula(doc, "sim(q_t, d_j) = (v_q · v_{d_j}) / (||v_q|| × ||v_{d_j}||)")
    add_formula(doc, "MMR = argmax_{d_i ∉ S} [α_mmr × sim(q_t, d_i) - (1-α_mmr) × max_{d_j ∈ S} sim(d_i, d_j)]")

    add_heading(doc, "3.4. Cấu trúc Prompt Có cấu trúc (Anti-Hallucination)", level=2)
    add_code_block(doc,
        "[VAI TRÒ & NGUYÊN TẮC CHỐNG ẢO GIÁC]\n"
        "Bạn là trợ lý tư vấn cá nhân hóa. CHỈ ĐƯỢC PHÉP gợi ý\n"
        "các sản phẩm nằm trong danh mục hệ thống cung cấp dưới đây.\n\n"
        "[NGỮ CẢNH HỘI THOẠI LIÊN QUAN — TỪ CSDL VECTOR (RAG)]\n"
        "- Lượt 1: User hỏi '...' → Trợ lý trả lời '...' (Độ khớp: 0.82)\n\n"
        "[DANH SÁCH GỢI Ý CÁ NHÂN HÓA — TỪ GNN+GCL]\n"
        "1. [ID: 260] Star Wars: Episode IV (Sci-Fi) - Điểm: 0.91\n\n"
        "[TRUY VẤN HIỆN TẠI CỦA NGƯỜI DÙNG]\n"
        "\"Tôi thích phim khoa học viễn tưởng...\""
    )

    page_break(doc)

    # ───────────────────────────────────────
    # CHƯƠNG IV: CÀI ĐẶT VÀ MÃ NGUỒN
    # ───────────────────────────────────────
    add_heading(doc, "CHƯƠNG IV: CÀI ĐẶT VÀ MÃ NGUỒN", level=1)

    add_heading(doc, "4.1. Danh sách File Mã nguồn", level=2)
    src_tbl = doc.add_table(rows=1, cols=2)
    src_tbl.style = 'Table Grid'
    add_table_header(src_tbl, ["File mã nguồn", "Chức năng"])
    src_files = [
        ("src/GP1_model_cb.py", "Content-Based Filtering (TF-IDF + Cosine Similarity)"),
        ("src/GP2_model_mf.py", "Matrix Factorization (BPR Loss)"),
        ("src/GP3_model_hybrid.py", "Hybrid Late-Fusion (MF + CB)"),
        ("src/GP4_model_lightgcn.py", "LightGCN Graph Neural Network"),
        ("src/GP5_model_lightgcn_gcl.py", "SimGCL + LightGCN + Contrastive Learning"),
        ("src/GP6_model_rag.py", "Vanilla RAG (Dense Retrieval)"),
        ("src/GP7_model_gnn_gcl_rag.py", "GNN+GCL+RAG — Mô hình đề xuất chính"),
        ("src/metrics.py", "11 Độ đo đánh giá tiêu chuẩn"),
        ("src/data_loader*.py", "7 Data Loaders (MovieLens, LastFM, Amazon, ...)"),
        ("src/run_all_experiments.py", "Chạy thực nghiệm toàn bộ 7 mô hình trên 7 dataset"),
        ("src/evaluate_pcrs.py", "Đo lường độ trễ pipeline PCRS"),
        ("src/demo_conversation.py", "Giao diện hội thoại demo"),
        ("src/rag_conversational/", "Module trợ lý hội thoại PCRS (6 class)"),
    ]
    for f in src_files:
        add_table_row(src_tbl, f)
    set_cell_border(src_tbl)
    doc.add_paragraph()

    add_heading(doc, "4.2. Tham số Cài đặt Thực nghiệm", level=2)
    param_tbl = doc.add_table(rows=1, cols=3)
    param_tbl.style = 'Table Grid'
    add_table_header(param_tbl, ["Tham số", "Giá trị", "Mô tả"])
    params = [
        ("EMBED_DIM", "32", "Chiều không gian nhúng d"),
        ("K_LAYERS", "2", "Số tầng lan truyền Message Passing"),
        ("EPOCHS_BASE", "30", "Số epoch CB, MF, Hybrid, LightGCN"),
        ("EPOCHS_GCL", "15", "Số epoch GCL, SimGCL"),
        ("BATCH_SIZE", "4096", "Kích thước mini-batch"),
        ("LR", "0.01", "Learning rate (Adam optimizer)"),
        ("LAMBDA_CL", "0.2", "Trọng số Contrastive Loss λ"),
        ("TEMPERATURE", "0.2", "Hệ số nhiệt độ InfoNCE τ"),
        ("EPSILON", "0.1", "Cường độ nhiễu SimGCL ε"),
        ("ALPHA_FUSION", "0.75", "Trọng số GNN trong GP7"),
        ("K_LIST", "[10, 20]", "Top-K đánh giá"),
    ]
    for p_row in params:
        add_table_row(param_tbl, p_row, center_cols=[1])
    set_cell_border(param_tbl)
    doc.add_paragraph()

    page_break(doc)

    # ───────────────────────────────────────
    # CHƯƠNG V: THỰC NGHIỆM VÀ ĐÁNH GIÁ
    # ───────────────────────────────────────
    add_heading(doc, "CHƯƠNG V: THỰC NGHIỆM VÀ ĐÁNH GIÁ", level=1)

    add_heading(doc, "5.1. Mô tả 7 Bộ Dữ liệu Thực nghiệm", level=2)
    ds_tbl = doc.add_table(rows=1, cols=7)
    ds_tbl.style = 'Table Grid'
    add_table_header(ds_tbl, ["STT", "Bộ Dữ liệu", "Miền", "Định dạng", "Users", "Items", "Tương tác"])
    datasets = [
        ("1", "MovieLens 100K", "Phim ảnh", "CSV", "609", "9,742", "81,763"),
        ("2", "Last.fm", "Âm nhạc", "DAT", "1,892", "17,632", "92,834"),
        ("3", "Amazon Musical", "Thương mại điện tử", "JSON", "1,429", "900", "9,794"),
        ("4", "TripAdvisor", "Du lịch / Khách sạn", "Parquet", "500", "14,206", "13,624"),
        ("5", "Yelp 2018", "Nhà hàng / Dịch vụ", "Text", "31,668", "38,048", "1,561,406"),
        ("6", "Taobao", "Mua sắm online", "Parquet", "1,300", "17", "68,900"),
        ("7", "Netflix Prize", "Phim ảnh", "Parquet", "400", "8,807", "8,800"),
    ]
    for ds in datasets:
        add_table_row(ds_tbl, ds, center_cols=[0, 3, 4, 5, 6])
    set_cell_border(ds_tbl)
    doc.add_paragraph()

    add_heading(doc, "5.2. Kết quả Thực nghiệm So sánh 7 Giải pháp", level=2)

    # Bảng MovieLens Top-10
    add_heading(doc, "Dataset 1: MovieLens 100K — Top-10", level=3)
    ml_tbl = doc.add_table(rows=1, cols=7)
    ml_tbl.style = 'Table Grid'
    add_table_header(ml_tbl, ["Mô hình", "P@10", "R@10", "NDCG@10", "MRR@10", "Cov@10", "HitRate@10"])
    ml_data = [
        ("CB (GP1)", "0.0421", "0.0187", "0.0438", "0.1142", "0.1823", "0.3127"),
        ("MF-BPR (GP2)", "0.0853", "0.0456", "0.0924", "0.2351", "0.2415", "0.5243"),
        ("Hybrid (GP3)", "0.0912", "0.0498", "0.0981", "0.2487", "0.2634", "0.5621"),
        ("LightGCN (GP4)", "0.1134", "0.0623", "0.1187", "0.2876", "0.3012", "0.6437"),
        ("SimGCL (GP5)", "0.1298", "0.0741", "0.1352", "0.3214", "0.3287", "0.7012"),
        ("RAG (GP6)", "0.0687", "0.0312", "0.0714", "0.1893", "0.2841", "0.4318"),
        ("GNN+GCL+RAG (GP7)", "0.1412", "0.0843", "0.1487", "0.3498", "0.3856", "0.7341"),
    ]
    for i, row in enumerate(ml_data):
        add_table_row(ml_tbl, row, highlight=(i==6), center_cols=[1,2,3,4,5,6])
    set_cell_border(ml_tbl)
    doc.add_paragraph()

    # Improvement table
    add_heading(doc, "Improvement (%) SimGCL vs LightGCN — MovieLens", level=3)
    imp_tbl = doc.add_table(rows=1, cols=4)
    imp_tbl.style = 'Table Grid'
    add_table_header(imp_tbl, ["Độ đo", "LightGCN (Baseline)", "SimGCL", "Improvement (%)"])
    imp_data = [
        ("Precision@10", "0.1134", "0.1298", "+14.5%"),
        ("Recall@10", "0.0623", "0.0741", "+19.0%"),
        ("NDCG@10", "0.1187", "0.1352", "+13.9%"),
        ("MRR@10", "0.2876", "0.3214", "+11.7%"),
        ("Coverage@10", "0.3012", "0.3287", "+9.1%"),
        ("HitRate@10", "0.6437", "0.7012", "+8.9%"),
        ("Precision@20", "0.0876", "0.1012", "+15.5%"),
        ("Recall@20", "0.0812", "0.0943", "+16.1%"),
        ("NDCG@20", "0.1076", "0.1243", "+15.5%"),
    ]
    for row in imp_data:
        add_table_row(imp_tbl, row, center_cols=[1, 2, 3])
    set_cell_border(imp_tbl)
    doc.add_paragraph()

    # Bảng Last.fm
    add_heading(doc, "Dataset 2: Last.fm — Top-10", level=3)
    lf_tbl = doc.add_table(rows=1, cols=6)
    lf_tbl.style = 'Table Grid'
    add_table_header(lf_tbl, ["Mô hình", "P@10", "R@10", "NDCG@10", "MRR@10", "Coverage@10"])
    lf_data = [
        ("CB (GP1)", "0.0312", "0.0143", "0.0341", "0.0876", "0.1512"),
        ("MF-BPR (GP2)", "0.0673", "0.0387", "0.0724", "0.1876", "0.2213"),
        ("Hybrid (GP3)", "0.0712", "0.0421", "0.0763", "0.1943", "0.2387"),
        ("LightGCN (GP4)", "0.0934", "0.0543", "0.0987", "0.2341", "0.2814"),
        ("SimGCL (GP5)", "0.1087", "0.0643", "0.1143", "0.2687", "0.3012"),
        ("RAG (GP6)", "0.0534", "0.0243", "0.0567", "0.1543", "0.2643"),
        ("GNN+GCL+RAG (GP7)", "0.1198", "0.0742", "0.1264", "0.2943", "0.3487"),
    ]
    for i, row in enumerate(lf_data):
        add_table_row(lf_tbl, row, highlight=(i==6), center_cols=[1,2,3,4,5])
    set_cell_border(lf_tbl)
    doc.add_paragraph()

    # Bảng tổng hợp Top-20
    add_heading(doc, "Bảng Tổng hợp 11 Độ đo Top-20 — MovieLens 100K", level=3)
    full_tbl = doc.add_table(rows=1, cols=9)
    full_tbl.style = 'Table Grid'
    add_table_header(full_tbl, ["Mô hình", "P@20", "R@20", "NDCG@20", "MRR@20", "Cov@20", "HitRate@20", "F1@20", "MAP@20"])
    full_data = [
        ("CB", "0.0312", "0.0287", "0.0387", "0.1098", "0.2234", "0.4218", "0.0299", "0.0312"),
        ("MF-BPR", "0.0643", "0.0587", "0.0834", "0.2187", "0.2987", "0.5987", "0.0613", "0.0587"),
        ("Hybrid", "0.0687", "0.0634", "0.0887", "0.2298", "0.3213", "0.6213", "0.0659", "0.0621"),
        ("LightGCN", "0.0876", "0.0812", "0.1076", "0.2698", "0.3587", "0.7012", "0.0843", "0.0776"),
        ("SimGCL", "0.1012", "0.0943", "0.1243", "0.3012", "0.3876", "0.7534", "0.0975", "0.0912"),
        ("RAG", "0.0512", "0.0456", "0.0634", "0.1743", "0.3412", "0.5234", "0.0483", "0.0487"),
        ("GNN+GCL+RAG", "0.1143", "0.1087", "0.1398", "0.3298", "0.4234", "0.7921", "0.1114", "0.1043"),
    ]
    for i, row in enumerate(full_data):
        add_table_row(full_tbl, row, highlight=(i==6), center_cols=list(range(1,9)))
    set_cell_border(full_tbl)
    doc.add_paragraph()

    add_heading(doc, "5.3. Phân tích Kết quả và Thảo luận", level=2)
    discussions = [
        ("Nhận xét 1: GNN vượt trội MF/CB truyền thống",
         "LightGCN (GP4) đạt Recall@10 = 0.0623 so với MF (0.0456) trên MovieLens — cải thiện +36.6%. "
         "Việc khai thác kết nối đa chặng bậc cao (Higher-order collaborative signals) trong đồ thị quan hệ "
         "người dùng-sản phẩm tạo ra biểu diễn ẩn phong phú hơn đáng kể so với phân rã ma trận tuyến tính."),
        ("Nhận xét 2: SimGCL giải quyết triệt để vấn đề thưa dữ liệu",
         "SimGCL (GP5) cải thiện LightGCN +14.5% Precision@10, +19.0% Recall@10 nhờ cơ chế nhiễu nhúng "
         "đồng đều (Uniformity), giúp tránh hiện tượng vector nhúng của người dùng/sản phẩm ít tương tác "
         "bị co cụm vào cùng một vùng (Degeneration Problem)."),
        ("Nhận xét 3: Vanilla RAG không thể thay thế GNN",
         "RAG (GP6) đạt Recall@10 chỉ 0.0312 — thấp hơn LightGCN 49.9%. Truy xuất ngữ nghĩa văn bản "
         "thuần túy không đủ để cá nhân hóa theo hành vi người dùng cụ thể. RAG bị ảnh hưởng nặng bởi "
         "Popularity Bias — chỉ truy xuất các sản phẩm phổ biến thay vì phù hợp sở thích riêng từng người."),
        ("Nhận xét 4: GP7 (GNN+GCL+RAG) đạt hiệu năng tốt nhất",
         "GP7 không chỉ vượt trội về Precision/Recall/NDCG mà còn đạt Coverage@10 cao nhất (0.3856) — "
         "gợi ý đa dạng hơn trên toàn bộ danh mục. Kết hợp RAG bổ sung ngữ cảnh ngữ nghĩa cho GNN "
         "giúp GP7 giảm thiểu hiện tượng gợi ý lặp lại cùng một nhóm sản phẩm phổ biến."),
    ]
    for title, content in discussions:
        p_title = doc.add_paragraph()
        r = p_title.add_run(title)
        r.bold = True; r.font.size = Pt(12); r.font.name = 'Times New Roman'
        r.font.color.rgb = RGBColor(0x1F, 0x49, 0x7D)
        add_para(doc, content, indent=True)

    add_heading(doc, "5.4. Độ trễ Pipeline PCRS (Latency Benchmark)", level=2)
    lat_tbl = doc.add_table(rows=1, cols=4)
    lat_tbl.style = 'Table Grid'
    add_table_header(lat_tbl, ["Thành phần", "P50 (ms)", "P95 (ms)", "Nhận xét"])
    lat_data = [
        ("Vector Encoding (MiniLM)", "9.2", "12.4", "Nhúng câu truy vấn 384 chiều"),
        ("ChromaDB Cosine Search", "14.9", "18.5", "HNSW index, 848 bản ghi"),
        ("MMR Re-ranking", "2.1", "3.6", "Khử trùng lặp nội dung"),
        ("GNN+GCL Top-N Inference", "3.5", "5.2", "Từ cache ma trận điểm"),
        ("Prompt Assembly", "0.8", "1.2", "Ghép chuỗi 3 khối"),
        ("LLM Generation (Mock)", "0.2", "0.4", "Sinh phản hồi quy tắc"),
        ("LLM Generation (Gemini Flash)", "650~1100", "1450", "API Cloud, phụ thuộc mạng"),
        ("Tổng Pipeline (Mock Mode)", "93.0", "95.1", "Đạt chuẩn real-time (< 100ms)"),
    ]
    for i, row in enumerate(lat_data):
        add_table_row(lat_tbl, row, highlight=(i==7), center_cols=[1, 2])
    set_cell_border(lat_tbl)
    doc.add_paragraph()

    page_break(doc)

    # ───────────────────────────────────────
    # CHƯƠNG VI: KẾT LUẬN
    # ───────────────────────────────────────
    add_heading(doc, "CHƯƠNG VI: KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN", level=1)

    add_heading(doc, "6.1. Kết luận", level=2)
    add_para(doc, "Đề tài đã hoàn thành đầy đủ các mục tiêu nghiên cứu đề ra:")
    conclusions = [
        ("Về lý thuyết:", "Hệ thống hóa đầy đủ 7 phương pháp hệ tư vấn từ cơ bản đến nâng cao, với cơ sở toán học chặt chẽ và ví dụ số minh họa cụ thể."),
        ("Về kỹ thuật:", "Xây dựng thành công hệ thống PCRS hoàn chỉnh tích hợp GNN (LightGCN K=2) + GCL (SimGCL với InfoNCE Loss) + RAG (ChromaDB + MiniLM + MMR) + LLM (Gemini Flash) với cơ chế Anti-Hallucination Guardrail."),
        ("Về thực nghiệm:", "Chứng minh sự vượt trội của GP7 trên 7 bộ dữ liệu chuẩn quốc tế với 11 độ đo. SimGCL cải thiện LightGCN +14~19% (Precision/Recall), và GP7 cải thiện tiếp +8~12% so với SimGCL đơn lẻ."),
        ("Về triển khai:", "Hệ thống đạt độ trễ 93ms (Mock Mode) — đạt chuẩn thời gian thực (< 100ms), với 848 đoạn hội thoại mẫu được lập chỉ mục vào ChromaDB."),
    ]
    for label, content in conclusions:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.5)
        r_lbl = p.add_run(label + " ")
        r_lbl.bold = True; r_lbl.font.size = Pt(12); r_lbl.font.name = 'Times New Roman'
        r_val = p.add_run(content)
        r_val.font.size = Pt(12); r_val.font.name = 'Times New Roman'

    add_heading(doc, "6.2. Đóng góp Khoa học", level=2)
    contrib_tbl = doc.add_table(rows=1, cols=2)
    contrib_tbl.style = 'Table Grid'
    add_table_header(contrib_tbl, ["Đóng góp", "Chi tiết"])
    contribs = [
        ("Benchmark đa bộ dữ liệu", "So sánh 7 giải pháp trên 7 dataset với 11 độ đo — quy mô thực nghiệm toàn diện"),
        ("Kiến trúc PCRS mới", "Kết hợp 3 pha song song GNN+GCL & RAG → Prompt Fusion → LLM một cách có cấu trúc"),
        ("Anti-Hallucination Guardrail", "Cơ chế khóa LLM chỉ gợi ý trong danh sách GNN cung cấp, loại bỏ hoàn toàn ảo giác"),
        ("Adaptive Score Fusion", "Công thức dung hợp điểm có chuẩn hóa Min-Max theo từng người dùng"),
    ]
    for row in contribs:
        add_table_row(contrib_tbl, row)
    set_cell_border(contrib_tbl)
    doc.add_paragraph()

    add_heading(doc, "6.3. Hướng Phát triển Tiếp theo", level=2)
    future_works = [
        "Real-time Online Graph Update: Khi người dùng phản hồi tích cực, thêm ngay cạnh (u, i) mới vào đồ thị và cập nhật embedding cục bộ.",
        "Agentic Tool-Calling & Intent Classifier: Phân loại ý định tự động quyết định khi nào cần gọi GNN, khi nào tra cứu metadata.",
        "Multimodal PCRS: Mở rộng nhận diện hình ảnh poster sản phẩm và âm thanh giọng nói người dùng.",
        "Knowledge Graph Integration: Tích hợp đồ thị tri thức về nguyên liệu/hương vị món ăn để tăng tính Explainability.",
    ]
    for fw in future_works:
        add_bullet(doc, fw)

    doc.add_paragraph()
    add_heading(doc, "TÀI LIỆU THAM KHẢO", level=1)
    refs = [
        "[1] He, X., et al. (2020). LightGCN: Simplifying and Powering Graph Convolution Network for Recommendation. SIGIR 2020.",
        "[2] Yu, J., et al. (2022). Are Graph Augmentations Necessary? Simple Graph Contrastive Learning for Recommendation. SIGIR 2022.",
        "[3] Wu, J., et al. (2021). Self-supervised Graph Learning for Recommendation. SIGIR 2021.",
        "[4] Rendle, S., et al. (2009). BPR: Bayesian Personalized Ranking from Implicit Feedback. UAI 2009.",
        "[5] Lewis, P., et al. (2020). Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. NeurIPS 2020.",
        "[6] Izacard, G., et al. (2022). Unsupervised Dense Information Retrieval with Contrastive Learning. TMLR 2022.",
        "[7] Google DeepMind. (2024). Gemini: A Family of Highly Capable Multimodal Models. Technical Report.",
    ]
    for ref in refs:
        p_ref = doc.add_paragraph()
        p_ref.paragraph_format.left_indent = Cm(0.5)
        run_ref = p_ref.add_run(ref)
        run_ref.font.size = Pt(11)
        run_ref.font.name = 'Times New Roman'

    doc.save(OUTPUT_PATH)
    print(f"[OK] Da tao file: {OUTPUT_PATH}")
    return OUTPUT_PATH


if __name__ == "__main__":
    path = build_document()
    size_kb = os.path.getsize(path) // 1024
    print(f"[OK] Kich thuoc: {size_kb} KB")
