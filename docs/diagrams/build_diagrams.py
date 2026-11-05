"""Sinh toàn bộ sơ đồ từ một nguồn: pcrs_diagrams.drawio (mở và sửa được bằng draw.io) + SVG/PNG để chèn vào Word.

Chạy: python docs/diagrams/build_diagrams.py
Nội dung hình phải khớp với pcrs/models.py, pcrs/train.py, pcrs/rag.py, pcrs/run_redial.py.
Ký pháp trong chuỗi: ^{x} là chỉ số trên, _{x} là chỉ số dưới.
"""
from __future__ import annotations

import html
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, FancyArrowPatch, FancyBboxPatch, Rectangle

OUT = Path(__file__).resolve().parent
PX = 100.0
plt.rcParams.update({"font.family": ["Times New Roman", "Cambria Math", "Segoe UI Symbol"], "mathtext.fontset": "stix",
                     "svg.fonttype": "path"})
SUBSUP = re.compile(r"([\^_])\{([^}]*)\}")


def to_html(s: str) -> str:
    out, pos = [], 0
    for m in SUBSUP.finditer(s):
        out.append(html.escape(s[pos : m.start()], quote=False))
        tag = "sup" if m.group(1) == "^" else "sub"
        out.append(f"<{tag}>{html.escape(m.group(2), quote=False)}</{tag}>")
        pos = m.end()
    out.append(html.escape(s[pos:], quote=False))
    return "".join(out).replace("\n", "<br>")


def to_mpl(s: str) -> str:
    s = s.replace("$", r"\$")
    # Các ký hiệu này không có trong Times New Roman khi chuỗi đi qua mathtext
    s = s.replace("∈", r"$\in$").replace("‖", r"$\|$").replace("⊙", r"$\odot$")
    return SUBSUP.sub(lambda m: "$" + m.group(1) + "{" + m.group(2).replace(" ", r"\ ").replace("%", r"\%") + "}$", s)


class Figure:
    def __init__(self, name: str, title: str, w: int, h: int):
        self.name, self.title, self.w, self.h = name, title, w, h
        self.items: list[tuple] = []
        self.boxes: dict[str, tuple] = {}
        self.n = 2

    def _id(self) -> str:
        self.n += 1
        return f"c{self.n}"

    def box(self, key, x, y, w, h, title="", body="", shape="rect", size=13, align="center", dash=False, fill="#ffffff"):
        cid = self._id()
        self.boxes[key] = (x, y, w, h, cid)
        self.items.append(("box", cid, x, y, w, h, title, body, shape, size, align, dash, fill))

    def group(self, x, y, w, h, title, size=13):
        self.items.append(("group", self._id(), x, y, w, h, title, size))

    def text(self, x, y, w, h, s, size=12, bold=False, align="center"):
        self.items.append(("text", self._id(), x, y, w, h, s, size, bold, align))

    def _port(self, key, side):
        x, y, w, h, cid = self.boxes[key]
        fx, fy = {"l": (0, 0.5), "r": (1, 0.5), "t": (0.5, 0), "b": (0.5, 1)}[side[0]]
        if len(side) > 1:
            f = float(side[1:])
            if side[0] in "lr":
                fy = f
            else:
                fx = f
        return x + fx * w, y + fy * h, fx, fy, cid

    def arrow(self, a, sa, b, sb, via=(), label="", lx=None, ly=None, dash=False, both=False, head=True, size=11):
        ax, ay, afx, afy, ac = self._port(a, sa)
        bx, by, bfx, bfy, bc = self._port(b, sb)
        self.items.append(("edge", self._id(), [(ax, ay), *via, (bx, by)], ac, bc, (afx, afy), (bfx, bfy), label, lx, ly, dash, both, head, size))

    # ---------- xuất draw.io ----------
    def to_xml(self, page: int) -> str:
        cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
        for it in self.items:
            kind = it[0]
            if kind == "box":
                _, cid, x, y, w, h, title, body, shape, size, align, dash, fill = it
                label = (f"<b>{to_html(title)}</b>" if title else "") + ("<br>" if title and body else "") + to_html(body)
                shape_style = {"rect": "rounded=1;arcSize=8;", "plain": "rounded=0;", "ellipse": "ellipse;"}[shape]
                style = (f"{shape_style}whiteSpace=wrap;html=1;fillColor={fill};strokeColor=#000000;fontColor=#000000;"
                         f"fontFamily=Times New Roman;fontSize={size};align={align};spacingLeft=6;spacingRight=6;"
                         + ("dashed=1;" if dash else ""))
                cells.append(f'<mxCell id="{cid}" value="{html.escape(label)}" style="{style}" vertex="1" parent="1">'
                             f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
            elif kind == "group":
                _, cid, x, y, w, h, title, size = it
                style = (f"rounded=0;whiteSpace=wrap;html=1;dashed=1;fillColor=none;strokeColor=#000000;fontColor=#000000;"
                         f"fontFamily=Times New Roman;fontSize={size};fontStyle=1;verticalAlign=top;align=left;spacingLeft=6;")
                cells.append(f'<mxCell id="{cid}" value="{html.escape(to_html(title))}" style="{style}" vertex="1" parent="1">'
                             f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
            elif kind == "text":
                _, cid, x, y, w, h, s, size, bold, align = it
                style = (f"text;html=1;strokeColor=none;fillColor=none;whiteSpace=wrap;fontFamily=Times New Roman;fontColor=#000000;"
                         f"fontSize={size};align={align};verticalAlign=middle;" + ("fontStyle=1;" if bold else ""))
                cells.append(f'<mxCell id="{cid}" value="{html.escape(to_html(s))}" style="{style}" vertex="1" parent="1">'
                             f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
            else:
                _, cid, pts, ac, bc, (afx, afy), (bfx, bfy), label, lx, ly, dash, both, head, size = it
                style = (f"edgeStyle=none;html=1;rounded=0;strokeColor=#000000;fontColor=#000000;fontFamily=Times New Roman;fontSize={size};"
                         f"exitX={afx};exitY={afy};exitDx=0;exitDy=0;entryX={bfx};entryY={bfy};entryDx=0;entryDy=0;"
                         f"endArrow={'block' if head else 'none'};endFill=1;" + ("startArrow=block;startFill=1;" if both else "")
                         + ("dashed=1;" if dash else ""))
                via = "".join(f'<mxPoint x="{px}" y="{py}"/>' for px, py in pts[1:-1])
                array = f'<Array as="points">{via}</Array>' if via else ""
                cells.append(f'<mxCell id="{cid}" value="" style="{style}" edge="1" source="{ac}" target="{bc}" parent="1">'
                             f'<mxGeometry relative="1" as="geometry">{array}</mxGeometry></mxCell>')
                if label:
                    x0, y0 = (lx, ly) if lx is not None else ((pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2)
                    lid = self._id()
                    lstyle = (f"text;html=1;strokeColor=none;fillColor=#ffffff;fontFamily=Times New Roman;fontColor=#000000;"
                              f"fontSize={size};align=center;verticalAlign=middle;whiteSpace=nowrap;")
                    lw, lh = self._label_size(label, size)
                    cells.append(f'<mxCell id="{lid}" value="{html.escape(to_html(label))}" style="{lstyle}" vertex="1" parent="1">'
                                 f'<mxGeometry x="{x0 - lw / 2}" y="{y0 - lh / 2}" width="{lw}" height="{lh}" as="geometry"/></mxCell>')
        body = "".join(cells)
        return (f'<diagram name="{html.escape(self.title)}" id="pcrs-{page}"><mxGraphModel dx="1000" dy="600" grid="0" gridSize="10" '
                f'guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="{self.w}" pageHeight="{self.h}" '
                f'math="0" shadow="0"><root>{body}</root></mxGraphModel></diagram>')

    @staticmethod
    def _label_size(label: str, size: int) -> tuple[float, float]:
        lines = SUBSUP.sub(r"\2", label).split("\n")
        return max(len(s) for s in lines) * size * 0.5 + 6, len(lines) * size * 1.25

    # ---------- xuất SVG/PNG ----------
    def render(self) -> None:
        fig = plt.figure(figsize=(self.w / PX, self.h / PX))
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set_xlim(0, self.w)
        ax.set_ylim(self.h, 0)
        ax.axis("off")
        pt = lambda px: px * 0.72
        for it in self.items:
            kind = it[0]
            if kind == "box":
                _, _, x, y, w, h, title, body, shape, size, align, dash, fill = it
                ls = (0, (4, 3)) if dash else "-"
                if shape == "ellipse":
                    ax.add_patch(Ellipse((x + w / 2, y + h / 2), w, h, fc=fill, ec="black", lw=1.0, ls=ls, zorder=2))
                elif shape == "plain":
                    ax.add_patch(Rectangle((x, y), w, h, fc=fill, ec="black", lw=1.0, ls=ls, zorder=2))
                else:
                    ax.add_patch(FancyBboxPatch((x + 4, y + 4), w - 8, h - 8, boxstyle="round,pad=4,rounding_size=8", fc=fill, ec="black", lw=1.0, ls=ls, zorder=2))
                self._label(ax, x, y, w, h, title, body, size, align, pt)
            elif kind == "group":
                _, _, x, y, w, h, title, size = it
                ax.add_patch(Rectangle((x, y), w, h, fc="none", ec="black", lw=0.9, ls=(0, (5, 3)), zorder=1))
                ax.text(x + 8, y + 6, to_mpl(title), fontsize=pt(size), fontweight="bold", va="top", ha="left", zorder=5)
            elif kind == "text":
                _, _, x, y, w, h, s, size, bold, align = it
                hx = {"center": x + w / 2, "left": x, "right": x + w}[align]
                ax.text(hx, y + h / 2, to_mpl(s), fontsize=pt(size), fontweight="bold" if bold else "normal", ha=align, va="center", linespacing=1.3, zorder=5)
            else:
                _, _, pts, _, _, _, _, label, lx, ly, dash, both, head, size = it
                ls = (0, (4, 3)) if dash else "-"
                for j in range(len(pts) - 1):
                    last = j == len(pts) - 2
                    style = "-|>" if (last and head) else "-"
                    if both and j == 0:
                        style = "<|-|>" if len(pts) == 2 else "<|-"
                    ax.add_patch(FancyArrowPatch(pts[j], pts[j + 1], arrowstyle=style, mutation_scale=11, lw=1.0, color="black", ls=ls, shrinkA=0, shrinkB=0, zorder=3))
                if label:
                    x0, y0 = (lx, ly) if lx is not None else ((pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2)
                    ax.text(x0, y0, to_mpl(label), fontsize=pt(size), ha="center", va="center", linespacing=1.2, zorder=6,
                            bbox=dict(fc="white", ec="none", pad=1.2))
        fig.savefig(OUT / f"{self.name}.svg")
        fig.savefig(OUT / f"{self.name}.png", dpi=220)
        plt.close(fig)

    @staticmethod
    def _label(ax, x, y, w, h, title, body, size, align, pt):
        hx = {"center": x + w / 2, "left": x + 9}[align]
        lines_body = body.split("\n") if body else []
        line_h = size * 1.3
        total = (line_h if title else 0) * (title.count("\n") + 1 if title else 0) + line_h * len(lines_body)
        top = y + h / 2 - total / 2
        cur = top
        if title:
            for t in title.split("\n"):
                ax.text(x + w / 2 if align == "center" else hx, cur + line_h / 2, to_mpl(t), fontsize=pt(size), fontweight="bold", ha=align, va="center", zorder=5)
                cur += line_h
        for b in lines_body:
            ax.text(hx, cur + line_h / 2, to_mpl(b), fontsize=pt(size), ha=align, va="center", zorder=5)
            cur += line_h


def fig_ipo() -> Figure:
    f = Figure("hinh_1_1_ipo", "Hình 1.1 - Input Process Output", 1000, 300)
    f.box("in", 10, 50, 250, 200, "INPUT", "x_{t} = (u, q_{t}, H_{t-1}, M, G, D)\nu: người dùng; q_{t}: câu hỏi\nH_{t-1}: lịch sử hội thoại\nM: dữ liệu thực đơn (món, thuộc tính)\nG: đồ thị người dùng - món - thuộc tính\nD: kho hội thoại đã có", align="left")
    f.box("rag", 340, 30, 320, 95, "Truy xuất ngữ cảnh", "C_{t} = Retrieve(q_{t}, H_{t-1}; D)\ncác đoạn hội thoại liên quan nhất")
    f.box("rec", 340, 175, 320, 95, "Gợi ý cá nhân hóa", "I_{t} = Top-N(s(u, i) | i ∈ I)\nđiểm s học bằng GNN + GCL")
    f.box("out", 740, 50, 250, 200, "OUTPUT", "y_{t} = (r_{t}, L_{t})\nr_{t}: phản hồi tự nhiên\nL_{t}: danh sách Item gợi ý\ntrong phản hồi", align="left")
    f.arrow("in", "r0.3", "rag", "l", label="q_{t}, H_{t-1}, D", lx=300, ly=85)
    f.arrow("in", "r0.7", "rec", "l", label="u, G", lx=300, ly=212)
    f.arrow("rag", "r", "out", "l0.3", label="C_{t}", lx=700, ly=85)
    f.arrow("rec", "r", "out", "l0.7", label="I_{t}", lx=700, ly=212)
    f.text(340, 128, 320, 44, "PROCESS: hai nhánh chạy song song,\nhợp nhất vào prompt rồi LLM sinh phản hồi", size=11)
    return f


def fig_arch() -> Figure:
    f = Figure("hinh_2_1_kien_truc", "Hình 2.1 - Kiến trúc tổng quát", 1140, 560)
    f.group(10, 10, 1120, 225, "PHA NGOẠI TUYẾN: học biểu diễn và lập chỉ mục")
    f.box("d1", 25, 50, 180, 70, "Dữ liệu tương tác, thực đơn", "(user, Item, đánh giá;\nnguyên liệu, thẻ)")
    f.box("d2", 25, 145, 180, 70, "Kho hội thoại", "(các lượt thoại đã có)")
    f.box("p", 265, 95, 180, 90, "2.2 Tiền xử lý", "lọc, k-core, chia dữ liệu;\nchuẩn hóa, trích thực thể,\ncắt đoạn thoại")
    f.box("g", 505, 50, 170, 70, "2.3 Đồ thị", "G = (U ∪ I ∪ A, E, W), Â")
    f.box("t", 735, 50, 170, 70, "2.4 GNN + GCL", "L = L_{CE} + λL_{CL} + βL_{reg}")
    f.box("e", 960, 50, 155, 70, "Embedding", "Z_{U}, Z_{I}")
    f.box("v", 505, 145, 400, 70, "2.5 Mã hóa SBERT + lập chỉ mục ChromaDB", "mỗi đoạn thoại d → v_{d} ∈ R^{384}")
    f.box("db", 960, 145, 155, 70, "Vector DB", "HNSW, cosine")
    f.arrow("d1", "r", "p", "l0.3", via=[(235, 85), (235, 122)])
    f.arrow("d2", "r", "p", "l0.7", via=[(235, 180), (235, 158)])
    f.arrow("p", "r0.3", "g", "l", via=[(475, 122), (475, 85)])
    f.arrow("g", "r", "t", "l")
    f.arrow("t", "r", "e", "l")
    f.arrow("p", "r0.7", "v", "l", via=[(475, 158), (475, 180)])
    f.arrow("v", "r", "db", "l")

    f.group(10, 250, 1120, 300, "PHA TRỰC TUYẾN: xử lý một lượt hội thoại")
    f.box("q", 25, 345, 170, 100, "Đầu vào lượt t", "người dùng u\ncâu hỏi q_{t}\nlịch sử H_{t-1}")
    f.box("r1", 265, 285, 260, 85, "Nhánh ngữ cảnh (RAG)", "truy xuất top-m cosine,\nMMR chọn n đoạn → C_{t}")
    f.box("r2", 265, 420, 260, 85, "Nhánh gợi ý (GNN + GCL)", "tính s(u, i), loại Item đã thấy\nlấy Top-N → I_{t}")
    f.box("pr", 600, 330, 220, 130, "Prompt có cấu trúc", "1. Chỉ thị\n2. Hội thoại hiện tại\n3. Đoạn thoại liên quan C_{t}\n4. Top-N Item I_{t}\n5. Câu hỏi mới nhất q_{t}", align="left", size=12)
    f.box("llm", 880, 345, 110, 100, "LLM", "Gemini")
    f.box("o", 1040, 345, 80, 100, "Đầu ra", "r_{t}, L_{t}", size=12)
    f.arrow("q", "r0.3", "r1", "l", via=[(230, 375), (230, 327)])
    f.arrow("q", "r0.7", "r2", "l", via=[(230, 415), (230, 462)])
    f.arrow("r1", "r", "pr", "l0.3", via=[(562, 327), (562, 369)])
    f.arrow("r2", "r", "pr", "l0.7", via=[(562, 462), (562, 421)])
    f.arrow("pr", "r", "llm", "l")
    f.arrow("llm", "r", "o", "l")
    f.arrow("db", "b", "r1", "t", via=[(1037, 245), (395, 245)], dash=True)
    f.arrow("e", "r", "r2", "b", via=[(1124, 85), (1124, 530), (395, 530)], dash=True)
    return f


def fig_preprocess() -> Figure:
    f = Figure("hinh_2_2_tien_xu_ly", "Hình 2.2 - Tiền xử lý", 1100, 400)
    f.group(10, 10, 1080, 180, "A. Dữ liệu tương tác")
    a = [("a0", "Bộ (u, i, r)", "tương tác gốc"), ("a1", "Phản hồi ngầm", "giữ cạnh r ≥ 4"), ("a2", "Lọc k-core", "lặp đến khi mọi user\nvà Item có ≥ k cạnh"),
         ("a3", "Thuộc tính món", "nguyên liệu, thẻ (idf)\ncạnh Item-Item (cosine)"), ("a4", "Chia theo từng user", "80 / 10 / 10\nseed cố định")]
    for j, (k, t, b) in enumerate(a):
        f.box(k, 25 + j * 212, 60, 180, 110, t, b)
    for j in range(4):
        f.arrow(a[j][0], "r", a[j + 1][0], "l")
    f.group(10, 205, 1080, 185, "B. Dữ liệu hội thoại")
    b = [("b0", "Tin nhắn thô", "có mã @id Item"), ("b1", "Chuẩn hóa", "@id → tên Item\ngộp tin cùng người gửi"), ("b2", "Trích thực thể", "món, nguyên liệu, khẩu vị,\ndịp ăn, thời gian"),
         ("b3", "Cắt đoạn trượt", "4 lượt, bước 2"), ("b4", "Sinh embedding", "SBERT MiniLM\nv ∈ R^{384}, ‖v‖_{2} = 1")]
    for j, (k, t, c) in enumerate(b):
        f.box(k, 25 + j * 212, 255, 180, 115, t, c)
    for j in range(4):
        f.arrow(b[j][0], "r", b[j + 1][0], "l")
    return f


def fig_graph() -> Figure:
    f = Figure("hinh_2_3_do_thi", "Hình 2.3 - Đồ thị và ma trận kề", 1000, 360)
    f.text(60, 15, 330, 28, "Đồ thị G = (U ∪ I ∪ A, E, W)", bold=True, size=14)
    us = {"u1": 110, "u2": 240}
    for k, y in us.items():
        f.box(k, 90, y - 28, 56, 56, "", f"u_{{{k[1]}}}", shape="ellipse", size=15)
    its = {"i1": 70, "i2": 175, "i3": 280}
    for k, y in its.items():
        f.box(k, 300, y - 26, 56, 52, "", f"i_{{{k[1]}}}", shape="plain", size=15)
    for a, b in (("u1", "i1"), ("u1", "i2"), ("u2", "i2"), ("u2", "i3")):
        f.arrow(a, "r", b, "l", head=False)
    f.box("a1", 395, 95, 46, 46, "", "a_{1}", shape="ellipse", size=13, dash=True)
    f.box("a2", 395, 225, 46, 46, "", "a_{2}", shape="ellipse", size=13, dash=True)
    for a, b in (("i1", "a1"), ("i2", "a1"), ("i3", "a2")):
        f.arrow(a, "r", b, "l", head=False, dash=True)
    f.text(35, 310, 380, 44, "Nét liền: R_{ui} = 1. Nét đứt: Item - thuộc tính a (idf).\nCác bậc và ví dụ bên phải chỉ tính phần người dùng - món.", size=12)
    f.text(450, 15, 530, 28, "Ma trận kề và chuẩn hóa đối xứng", bold=True, size=14)
    f.box("A", 450, 55, 240, 140, "Ma trận kề A", "A = [ 0, R, 0 ; R^{T}, W_{II}, W_{IA} ; 0, W_{IA}^{T}, 0 ]\nkích thước (M + N + K) × (M + N + K)")
    f.box("D", 740, 55, 240, 140, "Ma trận bậc D", "D_{ii} = số cạnh của đỉnh i\nd(u_{1}) = 2, d(i_{2}) = 2\nd(i_{1}) = 1")
    f.box("N", 450, 225, 530, 110, "Â = D^{-1/2} A D^{-1/2}", "Â_{ui} = 1 / √(d(u) · d(i))\nVí dụ: Â(u_{1}, i_{1}) = 1/√2 ≈ 0,707 ; Â(u_{1}, i_{2}) = 1/√4 = 0,5\nLưu dạng thưa CSR trên GPU: chỉ tốn bộ nhớ theo số cạnh")
    f.arrow("A", "b", "N", "t0.226")
    f.arrow("D", "b", "N", "t0.774")
    return f


def fig_signal() -> Figure:
    f = Figure("hinh_2_4_tin_hieu", "Hình 2.4 - Tín hiệu cộng tác đa bước", 980, 310)
    xs = [60, 260, 460, 660]
    f.box("u1", xs[0], 70, 70, 70, "", "u_{1}", shape="ellipse", size=15)
    f.box("i1", xs[1], 70, 70, 70, "", "i_{1}", shape="plain", size=15)
    f.box("u2", xs[2], 70, 70, 70, "", "u_{2}", shape="ellipse", size=15)
    f.box("i2", xs[3], 70, 70, 70, "", "i_{2}", shape="plain", size=15)
    f.arrow("i1", "l", "u1", "r", label="bước 1", lx=195, ly=88)
    f.arrow("u2", "l", "i1", "r", label="bước 2", lx=395, ly=88)
    f.arrow("i2", "l", "u2", "r", label="bước 3", lx=595, ly=88)
    f.text(50, 150, 680, 30, "Thông tin của i_{2} đi về u_{1} sau 3 tầng, dù u_{1} chưa từng tương tác với i_{2}", size=13)
    f.box("t1", 40, 195, 215, 95, "Tầng 1 (1 bước)", "u_{1} nhận tin từ Item đã\ntương tác, như i_{1}")
    f.box("t2", 280, 195, 215, 95, "Tầng 2 (2 bước)", "u_{1} nhận tin từ user có\nchung Item, như u_{2}")
    f.box("t3", 520, 195, 215, 95, "Tầng 3 (3 bước)", "u_{1} nhận tin từ Item của\nuser giống mình, như i_{2}")
    f.box("x", 765, 60, 200, 230, "Vì sao gợi ý được", "Điểm s(u_{1}, i_{2}) tăng khi\ncó nhiều đường đi\nu_{1} - i - u - i_{2}\nĐường đi này cũng là\nlời giải thích cho\nkết quả gợi ý")
    return f


def fig_lightgcn() -> Figure:
    f = Figure("hinh_2_5_lightgcn", "Hình 2.5 - LightGCN nhiều tầng", 1100, 340)
    f.box("in", 15, 110, 135, 120, "Đầu vào", "E^{(0)} ∈ R^{(M+N)×d}\nÂ thưa")
    xs = [205, 395, 585]
    for j, x in enumerate(xs):
        f.box(f"l{j}", x, 110, 145, 120, f"Tầng {j + 1}", f"E^{{({j + 1})}} = Â E^{{({j})}}\nkhông có W\nkhông có σ")
    f.box("ro", 780, 105, 150, 130, "Readout", "Z = (1 / (L + 1)) ·\nΣ_{l=0..L} E^{(l)}")
    f.box("s", 975, 80, 115, 180, "Đầu ra", "s(u, i) =\nz_{u}^{T} z_{i}\n\nTop-N\nsau khi\nloại Item\nđã thấy", size=12)
    f.arrow("in", "r", "l0", "l", label="E^{(0)}", lx=178, ly=150)
    f.arrow("l0", "r", "l1", "l", label="E^{(1)}", lx=368, ly=150)
    f.arrow("l1", "r", "l2", "l", label="E^{(2)}", lx=558, ly=150)
    f.arrow("l2", "r", "ro", "l", label="E^{(3)}", lx=755, ly=150)
    f.arrow("ro", "r", "s", "l", label="Z", lx=953, ly=150)
    f.text(205, 25, 525, 40, "Các tầng xếp chồng: mỗi tầng mở rộng tầm nhìn thêm 1 bước trên đồ thị", size=13, bold=True)
    f.text(15, 260, 915, 50, "Tham số học duy nhất là E^{(0)}. Readout giữ cả tầng 0, nên biểu diễn còn đặc trưng riêng của từng đỉnh\nvà giảm hiện tượng làm mịn quá mức khi tăng số tầng L.", size=12)
    return f


def fig_simgcl() -> Figure:
    f = Figure("hinh_2_6_simgcl", "Hình 2.6 - SimGCL và InfoNCE", 1150, 560)
    f.box("in", 15, 205, 145, 130, "Đầu vào", "E^{(0)}, Â\nbatch (u, i)\nε, τ, λ")
    f.box("c", 215, 40, 360, 90, "Nhánh gợi ý (không nhiễu)", "E^{(l)} = Â E^{(l-1)}\nZ = (1/L) Σ_{l=1..L} E^{(l)}  (bỏ tầng 0)")
    f.box("v1", 215, 175, 360, 110, "Góc nhìn 1", "E'^{(l)} = Â E'^{(l-1)} + Δ'^{(l)},  l = 1..L\nΔ'^{(l)}: rút ngẫu nhiên riêng cho từng tầng\nZ' = (1/L) Σ_{l=1..L} E'^{(l)}")
    f.box("v2", 215, 310, 360, 110, "Góc nhìn 2", "E''^{(l)} = Â E''^{(l-1)} + Δ''^{(l)},  l = 1..L\nΔ''^{(l)}: rút độc lập với góc nhìn 1\nZ'' = (1/L) Σ_{l=1..L} E''^{(l)}")
    f.box("n", 215, 445, 360, 100, "Cách tạo nhiễu cho mỗi đỉnh", "Δ = ε · (r / ‖r‖_{2}) ⊙ sign(e),  r ~ U(0, 1)^{d}\n‖Δ‖_{2} = ε, và Δ cùng dấu với e từng chiều:\nnhiễu chỉ lệch hướng nhỏ, không đổi góc phần tư", dash=True)
    f.box("ce", 640, 40, 290, 90, "Mất mát gợi ý", "L_{CE} = -log [ e^{s(u,i)} /\n(e^{s(u,i)} + Σ_{j} e^{s(u,j)}) ], M mẫu âm j")
    f.box("cl", 640, 215, 290, 165, "Mất mát tương phản InfoNCE\ntrong batch", "Cặp dương: (z'_{v}, z''_{v}) cùng đỉnh v\nCặp âm: (z'_{v}, z''_{w}), w ≠ v trong batch\nL_{CL} = -log [ exp(sim(z'_{v}, z''_{v})/τ) /\nΣ_{w} exp(sim(z'_{v}, z''_{w})/τ) ]\nTính riêng cho user và Item rồi cộng", size=12)
    f.box("L", 985, 130, 150, 160, "Mất mát tổng", "L = L_{CE}\n+ λ L_{CL}\n+ β L_{reg}")
    f.box("o", 985, 345, 150, 110, "Đầu ra", "E^{(0)} đã cập nhật\nbằng Adam;\nZ dùng để gợi ý")
    f.arrow("in", "r0.3", "c", "l", via=[(187, 244), (187, 85)])
    f.arrow("in", "r0.5", "v1", "l", via=[(187, 270), (187, 230)])
    f.arrow("in", "r0.7", "v2", "l", via=[(187, 296), (187, 365)])
    f.arrow("c", "r", "ce", "l", label="Z", lx=607, ly=85)
    f.arrow("v1", "r", "cl", "l0.3", via=[(607, 230), (607, 264)], label="Z'", lx=607, ly=210)
    f.arrow("v2", "r", "cl", "l0.7", via=[(607, 365), (607, 330)], label="Z''", lx=607, ly=385)
    f.arrow("ce", "r", "L", "l0.3", via=[(957, 85), (957, 178)])
    f.arrow("cl", "r", "L", "l0.7", via=[(957, 297), (957, 242)])
    f.arrow("L", "b", "o", "t")
    f.arrow("n", "t", "v2", "b", dash=True)
    return f


def fig_train() -> Figure:
    f = Figure("hinh_2_7_huan_luyen", "Hình 2.7 - Huấn luyện theo batch trên GPU", 1100, 340)
    steps = [("s0", "Lấy batch", "(u, i) trong train\nB = 2048"), ("s1", "Lấy mẫu âm", "j ~ U(I), loại Item đã\ntương tác bằng tìm\nnhị phân trên GPU"), ("s2", "Lan truyền", "E → Z bằng Â thưa\nthêm 2 góc nhìn nếu\ndùng GCL"), ("s3", "Tính mất mát", "L_{CE} + λL_{CL}\n+ βL_{reg}"), ("s4", "Cập nhật", "lan truyền ngược,\nAdam, lr = 10^{-3}")]
    for j, (k, t, b) in enumerate(steps):
        f.box(k, 15 + j * 218, 40, 190, 120, t, b)
    for j in range(4):
        f.arrow(steps[j][0], "r", steps[j + 1][0], "l")
    f.box("ev", 450, 215, 300, 105, "Đánh giá định kỳ trên val", "mỗi 10 epoch: Recall@20, theo chunk user\nlưu trọng số tốt nhất")
    f.box("stop", 815, 215, 270, 105, "Dừng sớm", "10 lần liên tiếp không cải thiện:\nnạp trọng số tốt nhất và đo trên test")
    f.arrow("s4", "b", "ev", "t", via=[(977, 190), (600, 190)], label="hết epoch", lx=790, ly=190)
    f.arrow("ev", "l", "s0", "b", via=[(110, 268)], label="chưa dừng", lx=280, ly=268)
    f.arrow("ev", "r", "stop", "l")
    return f


def fig_rag() -> Figure:
    f = Figure("hinh_2_8_rag", "Hình 2.8 - Luồng RAG và sinh phản hồi", 1120, 430)
    f.box("q", 15, 55, 150, 95, "Đầu vào", "q_{t}, H_{t-1}\nu (hoặc các Item\ntrong ngữ cảnh)", size=12)
    f.box("e", 215, 55, 170, 95, "Mã hóa truy vấn", "3 lượt gần nhất\n→ v_{q} ∈ R^{384}")
    f.box("s", 435, 55, 170, 95, "Truy xuất", "ChromaDB, cosine\nlấy m = 20 đoạn")
    f.box("m", 655, 55, 190, 95, "Đa dạng hóa MMR", "λ_{m} = 0,7\nchọn n = 3 đoạn: C_{t}")
    f.box("g", 215, 200, 390, 95, "Gợi ý GNN + GCL", "q_{u} = trung bình embedding các Item đã nhắc (fold-in)\ns(i) = q_{u}^{T} z_{i}, loại Item đã nhắc → Top-10: I_{t}", size=12)
    f.box("p", 655, 190, 245, 215, "Prompt 5 khối", "1. Chỉ thị và định dạng\n2. Hội thoại hiện tại (8 lượt)\n3. Đoạn thoại liên quan C_{t}\n4. Danh sách Item I_{t}\n5. Câu hỏi mới nhất q_{t}", align="left")
    f.box("l", 950, 55, 155, 95, "Gemini", "nhiệt độ 0,2")
    f.box("o", 950, 240, 155, 115, "Đầu ra", "REPLY: r_{t}\nMOVIES: L_{t}\n(tách để đo riêng)")
    f.arrow("q", "r", "e", "l")
    f.arrow("e", "r", "s", "l")
    f.arrow("s", "r", "m", "l")
    f.arrow("m", "b", "p", "t0.3", via=[(750, 170), (728, 170)], label="C_{t}", lx=790, ly=170)
    f.arrow("q", "b", "g", "l", via=[(90, 247)])
    f.arrow("g", "r", "p", "l0.27", label="I_{t}", lx=630, ly=247)
    f.arrow("p", "r0.2", "l", "b", via=[(925, 233), (925, 170), (1027, 170)])
    f.arrow("l", "r", "o", "r", via=[(1115, 102), (1115, 297)])
    f.box("cfg", 15, 330, 590, 75, "So sánh 3 cấu hình", "Vanilla LLM: khối 1, 2, 5    |    Vanilla RAG: khối 1, 2, 3, 5\nGNN+GCL+RAG: đủ 5 khối", dash=True)
    return f


def fig_eval() -> Figure:
    f = Figure("hinh_2_9_danh_gia", "Hình 2.9 - Chia dữ liệu và đánh giá", 1120, 490)
    f.group(10, 10, 1100, 225, "A. Gợi ý trên Food.com")
    f.box("a", 25, 60, 150, 85, "Tương tác", "r ≥ 4, 10-core")
    f.box("t", 245, 45, 170, 50, "Train 80%", "", size=13)
    f.box("v", 245, 105, 170, 50, "Validation 10%", "", size=13)
    f.box("x", 245, 165, 170, 50, "Test 10%", "", size=13)
    f.box("m", 490, 45, 200, 50, "Huấn luyện mô hình", "", size=13)
    f.box("sel", 490, 105, 200, 50, "Chọn tham số, dừng sớm", "", size=13)
    f.box("ev", 490, 165, 200, 50, "Xếp hạng toàn bộ Item", "", size=13)
    f.box("mask", 750, 45, 345, 75, "Loại Item đã thấy khi xếp hạng", "val: loại train  |  test: loại train + val", size=12)
    f.box("met", 750, 140, 345, 80, "Metric, lặp 5 seed, mean ± std", "Precision, Recall, NDCG, MRR, HitRate@K\nCoverage, Novelty, Diversity, Improvement%", size=12)
    f.arrow("a", "r0.3", "t", "l", via=[(210, 85), (210, 70)])
    f.arrow("a", "r0.5", "v", "l", via=[(210, 102), (210, 130)], head=True)
    f.arrow("a", "r0.7", "x", "l", via=[(195, 120), (195, 190)])
    f.arrow("t", "r", "m", "l")
    f.arrow("v", "r", "sel", "l")
    f.arrow("x", "r", "ev", "l")
    f.arrow("m", "b", "sel", "t")
    f.arrow("sel", "b", "ev", "t")
    f.arrow("ev", "r", "met", "l", via=[(720, 190), (720, 180)])
    f.arrow("mask", "b0.1", "ev", "r0.2", via=[(785, 130), (720, 130), (720, 175)], dash=True)
    f.group(10, 250, 1100, 230, "B. Hội thoại trên ReDial (Item là phim, tiếng Anh)")
    f.box("rv", 25, 300, 175, 70, "valid.jsonl", "kho tri thức + đồ thị")
    f.box("rt", 25, 390, 175, 70, "test.jsonl", "chỉ để đánh giá")
    f.box("g", 265, 280, 200, 60, "Đồ thị hội thoại - phim", "huấn luyện GNN + GCL", size=12)
    f.box("idx", 265, 350, 200, 45, "ChromaDB (đoạn thoại)", "", size=12)
    f.box("turn", 265, 410, 200, 55, "Lượt gợi ý của Recommender", "ngữ cảnh → câu thật + phim", size=12)
    f.box("off", 535, 280, 260, 80, "Toàn bộ lượt: xếp hạng phim", "fold-in từ phim trong ngữ cảnh\nRecall, NDCG, MRR@K (không gọi LLM)", size=12)
    f.box("on", 535, 385, 260, 80, "100 lượt × 3 hệ thống Gemini", "Vanilla LLM, Vanilla RAG, GNN+GCL+RAG", size=12)
    f.box("mr", 860, 280, 235, 80, "Chất lượng gợi ý", "so với phim thật\nRecall@K", size=12)
    f.box("mt", 860, 385, 235, 80, "Chất lượng hội thoại", "BLEU-4, ROUGE-L, Distinct-n\nso với câu thật", size=12)
    f.arrow("rv", "r0.3", "g", "l", via=[(232, 321), (232, 310)])
    f.arrow("rv", "r0.7", "idx", "l", via=[(232, 349), (232, 372)])
    f.arrow("rt", "r", "turn", "l", via=[(232, 425), (232, 437)])
    f.arrow("g", "r", "off", "l0.375")
    f.arrow("turn", "r", "on", "l0.65", via=[(500, 437), (500, 437)])
    f.arrow("idx", "r", "on", "l0.3", via=[(500, 372), (500, 409)])
    f.arrow("off", "r", "mr", "l")
    f.arrow("on", "r", "mt", "l")
    return f


FIGURES = [fig_ipo, fig_arch, fig_preprocess, fig_graph, fig_signal, fig_lightgcn, fig_simgcl, fig_train, fig_rag, fig_eval]


def main() -> None:
    figs = [fn() for fn in FIGURES]
    pages = "".join(f.to_xml(j) for j, f in enumerate(figs))
    (OUT / "pcrs_diagrams.drawio").write_text(
        f'<mxfile host="app.diagrams.net" pages="{len(figs)}">{pages}</mxfile>', encoding="utf-8")
    for f in figs:
        f.render()
        print(f.name)


if __name__ == "__main__":
    main()
