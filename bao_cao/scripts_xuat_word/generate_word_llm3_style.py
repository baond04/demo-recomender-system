# -*- coding: utf-8 -*-
"""
generate_word_llm3_style.py
Xuất file Word (DOCX) hoàn hảo từ BAO_CAO_TAI_CAU_TRUC_2_CHUONG.md
- KHÔNG sinh trang bìa (Cover Page)
- KHÔNG sinh mục lục (Table of Contents)
- Tích hợp Native Office Math (OMML) chuẩn Microsoft Word
- Đầu đề 1, 2, 3 chuẩn Word Heading (style='Heading 1', 'Heading 2', 'Heading 3') với chữ màu ĐEN
- Bảng biểu chuẩn bảng trắng chữ đen, không tô màu nền, in đậm nội dung
- Tích hợp đầy đủ các sơ đồ kiến trúc vector/ảnh chất lượng cao
"""

import sys
import os
import re
import docx
from docx import Document
from docx.shared import Pt, Cm, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn, nsdecls
from docx.oxml import OxmlElement, parse_xml

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

import latex2mathml.converter
from lxml import etree

# ─────────────────────────────────────────────────────────────
# 1. CẤU HÌNH MATHML -> OMML
# ─────────────────────────────────────────────────────────────
XSLT_PATH = r'C:\Program Files\Microsoft Office\root\Office16\MML2OMML.XSL'
if os.path.exists(XSLT_PATH):
    xslt_doc = etree.parse(XSLT_PATH)
    mml_transform = etree.XSLT(xslt_doc)
else:
    mml_transform = None

UNICODE_MATH_MAP = {
    r'\mathcal{U}': '𝒰', r'\mathcal{I}': 'ℐ', r'\mathcal{A}': '𝒜',
    r'\mathcal{G}': '𝒢', r'\mathcal{V}': '𝒱', r'\mathcal{E}': 'ℰ',
    r'\mathcal{M}': 'ℳ', r'\mathcal{S}': '𝒮', r'\mathcal{L}': 'ℒ',
    r'\mathcal{D}': '𝒟', r'\mathbf{R}': 'R', r'\mathbf{A}': 'A',
    r'\mathbf{D}': 'D', r'\mathbf{e}': 'e', r'\mathbf{z}': 'z',
    r'\hat{\mathbf{A}}': 'Â', r'\hat{y}': 'ŷ', r'\hat{\mathcal{I}}': 'Î',
    r'\in': '∈', r'\cup': '∪', r'\times': '×', r'\top': 'ᵀ',
    r'\mathbb{R}': 'ℝ', r'\dots': '…', r'\ldots': '…',
    r'\sum': '∑', r'\sqrt': '√', r'\alpha': 'α', r'\beta': 'β',
    r'\lambda': 'λ', r'\tau': 'τ', r'\epsilon': 'ε', r'\Theta': 'Θ',
    r'\sigma': 'σ', r'\Delta': 'Δ', r'\approx': '≈', r'\to': '→',
    r'\le': '≤', r'\ge': '≥', r'\neq': '≠', r'\vert': '|'
}

def clean_latex_fallback(latex_code):
    s = latex_code
    for k, v in UNICODE_MATH_MAP.items():
        s = s.replace(k, v)
    s = re.sub(r'\\mathbf\{([A-Za-z0-9]+)\}', r'\1', s)
    s = re.sub(r'\\mathcal\{([A-Za-z0-9]+)\}', r'\1', s)
    s = re.sub(r'\\mathrm\{([A-Za-z0-9]+)\}', r'\1', s)
    s = re.sub(r'\\text\{([^\}]+)\}', r'\1', s)
    s = s.replace('\\', '').replace('{', '').replace('}', '')
    return s

def add_math(paragraph, latex_code):
    """Chuyển đổi công thức LaTeX sang OMML native Word hoặc fallback sạch."""
    if not mml_transform:
        r = paragraph.add_run(clean_latex_fallback(latex_code))
        r.font.name = 'Cambria Math'
        return False

    clean = latex_code.strip()
    clean = re.sub(r'\\tag\{.*?\}', '', clean).strip()
    try:
        mathml = latex2mathml.converter.convert(clean)
        tree = etree.fromstring(mathml)
        omml = mml_transform(tree)
        omml_bytes = etree.tostring(omml)
        omml_element = parse_xml(omml_bytes)
        paragraph._p.append(omml_element)
        return True
    except Exception:
        fallback_text = clean_latex_fallback(clean)
        r = paragraph.add_run(fallback_text)
        r.font.name = 'Cambria Math'
        r.font.italic = True
        return False

# ─────────────────────────────────────────────────────────────
# 2. HELPER FUNCTIONS CHO TABLE, CELL & BORDER
# ─────────────────────────────────────────────────────────────
def create_element(name):
    return OxmlElement(name)

def set_cell_background(cell, hex_color="FFFFFF"):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = create_element('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), hex_color)
    tcPr.append(shd)

def set_cell_margins(cell, top=90, bottom=90, left=120, right=120):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = create_element('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = create_element(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def set_table_borders(table, color="000000", sz="6"):
    """Đặt viền đen thanh lịch chuẩn ECMA-376 schema cho bảng."""
    tblPr = table._tbl.tblPr
    for el in tblPr.findall(qn('w:tblBorders')):
        tblPr.remove(el)
    
    borders = parse_xml(f'''
        <w:tblBorders {nsdecls("w")}>
            <w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>
            <w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>
            <w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>
            <w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>
            <w:insideH w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>
            <w:insideV w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>
        </w:tblBorders>
    ''')
    inserted = False
    for tag in ['w:shd', 'w:tblLayout', 'w:tblCellMar', 'w:tblLook']:
        target = tblPr.find(qn(tag))
        if target is not None:
            target.addprevious(borders)
            inserted = True
            break
    if not inserted:
        tblPr.append(borders)

def make_row_header(row):
    """Lặp lại tiêu đề bảng khi sang trang mới."""
    trPr = row._tr.get_or_add_trPr()
    if trPr.find(qn('w:tblHeader')) is None:
        trPr.append(create_element('w:tblHeader'))

def make_row_cant_split(row):
    """Không cắt đôi dòng bảng giữa 2 trang."""
    trPr = row._tr.get_or_add_trPr()
    if trPr.find(qn('w:cantSplit')) is None:
        trPr.append(create_element('w:cantSplit'))

def add_page_number(run):
    """Chèn số trang tự động chuẩn Office OpenXML."""
    fldSimple = OxmlElement('w:fldSimple')
    fldSimple.set(qn('w:instr'), 'PAGE')
    run._r.append(fldSimple)

# ─────────────────────────────────────────────────────────────
# 3. TEXT PARSER (BOLD, ITALIC, INLINE MATH, CODE)
# ─────────────────────────────────────────────────────────────
def add_formatted_text(paragraph, text, is_header=False, default_color=None, base_font_size=None, is_bold=False):
    if default_color is None:
        default_color = RGBColor(0x00, 0x00, 0x00)

    text = text.replace('&nbsp;', ' ')
    tokens = re.split(r'(\$(?:\\\$|[^\$])+\$)', text)
    for token in tokens:
        if not token:
            continue
        if token.startswith('$') and token.endswith('$') and len(token) > 1:
            latex_expr = token[1:-1]
            add_math(paragraph, latex_expr)
        else:
            sub_tokens = re.split(r'(\*\*.*?\*\*)', token)
            for st in sub_tokens:
                if not st:
                    continue
                if st.startswith('**') and st.endswith('**'):
                    run = paragraph.add_run(st[2:-2])
                    run.font.name = 'Times New Roman'
                    run.font.bold = True
                    if base_font_size:
                        run.font.size = base_font_size
                    run.font.color.rgb = default_color
                else:
                    clean_st = st.replace('`', '')
                    run = paragraph.add_run(clean_st)
                    run.font.name = 'Times New Roman'
                    if is_bold or is_header:
                        run.font.bold = True
                    if base_font_size:
                        run.font.size = base_font_size
                    run.font.color.rgb = default_color

def split_table_row(line):
    raw = line.strip()
    if raw.startswith('|'): raw = raw[1:]
    if raw.endswith('|'): raw = raw[:-1]
    
    cells = []
    current = []
    in_math = False
    i = 0
    n = len(raw)
    while i < n:
        ch = raw[i]
        if ch == '\\':
            if i + 1 < n and raw[i+1] == '$':
                current.append('$')
                i += 2
                continue
            else:
                current.append(ch)
                i += 1
                continue
        elif ch == '$':
            in_math = not in_math
            current.append(ch)
            i += 1
            continue
        elif ch == '|' and not in_math:
            cells.append("".join(current).strip())
            current = []
            i += 1
            continue
        else:
            current.append(ch)
            i += 1
            
    cells.append("".join(current).strip())
    return cells

# ─────────────────────────────────────────────────────────────
# 4. CHƯƠNG TRÌNH BIÊN DỊCH CHÍNH (COMPILER)
# ─────────────────────────────────────────────────────────────
def generate_docx(md_path, docx_path, images_dir):
    print(f"BẮT ĐẦU TẠO BÁO CÁO WORD THEO YÊU CẦU ĐẦU ĐỀ 1,2,3 & BẢNG TRẮNG CHỮ ĐEN...")
    doc = Document()

    # Căn lề chuẩn đồ án PTIT: Top 2.0cm, Bottom 2.0cm, Left 3.0cm, Right 2.0cm
    section = doc.sections[0]
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(2.0)
    section.left_margin = Cm(3.0)
    section.right_margin = Cm(2.0)
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)

    # Đánh số trang ở Footer
    footer = section.footer
    f_p = footer.paragraphs[0]
    f_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    f_run = f_p.add_run("Trang ")
    f_run.font.name = 'Times New Roman'
    f_run.font.size = Pt(9.5)
    f_run.font.color.rgb = RGBColor(0x88, 0x88, 0x88)
    add_page_number(f_p.add_run())

    # Header trang nhẹ nhàng
    header = section.header
    h_p = header.paragraphs[0]
    h_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    h_run = h_p.add_run("Báo cáo Nghiên cứu & Thực nghiệm Chuyên sâu — Khóa luận Tốt nghiệp PTIT")
    h_run.font.name = 'Times New Roman'
    h_run.font.size = Pt(8.5)
    h_run.font.italic = True
    h_run.font.color.rgb = RGBColor(0x99, 0x99, 0x99)

    # Cấu hình Base style Normal
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Times New Roman'
    normal_style.font.size = Pt(12)
    normal_style.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
    normal_style.paragraph_format.line_spacing = 1.25
    normal_style.paragraph_format.space_after = Pt(4.5)

    # Cấu hình các style Headings chuẩn Word sang màu ĐEN
    heading_configs = [
        ('Heading 1', 15.0, True, False, 16, 8),
        ('Heading 2', 13.5, True, False, 14, 6),
        ('Heading 3', 12.5, True, False, 10, 4),
        ('Heading 4', 12.0, True, True, 8, 3),
        ('Heading 5', 11.5, True, False, 6, 2),
    ]
    for h_name, sz, is_b, is_it, sp_b, sp_a in heading_configs:
        try:
            st = doc.styles[h_name]
            st.font.name = 'Times New Roman'
            st.font.size = Pt(sz)
            st.font.bold = is_b
            st.font.italic = is_it
            st.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
            st.paragraph_format.line_spacing = 1.25
            st.paragraph_format.space_before = Pt(sp_b)
            st.paragraph_format.space_after = Pt(sp_a)
            st.paragraph_format.keep_with_next = True
        except Exception:
            pass

    with open(md_path, 'r', encoding='utf-8') as f:
        content = f.read()

    lines = content.split('\n')
    i = 0
    in_code_block = False
    code_lines = []
    first_chapter = True

    # Bản đồ hình vẽ sang file ảnh PNG trích xuất từ LLM3 và ảnh vẽ mới
    image_map = {
        'Hinh_1_1_Input_Process_Output.drawio': ('Hinh_1_1_Input_Process_Output.png', 15.6, 'Hình 1.1: Sơ đồ mô hình hóa luồng xử lý Input – Process – Output của Trợ lý hội thoại AI nhà hàng'),
        'PCRS_Architecture.drawio': ('image4.png', 15.6, 'Hình 2.1: Sơ đồ kiến trúc tổng thể mô hình lai GNN – GCL – RAG (PCRS) cho Trợ lý hội thoại AI nhà hàng'),
        'Hinh_1_1_Bipartite_Graph.drawio': ('image2.png', 14.2, 'Hình 2.2: Mô hình đồ thị hai phía Khách hàng – Món ăn (Bipartite User-Item Graph) và các liên kết tương tác'),
        'Hinh_2_1_Collaborative_Signal_2hop.drawio': ('image3.png', 14.2, 'Hình 2.3: Cơ chế lan truyền tín hiệu cộng tác 2-hop và 3-hop trên đồ thị ẩm thực'),
        'Hinh_2_2_LightGCN_Architecture.drawio': ('image6.png', 15.6, 'Hình 2.4: Kiến trúc gom tụ láng giềng đa tầng và hàm kết hợp Readout của LightGCN'),
        'Hinh_3_1_GCL_Framework_Principle.drawio': ('image7.png', 15.6, 'Hình 2.5: Khung nguyên lý học tương phản đồ thị (Graph Contrastive Learning Framework)'),
        'Hinh_3_2_SimGCL_JointLoss_Architecture.drawio': ('image8.png', 15.2, 'Hình 2.6: Kiến trúc huấn luyện liên hợp Joint Multi-Task Loss của mô hình SimGCL'),
    }

    while i < len(lines):
        line = lines[i]

        # Kiểm tra nếu là dòng tham chiếu ảnh drawio
        matched_img = None
        for drawio_name, (img_fname, width_cm, caption_text) in image_map.items():
            if drawio_name in line:
                matched_img = (img_fname, width_cm, caption_text)
                break

        if matched_img:
            img_fname, width_cm, caption_text = matched_img
            img_full_path = os.path.join(images_dir, img_fname)
            if os.path.exists(img_full_path):
                # Bảng 1x1 bo viền cho ảnh
                img_tbl = doc.add_table(rows=1, cols=1)
                img_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
                cell = img_tbl.cell(0, 0)
                set_cell_background(cell, "FFFFFF")
                set_table_borders(img_tbl, color="000000", sz="4")
                set_cell_margins(cell, top=80, bottom=80, left=80, right=80)
                
                p_img = cell.paragraphs[0]
                p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_img.paragraph_format.space_after = Pt(2)
                p_img.paragraph_format.space_before = Pt(2)
                run_img = p_img.add_run()
                run_img.add_picture(img_full_path, width=Cm(width_cm))
                
                p_cap = doc.add_paragraph()
                p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_cap.paragraph_format.space_before = Pt(4)
                p_cap.paragraph_format.space_after = Pt(10)
                r_cap = p_cap.add_run(caption_text)
                r_cap.font.name = 'Times New Roman'
                r_cap.font.size = Pt(10.5)
                r_cap.font.bold = True
                r_cap.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
            i += 1
            continue

        # Khối mã nguồn Code Block
        if line.startswith('```'):
            if not in_code_block:
                in_code_block = True
                code_lines = []
                i += 1
                continue
            else:
                in_code_block = False
                code_text = '\n'.join(code_lines)
                table = doc.add_table(rows=1, cols=1)
                table.alignment = WD_TABLE_ALIGNMENT.CENTER
                cell = table.cell(0, 0)
                set_cell_background(cell, "FFFFFF")
                set_table_borders(table, color="000000", sz="4")
                set_cell_margins(cell, top=100, bottom=100, left=150, right=150)
                p = cell.paragraphs[0]
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.15
                run = p.add_run(code_text)
                run.font.name = 'Consolas'
                run.font.size = Pt(9.5)
                run.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
                p_sp = doc.add_paragraph()
                p_sp.paragraph_format.space_after = Pt(4)
                i += 1
                continue

        if in_code_block:
            code_lines.append(line)
            i += 1
            continue

        # Xử lý ngắt trang chủ động
        if '<div style="page-break-after: always;"></div>' in line or '\\pagebreak' in line or line.strip() == '[PAGE_BREAK]':
            doc.add_page_break()
            i += 1
            continue

        # Markdown Table -> Bảng Trắng Chữ Đen, Viền Đen, In Đậm
        if '|' in line and i + 1 < len(lines) and re.match(r'^\s*\|?\s*[-:]+[-| :]*\|?\s*$', lines[i+1]):
            table_lines = [line]
            i += 2
            while i < len(lines) and '|' in lines[i] and lines[i].strip():
                table_lines.append(lines[i])
                i += 1

            parsed_rows = [split_table_row(tl) for tl in table_lines]
            if parsed_rows:
                num_cols = max(len(r) for r in parsed_rows)
                tbl = doc.add_table(rows=len(parsed_rows), cols=num_cols)
                tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
                set_table_borders(tbl, color="000000", sz="6")

                # Thiết lập lặp lại tiêu đề trên từng trang và không cắt đôi hàng
                make_row_header(tbl.rows[0])
                for row in tbl.rows:
                    make_row_cant_split(row)

                is_notation_tbl = (parsed_rows[0][0] == 'Ký hiệu' and num_cols == 3)
                tbl_widths = None
                if is_notation_tbl:
                    tbl_widths = [Cm(3.0), Cm(5.5), Cm(7.5)]
                    tbl.autofit = False

                for r_idx, row_data in enumerate(parsed_rows):
                    is_header = (r_idx == 0)
                    for c_idx in range(num_cols):
                        cell = tbl.cell(r_idx, c_idx)
                        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                        if tbl_widths and c_idx < len(tbl_widths):
                            cell.width = tbl_widths[c_idx]
                        set_cell_margins(cell, top=80, bottom=80, left=100, right=100)
                        val = row_data[c_idx] if c_idx < len(row_data) else ""

                        p = cell.paragraphs[0]
                        p.paragraph_format.space_after = Pt(2)
                        p.paragraph_format.space_before = Pt(1)
                        p.paragraph_format.line_spacing = 1.15

                        if is_header:
                            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                            add_formatted_text(p, val, is_header=True, default_color=RGBColor(0x00, 0x00, 0x00), base_font_size=Pt(10.0), is_bold=True)
                        else:
                            if is_notation_tbl:
                                if c_idx == 0:
                                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                                else:
                                    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                            elif c_idx == 0 and num_cols > 3:
                                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                            elif any(metric in val for metric in ['0.', '%', 'P50', 'P95']):
                                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                            else:
                                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                            
                            # In đậm cột đầu tiên của các bảng so sánh/kết quả
                            bold_col = (c_idx == 0 and not is_notation_tbl)
                            add_formatted_text(p, val, is_header=False, default_color=RGBColor(0x00, 0x00, 0x00), base_font_size=Pt(9.5), is_bold=bold_col)
                p_sp = doc.add_paragraph()
                p_sp.paragraph_format.space_after = Pt(4)
            continue

        # Display Math ($$ ... $$)
        if line.strip().startswith('$$'):
            eq_raw = line.strip().strip('$').strip()
            tag_match = re.search(r'\\tag\{(.*?)\}', eq_raw)
            tag_text = tag_match.group(1) if tag_match else None
            eq_clean = re.sub(r'\\tag\{.*?\}', '', eq_raw).strip()

            if tag_text:
                eq_tbl = doc.add_table(rows=1, cols=2)
                eq_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
                eq_tbl.autofit = False
                eq_tbl.columns[0].width = Inches(5.4)
                eq_tbl.columns[1].width = Inches(1.1)
                
                cell_eq = eq_tbl.cell(0, 0)
                p_eq = cell_eq.paragraphs[0]
                p_eq.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_eq.paragraph_format.space_before = Pt(3)
                p_eq.paragraph_format.space_after = Pt(3)
                add_math(p_eq, eq_clean)

                cell_tag = eq_tbl.cell(0, 1)
                p_tag = cell_tag.paragraphs[0]
                p_tag.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                p_tag.paragraph_format.space_before = Pt(3)
                p_tag.paragraph_format.space_after = Pt(3)
                r_tag = p_tag.add_run(f"({tag_text})")
                r_tag.font.name = 'Times New Roman'
                r_tag.font.size = Pt(11)
                r_tag.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
            else:
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(6)
                p.paragraph_format.space_after = Pt(6)
                add_math(p, eq_clean)

            i += 1
            continue

        # Heading 1 (# CHƯƠNG ...) -> Word Style 'Heading 1' Chữ ĐEN
        if line.startswith('# '):
            text = line[2:].strip()
            if "CHƯƠNG" in text.upper():
                if not first_chapter:
                    doc.add_page_break()
                first_chapter = False
                p = doc.add_paragraph(style='Heading 1')
                p.paragraph_format.space_before = Pt(16)
                p.paragraph_format.space_after = Pt(10)
                add_formatted_text(p, text, default_color=RGBColor(0x00, 0x00, 0x00), base_font_size=Pt(15), is_bold=True)
            elif "NGHIÊN CỨU" in text.upper():
                p = doc.add_paragraph(style='Heading 1')
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(18)
                p.paragraph_format.space_after = Pt(8)
                add_formatted_text(p, text, default_color=RGBColor(0x00, 0x00, 0x00), base_font_size=Pt(16), is_bold=True)
            else:
                p = doc.add_paragraph(style='Heading 1')
                p.paragraph_format.space_before = Pt(14)
                p.paragraph_format.space_after = Pt(8)
                add_formatted_text(p, text, default_color=RGBColor(0x00, 0x00, 0x00), base_font_size=Pt(14), is_bold=True)
            i += 1
            continue

        # Heading 2 (## ...) -> Word Style 'Heading 2' Chữ ĐEN
        if line.startswith('## '):
            text = line[3:].strip()
            p = doc.add_paragraph(style='Heading 2')
            if "BÁO CÁO NGHIÊN CỨU" in text.upper():
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(4)
                p.paragraph_format.space_after = Pt(14)
                add_formatted_text(p, text, default_color=RGBColor(0x00, 0x00, 0x00), base_font_size=Pt(13.5), is_bold=True)
            else:
                p.paragraph_format.space_before = Pt(14)
                p.paragraph_format.space_after = Pt(6)
                add_formatted_text(p, text, default_color=RGBColor(0x00, 0x00, 0x00), base_font_size=Pt(13.5), is_bold=True)
            i += 1
            continue

        # Heading 3 (### ...) -> Word Style 'Heading 3' Chữ ĐEN
        if line.startswith('### '):
            text = line[4:].strip()
            p = doc.add_paragraph(style='Heading 3')
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(4)
            add_formatted_text(p, text, default_color=RGBColor(0x00, 0x00, 0x00), base_font_size=Pt(12.5), is_bold=True)
            i += 1
            continue

        # Heading 4 (#### ...) -> Word Style 'Heading 4' Chữ ĐEN
        if line.startswith('#### '):
            text = line[5:].strip()
            p = doc.add_paragraph(style='Heading 4')
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(3)
            add_formatted_text(p, text, default_color=RGBColor(0x00, 0x00, 0x00), base_font_size=Pt(12.0), is_bold=True)
            i += 1
            continue

        # Heading 5 (##### ...) -> Word Style 'Heading 5' Chữ ĐEN
        if line.startswith('##### '):
            text = line[6:].strip()
            p = doc.add_paragraph(style='Heading 5')
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(2)
            add_formatted_text(p, text, default_color=RGBColor(0x00, 0x00, 0x00), base_font_size=Pt(11.5), is_bold=True)
            i += 1
            continue

        # Blockquote (> ...) -> Hộp Callout nền trắng viền đen (Gộp các dòng liên tiếp)
        if line.startswith('> '):
            bq_lines = []
            while i < len(lines) and lines[i].startswith('> '):
                bq_lines.append(lines[i][2:].strip().replace('&nbsp;', ' '))
                i += 1

            table = doc.add_table(rows=1, cols=1)
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            table.autofit = False
            cell = table.cell(0, 0)
            cell.width = Cm(16.0)
            
            tcPr = cell._tc.get_or_add_tcPr()
            tblBorders = create_element('w:tcBorders')
            left_b = create_element('w:left')
            left_b.set(qn('w:val'), 'single')
            left_b.set(qn('w:sz'), '24')
            left_b.set(qn('w:space'), '0')
            left_b.set(qn('w:color'), '000000')
            tblBorders.append(left_b)
            for side in ['top', 'bottom', 'right']:
                b = create_element(f'w:{side}')
                b.set(qn('w:val'), 'none')
                tblBorders.append(b)
            tcPr.append(tblBorders)
            set_cell_margins(cell, top=80, bottom=80, left=140, right=140)

            for idx_p, bq_text in enumerate(bq_lines):
                if idx_p == 0:
                    p = cell.paragraphs[0]
                else:
                    p = cell.add_paragraph()
                p.paragraph_format.space_before = Pt(1)
                p.paragraph_format.space_after = Pt(2)
                p.paragraph_format.line_spacing = 1.15
                add_formatted_text(p, bq_text, is_header=False, default_color=RGBColor(0x00, 0x00, 0x00), base_font_size=Pt(10.5))
                for run in p.runs:
                    if not run.font.bold:
                        run.font.italic = True
                        run.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

            p_sp = doc.add_paragraph()
            p_sp.paragraph_format.space_after = Pt(3)
            continue

        # Đường kẻ ngang (---)
        if line.strip() in ['---', '***', '___']:
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(6)
            run = p.add_run('—' * 55)
            run.font.color.rgb = RGBColor(0x88, 0x88, 0x88)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            i += 1
            continue

        # Bullet List Item
        if line.strip().startswith(('-', '*', '+')) and not line.strip().startswith(('---', '***')):
            item_text = re.sub(r'^\s*[-*+]\s+', '', line).strip()
            p = doc.add_paragraph(style='List Bullet')
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.25
            add_formatted_text(p, item_text, default_color=RGBColor(0x00, 0x00, 0x00), base_font_size=Pt(12))
            i += 1
            continue

        # Numbered List Item
        if re.match(r'^\s*\d+\.\s+', line):
            item_text = re.sub(r'^\s*\d+\.\s+', '', line).strip()
            p = doc.add_paragraph(style='List Number')
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.25
            add_formatted_text(p, item_text, default_color=RGBColor(0x00, 0x00, 0x00), base_font_size=Pt(12))
            i += 1
            continue

        # Đoạn văn bản thường
        if line.strip():
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.space_after = Pt(4.5)
            p.paragraph_format.line_spacing = 1.25
            add_formatted_text(p, line, default_color=RGBColor(0x00, 0x00, 0x00), base_font_size=Pt(12))

        i += 1

    saved_path = docx_path
    try:
        doc.save(docx_path)
    except PermissionError:
        saved_path = os.path.join(os.path.dirname(docx_path), "BAO_CAO_TAI_CAU_TRUC_2_CHUONG_UPDATED.docx")
        doc.save(saved_path)
        print(f"[CẢNH BÁO] File {docx_path} đang được mở trong Word nên đã lưu bản mới nhất vào: {saved_path}")

    # Đồng thời lưu vào thư mục bao_cao/
    bao_cao_copy = os.path.join(os.path.dirname(docx_path), "bao_cao", "BAO_CAO_TAI_CAU_TRUC_2_CHUONG.docx")
    try:
        doc.save(bao_cao_copy)
    except Exception:
        pass

    print(f"XUẤT THÀNH CÔNG FILE WORD CHUẨN ĐẦU ĐỀ 1,2,3 & BẢNG TRẮNG CHỮ ĐEN: {saved_path}")
    print(f"Dung lượng file: {os.path.getsize(saved_path):,} bytes")

if __name__ == '__main__':
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    md_file = os.path.join(base_dir, "BAO_CAO_TAI_CAU_TRUC_2_CHUONG.md")
    out_docx = os.path.join(base_dir, "BAO_CAO_TAI_CAU_TRUC_2_CHUONG.docx")
    images_dir = os.path.join(base_dir, "bao_cao", "scripts_xuat_word")

    generate_docx(md_file, out_docx, images_dir)
