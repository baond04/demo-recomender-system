"""
Script xây dựng file Word (DOCX) hoàn hảo từ BAO_CAO_TAI_CAU_TRUC_2_CHUONG.md
Tích hợp:
1. Chuyển đổi toàn bộ công thức LaTeX (inline $...$ và display $$...$$) sang Native Office Math (OMML) của Microsoft Word.
2. Bộ bóc tách bảng thông minh (Smart Table Splitter) không tách nhầm dấu | bên trong công thức toán ($|U| = M$).
3. Bảng biểu chuẩn PTIT: viền đẹp, tiêu đề Navy nền xanh chữ trắng, các dòng xen kẽ màu nền.
4. Công thức có đánh số (tag) được căn giữa công thức và căn phải số thứ tự.
"""

import sys
import os
import re
import docx
from docx import Document
from docx.shared import Pt, Cm, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement, parse_xml
import latex2mathml.converter
from lxml import etree

sys.stdout.reconfigure(encoding='utf-8')

# Đường dẫn stylesheet chuyển MathML sang OMML của Microsoft Office
XSLT_PATH = r'C:\Program Files\Microsoft Office\root\Office16\MML2OMML.XSL'
if os.path.exists(XSLT_PATH):
    xslt_doc = etree.parse(XSLT_PATH)
    mml_transform = etree.XSLT(xslt_doc)
else:
    mml_transform = None

def create_element(name):
    return OxmlElement(name)

def set_cell_background(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = create_element('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), hex_color)
    tcPr.append(shd)

def set_table_borders(table, color="B0C4DE", sz="4"):
    tblPr = table._tbl.tblPr
    tblBorders = create_element('w:tblBorders')
    for border_name in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
        border = create_element(f'w:{border_name}')
        border.set(qn('w:val'), 'single')
        border.set(qn('w:sz'), sz)
        border.set(qn('w:space'), '0')
        border.set(qn('w:color'), color)
        tblBorders.append(border)
    tblPr.append(tblBorders)

def set_cell_margins(cell, top=100, bottom=100, left=140, right=140):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = create_element('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = create_element(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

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
    except Exception as e:
        # Fallback sang ký tự toán Unicode chuẩn đẹp
        fallback_text = clean_latex_fallback(clean)
        r = paragraph.add_run(fallback_text)
        r.font.name = 'Cambria Math'
        r.font.italic = True
        return False

def add_formatted_text(paragraph, text, is_header=False, default_color=None, base_font_size=None):
    """Render chuỗi văn bản có chứa cả inline math $...$, bold **...**, và code `...`"""
    # Tách inline math: $...$
    tokens = re.split(r'(\$(?:\\\$|[^\$])+\$)', text)
    for token in tokens:
        if not token:
            continue
        if token.startswith('$') and token.endswith('$') and len(token) > 1:
            latex_expr = token[1:-1]
            add_math(paragraph, latex_expr)
        else:
            # Tách **bold**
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
                    if is_header:
                        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                    elif default_color:
                        run.font.color.rgb = default_color
                else:
                    clean_st = st.replace('`', '')
                    run = paragraph.add_run(clean_st)
                    run.font.name = 'Times New Roman'
                    if base_font_size:
                        run.font.size = base_font_size
                    if is_header:
                        run.font.bold = True
                        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                    elif default_color:
                        run.font.color.rgb = default_color

def split_table_row(line):
    """
    Tách dòng Markdown Table thành danh sách cell mà KHÔNG tách nhầm dấu |
    nằm bên trong công thức toán học $...$ hoặc được escape \\|
    """
    cells = []
    current = []
    in_math = False
    in_escape = False
    raw = line.strip()
    if raw.startswith('|'): raw = raw[1:]
    if raw.endswith('|'): raw = raw[:-1]
    for char in raw:
        if char == '\\':
            in_escape = not in_escape
            current.append(char)
        elif char == '$' and not in_escape:
            in_math = not in_math
            current.append(char)
        elif char == '|' and not in_math and not in_escape:
            cells.append(''.join(current).strip())
            current = []
        else:
            in_escape = False
            current.append(char)
    if current:
        cells.append(''.join(current).strip())
    return cells

def build_docx(md_path, docx_path):
    doc = Document()

    # Căn lề chuẩn đồ án PTIT: Top 2cm, Bottom 2cm, Left 3cm, Right 2cm
    for section in doc.sections:
        section.top_margin = Cm(2.0)
        section.bottom_margin = Cm(2.0)
        section.left_margin = Cm(3.0)
        section.right_margin = Cm(2.0)
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)

    # Base style
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Times New Roman'
    normal_style.font.size = Pt(13)
    normal_style.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
    normal_style.paragraph_format.line_spacing = 1.3
    normal_style.paragraph_format.space_after = Pt(4)

    with open(md_path, 'r', encoding='utf-8') as f:
        content = f.read()

    lines = content.split('\n')
    i = 0
    in_code_block = False
    code_lines = []

    while i < len(lines):
        line = lines[i]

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
                set_cell_background(cell, "F4F6F9")
                set_table_borders(table, color="D0D7DE", sz="6")
                set_cell_margins(cell, top=140, bottom=140, left=200, right=200)
                p = cell.paragraphs[0]
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.15
                run = p.add_run(code_text)
                run.font.name = 'Consolas'
                run.font.size = Pt(9.5)
                run.font.color.rgb = RGBColor(0x24, 0x29, 0x2F)
                doc.add_paragraph()  # spacing
                i += 1
                continue

        if in_code_block:
            code_lines.append(line)
            i += 1
            continue

        # Markdown Table Detection
        if '|' in line and i + 1 < len(lines) and re.match(r'^\s*\|?\s*[-:]+[-| :]*\|?\s*$', lines[i+1]):
            table_lines = [line]
            i += 2  # skip separator
            while i < len(lines) and '|' in lines[i] and lines[i].strip():
                table_lines.append(lines[i])
                i += 1

            parsed_rows = [split_table_row(tl) for tl in table_lines]
            if parsed_rows:
                num_cols = max(len(r) for r in parsed_rows)
                tbl = doc.add_table(rows=len(parsed_rows), cols=num_cols)
                tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
                set_table_borders(tbl, color="B0C4DE", sz="4")

                for r_idx, row_data in enumerate(parsed_rows):
                    is_header = (r_idx == 0)
                    for c_idx in range(num_cols):
                        cell = tbl.cell(r_idx, c_idx)
                        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                        set_cell_margins(cell, top=100, bottom=100, left=120, right=120)
                        val = row_data[c_idx] if c_idx < len(row_data) else ""

                        p = cell.paragraphs[0]
                        p.paragraph_format.space_after = Pt(2)
                        p.paragraph_format.line_spacing = 1.15

                        if is_header:
                            set_cell_background(cell, "1F497D")
                            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                            add_formatted_text(p, val, is_header=True, base_font_size=Pt(10.5))
                        else:
                            bg = "F9FAFC" if r_idx % 2 == 1 else "FFFFFF"
                            set_cell_background(cell, bg)
                            if c_idx == 0 and num_cols > 3:
                                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                            else:
                                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                            add_formatted_text(p, val, is_header=False, default_color=RGBColor(0x33, 0x33, 0x33), base_font_size=Pt(10))
                doc.add_paragraph()
            continue

        # Công thức Display Math ($$ ... $$)
        if line.strip().startswith('$$'):
            eq_raw = line.strip().strip('$').strip()
            tag_match = re.search(r'\\tag\{(.*?)\}', eq_raw)
            tag_text = tag_match.group(1) if tag_match else None
            eq_clean = re.sub(r'\\tag\{.*?\}', '', eq_raw).strip()

            if tag_text:
                # Bảng 2 cột không viền: Cột 1 căn giữa công thức, Cột 2 căn phải số thứ tự
                eq_tbl = doc.add_table(rows=1, cols=2)
                eq_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
                eq_tbl.autofit = False
                eq_tbl.columns[0].width = Inches(5.3)
                eq_tbl.columns[1].width = Inches(1.0)
                
                cell_eq = eq_tbl.cell(0, 0)
                p_eq = cell_eq.paragraphs[0]
                p_eq.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_eq.paragraph_format.space_after = Pt(2)
                add_math(p_eq, eq_clean)
                
                cell_tag = eq_tbl.cell(0, 1)
                p_tag = cell_tag.paragraphs[0]
                p_tag.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                p_tag.paragraph_format.space_after = Pt(2)
                r_tag = p_tag.add_run(f"({tag_text})")
                r_tag.font.name = 'Times New Roman'
                r_tag.font.size = Pt(11)
                r_tag.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
            else:
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(6)
                p.paragraph_format.space_after = Pt(6)
                add_math(p, eq_clean)

            i += 1
            continue

        # Heading 1
        if line.startswith('# '):
            text = line[2:].strip()
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if "NGHIÊN CỨU" in text else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(16)
            p.paragraph_format.space_after = Pt(8)
            add_formatted_text(p, text, is_header=False, default_color=RGBColor(0x1F, 0x49, 0x7D), base_font_size=Pt(16))
            for run in p.runs: run.font.bold = True
            i += 1
            continue

        # Heading 2
        if line.startswith('## '):
            text = line[3:].strip()
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.space_after = Pt(6)
            add_formatted_text(p, text, is_header=False, default_color=RGBColor(0x2E, 0x74, 0xB5), base_font_size=Pt(14))
            for run in p.runs: run.font.bold = True
            i += 1
            continue

        # Heading 3
        if line.startswith('### '):
            text = line[4:].strip()
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(4)
            add_formatted_text(p, text, is_header=False, default_color=RGBColor(0x1F, 0x49, 0x7D), base_font_size=Pt(13))
            for run in p.runs: run.font.bold = True
            i += 1
            continue

        # Heading 4
        if line.startswith('#### '):
            text = line[5:].strip()
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(3)
            add_formatted_text(p, text, is_header=False, default_color=RGBColor(0x33, 0x33, 0x33), base_font_size=Pt(12))
            for run in p.runs:
                run.font.bold = True
                run.font.italic = True
            i += 1
            continue

        # Heading 5
        if line.startswith('##### '):
            text = line[6:].strip()
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(2)
            add_formatted_text(p, text, is_header=False, default_color=RGBColor(0x44, 0x44, 0x44), base_font_size=Pt(11.5))
            for run in p.runs: run.font.bold = True
            i += 1
            continue

        # Blockquote (> ...)
        if line.startswith('> '):
            text = line[2:].strip()
            table = doc.add_table(rows=1, cols=1)
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            cell = table.cell(0, 0)
            set_cell_background(cell, "F0F4F8")
            
            tcPr = cell._tc.get_or_add_tcPr()
            tblBorders = create_element('w:tcBorders')
            left_b = create_element('w:left')
            left_b.set(qn('w:val'), 'single')
            left_b.set(qn('w:sz'), '24')
            left_b.set(qn('w:space'), '0')
            left_b.set(qn('w:color'), '1F497D')
            tblBorders.append(left_b)
            for side in ['top', 'bottom', 'right']:
                b = create_element(f'w:{side}')
                b.set(qn('w:val'), 'none')
                tblBorders.append(b)
            tcPr.append(tblBorders)
            set_cell_margins(cell, top=100, bottom=100, left=160, right=140)

            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.2
            add_formatted_text(p, text, is_header=False, default_color=RGBColor(0x33, 0x44, 0x55), base_font_size=Pt(11))
            for run in p.runs: run.font.italic = True
            i += 1
            continue

        # Đường kẻ ngang (---)
        if line.strip() in ['---', '***', '___']:
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(6)
            run = p.add_run('—' * 55)
            run.font.color.rgb = RGBColor(0xCC, 0xCC, 0xCC)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            i += 1
            continue

        # Bullet List Item
        if line.strip().startswith(('-', '*', '+')) and not line.strip().startswith(('---', '***')):
            item_text = re.sub(r'^\s*[-*+]\s+', '', line).strip()
            p = doc.add_paragraph(style='List Bullet')
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.25
            add_formatted_text(p, item_text, default_color=RGBColor(0x22, 0x22, 0x22))
            i += 1
            continue

        # Numbered List Item
        if re.match(r'^\s*\d+\.\s+', line):
            item_text = re.sub(r'^\s*\d+\.\s+', '', line).strip()
            p = doc.add_paragraph(style='List Number')
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.25
            add_formatted_text(p, item_text, default_color=RGBColor(0x22, 0x22, 0x22))
            i += 1
            continue

        # Đoạn văn bản thường
        if line.strip():
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.line_spacing = 1.3
            add_formatted_text(p, line, default_color=RGBColor(0x22, 0x22, 0x22))

        i += 1

    doc.save(docx_path)
    print(f"BÁO CÁO TOÁN HỌC WORD HOÀN HẢO ĐÃ ĐƯỢC XUẤT THÀNH CÔNG: {docx_path}")

if __name__ == '__main__':
    src_md = r"d:\dowload\aidoan\demo-recomender-system\demo\demo-recomender-system\BAO_CAO_TAI_CAU_TRUC_2_CHUONG.md"
    dst_docx = r"d:\dowload\aidoan\demo-recomender-system\demo\demo-recomender-system\BAO_CAO_TAI_CAU_TRUC_2_CHUONG.docx"
    build_docx(src_md, dst_docx)
