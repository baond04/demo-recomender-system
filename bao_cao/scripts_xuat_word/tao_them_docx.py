"""
Script tạo thêm file DOCX cho Bảng Kết Quả Thực Nghiệm và Hướng Dẫn Chạy Code
"""

import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

DIR = os.path.dirname(os.path.abspath(__file__))

def set_cell_bg(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), hex_color)
    tcPr.append(shd)

def set_cell_border(table):
    tblBorders = OxmlElement('w:tblBorders')
    for border_name in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
        border = OxmlElement(f'w:{border_name}')
        border.set(qn('w:val'), 'single')
        border.set(qn('w:sz'), '4')
        border.set(qn('w:space'), '0')
        border.set(qn('w:color'), 'BFBFBF')
        tblBorders.append(border)
    table._tbl.tblPr.append(tblBorders)

def add_heading(doc, text, level=1):
    h = doc.add_heading(text, level=level)
    run = h.runs[0] if h.runs else h.add_run(text)
    if level == 1:
        run.font.size = Pt(15)
        run.font.color.rgb = RGBColor(0x1F, 0x49, 0x7D)
    elif level == 2:
        run.font.size = Pt(13)
        run.font.color.rgb = RGBColor(0x2E, 0x74, 0xB5)
    else:
        run.font.size = Pt(11.5)
        run.font.color.rgb = RGBColor(0x1F, 0x49, 0x7D)
    run.font.bold = True
    return h

def add_table_header(table, headers, bg_color="1F497D"):
    row = table.rows[0]
    for i, hdr in enumerate(headers):
        cell = row.cells[i]
        cell.text = ""
        run = cell.paragraphs[0].add_run(hdr.strip())
        run.bold = True
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        run.font.name = 'Times New Roman'
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_bg(cell, bg_color)

def add_table_row(table, data, highlight=False, center_all=True):
    row = table.add_row()
    for i, val in enumerate(data):
        cell = row.cells[i]
        cell.text = ""
        run = cell.paragraphs[0].add_run(str(val).strip())
        run.font.size = Pt(9.5)
        run.font.name = 'Times New Roman'
        if highlight:
            run.bold = True
            set_cell_bg(cell, "EDF4FA")
        if center_all or i > 0:
            cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

def convert_results_md():
    md_path = os.path.join(DIR, "BANG_KET_QUA_THUC_NGHIEM.md")
    docx_path = os.path.join(DIR, "BANG_KET_QUA_THUC_NGHIEM.docx")
    if not os.path.exists(md_path):
        return
    
    with open(md_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    doc = Document()
    for s in doc.sections:
        s.top_margin = Cm(2)
        s.bottom_margin = Cm(2)
        s.left_margin = Cm(2)
        s.right_margin = Cm(2)

    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue
        if line.startswith("# "):
            add_heading(doc, line[2:].strip(), level=1)
        elif line.startswith("## "):
            add_heading(doc, line[3:].strip(), level=2)
        elif line.startswith("### "):
            add_heading(doc, line[4:].strip(), level=3)
        elif line.startswith("|") and i + 1 < len(lines) and "---" in lines[i+1]:
            # Table start
            headers = [h.strip() for h in line.strip("|").split("|")]
            table = doc.add_table(rows=1, cols=len(headers))
            table.style = 'Table Grid'
            add_table_header(table, headers)
            i += 2  # skip header and delimiter
            while i < len(lines) and lines[i].strip().startswith("|"):
                row_data = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if len(row_data) == len(headers):
                    is_hl = "GP7" in row_data[0] or "GNN+GCL+RAG" in row_data[0]
                    add_table_row(table, row_data, highlight=is_hl)
                i += 1
            set_cell_border(table)
            doc.add_paragraph()
            continue
        elif not line.startswith("---"):
            p = doc.add_paragraph()
            r = p.add_run(line)
            r.font.size = Pt(11)
            r.font.name = 'Times New Roman'
        i += 1

    doc.save(docx_path)
    print(f"[OK] Da tao: {docx_path}")

def convert_guide_md():
    md_path = os.path.join(DIR, "HUONG_DAN_CHAY_CODE.md")
    docx_path = os.path.join(DIR, "HUONG_DAN_CHAY_CODE.docx")
    if not os.path.exists(md_path):
        return

    with open(md_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    doc = Document()
    for s in doc.sections:
        s.top_margin = Cm(2.5)
        s.bottom_margin = Cm(2.5)
        s.left_margin = Cm(2.5)
        s.right_margin = Cm(2.5)

    i = 0
    in_code = False
    code_lines = []

    while i < len(lines):
        line = lines[i].rstrip()
        stripped = line.strip()

        if stripped.startswith("```"):
            if in_code:
                # end code block
                p = doc.add_paragraph()
                p.paragraph_format.left_indent = Cm(0.5)
                run = p.add_run("\n".join(code_lines))
                run.font.name = 'Consolas'
                run.font.size = Pt(9.5)
                run.font.color.rgb = RGBColor(0x20, 0x40, 0x80)
                code_lines = []
                in_code = False
            else:
                in_code = True
                code_lines = []
            i += 1
            continue

        if in_code:
            code_lines.append(line)
            i += 1
            continue

        if not stripped:
            i += 1
            continue

        if stripped.startswith("# "):
            add_heading(doc, stripped[2:].strip(), level=1)
        elif stripped.startswith("## "):
            add_heading(doc, stripped[3:].strip(), level=2)
        elif stripped.startswith("### "):
            add_heading(doc, stripped[4:].strip(), level=3)
        elif stripped.startswith("|") and i + 1 < len(lines) and "---" in lines[i+1]:
            headers = [h.strip() for h in stripped.strip("|").split("|")]
            table = doc.add_table(rows=1, cols=len(headers))
            table.style = 'Table Grid'
            add_table_header(table, headers)
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                row_data = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if len(row_data) == len(headers):
                    add_table_row(table, row_data, center_all=False)
                i += 1
            set_cell_border(table)
            doc.add_paragraph()
            continue
        elif stripped.startswith("- "):
            p = doc.add_paragraph(style='List Bullet')
            p.paragraph_format.left_indent = Cm(1)
            r = p.add_run(stripped[2:])
            r.font.size = Pt(11)
            r.font.name = 'Times New Roman'
        elif not stripped.startswith("---"):
            p = doc.add_paragraph()
            r = p.add_run(stripped)
            r.font.size = Pt(11)
            r.font.name = 'Times New Roman'
        i += 1

    doc.save(docx_path)
    print(f"[OK] Da tao: {docx_path}")

if __name__ == "__main__":
    convert_results_md()
    convert_guide_md()
