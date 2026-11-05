"""Tiện ích tạo Word: công thức OMML sửa được, đánh số công thức/hình/bảng, mục lục."""
from __future__ import annotations

import re
from pathlib import Path
from xml.sax.saxutils import escape

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.oxml.shared import OxmlElement
from docx.shared import Cm, Pt, RGBColor

NS = ('xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math" '
      'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"')
FONT = "Times New Roman"


def _run(text: str, plain: bool = False) -> str:
    sty = '<m:rPr><m:sty m:val="p"/></m:rPr>' if plain else ""
    return (f'<m:r>{sty}<w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math"/></w:rPr>'
            f'<m:t xml:space="preserve">{escape(text)}</m:t></m:r>')


def _group(src: str, pos: int) -> tuple[str, int]:
    """Đọc {...} bắt đầu tại pos, trả về nội dung và vị trí sau dấu đóng."""
    assert src[pos] == "{", src
    depth, j = 0, pos
    while True:
        if src[j] == "{":
            depth += 1
        elif src[j] == "}":
            depth -= 1
            if depth == 0:
                return src[pos + 1 : j], j + 1
        j += 1


def omml(src: str) -> str:
    """Ký pháp gọn: x_{a}, x^{b}, x_{a}^{b}, \\frac{a}{b}, \\sum_{a}^{b}, \\sqrt{a}, \\hat{a}, \\text{chữ đứng}, {nhóm}."""
    items: list[str] = []
    i = 0
    while i < len(src):
        c = src[i]
        if src.startswith(r"\frac", i):
            a, i = _group(src, i + 5)
            b, i = _group(src, i)
            items.append(f"<m:f><m:num>{omml(a)}</m:num><m:den>{omml(b)}</m:den></m:f>")
        elif src.startswith(r"\sum", i):
            i += 4
            low, up = "", ""
            if i < len(src) and src[i] == "_":
                low, i = _group(src, i + 1)
            if i < len(src) and src[i] == "^":
                up, i = _group(src, i + 1)
            hide = '<m:supHide m:val="1"/>' if not up else ""
            items.append('<m:nary><m:naryPr><m:chr m:val="∑"/><m:limLoc m:val="undOvr"/>' + hide + "</m:naryPr>"
                         f"<m:sub>{omml(low)}</m:sub><m:sup>{omml(up)}</m:sup><m:e></m:e></m:nary>")
        elif src.startswith(r"\sqrt", i):
            a, i = _group(src, i + 5)
            items.append(f'<m:rad><m:radPr><m:degHide m:val="1"/></m:radPr><m:deg/><m:e>{omml(a)}</m:e></m:rad>')
        elif src.startswith(r"\hat", i):
            a, i = _group(src, i + 4)
            items.append(f'<m:acc><m:accPr><m:chr m:val="̂"/></m:accPr><m:e>{omml(a)}</m:e></m:acc>')
        elif src.startswith(r"\text", i):
            a, i = _group(src, i + 5)
            items.append(_run(a, plain=True))
        elif src.startswith("\{", i) or src.startswith("\}", i):
            items.append(_run(src[i + 1]))
            i += 2
        elif c == "{":
            a, i = _group(src, i)
            items.append(omml(a))
        elif c in "_^":
            base = items.pop() if items else _run("")
            sub = sup = None
            while i < len(src) and src[i] in "_^":
                kind = src[i]
                val, i = _group(src, i + 1)
                if kind == "_":
                    sub = val
                else:
                    sup = val
            if sub is not None and sup is not None:
                items.append(f"<m:sSubSup><m:e>{base}</m:e><m:sub>{omml(sub)}</m:sub><m:sup>{omml(sup)}</m:sup></m:sSubSup>")
            elif sub is not None:
                items.append(f"<m:sSub><m:e>{base}</m:e><m:sub>{omml(sub)}</m:sub></m:sSub>")
            else:
                items.append(f"<m:sSup><m:e>{base}</m:e><m:sup>{omml(sup)}</m:sup></m:sSup>")
        else:
            items.append(_run(c))
            i += 1
    return "".join(items)


def math_element(src: str):
    return parse_xml(f"<m:oMath {NS}>{omml(src)}</m:oMath>")


class Report:
    def __init__(self):
        self.doc = Document()
        self.eq_chapter = 0
        self.eq_no = 0
        self.fig_no = {}
        self.tab_no = {}
        sec = self.doc.sections[0]
        sec.page_width, sec.page_height = Cm(21), Cm(29.7)
        sec.left_margin, sec.right_margin = Cm(3), Cm(2)
        sec.top_margin, sec.bottom_margin = Cm(2.2), Cm(2.2)
        st = self.doc.styles["Normal"]
        st.font.name, st.font.size = FONT, Pt(13)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        st.paragraph_format.space_after = Pt(6)
        st.paragraph_format.line_spacing = 1.2
        for name, size, before, after, align in (("Heading 1", 15, 12, 10, WD_ALIGN_PARAGRAPH.CENTER), ("Heading 2", 14, 12, 6, None),
                                                 ("Heading 3", 13, 10, 4, None), ("Heading 4", 13, 8, 4, None)):
            h = self.doc.styles[name]
            h.font.name, h.font.size, h.font.bold, h.font.italic = FONT, Pt(size), True, name == "Heading 4"
            h.font.color.rgb = RGBColor(0, 0, 0)
            h.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
            h.element.rPr.rFonts.set(qn("w:ascii"), FONT)
            h.element.rPr.rFonts.set(qn("w:hAnsi"), FONT)
            for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
                h.element.rPr.rFonts.attrib.pop(qn(attr), None)
            h.paragraph_format.space_before, h.paragraph_format.space_after = Pt(before), Pt(after)
            h.paragraph_format.keep_with_next = True
            if align is not None:
                h.paragraph_format.alignment = align
        self._footer()

    def _footer(self) -> None:
        p = self.doc.sections[0].footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self._field(p, "PAGE")

    @staticmethod
    def _field(p, code: str) -> None:
        r = p.add_run()
        for kind, text in (("begin", None), (None, code), ("separate", None), ("t", "1"), ("end", None)):
            if kind in ("begin", "separate", "end"):
                el = OxmlElement("w:fldChar")
                el.set(qn("w:fldCharType"), kind)
            elif kind == "t":
                el = OxmlElement("w:t")
                el.text = text
            else:
                el = OxmlElement("w:instrText")
                el.set(qn("xml:space"), "preserve")
                el.text = f" {text} "
            r._r.append(el)

    def rich(self, p, text: str) -> None:
        """Trong chuỗi: $...$ là công thức, **...** là chữ đậm, __...__ là chữ nghiêng."""
        for tok in re.split(r"(\$[^$]+\$|\*\*[^*]+\*\*|__[^_]+__)", text):
            if not tok:
                continue
            if tok[0] == "$":
                p._p.append(math_element(tok[1:-1]))
            elif tok.startswith("**"):
                p.add_run(tok[2:-2]).bold = True
            elif tok.startswith("__"):
                p.add_run(tok[2:-2]).italic = True
            else:
                p.add_run(tok)

    def h(self, text: str, level: int = 2) -> None:
        self.doc.add_heading(text, level=level)
        m = re.match(r"CHƯƠNG (\d+)", text)
        if m:
            self.eq_chapter, self.eq_no = int(m.group(1)), 0

    def p(self, text: str, indent: bool = True, align=WD_ALIGN_PARAGRAPH.JUSTIFY, keep=False) -> None:
        para = self.doc.add_paragraph()
        para.alignment = align
        if indent:
            para.paragraph_format.first_line_indent = Cm(0.8)
        para.paragraph_format.keep_with_next = keep
        self.rich(para, text)

    def b(self, items: list[str]) -> None:
        for it in items:
            para = self.doc.add_paragraph(style="List Bullet")
            para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            para.paragraph_format.space_after = Pt(3)
            self.rich(para, it)

    def eq(self, src: str, label: str | None = None) -> str:
        """Công thức căn giữa, số thứ tự căn phải. Trả về chuỗi số, ví dụ (2.3)."""
        self.eq_no += 1
        num = f"({self.eq_chapter}.{self.eq_no})"
        para = self.doc.add_paragraph()
        para.paragraph_format.tab_stops.add_tab_stop(Cm(8), WD_TAB_ALIGNMENT.CENTER)
        para.paragraph_format.tab_stops.add_tab_stop(Cm(16), WD_TAB_ALIGNMENT.RIGHT)
        para.add_run("\t")
        para._p.append(math_element(src))
        para.add_run(f"\t{num}")
        return num

    def fig(self, path: Path, caption: str, width_cm: float = 16) -> str:
        n = self.fig_no[self.eq_chapter] = self.fig_no.get(self.eq_chapter, 0) + 1
        label = f"Hình {self.eq_chapter}.{n}"
        para = self.doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.keep_with_next = True
        para.add_run().add_picture(str(path), width=Cm(width_cm))
        cap = self.doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = cap.add_run(f"{label}. {caption}")
        r.bold, r.font.size = True, Pt(12)
        return label

    def table(self, header: list[str], rows: list[list], caption: str, widths: list[float] | None = None, size: int = 11) -> str:
        n = self.tab_no[self.eq_chapter] = self.tab_no.get(self.eq_chapter, 0) + 1
        label = f"Bảng {self.eq_chapter}.{n}"
        cap = self.doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.keep_with_next = True
        r = cap.add_run(f"{label}. {caption}")
        r.bold, r.font.size = True, Pt(12)
        t = self.doc.add_table(rows=1 + len(rows), cols=len(header))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for j, text in enumerate(header):
            self._cell(t.cell(0, j), text, size, bold=True)
            shade = parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="E7E6E6"/>')
            t.cell(0, j)._tc.get_or_add_tcPr().append(shade)
        for i, row in enumerate(rows, 1):
            for j, text in enumerate(row):
                self._cell(t.cell(i, j), str(text), size)
        if widths:
            t.autofit = False
            for row in t.rows:
                for j, w in enumerate(widths):
                    row.cells[j].width = Cm(w)
        for row in t.rows:  # không để một hàng bị cắt qua hai trang
            row._tr.get_or_add_trPr().append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        tr = t.rows[0]._tr.get_or_add_trPr()
        tr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
        self.doc.add_paragraph().paragraph_format.space_after = Pt(2)
        return label

    def _cell(self, cell, text: str, size: int, bold: bool = False) -> None:
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        self.rich(p, text)
        for r in p.runs:
            r.font.size = Pt(size)
            if bold:
                r.bold = True

    def code(self, lines: list[str]) -> None:
        for line in lines:
            para = self.doc.add_paragraph()
            para.paragraph_format.space_after = Pt(0)
            para.paragraph_format.line_spacing = 1.0
            r = para.add_run(line)
            r.font.name, r.font.size = "Consolas", Pt(10)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(2)

    def page_break(self) -> None:
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def toc(self) -> None:
        para = self.doc.add_paragraph()
        r = para.add_run()
        for kind, text in (("begin", None), (None, r'TOC \o "1-3" \h \z \u'), ("separate", None), ("t", "Mở bằng Word và cập nhật mục lục"), ("end", None)):
            if kind in ("begin", "separate", "end"):
                el = OxmlElement("w:fldChar")
                el.set(qn("w:fldCharType"), kind)
            elif kind == "t":
                el = OxmlElement("w:t")
                el.text = text
            else:
                el = OxmlElement("w:instrText")
                el.set(qn("xml:space"), "preserve")
                el.text = text
            r._r.append(el)

    def save(self, path: Path) -> None:
        self.doc.save(path)
