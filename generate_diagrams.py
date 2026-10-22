# -*- coding: utf-8 -*-
"""
generate_diagrams.py
Vẽ lại toàn bộ tất cả các sơ đồ kiến trúc cho báo cáo PCRS theo Checklist:
- PHONG CÁCH HỌC THUẬT: Ô TRẮNG, CHỮ ĐEN, VIỀN ĐEN (Academic B&W Style)
- KÝ HIỆU TOÁN HỌC CHUẨN XÁC, RÕ RÀNG
- Hinh 1.1: Luong xu ly Input - Process - Output (Muc 1.2, khong co dat ban)
- Hinh 2.1: Kien truc tong quat PCRS 4 khoi tuan tu (Muc 2.1)
- Hinh 2.2: Luong tien xu ly va trich xuat dac trung (Muc 2.2, them moi)
- Hinh 2.3: Do thi quan he Tri-partite Khach hang - Item - Thuoc tinh (Muc 2.3)
- Hinh 2.4: Lan truyen tin hieu cong tac da buoc 2-hop (Muc 2.3, them moi)
- Hinh 2.5: Co che lan truyen da tang tuyen tinh LightGCN K=2 (Muc 2.4)
- Hinh 2.6: SimGCL - Bom nhieu dong deu va InfoNCE Contrastive Loss (Muc 2.4)
- Hinh 2.7: Luong tich hop RAG truy xuat va Prompting (Muc 2.5, them moi)
"""

import os
import sys
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

plt.style.use('default')
plt.rcParams['font.sans-serif'] = ['DejaVu Sans', 'Arial', 'Calibri', 'sans-serif']
plt.rcParams['axes.unicode_minus'] = False

OUT_DIR = os.path.join(os.path.dirname(__file__), 'bao_cao', 'hinh_anh_moi')
os.makedirs(OUT_DIR, exist_ok=True)


def save_diag(fig, filename):
    png_path = os.path.join(OUT_DIR, f"{filename}.png")
    svg_path = os.path.join(OUT_DIR, f"{filename}.svg")
    fig.savefig(png_path, dpi=300, bbox_inches='tight', facecolor='white')
    fig.savefig(svg_path, format='svg', bbox_inches='tight', facecolor='white')
    plt.close(fig)
    print(f"Saved diagram (B&W Academic): {filename}.png & .svg")


def draw_box(ax, xy, width, height, title, lines, fc='white', ec='black', lw=1.5, title_color='black', font_size=8.5):
    """Ve hop co tieu de va noi dung danh sach (Academic B&W style: Ô trắng chữ đen)"""
    box = FancyBboxPatch(xy, width, height, boxstyle="round,pad=0.02,rounding_size=0.03",
                         facecolor='white', edgecolor='black', linewidth=lw)
    ax.add_patch(box)
    
    # Title
    ax.text(xy[0] + width/2, xy[1] + height - 0.05, title,
            ha='center', va='top', fontsize=font_size+1, fontweight='bold', color='black')
    
    # Horizontal divider
    ax.plot([xy[0] + 0.02, xy[0] + width - 0.02], [xy[1] + height - 0.08, xy[1] + height - 0.08],
            color='black', linewidth=0.8, alpha=0.4)
    
    # Body lines
    y_start = xy[1] + height - 0.12
    for i, line in enumerate(lines):
        ax.text(xy[0] + 0.03, y_start - i * 0.048, line,
                ha='left', va='top', fontsize=font_size, color='black')


def make_hinh_1_1():
    """Hinh 1.1: Luong xu ly Input - Process - Output (Khong co dat ban)"""
    fig, ax = plt.subplots(figsize=(13.5, 6.2))
    ax.set_xlim(0, 1.35)
    ax.set_ylim(0, 0.95)
    ax.axis('off')

    ax.text(0.675, 0.91, 'HINH 1.1: MO HINH HOA LUONG XU LY INPUT - PROCESS - OUTPUT CUA PCRS',
            ha='center', va='center', fontsize=12, fontweight='bold', color='black')

    draw_box(ax, (0.04, 0.08), 0.33, 0.76, '1. DAU VAO HE THONG (INPUT X)',
             ['u: Nguoi dung (user_id, lich su tuong tac)',
              'q_t: Phat ngon hoi thoai tai luot thu t',
              'C_{t-1}: Lich su hoi thoai da luot truoc do',
              'G = (V, E): Do thi tri thuc am thuc',
              '  - Food.com: 25K users, 160K mon, 698K tuong tac',
              '  - Zomato: 2.2K users, 1K nha hang, review',
              'M: CSDL Thuc don & danh gia chi tiet',
              '---------------------------------------------',
              'Cong thuc bieu dien tong quat:',
              'X = (u, q_t, C_{t-1}, G, M)',
              '---------------------------------------------',
              '* KHONG CO CHUC NANG DAT BAN'],
             lw=1.8, font_size=8.5)

    draw_box(ax, (0.43, 0.08), 0.47, 0.76, '2. QUA TRINH XU LY (PROCESS)',
             ['(a) Trich xuat y dinh & Ma hoa ngu nghia:',
              '  - e_q = Enc(q_t) in R^384 (MiniLM-L6-v2)',
              '  - Intent: 6 nhom (Taste, Vibe, Pricing, Staff...)',
              '---------------------------------------------',
              '(b) Truy xuat ngu canh dong thoi (RAG):',
              '  - D_ctx = Top-M {d | cos(e_q, e_d) >= theta}',
              '  - Vector DB (ChromaDB) + MMR da dang hoa',
              '---------------------------------------------',
              '(c) Khuyen nghi bang GNN + GCL:',
              '  - LightGCN: e^(k+1) = A_hat * e^(k) (2 tang)',
              '  - SimGCL: z_prime = z + eps * sign(delta_z)',
              '  - Du doan: y_hat_ui = z_u^T * z_i -> Danh sach I_K',
              '---------------------------------------------',
              '(d) Gop ngu canh vao Prompt & Goi LLM:',
              '  - P = Template(D_ctx, I_K, C_{t-1}, q_t)'],
             lw=1.8, font_size=8.5)

    draw_box(ax, (0.96, 0.08), 0.35, 0.76, '3. KET QUA DAU RA (OUTPUT Y)',
             ['r_t: Phan hoi ngon ngu tu nhien',
              '  - Do LLM sinh dua tren Prompt dong goi',
              '  - Lich thiep, giai thich calo/nguyen lieu',
              '  - Khoa tri thuc chat che theo thuc don',
              '---------------------------------------------',
              'I_K: Danh sach Top-K goi y ca nhan hoa',
              '  - Mon an / Nha hang phu hop so thich',
              '  - Pha vo thien lech pho bien (Popularity Bias)',
              '  - Do bao phu thuc don: 20.47%',
              '---------------------------------------------',
              'Cong thuc bieu dien tong quat:',
              'Y = (r_t, I_K)',
              '---------------------------------------------',
              'Do do danh gia: Recall, NDCG, BLEU-4'],
             lw=1.8, font_size=8.5)

    arrow1 = FancyArrowPatch((0.37, 0.46), (0.43, 0.46),
                             arrowstyle='simple,head_width=8,head_length=9,tail_width=2.0',
                             color='black', mutation_scale=1.0)
    ax.add_patch(arrow1)

    arrow2 = FancyArrowPatch((0.90, 0.46), (0.96, 0.46),
                             arrowstyle='simple,head_width=8,head_length=9,tail_width=2.0',
                             color='black', mutation_scale=1.0)
    ax.add_patch(arrow2)

    save_diag(fig, 'Hinh_1_1_Input_Process_Output')


def make_hinh_2_1():
    """Hinh 2.1: Kien truc tong quat PCRS (4 khoi tuan tu theo yeu cau co giao)"""
    fig, ax = plt.subplots(figsize=(15.5, 6.8))
    ax.set_xlim(0, 1.55)
    ax.set_ylim(0, 0.95)
    ax.axis('off')

    ax.text(0.775, 0.91, 'HINH 2.1: KIEN TRUC TONG QUAT HE THONG PCRS (GNN + GCL + RAG)',
            ha='center', va='center', fontsize=12, fontweight='bold', color='black')

    draw_box(ax, (0.03, 0.08), 0.32, 0.76, 'KHOI 1: TIEN XU LY DU LIEU',
             ['Input:',
              '  - Cau hoi tai luot t: q_t',
              '  - Lich su C_{t-1}, Metadata Food.com',
              'Process:',
              '  - Chuan hoa phat ngon: Norm(q_t)',
              '  - Trich xuat thuc the: E_t (Item, calo...)',
              '  - Ma hoa: e_q = Enc(q_t) in R^384',
              '  - Loc tuong tac user/item >= 5',
              'Output (Ky hieu toan hoc):',
              '  - Vector truy van: e_q',
              '  - Tap thuc the: E_t',
              '  - Ma tran tuong tac: R in R^(|U| x |I|)',
              '    w_ui = count(u,i) / max_count'],
             lw=1.8, font_size=8.5)

    draw_box(ax, (0.41, 0.08), 0.32, 0.76, 'KHOI 2: XAY DUNG DO THI',
             ['Tap dinh (Nodes): V = U union I union A',
              '  - Nguoi dung: u in U (Food.com 25K)',
              '  - Mon an/Item: i in I (Food.com 160K)',
              '  - Thuoc tinh (calo, tag): a in A',
              'Tap canh (Edges) & Trong so W:',
              '  - Tuong tac: (u,i), w_ui = count',
              '  - So thich: (u,a)',
              '  - Thuoc tinh: (i,a), w_ia = cos(e_i, e_a)',
              'Chuan hoa ma tran ke:',
              '  - A in R^(|V| x |V|), D_ii = sum_j A_ij',
              '  - A_hat = D^(-1/2) * A * D^(-1/2)',
              'Output (Ky hieu toan hoc):',
              '  - Do thi tri-partite: G = (V, E, W)',
              '  - Ma tran ke chuan hoa: A_hat'],
             lw=1.8, font_size=8.5)

    draw_box(ax, (0.79, 0.08), 0.33, 0.76, 'KHOI 3: HUAN LUYEN GNN + GCL',
             ['Lan truyen LightGCN (K=2 tang):',
              '  - e^(k+1) = A_hat * e^(k)',
              '  - Readout: z = (1/3) * sum_{k=0}^2 e^(k)',
              'Hoc tuong phan SimGCL:',
              '  - z_prime = z + eps * sign(delta_z)',
              '  - z_double_prime = z + eps * sign(delta_z_p)',
              '  - L_cl = InfoNCE(z_prime, z_double_prime; tau=0.2)',
              'Ham mat mat tong hop:',
              '  - L = L_CE + lambda * L_cl + beta * ||Theta||^2',
              'Du doan & Xep hang Top-K:',
              '  - y_hat_ui = z_u^T * z_i',
              'Output (Ky hieu toan hoc):',
              '  - Vector nhung toi uu: z_u*, z_i*',
              '  - Danh sach Top-K: I_K'],
             lw=1.8, font_size=8.5)

    draw_box(ax, (1.18, 0.08), 0.34, 0.76, 'KHOI 4: TICH HOP RAG VA LLM',
             ['Truy xuat vector (ChromaDB):',
              '  - D_ctx = Top-M {d | cos(e_q, e_d) >= theta}',
              'Reranking da dang hoa (MMR):',
              '  - score = alpha * sim(q,d) - (1-alpha) * div',
              'Xay dung Prompt co cau truc:',
              '  - P = Template(D_ctx, I_K, C_{t-1}, q_t)',
              '  - Khoa chat tri thuc theo thuc don',
              'Sinh phan hoi tu nhien (LLM):',
              '  - r_t = LLM(P)',
              'Output cuoi cung cua he thong:',
              '  - Y = (r_t, I_K)',
              '  - Chat luong: BLEU-4, ROUGE-L',
              '  - Do bao phu thuc don: 20.47%'],
             lw=1.8, font_size=8.5)

    for x_start, x_end in [(0.35, 0.41), (0.73, 0.79), (1.12, 1.18)]:
        arr = FancyArrowPatch((x_start, 0.46), (x_end, 0.46),
                              arrowstyle='simple,head_width=8,head_length=9,tail_width=2.0',
                              color='black', mutation_scale=1.0)
        ax.add_patch(arr)

    save_diag(fig, 'Hinh_2_1_Kien_truc_tong_quat_PCRS')


def make_hinh_2_2():
    """Hinh 2.2: Luong tien xu ly va trich xuat dac trung (Muc 2.2 cua Checklist)"""
    fig, ax = plt.subplots(figsize=(14.5, 6.0))
    ax.set_xlim(0, 1.45)
    ax.set_ylim(0, 0.95)
    ax.axis('off')

    ax.text(0.725, 0.91, 'HINH 2.2: LUONG TIEN XU LY VA TRICH XUAT DAC TRUNG HOI THOAI (MUC 2.2)',
            ha='center', va='center', fontsize=12, fontweight='bold', color='black')

    # Box 1: Input raw query
    draw_box(ax, (0.04, 0.12), 0.28, 0.70, '1. CAU HOI THO (RAW INPUT)',
             ['Input tu nguoi dung:',
              '  Phat ngon tu nhien q_t',
              '---------------------------',
              'Vi du cu the:',
              '  "Minh muon an mon gi',
              '   thanh dam it calo,',
              '   khong an cay vao buoi toi"',
              '---------------------------',
              'Lich su tuong tac:',
              '  - user_id = u_1042',
              '  - Lich su C_{t-1}'],
             lw=1.8, font_size=8.5)

    # Box 2: Preprocessing & Normalization
    draw_box(ax, (0.38, 0.12), 0.31, 0.70, '2. CHUAN HOA & PHAN TICH',
             ['Ham chuan hoa van ban:',
              '  q_norm = Norm(q_t)',
              '  (Ha chu thuong, xoa ky tu la,',
              '   tach tu va sua loi go)',
              '---------------------------',
              'Loc tuong tac Food.com:',
              '  - Loc user co tuong tac >= 5',
              '  - Loc mon an co tuong tac >= 5',
              '  - Tinh tan suat: count(u, i)'],
             lw=1.8, font_size=8.5)

    # Box 3: Entity Extraction & Embedding
    draw_box(ax, (0.75, 0.12), 0.32, 0.70, '3. TRICH XUAT THUC THE & MA HOA',
             ['Trich xuat tap thuc the E_t:',
              '  E_t = { (Item, "mon thanh dam"),',
              '          (Calo, "< 500 calo"),',
              '          (Taste, "khong cay"),',
              '          (Time, "buoi toi") }',
              '---------------------------',
              'Ma hoa vector ngu nghia:',
              '  e_q = Enc(q_t) in R^384',
              '  (Su dung MiniLM-L6-v2)',
              '  Vector san sang cho ChromaDB'],
             lw=1.8, font_size=8.5)

    # Box 4: Outputs ready for GNN & RAG
    draw_box(ax, (1.13, 0.12), 0.28, 0.70, '4. DAU RA KHOI TIEN XU LY',
             ['Tap dac trung chuan bi:',
              '  1. Vector truy van e_q',
              '     (Cho nhanh RAG truy xuat)',
              '  2. Tap thuc the rang buoc E_t',
              '     (Cho bo loc ngu nghia)',
              '  3. Ma tran tuong tac R:',
              '     w_ui = count(u,i) / max',
              '     (Cho nhanh GNN xay do thi)',
              '---------------------------',
              'Hoan tat khau chuan bi'],
             lw=1.8, font_size=8.5)

    # Connectors
    for x1, x2 in [(0.32, 0.38), (0.69, 0.75), (1.07, 1.13)]:
        arr = FancyArrowPatch((x1, 0.47), (x2, 0.47),
                              arrowstyle='simple,head_width=8,head_length=9,tail_width=2.0',
                              color='black', mutation_scale=1.0)
        ax.add_patch(arr)

    save_diag(fig, 'Hinh_2_2_Tien_xu_ly_va_Trich_xuat')


def make_hinh_2_3():
    """Hinh 2.3: Do thi quan he Tri-partite Khach hang - Item - Thuoc tinh"""
    fig, ax = plt.subplots(figsize=(11.5, 6.2))
    ax.set_xlim(0, 1.15)
    ax.set_ylim(0, 0.95)
    ax.axis('off')

    ax.text(0.575, 0.91, 'HINH 2.3: DO THI TRI-PARTITE KHACH HANG - MON AN - THUOC TINH (FOOD.COM)',
            ha='center', va='center', fontsize=12, fontweight='bold', color='black')

    users = [('u1\n(User 1)', 0.70), ('u2\n(User 2)', 0.45), ('u3\n(User 3)', 0.20)]
    for name, y in users:
        c = Circle((0.15, y), 0.055, facecolor='white', edgecolor='black', linewidth=1.8)
        ax.add_patch(c)
        ax.text(0.15, y, name, ha='center', va='center', fontsize=9, fontweight='bold', color='black')

    items = [('i1\nPho bo', 0.75), ('i2\nBun bo', 0.55), ('i3\nBanh mi', 0.35), ('i4\nGa nuong', 0.15)]
    for name, y in items:
        box = FancyBboxPatch((0.46, y-0.045), 0.12, 0.09, boxstyle="round,pad=0.01",
                             facecolor='white', edgecolor='black', linewidth=1.8)
        ax.add_patch(box)
        ax.text(0.52, y, name, ha='center', va='center', fontsize=8.5, fontweight='bold', color='black')

    attrs = [('a1\nProtein cao', 0.65), ('a2\nIt calo', 0.45), ('a3\nNhieu rau', 0.25)]
    for name, y in attrs:
        box = FancyBboxPatch((0.84, y-0.045), 0.12, 0.09, boxstyle="round,pad=0.01",
                             facecolor='white', edgecolor='black', linewidth=1.8)
        ax.add_patch(box)
        ax.text(0.90, y, name, ha='center', va='center', fontsize=8.5, fontweight='bold', color='black')

    edges_ui = [
        (0.15, 0.70, 0.46, 0.75, 'w=0.82'),
        (0.15, 0.70, 0.46, 0.55, 'w=0.61'),
        (0.15, 0.45, 0.46, 0.55, 'w=0.74'),
        (0.15, 0.45, 0.46, 0.35, 'w=0.90'),
        (0.15, 0.20, 0.46, 0.35, 'w=0.55'),
        (0.15, 0.20, 0.46, 0.15, 'w=0.88')
    ]
    for x1, y1, x2, y2, lbl in edges_ui:
        ax.plot([x1+0.055, x2], [y1, y2], color='black', linewidth=1.5, alpha=0.8)
        mid_x, mid_y = (x1+0.055+x2)/2, (y1+y2)/2
        ax.text(mid_x, mid_y+0.015, lbl, fontsize=7.5, color='black', ha='center',
                bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.9))

    edges_ia = [
        (0.58, 0.75, 0.84, 0.65, 'cos=0.91'),
        (0.58, 0.55, 0.84, 0.65, 'cos=0.84'),
        (0.58, 0.55, 0.84, 0.45, 'cos=0.78'),
        (0.58, 0.35, 0.84, 0.45, 'cos=0.82'),
        (0.58, 0.15, 0.84, 0.25, 'cos=0.65')
    ]
    for x1, y1, x2, y2, lbl in edges_ia:
        ax.plot([x1, x2], [y1, y2], color='black', linewidth=1.5, linestyle='--', alpha=0.8)
        mid_x, mid_y = (x1+x2)/2, (y1+y2)/2
        ax.text(mid_x, mid_y+0.015, lbl, fontsize=7.5, color='black', ha='center',
                bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.9))

    ax.text(0.15, 0.83, 'TAP DINH NGUOI DUNG\nu in U (Users)', ha='center', fontsize=9.5, fontweight='bold', color='black')
    ax.text(0.52, 0.86, 'TAP DINH MON AN\ni in I (Items Food.com)', ha='center', fontsize=9.5, fontweight='bold', color='black')
    ax.text(0.90, 0.83, 'TAP DINH THUOC TINH\na in A (Attributes)', ha='center', fontsize=9.5, fontweight='bold', color='black')

    save_diag(fig, 'Hinh_2_3_Do_thi_quan_he_U_I_A')


def make_hinh_2_4():
    """Hinh 2.4: Lan truyen tin hieu da buoc (2-hop collaborative signal)"""
    fig, ax = plt.subplots(figsize=(12, 4.5))
    ax.set_xlim(0, 1.2)
    ax.set_ylim(0, 0.7)
    ax.axis('off')

    ax.text(0.6, 0.65, 'HINH 2.4: MINH HOA LAN TRUYEN TIN HIEU CONG TAC MULTI-HOP (2-HOP)',
            ha='center', va='center', fontsize=12, fontweight='bold', color='black')

    c1 = Circle((0.15, 0.35), 0.065, facecolor='white', edgecolor='black', linewidth=2)
    ax.add_patch(c1)
    ax.text(0.15, 0.35, 'u1\n(Hop 0)', ha='center', va='center', fontsize=9.5, fontweight='bold', color='black')

    a1 = FancyArrowPatch((0.215, 0.35), (0.385, 0.35), arrowstyle='simple,head_width=8,head_length=9,tail_width=2.0',
                         color='black', mutation_scale=1.0)
    ax.add_patch(a1)
    ax.text(0.30, 0.40, 'Dat mon (w=0.8)\nHop 1', ha='center', va='bottom', fontsize=8.5, fontweight='bold', color='black')

    b1 = FancyBboxPatch((0.39, 0.28), 0.12, 0.14, boxstyle="round,pad=0.01", facecolor='white', edgecolor='black', linewidth=2)
    ax.add_patch(b1)
    ax.text(0.45, 0.35, 'i2\n(Bun bo)', ha='center', va='center', fontsize=9.5, fontweight='bold', color='black')

    a2 = FancyArrowPatch((0.51, 0.35), (0.68, 0.35), arrowstyle='simple,head_width=8,head_length=9,tail_width=2.0',
                         color='black', mutation_scale=1.0)
    ax.add_patch(a2)
    ax.text(0.60, 0.40, 'Cung dat mon\nHop 2', ha='center', va='bottom', fontsize=8.5, fontweight='bold', color='black')

    c2 = Circle((0.75, 0.35), 0.065, facecolor='white', edgecolor='black', linewidth=2)
    ax.add_patch(c2)
    ax.text(0.75, 0.35, 'u2\n(Dong so thich)', ha='center', va='center', fontsize=9, fontweight='bold', color='black')

    a3 = FancyArrowPatch((0.815, 0.35), (0.985, 0.35), arrowstyle='simple,head_width=8,head_length=9,tail_width=2.0',
                         color='black', mutation_scale=1.0)
    ax.add_patch(a3)
    ax.text(0.90, 0.40, 'Kham pha mon moi\n(Goi y cho u1)', ha='center', va='bottom', fontsize=8.5, fontweight='bold', color='black')

    b2 = FancyBboxPatch((0.99, 0.28), 0.15, 0.14, boxstyle="round,pad=0.01", facecolor='white', edgecolor='black', linewidth=2)
    ax.add_patch(b2)
    ax.text(1.065, 0.35, 'i3 (Banh mi)\nu1 chua tung an!', ha='center', va='center', fontsize=9, fontweight='bold', color='black')

    ax.text(0.6, 0.12, 'Cong thuc lan truyen: e_u1^(k+1) = A_hat * e_u1^(k). Nho 2 tang GNN, u1 nhan duoc tin hieu tu i3 ma CF truyen thong bo sot.',
            ha='center', va='center', fontsize=9.5, fontstyle='italic', color='black',
            bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="black", lw=1))

    save_diag(fig, 'Hinh_2_4_Multi_hop_2hop_signal')


def make_hinh_2_5():
    """Hinh 2.5: Co che lan truyen da tang LightGCN (K=2 tang tuyen tinh)"""
    fig, ax = plt.subplots(figsize=(13.5, 6.2))
    ax.set_xlim(0, 1.35)
    ax.set_ylim(0, 0.95)
    ax.axis('off')

    ax.text(0.675, 0.91, 'HINH 2.5: CO CHE LAN TRUYEN DA TANG VA READOUT CUA LIGHTGCN (K = 2)',
            ha='center', va='center', fontsize=12, fontweight='bold', color='black')

    draw_box(ax, (0.05, 0.12), 0.25, 0.70, 'LAYER 0: KHOI TAO',
             ['Khoi tao vector ngau nhien:',
              '  e_u^(0) in R^d (d=64)',
              '  e_i^(0) in R^d',
              '---------------------------',
              'Chua lan truyen tin hieu',
              'Chua co thong tin do thi'],
             lw=1.8, font_size=8.5)

    draw_box(ax, (0.37, 0.12), 0.27, 0.70, 'LAYER 1: 1-HOP LIS',
             ['Lan truyen cap 1 (Lang gieng 1):',
              '  e_u^(1) = sum (1 / sqrt(deg)) * e_i^(0)',
              '  e_i^(1) = sum (1 / sqrt(deg)) * e_u^(0)',
              '---------------------------',
              'Ma tran: E^(1) = A_hat * E^(0)',
              'Thu nhan so thich truc tiep'],
             lw=1.8, font_size=8.5)

    draw_box(ax, (0.71, 0.12), 0.27, 0.70, 'LAYER 2: 2-HOP LIS',
             ['Lan truyen cap 2 (Lang gieng 2):',
              '  e_u^(2) = A_hat * e_u^(1)',
              '  e_i^(2) = A_hat * e_i^(1)',
              '---------------------------',
              'Ma tran: E^(2) = A_hat * E^(1)',
              'Bat tin hieu cong tac gian tiep',
              'Khong dung phi tuyen (ReLU)',
              'Tranh hien tuong Over-smoothing'],
             lw=1.8, font_size=8.5)

    draw_box(ax, (1.05, 0.12), 0.25, 0.70, 'READOUT & DU DOAN',
             ['Hop nhat cac tang (Readout):',
              '  z_u = (1/3) * sum_{k=0}^2 e_u^(k)',
              '  z_i = (1/3) * sum_{k=0}^2 e_i^(k)',
              '---------------------------',
              'Du doan diem so tuong tac:',
              '  y_hat_ui = z_u^T * z_i',
              '---------------------------',
              'Sap xep giam dan -> Danh sach I_K'],
             lw=1.8, font_size=8.5)

    for x1, x2 in [(0.30, 0.37), (0.64, 0.71), (0.98, 1.05)]:
        arr = FancyArrowPatch((x1, 0.47), (x2, 0.47),
                              arrowstyle='simple,head_width=8,head_length=9,tail_width=2.0',
                              color='black', mutation_scale=1.0)
        ax.add_patch(arr)

    save_diag(fig, 'Hinh_2_5_LightGCN_Architecture')


def make_hinh_2_6():
    """Hinh 2.6: SimGCL - Bop meo khong gian nhung bang nhieu dong deu & InfoNCE"""
    fig, ax = plt.subplots(figsize=(13.5, 6.2))
    ax.set_xlim(0, 1.35)
    ax.set_ylim(0, 0.95)
    ax.axis('off')

    ax.text(0.675, 0.91, 'HINH 2.6: HOC TUONG PHAN SIMGCL VOI NHIEU DONG DEU VA INFONCE LOSS',
            ha='center', va='center', fontsize=12, fontweight='bold', color='black')

    draw_box(ax, (0.05, 0.25), 0.25, 0.45, 'VECTOR NHUNG GOC',
             ['Dau ra tu LightGCN:',
              '  z in R^d (d=64)',
              'Chua qua tang cuong du lieu',
              '---------------------------',
              'He so nhieu: eps = 0.1',
              'Nguong nhiet do: tau = 0.2'],
             lw=1.8, font_size=8.5)

    draw_box(ax, (0.39, 0.52), 0.30, 0.32, 'VIEW 1: VECTOR NHIEU 1',
             ['Bom nhieu dong deu lan 1:',
              '  z_prime = z + eps * sign(delta_z)',
              '  delta_z ~ Uniform(0, 1)',
              'Giu nguyen do dai vector'],
             lw=1.8, font_size=8.5)

    draw_box(ax, (0.39, 0.10), 0.30, 0.32, 'VIEW 2: VECTOR NHIEU 2',
             ['Bom nhieu dong deu lan 2:',
              '  z_double_prime = z + eps * sign(delta_z_p)',
              '  delta_z_p ~ Uniform(0, 1)',
              'Tao cap mau duong: (z_prime, z_double_prime)'],
             lw=1.8, font_size=8.5)

    draw_box(ax, (0.77, 0.14), 0.53, 0.68, 'HAM MAT MAT TUONG PHAN INFONCE',
             ['Ham mat mat tuong phan cap mau (InfoNCE):',
              '  L_cl = -sum_{i in B} log [ exp(sim(z_i_p, z_i_pp) / tau)',
              '         / sum_{j in B} exp(sim(z_i_p, z_j_pp) / tau) ]',
              '-------------------------------------------------------',
              'Tac dung cot loi cua SimGCL trong PCRS:',
              '  - Keo gan 2 view cua cung 1 entity: sim(z_p, z_pp) -> 1',
              '  - Day xa cac entity khac nhau: phan bo deu tren mat cau',
              '  - PHONG CHONG POPULARITY BIAS TRIET DE',
              '  - Giup Coverage tang vot tu 2.79% (LightGCN) len 20.47% (PCRS)',
              '-------------------------------------------------------',
              'Mat mat tong hop: L = L_CE + lambda * L_cl + beta * ||Theta||^2',
              '  (lambda = 0.5, beta = 1e-4, Adam optimizer)'],
             lw=1.8, font_size=8.5)

    arr1 = FancyArrowPatch((0.30, 0.52), (0.39, 0.66), arrowstyle='simple,head_width=8,head_length=9,tail_width=2.0',
                          color='black', mutation_scale=1.0)
    ax.add_patch(arr1)

    arr2 = FancyArrowPatch((0.30, 0.42), (0.39, 0.28), arrowstyle='simple,head_width=8,head_length=9,tail_width=2.0',
                          color='black', mutation_scale=1.0)
    ax.add_patch(arr2)

    arr3 = FancyArrowPatch((0.69, 0.66), (0.77, 0.52), arrowstyle='simple,head_width=8,head_length=9,tail_width=2.0',
                          color='black', mutation_scale=1.0)
    ax.add_patch(arr3)

    arr4 = FancyArrowPatch((0.69, 0.28), (0.77, 0.42), arrowstyle='simple,head_width=8,head_length=9,tail_width=2.0',
                          color='black', mutation_scale=1.0)
    ax.add_patch(arr4)

    save_diag(fig, 'Hinh_2_6_SimGCL_Noise_Augmentation')


def make_hinh_2_7():
    """Hinh 2.7: Luong tich hop RAG sinh phan hoi co kiem soat"""
    fig, ax = plt.subplots(figsize=(14.5, 5.8))
    ax.set_xlim(0, 1.45)
    ax.set_ylim(0, 0.85)
    ax.axis('off')

    ax.text(0.725, 0.80, 'HINH 2.7: LUONG XU LY TRUY XUAT NGU CANH RAG VA SINH PHAN HOI',
            ha='center', va='center', fontsize=12, fontweight='bold', color='black')

    draw_box(ax, (0.04, 0.12), 0.21, 0.58, '1. CAU HOI',
             ['q_t: Phat ngon luot t',
              'Lich su: C_{t-1}',
              '-----------------',
              'Vi du thuc te:',
              '"Toi muon mon',
              'thanh dam,',
              'duoi 500 calo"'],
             lw=1.8, font_size=8.5)

    draw_box(ax, (0.29, 0.12), 0.23, 0.58, '2. VECTOR ENCODER',
             ['Sentence-Transformers',
              'MiniLM-L6-v2:',
              '  e_q = Enc(q_t)',
              '  e_q in R^384',
              '-----------------',
              'Ma hoa dac trung',
              'ngu nghia cau hoi'],
             lw=1.8, font_size=8.5)

    draw_box(ax, (0.56, 0.12), 0.28, 0.58, '3. CHROMADB + MMR',
             ['Truy xuat HNSW Index:',
              '  cos(e_q, e_d) >= theta',
              '-----------------',
              'Rerank MMR da dang:',
              '  alpha * sim - (1-alpha) * div',
              '-----------------',
              'Thu duoc: D_ctx (Cong',
              'thuc, calo, nguyen lieu)'],
             lw=1.8, font_size=8.5)

    draw_box(ax, (0.88, 0.12), 0.27, 0.58, '4. PROMPT BUILDER',
             ['Ghep 4 khoi tri thuc:',
              '  P = Template(',
              '    D_ctx,  // Ngu canh RAG',
              '    I_K,   // Goi y GNN',
              '    C_{t-1}, // Lich su',
              '    q_t      // Cau hoi',
              '  )',
              'Khoa phan vi thuc don'],
             lw=1.8, font_size=8.5)

    draw_box(ax, (1.19, 0.12), 0.22, 0.58, '5. LLM SINH PHAN HOI',
             ['Mo hinh ngon ngu:',
              '  r_t = LLM(P)',
              '-----------------',
              'Ket qua:',
              '  - r_t: Cau tra loi',
              '  - I_K: Danh sach Top-K',
              'Lich thiep, chuan calo',
              'BLEU-4: 0.342'],
             lw=1.8, font_size=8.5)

    for x1, x2 in [(0.25, 0.29), (0.52, 0.56), (0.84, 0.88), (1.15, 1.19)]:
        arr = FancyArrowPatch((x1, 0.41), (x2, 0.41),
                              arrowstyle='simple,head_width=8,head_length=9,tail_width=2.0',
                              color='black', mutation_scale=1.0)
        ax.add_patch(arr)

    save_diag(fig, 'Hinh_2_7_RAG_Pipeline')


if __name__ == '__main__':
    print("Generating all 8 Architecture Diagrams for PCRS (Academic B&W Style)...")
    make_hinh_1_1()
    make_hinh_2_1()
    make_hinh_2_2()
    make_hinh_2_3()
    make_hinh_2_4()
    make_hinh_2_5()
    make_hinh_2_6()
    make_hinh_2_7()
    print("All architecture diagrams generated successfully in:", OUT_DIR)
