# -*- coding: utf-8 -*-
"""
generate_drawio.py
Cập nhật toàn bộ các file .drawio theo phong cách HỌC THUẬT CHUẨN BÁO CÁO:
- Ô TRẮNG, CHỮ ĐEN, VIỀN ĐEN (fillColor=#FFFFFF, strokeColor=#000000, fontColor=#000000)
- Mũi tên màu đen (strokeColor=#000000) kèm nhãn dữ liệu rõ ràng (labelBackgroundColor=#FFFFFF)
- KÝ HIỆU TOÁN HỌC CHUẨN XÁC:
  + Dùng thẻ HTML chuẩn <sub> và <sup> hiển thị chỉ số dưới và mũ tuyệt đối không lỗi font
  + e_q ∈ ℝ^384, Â = D^-1/2 A D^-1/2, Top-K gợi ý I_K (không bị lỗi ký tự Î_K)
  + Bỏ toàn bộ emoji (👉), dùng ký hiệu báo cáo khoa học thuần túy
- Xuất từng file đơn lẻ (.drawio)
- Xuất file tổng hợp ĐA TRANG (MULTI-PAGE): Tong_Hop_Tat_Ca_Hinh_Ve_PCRS.drawio
  Chứa tất cả 8 hình trên 8 tab trang riêng biệt trong Draw.io!
"""

import os
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

DRAWIO_DIR = os.path.join(os.path.dirname(__file__), 'drawio_diagrams')
os.makedirs(DRAWIO_DIR, exist_ok=True)

def make_diagram_tag(diagram_id, diagram_name, xml_content):
    safe_name = diagram_name.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')
    return f'''  <diagram id="{diagram_id}" name="{safe_name}">
    <mxGraphModel dx="1600" dy="900" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="1654" pageHeight="1169" math="0" shadow="0">
      <root>
        <mxCell id="0" />
        <mxCell id="1" parent="0" />
{xml_content}
      </root>
    </mxGraphModel>
  </diagram>'''

def wrap_mxfile(diagram_tags_str):
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<mxfile host="app.diagrams.net" modified="2026-10-21T18:00:00.000Z" agent="Antigravity" version="21.0.0" type="device">
{diagram_tags_str}
</mxfile>'''

# ==================== 1. HÌNH 1.1: INPUT - PROCESS - OUTPUT ====================
INNER_1_1 = '''
        <mxCell id="title" value="MÔ HÌNH HÓA LUỒNG XỬ LÝ INPUT - PROCESS - OUTPUT CỦA HỆ THỐNG PCRS" style="text;html=1;align=center;verticalAlign=middle;fontSize=15;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="100" y="20" width="1400" height="35" as="geometry" />
        </mxCell>
        
        <!-- INPUT BOX -->
        <mxCell id="box_in" value="&lt;b&gt;1. ĐẦU VÀO HỆ THỐNG (INPUT X)&lt;/b&gt;&lt;br/&gt;&lt;br/&gt;• &lt;b&gt;u&lt;/b&gt;: Khách hàng (user_id, lịch sử tương tác)&lt;br/&gt;• &lt;b&gt;q&lt;sub&gt;t&lt;/sub&gt;&lt;/b&gt;: Phát ngôn hội thoại tại lượt thứ t&lt;br/&gt;• &lt;b&gt;C&lt;sub&gt;t-1&lt;/sub&gt;&lt;/b&gt;: Ngữ cảnh lịch sử đa lượt&lt;br/&gt;• &lt;b&gt;G = (V, E)&lt;/b&gt;: Đồ thị tri thức (Food.com 698K, Zomato 31K)&lt;br/&gt;• &lt;b&gt;M&lt;/b&gt;: CSDL thực đơn &amp;amp; đánh giá chi tiết&lt;br/&gt;&lt;br/&gt;&lt;b&gt;X = (u, q&lt;sub&gt;t&lt;/sub&gt;, C&lt;sub&gt;t-1&lt;/sub&gt;, G, M)&lt;/b&gt;&lt;br/&gt;&lt;i&gt;* Lưu ý: Hệ thống không có chức năng đặt bàn&lt;/i&gt;" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;align=left;spacingLeft=15;fontFamily=Times New Roman;fontSize=11;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="60" y="80" width="360" height="480" as="geometry" />
        </mxCell>
        
        <!-- PROCESS BOX -->
        <mxCell id="box_proc" value="&lt;b&gt;2. QUÁ TRÌNH XỬ LÝ (PROCESS)&lt;/b&gt;&lt;br/&gt;&lt;br/&gt;&lt;b&gt;(a) Nhánh RAG (Truy xuất tri thức):&lt;/b&gt;&lt;br/&gt;• Mã hóa: e&lt;sub&gt;q&lt;/sub&gt; = Enc(q&lt;sub&gt;t&lt;/sub&gt;) ∈ ℝ&lt;sup&gt;384&lt;/sup&gt; (MiniLM-L6-v2)&lt;br/&gt;• ChromaDB + Rerank MMR → Ngữ cảnh thực đơn D&lt;sub&gt;ctx&lt;/sub&gt;&lt;br/&gt;&lt;br/&gt;&lt;b&gt;(b) Nhánh GNN / GCL (Gợi ý cá nhân hóa):&lt;/b&gt;&lt;br/&gt;• LightGCN 2 tầng + SimGCL (nhiễu đồng đều ε = 0.1)&lt;br/&gt;• Dự đoán điểm &amp;amp; sinh Top-K món ăn / nhà hàng: I&lt;sub&gt;K&lt;/sub&gt;&lt;br/&gt;&lt;br/&gt;&lt;b&gt;(c) Prompt Builder:&lt;/b&gt;&lt;br/&gt;• P = Template(D&lt;sub&gt;ctx&lt;/sub&gt;, I&lt;sub&gt;K&lt;/sub&gt;, C&lt;sub&gt;t-1&lt;/sub&gt;, q&lt;sub&gt;t&lt;/sub&gt;)&lt;br/&gt;&lt;br/&gt;&lt;b&gt;(d) LLM Generator:&lt;/b&gt;&lt;br/&gt;• Khóa tri thức đóng, sinh phản hồi tự nhiên r&lt;sub&gt;t&lt;/sub&gt;" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;align=left;spacingLeft=15;fontFamily=Times New Roman;fontSize=11;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="500" y="80" width="650" height="480" as="geometry" />
        </mxCell>

        <!-- OUTPUT BOX -->
        <mxCell id="box_out" value="&lt;b&gt;3. KẾT QUẢ ĐẦU RA (OUTPUT Y)&lt;/b&gt;&lt;br/&gt;&lt;br/&gt;• &lt;b&gt;r&lt;sub&gt;t&lt;/sub&gt;&lt;/b&gt;: Phản hồi ngôn ngữ tự nhiên chuẩn xác,&lt;br/&gt;  giải thích hàm lượng dinh dưỡng, calo &amp;amp; hương vị&lt;br/&gt;&lt;br/&gt;• &lt;b&gt;I&lt;sub&gt;K&lt;/sub&gt;&lt;/b&gt;: Danh sách Top-K món ăn / nhà hàng cá nhân hóa&lt;br/&gt;  (Triệt tiêu thiên lệch phổ biến, Coverage = 20.47%)&lt;br/&gt;&lt;br/&gt;&lt;b&gt;Y = (r&lt;sub&gt;t&lt;/sub&gt;, I&lt;sub&gt;K&lt;/sub&gt;)&lt;/b&gt;" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;align=left;spacingLeft=15;fontFamily=Times New Roman;fontSize=11;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="1230" y="80" width="350" height="480" as="geometry" />
        </mxCell>

        <!-- CONNECTORS / ARROWS WITH DATA LABELS -->
        <mxCell id="edge1" value="Đầu vào X&lt;br/&gt;(u, q&lt;sub&gt;t&lt;/sub&gt;, C&lt;sub&gt;t-1&lt;/sub&gt;, G, M)" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.8;fontFamily=Times New Roman;fontSize=11;fontStyle=1;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="box_in" target="box_proc">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="edge2" value="Đầu ra Y&lt;br/&gt;(r&lt;sub&gt;t&lt;/sub&gt;, I&lt;sub&gt;K&lt;/sub&gt;)" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.8;fontFamily=Times New Roman;fontSize=11;fontStyle=1;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="box_proc" target="box_out">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
'''

# ==================== 2. HÌNH 2.1: KIẾN TRÚC TỔNG QUÁT 4 KHỐI ====================
INNER_2_1 = '''
        <mxCell id="title" value="KIẾN TRÚC TỔNG QUÁT HỆ THỐNG PCRS (GNN + GCL + RAG) - 4 KHỐI XỬ LÝ TUẦN TỰ" style="text;html=1;align=center;verticalAlign=middle;fontSize=15;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="100" y="20" width="1400" height="35" as="geometry" />
        </mxCell>
        <mxCell id="b1" value="&lt;b&gt;KHỐI 1: TIỀN XỬ LÝ&lt;/b&gt;&lt;br/&gt;&lt;br/&gt;• Chuẩn hóa: Norm(q&lt;sub&gt;t&lt;/sub&gt;)&lt;br/&gt;• Trích xuất thực thể: E&lt;sub&gt;t&lt;/sub&gt;&lt;br/&gt;• Vector hóa: e&lt;sub&gt;q&lt;/sub&gt; = Enc(q&lt;sub&gt;t&lt;/sub&gt;) ∈ ℝ&lt;sup&gt;384&lt;/sup&gt;&lt;br/&gt;• Lọc tương tác người dùng ≥ 5&lt;br/&gt;• Tính tần suất w&lt;sub&gt;ui&lt;/sub&gt; = count / max&lt;br/&gt;&lt;br/&gt;&lt;b&gt;Đầu ra: e&lt;sub&gt;q&lt;/sub&gt;, E&lt;sub&gt;t&lt;/sub&gt;, R (w&lt;sub&gt;ui&lt;/sub&gt;)&lt;/b&gt;" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;align=left;spacingLeft=12;fontFamily=Times New Roman;fontSize=11;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="40" y="90" width="310" height="430" as="geometry" />
        </mxCell>
        <mxCell id="b2" value="&lt;b&gt;KHỐI 2: XÂY ĐỒ THỊ&lt;/b&gt;&lt;br/&gt;&lt;br/&gt;• Đồ thị 3 phía: V = U ∪ I ∪ A&lt;br/&gt;• Trọng số (u, i): w&lt;sub&gt;ui&lt;/sub&gt; = count / max&lt;br/&gt;• Trọng số (i, a): w&lt;sub&gt;ia&lt;/sub&gt; = cos(e&lt;sub&gt;i&lt;/sub&gt;, e&lt;sub&gt;a&lt;/sub&gt;)&lt;br/&gt;• Ma trận kề chuẩn hóa:&lt;br/&gt;  Â = D&lt;sup&gt;-1/2&lt;/sup&gt; A D&lt;sup&gt;-1/2&lt;/sup&gt;&lt;br/&gt;&lt;br/&gt;&lt;b&gt;Đầu ra: Đồ thị G, Ma trận Â&lt;/b&gt;" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;align=left;spacingLeft=12;fontFamily=Times New Roman;fontSize=11;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="420" y="90" width="310" height="430" as="geometry" />
        </mxCell>
        <mxCell id="b3" value="&lt;b&gt;KHỐI 3: GNN + GCL&lt;/b&gt;&lt;br/&gt;&lt;br/&gt;• LightGCN 2 tầng: E&lt;sup&gt;(k+1)&lt;/sup&gt; = Â E&lt;sup&gt;(k)&lt;/sup&gt;&lt;br/&gt;• SimGCL: z&#39; = z + ε · sign(Δz)&lt;br/&gt;• Hàm mất mát tương phản InfoNCE&lt;br/&gt;• Tổng hàm mất mát:&lt;br/&gt;  L = L&lt;sub&gt;CE&lt;/sub&gt; + λ·L&lt;sub&gt;cl&lt;/sub&gt; + β||Θ||&lt;sup&gt;2&lt;/sup&gt;&lt;br/&gt;&lt;br/&gt;&lt;b&gt;Đầu ra: Vector nhúng z*, Top-K I&lt;sub&gt;K&lt;/sub&gt;&lt;/b&gt;" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;align=left;spacingLeft=12;fontFamily=Times New Roman;fontSize=11;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="800" y="90" width="330" height="430" as="geometry" />
        </mxCell>
        <mxCell id="b4" value="&lt;b&gt;KHỐI 4: RAG &amp;amp; LLM&lt;/b&gt;&lt;br/&gt;&lt;br/&gt;• ChromaDB tra cứu: D&lt;sub&gt;ctx&lt;/sub&gt; (Top-M)&lt;br/&gt;• Rerank đa dạng hóa bằng MMR&lt;br/&gt;• Prompt Builder:&lt;br/&gt;  P = Template(D&lt;sub&gt;ctx&lt;/sub&gt;, I&lt;sub&gt;K&lt;/sub&gt;, C&lt;sub&gt;t-1&lt;/sub&gt;, q&lt;sub&gt;t&lt;/sub&gt;)&lt;br/&gt;• Sinh phản hồi: r&lt;sub&gt;t&lt;/sub&gt; = LLM(P)&lt;br/&gt;&lt;br/&gt;&lt;b&gt;Đầu ra: Y = (r&lt;sub&gt;t&lt;/sub&gt;, I&lt;sub&gt;K&lt;/sub&gt;)&lt;/b&gt;" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;align=left;spacingLeft=12;fontFamily=Times New Roman;fontSize=11;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="1200" y="90" width="330" height="430" as="geometry" />
        </mxCell>
        
        <!-- CONNECTORS WITH LABELS -->
        <mxCell id="a1" value="e&lt;sub&gt;q&lt;/sub&gt;, E&lt;sub&gt;t&lt;/sub&gt;, R" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.8;fontFamily=Times New Roman;fontSize=11;fontStyle=1;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="b1" target="b2">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="a2" value="G = (V, E), Â" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.8;fontFamily=Times New Roman;fontSize=11;fontStyle=1;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="b2" target="b3">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="a3" value="Top-K gợi ý I&lt;sub&gt;K&lt;/sub&gt;" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.8;fontFamily=Times New Roman;fontSize=11;fontStyle=1;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="b3" target="b4">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
'''

# ==================== 3. HÌNH 2.2: TIỀN XỬ LÝ & TRÍCH XUẤT ====================
INNER_2_2 = '''
        <mxCell id="title" value="HÌNH 2.2: LUỒNG TIỀN XỬ LÝ VÀ TRÍCH XUẤT ĐẶC TRƯNG HỘI THOẠI (MỤC 2.2)" style="text;html=1;align=center;verticalAlign=middle;fontSize=15;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="100" y="20" width="1400" height="35" as="geometry" />
        </mxCell>
        <mxCell id="p1" value="&lt;b&gt;1. CÂU HỎI THÔ&lt;/b&gt;&lt;br/&gt;&lt;br/&gt;Phát ngôn q&lt;sub&gt;t&lt;/sub&gt;:&lt;br/&gt;&amp;quot;Mình muốn ăn món thanh đạm,&lt;br/&gt;ít calo, không cay vào tối nay&amp;quot;&lt;br/&gt;&lt;br/&gt;+ user_id (u)&lt;br/&gt;+ Lịch sử hội thoại C&lt;sub&gt;t-1&lt;/sub&gt;" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;align=left;spacingLeft=12;fontFamily=Times New Roman;fontSize=11;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="40" y="100" width="300" height="400" as="geometry" />
        </mxCell>
        <mxCell id="p2" value="&lt;b&gt;2. CHUẨN HÓA Norm(·)&lt;/b&gt;&lt;br/&gt;&lt;br/&gt;• Hạ chữ thường, lọc ký tự đặc biệt&lt;br/&gt;• Tách từ tiếng Việt / tiếng Anh&lt;br/&gt;• Lọc tương tác người dùng ≥ 5&lt;br/&gt;• Tính tần suất tương tác:&lt;br/&gt;  w&lt;sub&gt;ui&lt;/sub&gt; = count / max" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;align=left;spacingLeft=12;fontFamily=Times New Roman;fontSize=11;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="410" y="100" width="300" height="400" as="geometry" />
        </mxCell>
        <mxCell id="p3" value="&lt;b&gt;3. TRÍCH THỰC THỂ &amp;amp; MÃ HÓA&lt;/b&gt;&lt;br/&gt;&lt;br/&gt;• Tập thực thể E&lt;sub&gt;t&lt;/sub&gt;:&lt;br/&gt;  - Item: &amp;quot;món thanh đạm&amp;quot;&lt;br/&gt;  - Calo: &amp;quot;&amp;lt; 500 calo&amp;quot;&lt;br/&gt;  - Khẩu vị: &amp;quot;không cay&amp;quot;&lt;br/&gt;&lt;br/&gt;• Vector ngữ nghĩa hội thoại:&lt;br/&gt;  e&lt;sub&gt;q&lt;/sub&gt; = Enc(q&lt;sub&gt;t&lt;/sub&gt;) ∈ ℝ&lt;sup&gt;384&lt;/sup&gt; (MiniLM)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;align=left;spacingLeft=12;fontFamily=Times New Roman;fontSize=11;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="780" y="100" width="320" height="400" as="geometry" />
        </mxCell>
        <mxCell id="p4" value="&lt;b&gt;4. ĐẦU RA TIỀN XỬ LÝ&lt;/b&gt;&lt;br/&gt;&lt;br/&gt;• Cho nhánh RAG: Vector e&lt;sub&gt;q&lt;/sub&gt;&lt;br/&gt;• Cho bộ lọc thực đơn: Tập E&lt;sub&gt;t&lt;/sub&gt;&lt;br/&gt;• Cho nhánh GNN: Ma trận tương tác R (w&lt;sub&gt;ui&lt;/sub&gt;)&lt;br/&gt;&lt;br/&gt;&lt;b&gt;Chuyển tiếp sang Xây dựng đồ thị&lt;/b&gt;" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;align=left;spacingLeft=12;fontFamily=Times New Roman;fontSize=11;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="1170" y="100" width="320" height="400" as="geometry" />
        </mxCell>

        <!-- ARROWS WITH LABELS -->
        <mxCell id="ap1" value="q&lt;sub&gt;t&lt;/sub&gt; thô" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.8;fontFamily=Times New Roman;fontSize=11;fontStyle=1;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="p1" target="p2">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="ap2" value="q&lt;sub&gt;norm&lt;/sub&gt; = Norm(q&lt;sub&gt;t&lt;/sub&gt;)" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.8;fontFamily=Times New Roman;fontSize=11;fontStyle=1;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="p2" target="p3">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="ap3" value="e&lt;sub&gt;q&lt;/sub&gt;, E&lt;sub&gt;t&lt;/sub&gt;, w&lt;sub&gt;ui&lt;/sub&gt;" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.8;fontFamily=Times New Roman;fontSize=11;fontStyle=1;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="p3" target="p4">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
'''

# ==================== 4. HÌNH 2.3: ĐỒ THỊ QUAN HỆ U-I-A ====================
INNER_2_3 = '''
        <mxCell id="title" value="HÌNH 2.3: ĐỒ THỊ TRI-PARTITE KHÁCH HÀNG - MÓN ĂN - THUỘC TÍNH (FOOD.COM)" style="text;html=1;align=center;verticalAlign=middle;fontSize=15;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="100" y="20" width="1400" height="35" as="geometry" />
        </mxCell>
        <mxCell id="u1" value="u&lt;sub&gt;1&lt;/sub&gt; (User 1)" style="ellipse;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;" vertex="1" parent="1"><mxGeometry x="150" y="120" width="120" height="65" as="geometry" /></mxCell>
        <mxCell id="u2" value="u&lt;sub&gt;2&lt;/sub&gt; (User 2)" style="ellipse;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;" vertex="1" parent="1"><mxGeometry x="150" y="260" width="120" height="65" as="geometry" /></mxCell>
        <mxCell id="u3" value="u&lt;sub&gt;3&lt;/sub&gt; (User 3)" style="ellipse;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;" vertex="1" parent="1"><mxGeometry x="150" y="400" width="120" height="65" as="geometry" /></mxCell>
        
        <mxCell id="i1" value="i&lt;sub&gt;1&lt;/sub&gt; (Phở bò)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;" vertex="1" parent="1"><mxGeometry x="500" y="100" width="130" height="55" as="geometry" /></mxCell>
        <mxCell id="i2" value="i&lt;sub&gt;2&lt;/sub&gt; (Bún bò)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;" vertex="1" parent="1"><mxGeometry x="500" y="210" width="130" height="55" as="geometry" /></mxCell>
        <mxCell id="i3" value="i&lt;sub&gt;3&lt;/sub&gt; (Bánh mì)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;" vertex="1" parent="1"><mxGeometry x="500" y="320" width="130" height="55" as="geometry" /></mxCell>
        <mxCell id="i4" value="i&lt;sub&gt;4&lt;/sub&gt; (Gà nướng)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;" vertex="1" parent="1"><mxGeometry x="500" y="430" width="130" height="55" as="geometry" /></mxCell>

        <mxCell id="a1" value="a&lt;sub&gt;1&lt;/sub&gt; (Protein cao)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;" vertex="1" parent="1"><mxGeometry x="880" y="140" width="140" height="55" as="geometry" /></mxCell>
        <mxCell id="a2" value="a&lt;sub&gt;2&lt;/sub&gt; (Ít calo)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;" vertex="1" parent="1"><mxGeometry x="880" y="280" width="140" height="55" as="geometry" /></mxCell>
        <mxCell id="a3" value="a&lt;sub&gt;3&lt;/sub&gt; (Nhiều rau)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;" vertex="1" parent="1"><mxGeometry x="880" y="420" width="140" height="55" as="geometry" /></mxCell>

        <!-- EDGES U -> I -->
        <mxCell id="e_u1_i1" value="w = 0.82" style="endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.5;fontFamily=Times New Roman;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="u1" target="i1"><mxGeometry relative="1" as="geometry" /></mxCell>
        <mxCell id="e_u1_i2" value="w = 0.61" style="endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.5;fontFamily=Times New Roman;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="u1" target="i2"><mxGeometry relative="1" as="geometry" /></mxCell>
        <mxCell id="e_u2_i2" value="w = 0.74" style="endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.5;fontFamily=Times New Roman;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="u2" target="i2"><mxGeometry relative="1" as="geometry" /></mxCell>
        <mxCell id="e_u2_i3" value="w = 0.90" style="endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.5;fontFamily=Times New Roman;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="u2" target="i3"><mxGeometry relative="1" as="geometry" /></mxCell>
        <mxCell id="e_u3_i3" value="w = 0.55" style="endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.5;fontFamily=Times New Roman;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="u3" target="i3"><mxGeometry relative="1" as="geometry" /></mxCell>
        <mxCell id="e_u3_i4" value="w = 0.88" style="endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.5;fontFamily=Times New Roman;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="u3" target="i4"><mxGeometry relative="1" as="geometry" /></mxCell>

        <!-- EDGES I -> A -->
        <mxCell id="e_i1_a1" value="cos = 0.91" style="endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.5;dashed=1;fontFamily=Times New Roman;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="i1" target="a1"><mxGeometry relative="1" as="geometry" /></mxCell>
        <mxCell id="e_i2_a1" value="cos = 0.84" style="endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.5;dashed=1;fontFamily=Times New Roman;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="i2" target="a1"><mxGeometry relative="1" as="geometry" /></mxCell>
        <mxCell id="e_i2_a2" value="cos = 0.78" style="endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.5;dashed=1;fontFamily=Times New Roman;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="i2" target="a2"><mxGeometry relative="1" as="geometry" /></mxCell>
        <mxCell id="e_i3_a2" value="cos = 0.82" style="endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.5;dashed=1;fontFamily=Times New Roman;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="i3" target="a2"><mxGeometry relative="1" as="geometry" /></mxCell>
        <mxCell id="e_i4_a3" value="cos = 0.65" style="endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.5;dashed=1;fontFamily=Times New Roman;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="i4" target="a3"><mxGeometry relative="1" as="geometry" /></mxCell>
'''

# ==================== 5. HÌNH 2.4: LAN TRUYỀN 2-HOP ====================
INNER_2_4 = '''
        <mxCell id="title" value="HÌNH 2.4: MINH HỌA LAN TRUYỀN TÍN HIỆU CỘNG TÁC MULTI-HOP (2-HOP)" style="text;html=1;align=center;verticalAlign=middle;fontSize=15;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="100" y="30" width="1400" height="35" as="geometry" />
        </mxCell>
        <mxCell id="u1" value="u&lt;sub&gt;1&lt;/sub&gt;&lt;br/&gt;(Hop 0)" style="ellipse;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=2;fontStyle=1;fontSize=13;fontFamily=Times New Roman;fontColor=#000000;" vertex="1" parent="1"><mxGeometry x="100" y="200" width="130" height="90" as="geometry" /></mxCell>
        <mxCell id="i2" value="i&lt;sub&gt;2&lt;/sub&gt; (Bún bò)&lt;br/&gt;(Hop 1)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=2;fontStyle=1;fontSize=13;fontFamily=Times New Roman;fontColor=#000000;" vertex="1" parent="1"><mxGeometry x="450" y="200" width="160" height="90" as="geometry" /></mxCell>
        <mxCell id="u2" value="u&lt;sub&gt;2&lt;/sub&gt;&lt;br/&gt;(Hop 2)" style="ellipse;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=2;fontStyle=1;fontSize=13;fontFamily=Times New Roman;fontColor=#000000;" vertex="1" parent="1"><mxGeometry x="830" y="200" width="130" height="90" as="geometry" /></mxCell>
        <mxCell id="i3" value="i&lt;sub&gt;3&lt;/sub&gt; (Bánh mì)&lt;br/&gt;&lt;b&gt;Gợi ý cho u&lt;sub&gt;1&lt;/sub&gt;!&lt;/b&gt;" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=2;fontStyle=1;fontSize=13;fontFamily=Times New Roman;fontColor=#000000;" vertex="1" parent="1"><mxGeometry x="1170" y="200" width="180" height="90" as="geometry" /></mxCell>

        <!-- CONNECTORS WITH LABELS -->
        <mxCell id="ar1" value="u&lt;sub&gt;1&lt;/sub&gt; đặt món (w = 0.8)&lt;br/&gt;[Hop 1]" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=2;fontStyle=1;fontSize=11;fontFamily=Times New Roman;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="u1" target="i2">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="ar2" value="u&lt;sub&gt;2&lt;/sub&gt; cùng đặt món&lt;br/&gt;[Hop 2]" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=2;fontStyle=1;fontSize=11;fontFamily=Times New Roman;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="i2" target="u2">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="ar3" value="u&lt;sub&gt;2&lt;/sub&gt; thích i&lt;sub&gt;3&lt;/sub&gt;&lt;br/&gt;(u&lt;sub&gt;1&lt;/sub&gt; chưa từng tương tác)" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=2;fontStyle=1;fontSize=11;fontFamily=Times New Roman;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="u2" target="i3">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
'''

# ==================== 6. HÌNH 2.5: LIGHTGCN K=2 ====================
INNER_2_5 = '''
        <mxCell id="title" value="HÌNH 2.5: CƠ CHẾ LAN TRUYỀN TUYẾN TÍNH ĐA TẦNG VÀ READOUT CỦA LIGHTGCN (K = 2)" style="text;html=1;align=center;verticalAlign=middle;fontSize=15;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="100" y="20" width="1400" height="35" as="geometry" />
        </mxCell>
        <mxCell id="l0" value="&lt;b&gt;TẦNG 0: KHỞI TẠO&lt;/b&gt;&lt;br/&gt;&lt;br/&gt;• e&lt;sub&gt;u&lt;/sub&gt;&lt;sup&gt;(0)&lt;/sup&gt; ∈ ℝ&lt;sup&gt;d&lt;/sup&gt; (d = 64)&lt;br/&gt;• e&lt;sub&gt;i&lt;/sub&gt;&lt;sup&gt;(0)&lt;/sup&gt; ∈ ℝ&lt;sup&gt;d&lt;/sup&gt;&lt;br/&gt;&lt;br/&gt;- Nhúng ngẫu nhiên ban đầu&lt;br/&gt;- Chưa có thông tin cấu trúc đồ thị" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;align=left;spacingLeft=12;fontFamily=Times New Roman;fontSize=11;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="50" y="100" width="280" height="420" as="geometry" />
        </mxCell>
        <mxCell id="l1" value="&lt;b&gt;TẦNG 1: 1-HOP&lt;/b&gt;&lt;br/&gt;&lt;br/&gt;• E&lt;sup&gt;(1)&lt;/sup&gt; = Â · E&lt;sup&gt;(0)&lt;/sup&gt;&lt;br/&gt;&lt;br/&gt;- Thu thập thông tin láng giềng trực tiếp&lt;br/&gt;- Khách hàng ↔ Món ăn đã tương tác" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;align=left;spacingLeft=12;fontFamily=Times New Roman;fontSize=11;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="420" y="100" width="290" height="420" as="geometry" />
        </mxCell>
        <mxCell id="l2" value="&lt;b&gt;TẦNG 2: 2-HOP&lt;/b&gt;&lt;br/&gt;&lt;br/&gt;• E&lt;sup&gt;(2)&lt;/sup&gt; = Â · E&lt;sup&gt;(1)&lt;/sup&gt;&lt;br/&gt;&lt;br/&gt;- Bắt tín hiệu sở thích gián tiếp (2-hop)&lt;br/&gt;- K = 2 tối ưu, tránh Over-smoothing" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;align=left;spacingLeft=12;fontFamily=Times New Roman;fontSize=11;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="800" y="100" width="290" height="420" as="geometry" />
        </mxCell>
        <mxCell id="ro" value="&lt;b&gt;READOUT &amp;amp; DỰ ĐOÁN&lt;/b&gt;&lt;br/&gt;&lt;br/&gt;• z = (1/3) · (E&lt;sup&gt;(0)&lt;/sup&gt; + E&lt;sup&gt;(1)&lt;/sup&gt; + E&lt;sup&gt;(2)&lt;/sup&gt;)&lt;br/&gt;&lt;br/&gt;• Dự đoán điểm tương tác:&lt;br/&gt;  ŷ&lt;sub&gt;ui&lt;/sub&gt; = z&lt;sub&gt;u&lt;/sub&gt;&lt;sup&gt;T&lt;/sup&gt; · z&lt;sub&gt;i&lt;/sub&gt;&lt;br/&gt;&lt;br/&gt;&lt;b&gt;Sắp xếp giảm dần → Top-K gợi ý I&lt;sub&gt;K&lt;/sub&gt;&lt;/b&gt;" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;align=left;spacingLeft=12;fontFamily=Times New Roman;fontSize=11;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="1180" y="100" width="290" height="420" as="geometry" />
        </mxCell>

        <!-- ARROWS WITH LABELS -->
        <mxCell id="el1" value="E&lt;sup&gt;(1)&lt;/sup&gt; = Â · E&lt;sup&gt;(0)&lt;/sup&gt;" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.8;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="l0" target="l1">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="el2" value="E&lt;sup&gt;(2)&lt;/sup&gt; = Â · E&lt;sup&gt;(1)&lt;/sup&gt;" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.8;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="l1" target="l2">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="el3" value="Readout z*" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.8;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="l2" target="ro">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
'''

# ==================== 7. HÌNH 2.6: SIMGCL ====================
INNER_2_6 = '''
        <mxCell id="title" value="HÌNH 2.6: HỌC TƯƠNG PHẢN SIMGCL VỚI NHIỄU ĐỒNG ĐỀU VÀ INFONCE LOSS" style="text;html=1;align=center;verticalAlign=middle;fontSize=15;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="100" y="20" width="1400" height="35" as="geometry" />
        </mxCell>
        <mxCell id="zgoc" value="&lt;b&gt;VECTOR NHÚNG GỐC&lt;/b&gt;&lt;br/&gt;&lt;br/&gt;z = LightGCN(G) ∈ ℝ&lt;sup&gt;64&lt;/sup&gt;&lt;br/&gt;&lt;br/&gt;• Hệ số nhiễu: ε = 0.1&lt;br/&gt;• Nhiệt độ: τ = 0.2" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;align=center;fontFamily=Times New Roman;fontSize=11;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="60" y="220" width="250" height="180" as="geometry" />
        </mxCell>
        <mxCell id="v1" value="&lt;b&gt;VIEW 1 (Nhiễu #1)&lt;/b&gt;&lt;br/&gt;&lt;br/&gt;z&#39; = z + ε · sign(Δz)&lt;br/&gt;Δz ~ U(0, 1)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;align=center;fontFamily=Times New Roman;fontSize=11;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="440" y="110" width="280" height="150" as="geometry" />
        </mxCell>
        <mxCell id="v2" value="&lt;b&gt;VIEW 2 (Nhiễu #2)&lt;/b&gt;&lt;br/&gt;&lt;br/&gt;z&#39;&#39; = z + ε · sign(Δz&#39;)&lt;br/&gt;Δz&#39; ~ U(0, 1)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;align=center;fontFamily=Times New Roman;fontSize=11;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="440" y="360" width="280" height="150" as="geometry" />
        </mxCell>
        <mxCell id="loss" value="&lt;b&gt;HÀM MẤT MÁT TƯƠNG PHẢN INFONCE&lt;/b&gt;&lt;br/&gt;&lt;br/&gt;L&lt;sub&gt;cl&lt;/sub&gt; = -∑ log [ exp(sim(z&#39;, z&#39;&#39;) / τ) / ∑ exp(sim(z&#39;, z&lt;sub&gt;neg&lt;/sub&gt;&#39;&#39;) / τ) ]&lt;br/&gt;&lt;br/&gt;&lt;b&gt;TÁC DỤNG CỐT LÕI:&lt;/b&gt;&lt;br/&gt;• Phân bố đồng đều các vector nhúng trên không gian siêu cầu&lt;br/&gt;• &lt;b&gt;TRIỆT TIÊU THIÊN LỆCH PHỔ BIẾN (POPULARITY BIAS)&lt;/b&gt;&lt;br/&gt;• Tăng Coverage@20 từ 2.79% (LightGCN) lên 20.47% (PCRS)&lt;br/&gt;&lt;br/&gt;&lt;b&gt;Hàm mất mát tổng thể:&lt;/b&gt;&lt;br/&gt;L = L&lt;sub&gt;CE&lt;/sub&gt; + λ·L&lt;sub&gt;cl&lt;/sub&gt; + β||Θ||&lt;sup&gt;2&lt;/sup&gt;" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;align=left;spacingLeft=15;fontFamily=Times New Roman;fontSize=11;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="840" y="110" width="550" height="400" as="geometry" />
        </mxCell>

        <!-- ARROWS WITH LABELS -->
        <mxCell id="av1" value="+ ε · sign(Δz)" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.8;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="zgoc" target="v1">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="av2" value="+ ε · sign(Δz&#39;)" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.8;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="zgoc" target="v2">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="al1" value="Cặp mẫu (z&#39;, z&#39;&#39;)" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.8;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="v1" target="loss">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="al2" value="InfoNCE Loss" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.8;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="v2" target="loss">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
'''

# ==================== 8. HÌNH 2.7: LUỒNG RAG ====================
INNER_2_7 = '''
        <mxCell id="title" value="HÌNH 2.7: LUỒNG XỬ LÝ TRUY XUẤT NGỮ CẢNH RAG VÀ SINH PHẢN HỒI (MỤC 2.5)" style="text;html=1;align=center;verticalAlign=middle;fontSize=15;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="100" y="20" width="1400" height="35" as="geometry" />
        </mxCell>
        <mxCell id="r1" value="&lt;b&gt;1. CÂU HỎI q&lt;sub&gt;t&lt;/sub&gt;&lt;/b&gt;&lt;br/&gt;&lt;br/&gt;• Ngữ cảnh C&lt;sub&gt;t-1&lt;/sub&gt;&lt;br/&gt;• Ý định người dùng:&lt;br/&gt;&amp;quot;Món ít calo, thanh đạm&amp;quot;" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;align=center;fontFamily=Times New Roman;fontSize=11;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="40" y="150" width="230" height="280" as="geometry" />
        </mxCell>
        <mxCell id="r2" value="&lt;b&gt;2. VECTOR ENCODER&lt;/b&gt;&lt;br/&gt;&lt;br/&gt;• Mô hình: MiniLM-L6-v2&lt;br/&gt;• e&lt;sub&gt;q&lt;/sub&gt; = Enc(q&lt;sub&gt;t&lt;/sub&gt;) ∈ ℝ&lt;sup&gt;384&lt;/sup&gt;" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;align=center;fontFamily=Times New Roman;fontSize=11;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="340" y="150" width="230" height="280" as="geometry" />
        </mxCell>
        <mxCell id="r3" value="&lt;b&gt;3. CHROMADB + MMR&lt;/b&gt;&lt;br/&gt;&lt;br/&gt;• Chỉ mục HNSW tra cứu&lt;br/&gt;• Thuật toán MMR đa dạng hóa&lt;br/&gt;&lt;br/&gt;&lt;b&gt;Ngữ cảnh: D&lt;sub&gt;ctx&lt;/sub&gt;&lt;/b&gt;" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;align=center;fontFamily=Times New Roman;fontSize=11;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="640" y="150" width="240" height="280" as="geometry" />
        </mxCell>
        <mxCell id="r4" value="&lt;b&gt;4. PROMPT BUILDER&lt;/b&gt;&lt;br/&gt;&lt;br/&gt;P = Template(&lt;br/&gt;  D&lt;sub&gt;ctx&lt;/sub&gt;, I&lt;sub&gt;K&lt;/sub&gt;, C&lt;sub&gt;t-1&lt;/sub&gt;, q&lt;sub&gt;t&lt;/sub&gt;&lt;br/&gt;)&lt;br/&gt;&lt;br/&gt;Khóa chặt tri thức thực đơn đóng" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;align=center;fontFamily=Times New Roman;fontSize=11;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="950" y="150" width="250" height="280" as="geometry" />
        </mxCell>
        <mxCell id="r5" value="&lt;b&gt;5. LLM RESPONSE&lt;/b&gt;&lt;br/&gt;&lt;br/&gt;r&lt;sub&gt;t&lt;/sub&gt; = LLM(P)&lt;br/&gt;&lt;br/&gt;&lt;b&gt;Đầu ra cuối:&lt;/b&gt;&lt;br/&gt;• Phản hồi tự nhiên r&lt;sub&gt;t&lt;/sub&gt;&lt;br/&gt;• Top-K gợi ý I&lt;sub&gt;K&lt;/sub&gt;" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;align=center;fontFamily=Times New Roman;fontSize=11;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="1270" y="150" width="240" height="280" as="geometry" />
        </mxCell>

        <!-- CONNECTORS WITH LABELS -->
        <mxCell id="ra1" value="q&lt;sub&gt;t&lt;/sub&gt;" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.8;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="r1" target="r2">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="ra2" value="e&lt;sub&gt;q&lt;/sub&gt; ∈ ℝ&lt;sup&gt;384&lt;/sup&gt;" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.8;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="r2" target="r3">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="ra3" value="Ngữ cảnh D&lt;sub&gt;ctx&lt;/sub&gt;" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.8;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="r3" target="r4">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="ra4" value="Prompt P&lt;br/&gt;(+ I&lt;sub&gt;K&lt;/sub&gt; từ GNN)" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=classic;endFill=1;strokeColor=#000000;strokeWidth=1.8;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="r4" target="r5">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
'''

# ==================== PHẦN MỚI: DANH SÁCH TẤT CẢ CÁC BIỂU ĐỒ THỰC NGHIỆM ====================
import base64
IMG_DIR = os.path.join(os.path.dirname(__file__), 'bao_cao', 'hinh_anh_moi')

def make_chart_inner_xml(img_filename, title_text, desc_text):
    img_path = os.path.join(IMG_DIR, img_filename)
    if not os.path.exists(img_path):
        print(f"Warning: Image file not found: {img_path}")
        b64 = ""
    else:
        with open(img_path, 'rb') as f:
            b64 = base64.b64encode(f.read()).decode('ascii')
    
    # Escape XML
    safe_title = title_text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')
    safe_desc = desc_text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')
    
    return f'''
        <mxCell id="chart_title" value="{safe_title}" style="text;html=1;align=center;verticalAlign=middle;fontSize=15;fontStyle=1;fontFamily=Times New Roman;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="100" y="20" width="1400" height="35" as="geometry" />
        </mxCell>
        <mxCell id="chart_img" value="" style="shape=image;verticalLabelPosition=bottom;labelBackgroundColor=default;verticalAlign=top;aspect=fixed;imageAspect=0;image=data:image/png;base64,{b64};" vertex="1" parent="1">
          <mxGeometry x="127" y="70" width="1400" height="770" as="geometry" />
        </mxCell>
        <mxCell id="chart_desc" value="{safe_desc}" style="text;html=1;align=left;verticalAlign=top;fontSize=11;fontFamily=Times New Roman;fontColor=#000000;whiteSpace=wrap;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1;spacing=8;" vertex="1" parent="1">
          <mxGeometry x="127" y="860" width="1400" height="70" as="geometry" />
        </mxCell>
'''

CHART_PAGES = [
    {
        'id': 'page_chart_1',
        'tab_name': 'Biểu đồ 2.1 - Food.com Recall & NDCG',
        'img_filename': 'Bieu_do_1_Food_Recall_NDCG_cot.png',
        'title': 'BIỂU ĐỒ 2.1: SO SÁNH HIỆU NĂNG RECALL@20 VÀ NDCG@20 TRÊN BỘ DỮ LIỆU FOOD.COM (BẢNG 2.1)',
        'desc': '• Ghi chú: Biểu đồ cột trực quan hóa mức độ hồi tưởng (Recall@20) và chất lượng xếp hạng (NDCG@20) của 7 phương pháp trên Food.com. LightGCN (GP4) đạt Recall@20 = 0.0369 nhờ tín hiệu lan truyền đồ thị. PCRS (GP7) cân bằng giữa khám phá danh mục và xếp hạng cá nhân hóa.',
        'filenames': ['Bieu_do_1_Food_Recall_NDCG_cot.drawio']
    },
    {
        'id': 'page_chart_2',
        'tab_name': 'Biểu đồ 2.2 - Food.com HitRate & Coverage',
        'img_filename': 'Bieu_do_2_Food_HitRate_Coverage_cot.png',
        'title': 'BIỂU ĐỒ 2.2: ĐỐI SÁNH TỶ LỆ TRÚNG HITRATE@20 VÀ ĐỘ BAO PHỦ COVERAGE@20 TRÊN FOOD.COM (BẢNG 2.1)',
        'desc': '• Ghi chú: Minh chứng trực quan cho sự đánh đổi giữa độ trúng lịch sử và độ phủ thực đơn. LightGCN bị thiên kiến nặng vào món phổ biến (Coverage chỉ 2.79%), trong khi PCRS đẩy Coverage lên đỉnh 20.47% (khám phá hơn 1/5 kho thực đơn).',
        'filenames': ['Bieu_do_2_Food_HitRate_Coverage_cot.drawio']
    },
    {
        'id': 'page_chart_3',
        'tab_name': 'Biểu đồ 2.3 - Food.com Recall theo K (Đường)',
        'img_filename': 'Bieu_do_3_Food_Recall_theo_K_duong.png',
        'title': 'BIỂU ĐỒ 2.3: ĐƯỜNG XU HƯỚNG TĂNG TRƯỞNG RECALL@K THEO K (K = 5, 10, 15, 20) TRÊN FOOD.COM',
        'desc': '• Ghi chú: Biểu đồ đường phân tích độ nhạy của Recall@K khi mở rộng danh sách Top-K từ 5 đến 20. Thể hiện tính nhất quán và xu thế tăng trưởng của các mô hình đồ thị.',
        'filenames': ['Bieu_do_3_Food_Recall_theo_K_duong.drawio']
    },
    {
        'id': 'page_chart_4',
        'tab_name': 'Biểu đồ 2.4 - Zomato Top-10 Metrics',
        'img_filename': 'Bieu_do_4_Zomato_Top10_Metrics_cot.png',
        'title': 'BIỂU ĐỒ 2.4: ĐỐI SÁNH CÁC CHỈ SỐ GỢI Ý TOP-10 TRÊN BỘ DỮ LIỆU ZOMATO (BẢNG 2.2)',
        'desc': '• Ghi chú: Biểu đồ cột thể hiện Precision@10, Recall@10, NDCG@10, HitRate@10 trên Zomato. SimGCL và PCRS đạt hiệu năng vượt trội với HitRate@10 = 10.65% và NDCG@10 = 0.0466.',
        'filenames': ['Bieu_do_4_Zomato_Top10_Metrics_cot.drawio']
    },
    {
        'id': 'page_chart_5',
        'tab_name': 'Biểu đồ 2.5 - Zomato Top-20 Metrics',
        'img_filename': 'Bieu_do_5_Zomato_Top20_Metrics_cot.png',
        'title': 'BIỂU ĐỒ 2.5: ĐỐI SÁNH CÁC CHỈ SỐ GỢI Ý TOP-20 TRÊN BỘ DỮ LIỆU ZOMATO (BẢNG 2.2)',
        'desc': '• Ghi chú: Biểu đồ cột thể hiện hiệu năng Top-20 trên Zomato. PCRS đạt Recall@20 = 20.86%, HitRate@20 = 21.50% và Coverage@20 đạt 100.0%, bao phủ toàn bộ mạng lưới nhà hàng ẩm thực.',
        'filenames': ['Bieu_do_5_Zomato_Top20_Metrics_cot.drawio']
    },
    {
        'id': 'page_chart_6',
        'tab_name': 'Biểu đồ 2.6 - Zomato Metrics theo K (Đường)',
        'img_filename': 'Bieu_do_6_Zomato_Metrics_theo_K_duong.png',
        'title': 'BIỂU ĐỒ 2.6: ĐƯỜNG XU HƯỚNG TĂNG TRƯỞNG CÁC CHỈ SỐ THEO K TRÊN BỘ DỮ LIỆU ZOMATO',
        'desc': '• Ghi chú: Đường xu hướng của Recall@K và HitRate@K khi K tăng từ 5 đến 20 trên Zomato. Thể hiện năng lực hội tụ nhanh và ổn định vượt trội của hệ gợi ý PCRS.',
        'filenames': ['Bieu_do_6_Zomato_Metrics_theo_K_duong.drawio']
    },
    {
        'id': 'page_chart_7',
        'tab_name': 'Biểu đồ 2.7 - Ablation Coverage Food.com',
        'img_filename': 'Bieu_do_7_Ablation_Coverage_cot.png',
        'title': 'BIỂU ĐỒ 2.7: ĐỘT PHÁ ĐỘ BAO PHỦ THỰC ĐƠN COVERAGE@20 QUA 4 CẤU HÌNH ABLATION STUDY (BẢNG 2.4)',
        'desc': '• Ghi chú: Phân tích bóc tách thành phần kỹ thuật. Coverage@20 từ 2.79% (LightGCN) nhảy vọt lên 5.21% (SimGCL) và đạt đỉnh 20.47% (PCRS toàn diện), chứng minh hiệu ứng Superadditive khi kết hợp GNN+GCL+RAG.',
        'filenames': ['Bieu_do_7_Ablation_Coverage_cot.drawio']
    },
    {
        'id': 'page_chart_8',
        'tab_name': 'Biểu đồ 2.8 - So sánh Coverage 2 Dataset',
        'img_filename': 'Bieu_do_8_So_sanh_Coverage_2_Dataset_cot.png',
        'title': 'BIỂU ĐỒ 2.8: ĐỐI SÁNH ĐỘ BAO PHỦ DANH MỤC COVERAGE@20 LIÊN BỘ DỮ LIỆU (FOOD.COM VS ZOMATO)',
        'desc': '• Ghi chú: So sánh độ bao phủ thực đơn giữa môi trường siêu thưa Food.com (160K món, thưa 99.98%) và Zomato (mật độ 1.32%). PCRS đều đạt mức bao phủ cao nhất trên cả hai miền thử nghiệm.',
        'filenames': ['Bieu_do_8_So_sanh_Coverage_2_Dataset_cot.drawio']
    },
    {
        'id': 'page_chart_9',
        'tab_name': 'Biểu đồ 2.9 - Phân loại 6 nhóm Ý định Zomato',
        'img_filename': 'Bieu_do_9_Zomato_Intent_Classification_cot.png',
        'title': 'BIỂU ĐỒ 2.9: HIỆU NĂNG F1-SCORE PHÂN LOẠI 6 NHÓM Ý ĐỊNH KHÁCH HÀNG TRÊN ZOMATO (BẢNG 2.3)',
        'desc': '• Ghi chú: F1-Score phân loại 6 nhóm ý định thực khách (không có chức năng đặt bàn): Khiếu nại (93.58%), Không gian/View (92.41%), Giá cả (93.13%), Hương vị/Calo (77.10%), Món nổi bật (61.50%), Phục vụ (57.26%).',
        'filenames': ['Bieu_do_9_Zomato_Intent_Classification_cot.drawio']
    },
    {
        'id': 'page_hinh_2_8',
        'tab_name': 'Hình 2.8 - Phân bố tương tác Long-tail',
        'img_filename': 'Hinh_2_8_Long_tail_distribution.png',
        'title': 'HÌNH 2.8: PHÂN BỐ TƯƠNG TÁC DÀI ĐUÔI (LONG-TAIL DISTRIBUTION) TRÊN BỘ DỮ LIỆU FOOD.COM',
        'desc': '• Ghi chú: Phân bố số lượng tương tác theo luật lũy thừa (Power-Law). 80% tương tác chỉ tập trung vào dưới 5% món ăn phổ biến, khẳng định sự cần thiết sống còn của cơ chế học tương phản SimGCL và RAG trong PCRS.',
        'filenames': ['Hinh_2_8_Long_tail_distribution.drawio']
    }
]

# ==================== DANH SÁCH TẤT CẢ CÁC TRANG KIẾN TRÚC ====================
DIAGRAM_PAGES = [
    {
        'id': 'page_1_1',
        'tab_name': 'Hình 1.1 - Input Process Output',
        'inner_xml': INNER_1_1,
        'filenames': ['Hinh_1_1_Input_Process_Output.drawio']
    },
    {
        'id': 'page_2_1',
        'tab_name': 'Hình 2.1 - Kiến trúc tổng quát PCRS',
        'inner_xml': INNER_2_1,
        'filenames': ['PCRS_Architecture.drawio']
    },
    {
        'id': 'page_2_2',
        'tab_name': 'Hình 2.2 - Tiền xử lý & Trích xuất',
        'inner_xml': INNER_2_2,
        'filenames': ['Hinh_2_2_Tien_xu_ly_va_Trich_xuat.drawio']
    },
    {
        'id': 'page_2_3',
        'tab_name': 'Hình 2.3 - Đồ thị quan hệ U-I-A',
        'inner_xml': INNER_2_3,
        'filenames': ['Hinh_2_3_Do_thi_quan_he_U_I_A.drawio', 'Hinh_1_1_Bipartite_Graph.drawio']
    },
    {
        'id': 'page_2_4',
        'tab_name': 'Hình 2.4 - Collaborative Signal (2-hop)',
        'inner_xml': INNER_2_4,
        'filenames': ['Hinh_2_1_Collaborative_Signal_2hop.drawio']
    },
    {
        'id': 'page_2_5',
        'tab_name': 'Hình 2.5 - LightGCN K=2 & Readout',
        'inner_xml': INNER_2_5,
        'filenames': ['Hinh_2_2_LightGCN_Architecture.drawio']
    },
    {
        'id': 'page_2_6',
        'tab_name': 'Hình 2.6 - SimGCL & InfoNCE Loss',
        'inner_xml': INNER_2_6,
        'filenames': ['Hinh_3_2_SimGCL_JointLoss_Architecture.drawio']
    },
    {
        'id': 'page_2_7',
        'tab_name': 'Hình 2.7 - Luồng RAG & LLM',
        'inner_xml': INNER_2_7,
        'filenames': ['Hinh_2_7_RAG_Pipeline.drawio']
    },
]

# Chuẩn bị inner_xml cho các trang biểu đồ
for c in CHART_PAGES:
    c['inner_xml'] = make_chart_inner_xml(c['img_filename'], c['title'], c['desc'])

# 1. Ghi các file đơn lẻ cho HÌNH KIẾN TRÚC
for item in DIAGRAM_PAGES:
    d_tag = make_diagram_tag(item['id'], item['tab_name'], item['inner_xml'])
    single_file_content = wrap_mxfile(d_tag)
    for fname in item['filenames']:
        fpath = os.path.join(DRAWIO_DIR, fname)
        with open(fpath, 'w', encoding='utf-8') as f:
            f.write(single_file_content)
        print(f"Generated Single Draw.io (Architecture): {fname}")

# 2. Ghi các file đơn lẻ cho BIỂU ĐỒ THỰC NGHIỆM
for item in CHART_PAGES:
    d_tag = make_diagram_tag(item['id'], item['tab_name'], item['inner_xml'])
    single_file_content = wrap_mxfile(d_tag)
    for fname in item['filenames']:
        fpath = os.path.join(DRAWIO_DIR, fname)
        with open(fpath, 'w', encoding='utf-8') as f:
            f.write(single_file_content)
        print(f"Generated Single Draw.io (Chart): {fname}")

# 3. Ghi file TỔNG HỢP CHỈ RIÊNG BIỂU ĐỒ (Tong_Hop_Tat_Ca_Bieu_Do_PCRS.drawio)
chart_tags_list = []
for item in CHART_PAGES:
    tag = make_diagram_tag(item['id'], item['tab_name'], item['inner_xml'])
    chart_tags_list.append(tag)

charts_only_xml = wrap_mxfile("\n".join(chart_tags_list))
charts_master_file = os.path.join(DRAWIO_DIR, 'Tong_Hop_Tat_Ca_Bieu_Do_PCRS.drawio')
with open(charts_master_file, 'w', encoding='utf-8') as f:
    f.write(charts_master_file := charts_only_xml)
print(f"\n===> GENERATED CHARTS-ONLY MULTI-PAGE DRAW.IO: Tong_Hop_Tat_Ca_Bieu_Do_PCRS.drawio ({len(CHART_PAGES)} tabs)")

# 4. Ghi file ĐẠI TỔNG HỢP TOÀN BỘ (Tong_Hop_Tat_Ca_Hinh_Ve_PCRS.drawio)
# Gồm cả 8 hình kiến trúc + 10 biểu đồ/phân bố = 18 tabs!
all_combined = DIAGRAM_PAGES + CHART_PAGES
all_tags_list = []
for item in all_combined:
    tag = make_diagram_tag(item['id'], item['tab_name'], item['inner_xml'])
    all_tags_list.append(tag)

multi_page_xml = wrap_mxfile("\n".join(all_tags_list))
master_file = os.path.join(DRAWIO_DIR, 'Tong_Hop_Tat_Ca_Hinh_Ve_PCRS.drawio')
with open(master_file, 'w', encoding='utf-8') as f:
    f.write(multi_page_xml)

print(f"\n===> GENERATED MASTER MULTI-PAGE DRAW.IO: {master_file}")
print(f"File chứa TỔNG CỘNG {len(all_combined)} trang / tabs riêng biệt:")
print(f" - 8 Tabs Hình vẽ kiến trúc học thuật (Ô trắng, chữ đen, viền đen, công thức chuẩn)")
print(f" - 10 Tabs Biểu đồ thực nghiệm cột/đường & phân bố tương tác chuẩn xác")

