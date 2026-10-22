# -*- coding: utf-8 -*-
"""
create_hinh_1_1_diagram.py
Tạo sơ đồ Hình 1.1: Luồng xử lý Input - Process - Output cho Trợ lý hội thoại AI nhà hàng
- Xuất file Draw.io: drawio_diagrams/Hinh_1_1_Input_Process_Output.drawio
- Xuất file ảnh PNG độ nét cao (DPI 300): bao_cao/scripts_xuat_word/Hinh_1_1_Input_Process_Output.png
"""

import os
import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
import matplotlib.pyplot as plt
import matplotlib.patches as patches

# ─────────────────────────────────────────────────────────────
# 1. TẠO FILE DRAW.IO XML
# ─────────────────────────────────────────────────────────────
drawio_xml = '''<?xml version="1.0" encoding="UTF-8"?>
<mxfile host="app.diagrams.net" modified="2026-10-14T15:00:00.000Z" agent="Antigravity" version="21.0.0" type="device">
  <diagram id="fig_1_1_ipo" name="Input Process Output Flow">
    <mxGraphModel dx="1400" dy="850" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="1654" pageHeight="1169" math="0" shadow="0">
      <root>
        <mxCell id="0" />
        <mxCell id="1" parent="0" />

        <!-- TITLE -->
        <mxCell id="title" value="MÔ HÌNH HÓA LUỒNG XỬ LÝ INPUT - PROCESS - OUTPUT CỦA TRỢ LÝ HỘI THOẠI AI NHÀ HÀNG (PCRS)" 
          style="text;html=1;strokeColor=none;fillColor=none;align=center;verticalAlign=middle;whiteSpace=wrap;rounded=0;fontSize=15;fontStyle=1;fontColor=#000000;fontFamily=Times New Roman;" vertex="1" parent="1">
          <mxGeometry x="100" y="20" width="1400" height="35" as="geometry" />
        </mxCell>

        <!-- ==================== KHỐI INPUT ==================== -->
        <mxCell id="box_input" value="" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=2;" vertex="1" parent="1">
          <mxGeometry x="60" y="80" width="340" height="480" as="geometry" />
        </mxCell>
        <mxCell id="lbl_input" value="1. ĐẦU VÀO HỆ THỐNG (INPUT X)" style="text;html=1;strokeColor=none;fillColor=none;align=center;verticalAlign=top;fontStyle=1;fontSize=13;fontColor=#000000;fontFamily=Times New Roman;" vertex="1" parent="1">
          <mxGeometry x="70" y="90" width="320" height="30" as="geometry" />
        </mxCell>

        <mxCell id="in_user" value="Khách hàng u&#xa;ID người dùng, lịch sử tương tác" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.2;fontColor=#000000;fontFamily=Times New Roman;fontSize=11;" vertex="1" parent="1">
          <mxGeometry x="85" y="130" width="290" height="55" as="geometry" />
        </mxCell>

        <mxCell id="in_query" value="Phát ngôn hội thoại q&lt;sub&gt;t&lt;/sub&gt;&#xa;Câu hỏi/yêu cầu ngôn ngữ tự nhiên tại lượt t" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.2;fontColor=#000000;fontFamily=Times New Roman;fontSize=11;" vertex="1" parent="1">
          <mxGeometry x="85" y="200" width="290" height="55" as="geometry" />
        </mxCell>

        <mxCell id="in_hist" value="Lịch sử đối thoại đa lượt C&lt;sub&gt;t-1&lt;/sub&gt;&#xa;Ngữ cảnh tích lũy các lượt trao đổi trước" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.2;fontColor=#000000;fontFamily=Times New Roman;fontSize=11;" vertex="1" parent="1">
          <mxGeometry x="85" y="270" width="290" height="55" as="geometry" />
        </mxCell>

        <mxCell id="in_graph" value="Đồ thị tri thức ẩm thực G = (V, E)&#xa;Tương tác Khách hàng - Món ăn Food.com / Zomato" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.2;fontColor=#000000;fontFamily=Times New Roman;fontSize=11;" vertex="1" parent="1">
          <mxGeometry x="85" y="340" width="290" height="55" as="geometry" />
        </mxCell>

        <mxCell id="in_menu" value="CSDL Thực đơn thời gian thực M&#xa;Giá niêm yết, dinh dưỡng, calo, tình trạng còn/hết" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.2;fontColor=#000000;fontFamily=Times New Roman;fontSize=11;" vertex="1" parent="1">
          <mxGeometry x="85" y="410" width="290" height="55" as="geometry" />
        </mxCell>

        <mxCell id="in_math" value="X = ⟨u, q&lt;sub&gt;t&lt;/sub&gt;, C&lt;sub&gt;t-1&lt;/sub&gt;, G, M⟩" style="text;html=1;strokeColor=#000000;strokeWidth=1.5;fillColor=#FFFFFF;align=center;verticalAlign=middle;fontStyle=1;fontSize=12;fontColor=#000000;fontFamily=Times New Roman;rounded=1;" vertex="1" parent="1">
          <mxGeometry x="85" y="485" width="290" height="35" as="geometry" />
        </mxCell>

        <!-- ==================== KHỐI PROCESS ==================== -->
        <mxCell id="box_proc" value="" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=2;" vertex="1" parent="1">
          <mxGeometry x="460" y="80" width="670" height="480" as="geometry" />
        </mxCell>
        <mxCell id="lbl_proc" value="2. QUÁ TRÌNH XỬ LÝ LAI HAI NHÁNH SONG SONG (PROCESS)" style="text;html=1;strokeColor=none;fillColor=none;align=center;verticalAlign=top;fontStyle=1;fontSize=13;fontColor=#000000;fontFamily=Times New Roman;" vertex="1" parent="1">
          <mxGeometry x="480" y="90" width="630" height="30" as="geometry" />
        </mxCell>

        <!-- Nhánh 1A: RAG -->
        <mxCell id="box_rag" value="" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;" vertex="1" parent="1">
          <mxGeometry x="480" y="130" width="300" height="200" as="geometry" />
        </mxCell>
        <mxCell id="lbl_rag" value="Nhánh 1A: Ngữ nghĩa RAG&#xa;MiniLM (384-d) + ChromaDB + MMR&#xa;Tra cứu calo, công thức, thực đơn đóng&#xa;&#xa;👉 Thu được Ngữ cảnh D_ctx" style="text;html=1;strokeColor=none;fillColor=none;align=center;verticalAlign=middle;fontFamily=Times New Roman;fontSize=11;fontStyle=1;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="490" y="145" width="280" height="170" as="geometry" />
        </mxCell>

        <!-- Nhánh 1B: GNN + GCL -->
        <mxCell id="box_gnn" value="" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;" vertex="1" parent="1">
          <mxGeometry x="810" y="130" width="300" height="200" as="geometry" />
        </mxCell>
        <mxCell id="lbl_gnn" value="Nhánh 1B: Cấu trúc GNN + GCL&#xa;LightGCN 3 tầng + Nhiễu SimGCL&#xa;Tích vô hướng nhúng z_u · z_i + Train Masking&#xa;&#xa;👉 Thu được Top-K gợi ý Î_K" style="text;html=1;strokeColor=none;fillColor=none;align=center;verticalAlign=middle;fontFamily=Times New Roman;fontSize=11;fontStyle=1;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="820" y="145" width="280" height="170" as="geometry" />
        </mxCell>

        <!-- Hợp nhất Prompt -->
        <mxCell id="box_prompt" value="KHỐI HỢP NHẤT PROMPT CÓ CẤU TRÚC (PROMPT BUILDER)&#xa;P_prompt = Template(D_ctx, Î_K, C_t-1, q_t) — Ghép 5 khối tri thức có cấu trúc" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;fontFamily=Times New Roman;fontSize=11;fontStyle=1;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="480" y="350" width="630" height="60" as="geometry" />
        </mxCell>

        <!-- Sinh phản hồi LLM -->
        <mxCell id="box_llm" value="KHỐI SINH PHẢN HỒI CÓ KIỂM SOÁT (CONTROLLED LLM GENERATION)&#xa;Google Gemini Flash / Fallback Engine + Hàng rào 3 tầng chống ảo giác (Zero-Hallucination)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;fontFamily=Times New Roman;fontSize=11;fontStyle=1;fontColor=#000000;" vertex="1" parent="1">
          <mxGeometry x="480" y="430" width="630" height="60" as="geometry" />
        </mxCell>

        <!-- ==================== KHỐI OUTPUT ==================== -->
        <mxCell id="box_output" value="" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=2;" vertex="1" parent="1">
          <mxGeometry x="1190" y="80" width="340" height="480" as="geometry" />
        </mxCell>
        <mxCell id="lbl_output" value="3. KẾT QUẢ ĐẦU RA (OUTPUT Y)" style="text;html=1;strokeColor=none;fillColor=none;align=center;verticalAlign=top;fontStyle=1;fontSize=13;fontColor=#000000;fontFamily=Times New Roman;" vertex="1" parent="1">
          <mxGeometry x="1200" y="90" width="320" height="30" as="geometry" />
        </mxCell>

        <mxCell id="out_resp" value="Phản hồi đối thoại tự nhiên r&lt;sub&gt;t&lt;/sub&gt;&#xa;Câu trả lời lịch thiệp, chính xác 100% thực đơn, giải thích calo &amp; hương vị" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.2;fontColor=#000000;fontFamily=Times New Roman;fontSize=11;" vertex="1" parent="1">
          <mxGeometry x="1215" y="140" width="290" height="70" as="geometry" />
        </mxCell>

        <mxCell id="out_recs" value="Danh sách Top-K món ăn gợi ý Î&lt;sub&gt;K&lt;/sub&gt;&#xa;Được cá nhân hóa cao độ, phá vỡ thiên lệch phổ biến, độ phủ 20.47%" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.2;fontColor=#000000;fontFamily=Times New Roman;fontSize=11;" vertex="1" parent="1">
          <mxGeometry x="1215" y="235" width="290" height="70" as="geometry" />
        </mxCell>

        <mxCell id="out_action" value="Tác vụ hệ thống S&lt;sub&gt;action&lt;/sub&gt;&#xa;• CONFIRM_BOOKING: Xác nhận đặt bàn&#xa;• ORDER_ITEM: Ghi nhận gọi món&#xa;• ASK_CLARIFICATION: Làm rõ khẩu vị&#xa;• HANDLE_COMPLAINT: Phục hồi dịch vụ" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.2;fontColor=#000000;fontFamily=Times New Roman;fontSize=10.5;align=left;spacingLeft=10;" vertex="1" parent="1">
          <mxGeometry x="1215" y="330" width="290" height="120" as="geometry" />
        </mxCell>

        <mxCell id="out_math" value="Y = ⟨r&lt;sub&gt;t&lt;/sub&gt;, Î&lt;sub&gt;K&lt;/sub&gt;, S&lt;sub&gt;action&lt;/sub&gt;⟩" style="text;html=1;strokeColor=#000000;strokeWidth=1.5;fillColor=#FFFFFF;align=center;verticalAlign=middle;fontStyle=1;fontSize=12;fontColor=#000000;fontFamily=Times New Roman;rounded=1;" vertex="1" parent="1">
          <mxGeometry x="1215" y="475" width="290" height="35" as="geometry" />
        </mxCell>

        <!-- MŨI TÊN LIÊN KẾT CHÍNH -->
        <mxCell id="arrow1" edge="1" source="box_input" target="box_proc" parent="1" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;strokeColor=#000000;strokeWidth=2;exitX=1;exitY=0.5;entryX=0;entryY=0.5;">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="arrow2" edge="1" source="box_proc" target="box_output" parent="1" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;strokeColor=#000000;strokeWidth=2;exitX=1;exitY=0.5;entryX=0;entryY=0.5;">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>

      </root>
    </mxGraphModel>
  </diagram>
</mxfile>'''

drawio_dir = "drawio_diagrams"
os.makedirs(drawio_dir, exist_ok=True)
drawio_file = os.path.join(drawio_dir, "Hinh_1_1_Input_Process_Output.drawio")
with open(drawio_file, "w", encoding="utf-8") as f:
    f.write(drawio_xml.strip())
print(f"[OK] Đã tạo file Draw.io: {drawio_file}")

# ─────────────────────────────────────────────────────────────
# 2. XUẤT ẢNH PNG ĐỘ PHÂN GIẢI CAO (300 DPI) BẰNG MATPLOTLIB
# ─────────────────────────────────────────────────────────────
plt.rcParams['font.family'] = 'DejaVu Sans'
fig, ax = plt.subplots(figsize=(15, 8.5), dpi=300)
ax.set_xlim(0, 15)
ax.set_ylim(0, 8.5)
ax.axis('off')

# Tiêu đề
ax.text(7.5, 8.1, 'MÔ HÌNH HÓA LUỒNG XỬ LÝ INPUT – PROCESS – OUTPUT (PCRS)',
        ha='center', va='center', fontsize=15, fontweight='bold', color='#1F497D')

# 1. Khung INPUT
rect_in = patches.FancyBboxPatch((0.4, 0.6), 3.8, 6.9, boxstyle="round,pad=0.15",
                                ec='#2E74B5', fc='#EBF3FB', lw=2)
ax.add_patch(rect_in)
ax.text(2.3, 7.2, '1. ĐẦU VÀO (INPUT X)', ha='center', va='center', fontsize=12, fontweight='bold', color='#1F497D')

in_boxes = [
    ('Khách hàng u\nID khách, lịch sử cá nhân', 6.2),
    ('Phát ngôn người dùng q_t\nYêu cầu tự nhiên tại lượt t', 5.0),
    ('Lịch sử đối thoại C_{t-1}\nNgữ cảnh tích lũy các lượt trước', 3.8),
    ('Đồ thị ẩm thực G = (V, E)\nTương tác Food.com & Zomato', 2.6),
    ('CSDL Thực đơn đóng M\nGiá, calo, dinh dưỡng, tình trạng', 1.4)
]
for text, y in in_boxes:
    sub_box = patches.FancyBboxPatch((0.6, y - 0.45), 3.4, 0.8, boxstyle="round,pad=0.08",
                                     ec='#2E74B5', fc='#FFFFFF', lw=1.2)
    ax.add_patch(sub_box)
    ax.text(2.3, y, text, ha='center', va='center', fontsize=9.2, color='#1A252C')

# Nhãn toán học Input
m_in = patches.FancyBboxPatch((0.6, 0.75), 3.4, 0.45, boxstyle="round,pad=0.05", ec='#2E74B5', fc='#D4E6F1', lw=1.5)
ax.add_patch(m_in)
ax.text(2.3, 0.95, 'X = ⟨u, q_t, C_{t-1}, G, M⟩', ha='center', va='center', fontsize=10, fontweight='bold', color='#1B4F72')

# 2. Khung PROCESS
rect_proc = patches.FancyBboxPatch((4.7, 0.6), 5.6, 6.9, boxstyle="round,pad=0.15",
                                  ec='#1B4F72', fc='#FFFFFF', lw=2.5)
ax.add_patch(rect_proc)
ax.text(7.5, 7.2, '2. QUÁ TRÌNH XỬ LÝ LAI HAI NHÁNH (PROCESS)', ha='center', va='center', fontsize=12, fontweight='bold', color='#1B4F72')

# Nhánh 1A: RAG
rag_box = patches.FancyBboxPatch((4.9, 4.3), 2.5, 2.3, boxstyle="round,pad=0.08", ec='#117A65', fc='#E8F8F5', lw=1.5)
ax.add_patch(rag_box)
ax.text(6.15, 6.3, 'Nhánh Ngữ nghĩa (RAG)', ha='center', va='center', fontsize=10, fontweight='bold', color='#117A65')
ax.text(6.15, 5.3, '• Bi-Encoder MiniLM (384-d)\n• Quét vector HNSW ChromaDB\n• Tái xếp hạng đa dạng MMR\n\n--> Ngữ cảnh thực đơn D_ctx',
        ha='center', va='center', fontsize=8.5, color='#0E6251')

# Nhánh 1B: GNN+GCL
gnn_box = patches.FancyBboxPatch((7.6, 4.3), 2.5, 2.3, boxstyle="round,pad=0.08", ec='#B7950B', fc='#FEF9E7', lw=1.5)
ax.add_patch(gnn_box)
ax.text(8.85, 6.3, 'Nhánh Cấu trúc (GNN+GCL)', ha='center', va='center', fontsize=10, fontweight='bold', color='#B7950B')
ax.text(8.85, 5.3, '• LightGCN gom tụ láng giềng\n• Bơm nhiễu nhúng SimGCL\n• Tích vô hướng z_u · z_i\n• Lọc mặt nạ Train Masking\n\n--> Top-K món gợi ý Î_K',
        ha='center', va='center', fontsize=8.5, color='#7D6608')

# Prompt Builder
p_box = patches.FancyBboxPatch((4.9, 2.7), 5.2, 1.1, boxstyle="round,pad=0.08", ec='#2980B9', fc='#EBF5FB', lw=1.5)
ax.add_patch(p_box)
ax.text(7.5, 3.4, 'KHỐI HỢP NHẤT PROMPT CÓ CẤU TRÚC', ha='center', va='center', fontsize=10, fontweight='bold', color='#1B4F72')
ax.text(7.5, 2.95, 'P_prompt = Template(D_ctx, Î_K, C_{t-1}, q_t) — Ghép 5 khối tri thức có cấu trúc',
        ha='center', va='center', fontsize=8.8, color='#1A5276')

# Controlled LLM
llm_box = patches.FancyBboxPatch((4.9, 1.2), 5.2, 1.1, boxstyle="round,pad=0.08", ec='#8E44AD', fc='#F4ECF7', lw=1.5)
ax.add_patch(llm_box)
ax.text(7.5, 1.9, 'KHỐI SINH PHẢN HỒI CÓ KIỂM SOÁT (LLM)', ha='center', va='center', fontsize=10, fontweight='bold', color='#512E5F')
ax.text(7.5, 1.45, 'Google Gemini Flash / Fallback Engine + Khóa 3 tầng chống ảo giác (Zero-Hallucination)',
        ha='center', va='center', fontsize=8.8, color='#4A235A')

# 3. Khung OUTPUT
rect_out = patches.FancyBboxPatch((10.8, 0.6), 3.8, 6.9, boxstyle="round,pad=0.15",
                                 ec='#27AE60', fc='#EAFAF1', lw=2)
ax.add_patch(rect_out)
ax.text(12.7, 7.2, '3. ĐẦU RA (OUTPUT Y)', ha='center', va='center', fontsize=12, fontweight='bold', color='#1E8449')

out_boxes = [
    ('Phản hồi tự nhiên r_t\nCâu trả lời lịch thiệp, chính xác 100%,\ngiải thích rõ calo & thành phần', 5.7, 1.2),
    ('Danh sách Top-K món gợi ý Î_K\nĐược cá nhân hóa cao độ, phá vỡ\nPopularity bias, độ phủ 20.47%', 4.0, 1.2),
    ('Tác vụ hệ thống S_action\n• CONFIRM_BOOKING: Đặt bàn\n• ORDER_ITEM: Gọi món\n• ASK_CLARIFICATION: Làm rõ\n• HANDLE_COMPLAINT: Khiếu nại', 2.1, 1.7)
]
for text, y, h in out_boxes:
    sub_box = patches.FancyBboxPatch((11.0, y - h/2), 3.4, h, boxstyle="round,pad=0.08",
                                     ec='#27AE60', fc='#FFFFFF', lw=1.2)
    ax.add_patch(sub_box)
    ax.text(12.7, y, text, ha='center', va='center', fontsize=9.0, color='#145A32')

# Nhãn toán học Output
m_out = patches.FancyBboxPatch((11.0, 0.75), 3.4, 0.45, boxstyle="round,pad=0.05", ec='#27AE60', fc='#D5F5E3', lw=1.5)
ax.add_patch(m_out)
ax.text(12.7, 0.95, 'Y = ⟨r_t, Î_K, S_action⟩', ha='center', va='center', fontsize=10, fontweight='bold', color='#196F3D')

# Mũi tên liên kết chính giữa các khối
arrow_prop = dict(facecolor='#1F497D', edgecolor='none', width=3, headwidth=10, headlength=10)
ax.annotate('', xy=(4.65, 4.05), xytext=(4.25, 4.05), arrowprops=arrow_prop)

arrow_prop2 = dict(facecolor='#27AE60', edgecolor='none', width=3, headwidth=10, headlength=10)
ax.annotate('', xy=(10.75, 4.05), xytext=(10.35, 4.05), arrowprops=arrow_prop2)

out_img = os.path.join("bao_cao", "scripts_xuat_word", "Hinh_1_1_Input_Process_Output.png")
plt.tight_layout()
plt.savefig(out_img, dpi=300, bbox_inches='tight')
plt.close()
print(f"[OK] Đã xuất file ảnh đồ họa chất lượng cao: {out_img}")
