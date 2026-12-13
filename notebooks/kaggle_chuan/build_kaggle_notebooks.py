"""Sinh bộ 3 Kaggle Notebook độc lập (self-contained, 0 import file .py ngoài),
đánh số chuẩn Bước (1) -> Bước (9) khớp 1-1 với Hình 2.1 (KHÔNG dùng MMR):
1. 01_Thuc_nghiem_NhomA_HeTuVan_FoodCom_LastFM.ipynb  (Nhóm A: Food.com & Last.fm)
2. 02_Thuc_nghiem_NhomC_HeThong_NhaHang.ipynb (Nhóm C: 5 cấu hình)
3. 03_Trien_khai_Demo_Pipeline_9_Buoc_NhaHang.ipynb   (Demo triển khai 9 bước trên CSDL thật để bảo vệ)
"""
from __future__ import annotations

import ast
import json
import shutil
from pathlib import Path

OUT_WS = Path(__file__).resolve().parent
OUT_DL = Path(r"C:\Users\ADMIN\Downloads\Kaggle_Notebooks_Chuan")


def md(text: str) -> dict:
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": [line + "\n" for line in text.strip("\n").splitlines()],
    }


def code(src: str) -> dict:
    clean = src.strip("\n")
    py_only = "\n".join(l for l in clean.splitlines() if not l.lstrip().startswith("!"))
    ast.parse(py_only)  # Verify valid Python syntax at build time!
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [line + "\n" for line in clean.splitlines()],
    }


def make_nb(cells: list[dict]) -> dict:
    for i, cell in enumerate(cells):
        cell["id"] = f"cell-{i:02d}"
    return {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.10.0"},
        },
        "cells": cells,
    }


# =============================================================================
# SHARED SELF-CONTAINED PYTHON BLOCKS (for Notebook 02 & 03)
# =============================================================================
SHARED_STEP1_NHA_HANG = r'''
import json, math, os, re, time, unicodedata, zipfile
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import torch

DEFAULT_INFO_BLOCKS = [
    ("Gioi thieu & Gio mo cua", "Nhà hàng Bếp Việt phục vụ ẩm thực Việt Nam ba miền. Giờ mở cửa: 10:00 - 22:00 tất cả các ngày trong tuần, kể cả cuối tuần và ngày lễ."),
    ("Dia chi & Lien he", "Địa chỉ: 120 Nguyễn Trãi, Thanh Xuân, Hà Nội. Hotline đặt bàn: 024-3856-9999. Có bãi đỗ ô tô và xe máy miễn phí trước cửa."),
    ("Chinh sach dat ban", "Khách có thể đặt bàn trực tuyến trên trang Đặt bàn của website, tối đa trước 14 ngày. Nhóm từ 10 người trở lên vui lòng đặt trước ít nhất 2 tiếng để nhà hàng sắp xếp phòng riêng."),
    ("Chinh sach di ung & an chay", "Nhà hàng có thực đơn món chay riêng và hỗ trợ ghi chú tránh nguyên liệu gây dị ứng (đậu phộng, hải sản, sữa, gluten) khi gọi món tại bàn hoặc qua trợ lý AI."),
]

def _split_list_cell(val) -> list[str]:
    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]
    if val is None or (isinstance(val, float) and math.isnan(val)):
        return []
    s = str(val).strip()
    if not s or s.lower() == "nan":
        return []
    sep = "|" if "|" in s else (";" if ";" in s else ",")
    return [x.strip() for x in s.split(sep) if x.strip()]

def _clean_text(text: str) -> str:
    text = unicodedata.normalize("NFC", (text or "").replace("\u00a0", " "))
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()

def _chunk_document(title: str, raw_text: str, max_chars: int = 450) -> list[tuple[str, str]]:
    """Chia tài liệu văn bản (PDF/DOCX/MD/TXT) thành các đoạn gọn theo mục hoặc giới hạn ký tự."""
    txt = _clean_text(raw_text)
    if not txt:
        return []
    blocks = [b.strip() for b in re.split(r"\n\s*\n+", txt) if b.strip()]
    chunks, buf = [], ""
    for b in blocks:
        if buf and len(buf) + len(b) + 1 > max_chars:
            chunks.append((title, buf))
            buf = b
        else:
            buf = f"{buf}\n{b}".strip() if buf else b
    if buf:
        chunks.append((title, buf))
    return chunks

def load_external_info_docs(search_roots: list[Path]) -> list[tuple[str, str]]:
    """Tự động quét, kiểm tra định dạng và chuẩn hóa tài liệu thông tin quán (.pdf, .docx, .md, .txt)."""
    supported = {".pdf", ".docx", ".md", ".txt"}
    found_chunks = []
    seen_files = set()
    for root in search_roots:
        if not root.exists():
            continue
        for p in sorted(root.rglob("*")):
            if not p.is_file() or p.suffix.lower() not in supported:
                continue
            if p.name.lower() in ("requirements.txt",) or p.resolve() in seen_files:
                continue
            seen_files.add(p.resolve())
            ext = p.suffix.lower()
            raw_text = ""
            if ext == ".pdf":
                from pypdf import PdfReader
                reader = PdfReader(str(p))
                raw_text = "\n\n".join((pg.extract_text() or "") for pg in reader.pages)
            elif ext == ".docx":
                import docx as py_docx
                d = py_docx.Document(str(p))
                raw_text = "\n\n".join(par.text.strip() for par in d.paragraphs if par.text.strip())
            else:  # .md, .txt
                raw_text = p.read_text(encoding="utf-8", errors="ignore")
            # Tách theo tiêu đề PDF để nhãn không phụ thuộc số trang hay thứ tự tệp.
            headings = ["Giờ mở cửa", "Địa chỉ và đi lại", "Đặt bàn", "Thanh toán",
                        "Gọi món và vào bàn", "Nội quy", "Dị ứng và chế độ ăn"]
            text = _clean_text(raw_text)
            sections = re.split(r"(?m)^[ \t]*(" + "|".join(map(re.escape, headings)) + r")[ \t]*$", text)
            if len(sections) > 1:
                chunks = _chunk_document(p.stem, sections[0])
                for title, body in zip(sections[1::2], sections[2::2]):
                    chunks.extend(_chunk_document(title, body))
            else:
                chunks = _chunk_document(p.stem, text)
            if chunks:
                print(f"[Bước (1)] Đã đọc & chuẩn hóa tài liệu {ext.upper()}: {p.name} -> {len(chunks)} đoạn")
                found_chunks.extend(chunks)
    return found_chunks

def load_restaurant_sources() -> tuple[pd.DataFrame, pd.DataFrame, list[str], list[tuple[str, str]]]:
    """Đọc dữ liệu nhà hàng đa định dạng (.csv ưu tiên, hoặc .json/.zip) và chuẩn hóa về cùng lược đồ."""
    DATA_DIR = Path("/kaggle/input/restaurant-vi")
    search_roots = [DATA_DIR, Path("/kaggle/input"), Path("."), Path("./restaurant_dataset_csv"), Path("/kaggle/working")]

    # 1) Kiểm tra nguồn CSV chuẩn (restaurant_menu.csv + restaurant_interactions.csv)
    menu_csv = inter_csv = tables_csv = None
    for root in search_roots:
        if not root.exists():
            continue
        if menu_csv is None:
            hits = list(root.rglob("restaurant_menu.csv"))
            if hits:
                menu_csv = hits[0]
        if inter_csv is None:
            hits = list(root.rglob("restaurant_interactions.csv"))
            if hits:
                inter_csv = hits[0]
        if tables_csv is None:
            hits = list(root.rglob("restaurant_free_tables.csv"))
            if hits:
                tables_csv = hits[0]

    info_chunks = load_external_info_docs(search_roots)

    if menu_csv and inter_csv:
        print(f"[Bước (1)] Đã nạp CSDL dạng CSV: {menu_csv.name}, {inter_csv.name}")
        raw_menu = pd.read_csv(menu_csv)
        raw_inter = pd.read_csv(inter_csv)
        free_tables = pd.read_csv(tables_csv)["table_label"].dropna().astype(str).tolist() if tables_csv else []
        return raw_menu, raw_inter, free_tables, info_chunks

    # 2) Fallback sang JSON / ZIP snapshot nếu chưa upload bản CSV
    for root in search_roots:
        if not root.exists():
            continue
        for p in list(root.rglob("restaurant_snapshot.json")) + list(root.rglob("restaurant_kaggle_input.zip")):
            if p.suffix.lower() == ".json":
                print(f"[Bước (1)] Đã nạp CSDL dạng JSON: {p.name}")
                snap = json.loads(p.read_text(encoding="utf-8"))
            else:
                print(f"[Bước (1)] Đã nạp CSDL dạng ZIP: {p.name}")
                with zipfile.ZipFile(p) as zf:
                    snap = json.loads(zf.read("restaurant_snapshot.json").decode("utf-8"))
            raw_menu = pd.DataFrame([
                {
                    "item_id": int(it["id"]), "name": str(it["name"]).strip(),
                    "category": str(it.get("category", "")).strip(), "price": int(it["price"]),
                    "spicy_level": int(it.get("spicyLevel", 0)), "is_available": bool(it.get("isAvailable", True)),
                    "tags": it.get("tags", []), "ingredients": it.get("ingredients", []),
                    "description": str(it.get("description", "") or "").strip(),
                }
                for it in snap["menu"]
            ])
            raw_inter = pd.DataFrame([
                {"user_id": int(r["customerId"]), "item_id": int(r["itemId"]), "weight": float(r.get("weight", 1.0))}
                for r in snap["interactions"]
            ])
            return raw_menu, raw_inter, snap.get("freeTables", []), info_chunks

    raise FileNotFoundError(
        "Không tìm thấy bộ file CSV (restaurant_menu.csv, restaurant_interactions.csv) "
        "hoặc restaurant_snapshot.json trong /kaggle/input/restaurant-vi."
    )

raw_menu_df, raw_inter_df, FREE_TABLES, ext_info_chunks = load_restaurant_sources()

# KIỂM TRA & CHUẨN HÓA LƯỢC ĐỒ THỐNG NHẤT (Unified Schema):
# 1) items_df       : [item_id, name, category, price, spicy_level, is_available, tags, ingredients, attributes, description]
# 2) interactions_df: [user_id, item_id, weight]
# 3) docs_df        : [doc_id, kind, item_id, text, metadata]
req_menu_cols = {"item_id", "name", "price"}
req_inter_cols = {"user_id", "item_id"}
assert req_menu_cols.issubset(raw_menu_df.columns), f"Thiếu cột thực đơn: {req_menu_cols - set(raw_menu_df.columns)}"
assert req_inter_cols.issubset(raw_inter_df.columns), f"Thiếu cột tương tác: {req_inter_cols - set(raw_inter_df.columns)}"

menu_rows, doc_rows = [], []
for r in raw_menu_df.drop_duplicates("item_id").to_dict("records"):
    tags = _split_list_cell(r.get("tags", []))
    ings = _split_list_cell(r.get("ingredients", []))
    cat = _clean_text(str(r.get("category", "") or ""))
    desc = _clean_text(str(r.get("description", "") or ""))
    if desc.lower() == "nan":
        desc = ""
    attrs = sorted(set([f"dm:{cat.lower()}"] + [f"tt:{x.lower()}" for x in tags + ings]))
    row = {
        "item_id": int(r["item_id"]),
        "name": _clean_text(str(r["name"])),
        "category": cat,
        "price": max(0, int(float(r["price"]))),
        "spicy_level": int(float(r.get("spicy_level", 0) or 0)),
        "is_available": str(r.get("is_available", True)).strip().lower() not in ("false", "0", "no"),
        "tags": tags,
        "ingredients": ings,
        "attributes": attrs,
        "description": desc,
    }
    menu_rows.append(row)
    spicy_txt = f"cay mức {row['spicy_level']}/3" if row["spicy_level"] else "không cay"
    avail_txt = "còn phục vụ" if row["is_available"] else "tạm hết"
    doc_text = (
        f"{row['name']} | Danh mục: {cat} | Giá: {row['price']:,}đ | {spicy_txt} | {avail_txt} | "
        f"Thẻ: {', '.join(tags)} | Nguyên liệu: {', '.join(ings)} | Mô tả: {desc}"
    )
    doc_rows.append({
        "doc_id": f"item_{row['item_id']}",
        "kind": "menu",
        "item_id": row["item_id"],
        "text": doc_text,
        "metadata": {
            "kind": "menu", "item_id": row["item_id"], "name": row["name"],
            "category": cat, "price": row["price"], "spicy_level": row["spicy_level"],
            "vegetarian": "chay" in [t.lower() for t in tags], "available": row["is_available"],
        },
    })

items_df = pd.DataFrame(menu_rows)
valid_item_ids = set(items_df["item_id"])
interactions_df = raw_inter_df.copy()
interactions_df["user_id"] = interactions_df["user_id"].astype(int)
interactions_df["item_id"] = interactions_df["item_id"].astype(int)
interactions_df["weight"] = interactions_df["weight"].astype(float) if "weight" in interactions_df.columns else 1.0
interactions_df = interactions_df[interactions_df["item_id"].isin(valid_item_ids)].drop_duplicates(["user_id", "item_id"]).reset_index(drop=True)

info_blocks = ext_info_chunks if ext_info_chunks else DEFAULT_INFO_BLOCKS
for idx, (title, body) in enumerate(info_blocks, start=1):
    doc_rows.append({
        "doc_id": f"info_{idx}",
        "kind": "info",
        "item_id": -1,
        "text": f"{title}: {body}",
        "metadata": {"kind": "info", "item_id": -1, "name": title},
    })
docs_df = pd.DataFrame(doc_rows)

# Xuất bản chuẩn hóa dạng CSV ra thư mục làm việc để đối chiếu đầu ra Bước (1)
out_dir = Path("/kaggle/working") if Path("/kaggle/working").exists() else Path(".")
interactions_df.to_csv(out_dir / "interactions_std.csv", index=False, encoding="utf-8-sig")
items_df[["item_id", "name", "category", "price", "spicy_level", "is_available", "description"]].to_csv(
    out_dir / "items_std.csv", index=False, encoding="utf-8-sig"
)
docs_df[["doc_id", "kind", "item_id", "text"]].to_csv(out_dir / "docs_std.csv", index=False, encoding="utf-8-sig")

print("=== ĐẦU RA BƯỚC (1) — DỮ LIỆU ĐÃ KIỂM TRA & CHUẨN HÓA ĐA ĐỊNH DẠNG ===")
print(f"• interactions_df: {len(interactions_df):,} dòng | {interactions_df['user_id'].nunique()} khách | {interactions_df['item_id'].nunique()} món")
print(f"• items_df       : {len(items_df):,} món ({items_df['is_available'].sum()} còn phục vụ)")
print(f"• docs_df (D)    : {len(docs_df):,} đoạn ({(docs_df['kind']=='menu').sum()} món + {(docs_df['kind']=='info').sum()} thông tin quán)")
display(interactions_df.head(3))
display(items_df[["item_id", "name", "category", "price", "spicy_level", "is_available"]].head(3))
'''

SHARED_STEP2_3_ATTRGCL = r'''
# ==============================================================================
# BƯỚC (2) [M2 – Offline]: XÂY DỰNG ĐỒ THỊ (U – I – A) & MA TRẬN KỀ CHUẨN HÓA Â
# ==============================================================================
def build_normalized_adjacency(interactions_df: pd.DataFrame, items_df: pd.DataFrame,
                               attr_w: float = 0.5, max_df_ratio: float = 0.3):
    users = sorted(interactions_df["user_id"].unique().tolist())
    items = sorted(set(interactions_df["item_id"].unique().tolist()) | set(items_df["item_id"].unique().tolist()))
    u2i = {u: idx for idx, u in enumerate(users)}
    i2i = {it: idx for idx, it in enumerate(items)}
    m, n = len(users), len(items)

    # Độ phổ biến (dùng cho khách mới) và tập món đã gọi
    popularity, seen = {}, {}
    for row in interactions_df.itertuples(index=False):
        popularity[row.item_id] = popularity.get(row.item_id, 0.0) + float(row.weight)
        seen.setdefault(row.user_id, set()).add(row.item_id)

    # Lọc thuộc tính: 2 <= df <= max_df_ratio * N, trọng số cạnh I-A = attr_w * ln(N / df)
    df_cnt = Counter(a for lst in items_df["attributes"] for a in lst)
    vocab = sorted(a for a, c in df_cnt.items() if 2 <= c <= max_df_ratio * n)
    a2i = {a: idx for idx, a in enumerate(vocab)}
    k = len(vocab)

    u_idx = torch.tensor([u2i[u] for u in interactions_df["user_id"]], dtype=torch.long)
    i_idx = torch.tensor([i2i[it] for it in interactions_df["item_id"]], dtype=torch.long)

    rows = [u_idx, i_idx + m]
    cols = [i_idx + m, u_idx]
    vals = [torch.ones(2 * len(u_idx), dtype=torch.float32)]

    ai, an, aw = [], [], []
    for row in items_df.itertuples(index=False):
        if row.item_id not in i2i:
            continue
        for a in row.attributes:
            if a in a2i:
                ai.append(i2i[row.item_id])
                an.append(a2i[a])
                aw.append(attr_w * math.log(n / df_cnt[a]))
    if k and ai:
        ti = torch.tensor(ai, dtype=torch.long) + m
        ta = torch.tensor(an, dtype=torch.long) + m + n
        w = torch.tensor(aw, dtype=torch.float32)
        rows += [ti, ta]
        cols += [ta, ti]
        vals += [w, w]

    all_r = torch.cat(rows)
    all_c = torch.cat(cols)
    all_v = torch.cat(vals)
    total_nodes = m + n + k

    # Chuẩn hóa đối xứng: Â = D^(-1/2) W D^(-1/2)
    deg = torch.zeros(total_nodes, dtype=torch.float32)
    deg.scatter_add_(0, all_r, all_v)
    d_inv_sqrt = torch.where(deg > 0, deg.pow(-0.5), torch.zeros_like(deg))
    norm_v = all_v * d_inv_sqrt[all_r] * d_inv_sqrt[all_c]
    print("XỬ LÝ | Â = D^(-1/2) W D^(-1/2). Chỉ số bắt đầu từ 0, thứ tự U, I, A.")
    print(f"Giữ {k}/{len(df_cnt)} thuộc tính có 2 ≤ df ≤ {max_df_ratio*n:g}")
    sample = list(range(min(3,len(u_idx)))) + [2*len(u_idx)+j for j in range(min(3,len(ai)))]
    display(pd.DataFrame([{
        "Cạnh": "U–I" if j<len(u_idx) else "I–A", "v": int(all_r[j]), "t": int(all_c[j]),
        "W[v,t]": float(all_v[j]), "D[v]": float(deg[all_r[j]]), "D[t]": float(deg[all_c[j]]),
        "Â[v,t]": float(norm_v[j])} for j in sample]))
    adj = torch.sparse_coo_tensor(torch.stack([all_r, all_c]), norm_v, (total_nodes, total_nodes)).coalesce()

    return {
        "adj": adj, "u2i": u2i, "i2i": i2i, "a2i": a2i,
        "u_idx": u_idx, "i_idx": i_idx, "m": m, "n": n, "k": k,
        "popularity": popularity, "seen": seen, "vocab": vocab,
    }

print("ĐẦU VÀO (2) | Tương tác và món:", interactions_df.shape, items_df.shape)
graph_data = build_normalized_adjacency(interactions_df, items_df)
print("=== ĐẦU RA BƯỚC (2) — ĐỒ THỊ (U–I–A) & MA TRẬN KỀ Â ===")
print(f"• Số đỉnh: U={graph_data['m']}, I={graph_data['n']}, A={graph_data['k']} -> Tổng = {graph_data['m']+graph_data['n']+graph_data['k']}")
print(f"• Số phần tử khác 0 trong Â (nnz): {graph_data['adj']._nnz():,}")
print(f"• Ví dụ 8 thuộc tính đã giữ: {graph_data['vocab'][:8]}")
'''

SHARED_STEP3_TRAIN = r'''
# ==============================================================================
# BƯỚC (3) [M3 – Offline]: HUẤN LUYỆN MÔ HÌNH AttrGCL -> VECTOR Z_U, Z_I (64d)
# ==============================================================================
import torch.nn.functional as F

def simgcl_noise(e: torch.Tensor, eps: float) -> torch.Tensor:
    noise = torch.rand_like(e)
    return F.normalize(noise, dim=1) * torch.sign(e) * eps

def info_nce_loss(z1: torch.Tensor, z2: torch.Tensor, tau: float = 0.2) -> torch.Tensor:
    z1 = F.normalize(z1, dim=1)
    z2 = F.normalize(z2, dim=1)
    logits = (z1 @ z2.T) / tau
    labels = torch.arange(z1.size(0), device=z1.device)
    return F.cross_entropy(logits, labels)

def train_attrgcl(g: dict, dim: int = 64, layers: int = 3, epochs: int = 200,
                  lam: float = 0.02, eps: float = 0.1, tau: float = 0.2,
                  negatives: int = 10, lr: float = 0.01, seed: int = 0) -> dict:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    torch.manual_seed(seed)
    m, n, k = g["m"], g["n"], g["k"]
    adj = g["adj"].to(device)
    u = g["u_idx"].to(device)
    i = g["i_idx"].to(device)
    train_keys = torch.sort(u * n + i).values

    emb = torch.nn.Parameter(torch.nn.init.xavier_uniform_(torch.empty(m + n + k, dim, device=device)))
    opt = torch.optim.Adam([emb], lr=lr)

    def propagate(noise: float = 0.0) -> torch.Tensor:
        e, outs = emb, []
        for _ in range(layers):
            e = torch.sparse.mm(adj, e)
            if noise > 0:
                e = e + simgcl_noise(e, noise)
            outs.append(e)
        return torch.stack(outs, dim=0).mean(dim=0)

    def sample_negs(u_batch: torch.Tensor) -> torch.Tensor:
        neg = torch.randint(0, n, (len(u_batch), negatives), device=device)
        keys = u_batch.unsqueeze(1) * n + neg
        pos = torch.searchsorted(train_keys, keys).clamp(max=len(train_keys) - 1)
        clash = train_keys[pos] == keys
        while clash.any():
            neg[clash] = torch.randint(0, n, (int(clash.sum()),), device=device)
            keys = u_batch.unsqueeze(1) * n + neg
            pos = torch.searchsorted(train_keys, keys).clamp(max=len(train_keys) - 1)
            clash = train_keys[pos] == keys
        return neg

    t0 = time.time()
    history = []
    for ep in range(1, epochs + 1):
        z = propagate(0.0)
        neg = sample_negs(u)
        s_pos = (z[u] * z[m + i]).sum(dim=1, keepdim=True)
        s_neg = (z[u].unsqueeze(1) * z[m + neg]).sum(dim=2)
        logits = torch.cat([s_pos, s_neg], dim=1)
        l_rec = F.cross_entropy(logits, torch.zeros(len(u), dtype=torch.long, device=device))

        z1, z2 = propagate(eps), propagate(eps)
        l_cl = info_nce_loss(z1[:m], z2[:m], tau) + info_nce_loss(z1[m:m + n], z2[m:m + n], tau)
        l_reg = 0.5 * (emb[u].pow(2).sum() + emb[m + i].pow(2).sum() + emb[m + neg].pow(2).sum()) / len(u)
        loss = l_rec + lam * l_cl + 1e-4 * l_reg

        opt.zero_grad()
        loss.backward()
        opt.step()
        if ep in (1, 50, 100, 150, epochs):
            history.append((ep, float(loss), float(l_rec), float(l_cl)))

    with torch.no_grad():
        z_final = propagate(0.0).cpu().numpy()
    return {
        "U": z_final[:m], "I": z_final[m:m + n],
        "u2i": g["u2i"], "i2i": g["i2i"],
        "popularity": g["popularity"], "seen": g["seen"],
        "train_sec": round(time.time() - t0, 2), "history": history,
    }

print("ĐẦU VÀO (3) | Â:", tuple(graph_data["adj"].shape), "| Cặp dương:", len(graph_data["u_idx"]))
print("XỬ LÝ | Huấn luyện AttrGCL trên đồ thị, theo dõi loss tại các mốc epoch.")
attrgcl_model = train_attrgcl(graph_data, epochs=200)
print("=== ĐẦU RA BƯỚC (3) — MÔ HÌNH AttrGCL ĐÃ HUẤN LUYỆN ===")
print(f"• Ma trận Z_U: {attrgcl_model['U'].shape} | Z_I: {attrgcl_model['I'].shape} | Thời gian: {attrgcl_model['train_sec']}s")
for key in ["U", "I"]:
    print(f"→ Bước 7 | Z_{key}[0, :8] =", np.round(attrgcl_model[key][0,:8], 5))
for ep, l_tot, l_r, l_c in attrgcl_model["history"]:
    print(f"  Epoch {ep:3d}: loss={l_tot:.4f} (L_CE={l_r:.4f}, L_InfoNCE={l_c:.4f})")
'''

SHARED_STEP4_INDEX = r'''
# ==============================================================================
# BƯỚC (4) [M4 – Offline]: LẬP CHỈ MỤC RAG KÉP (ChromaDB + E5 & Chỉ mục BM25)
# ==============================================================================
import chromadb
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

E5_MODEL_NAME = "intfloat/multilingual-e5-small"

def strip_accents(s: str) -> str:
    s = s.replace("đ", "d").replace("Đ", "D")
    return "".join(ch for ch in unicodedata.normalize("NFD", s) if unicodedata.category(ch) != "Mn")

def tokenize_bm25(text: str) -> list[str]:
    # Luôn dùng chung hàm cho tài liệu và truy vấn. Không sửa văn bản gốc.
    return re.findall(r"\w+", strip_accents(unicodedata.normalize("NFC", text).casefold()))

print("ĐẦU VÀO (4) |",len(docs_df),"đoạn. Ví dụ:", docs_df.iloc[0]["text"])
print(f"[Bước (4)] Đang tải mô hình nhúng {E5_MODEL_NAME} ...")
e5_encoder = SentenceTransformer(E5_MODEL_NAME)

doc_ids = docs_df["doc_id"].tolist()
doc_texts = docs_df["text"].tolist()
doc_metas = docs_df["metadata"].tolist()

# Nhánh 1: Nhúng E5 (384 chiều, chuẩn hóa L2) -> lưu ChromaDB
passages = [f"passage: {t}" for t in doc_texts]
doc_embs = e5_encoder.encode(passages, normalize_embeddings=True, show_progress_bar=False)

chroma_client = chromadb.Client()
try:
    chroma_client.delete_collection("restaurant_docs")
except Exception:
    pass
chroma_col = chroma_client.create_collection(name="restaurant_docs", metadata={"hnsw:space": "cosine"})
chroma_col.add(ids=doc_ids, embeddings=doc_embs.tolist(), documents=doc_texts, metadatas=doc_metas)

# Nhánh 2: Chỉ mục từ khóa BM25
bm25_corpus = [tokenize_bm25(t) for t in doc_texts]
bm25_index = BM25Okapi(bm25_corpus)

print("XỬ LÝ |", doc_ids[0], "→ vector E5[:8]", np.round(doc_embs[0,:8],5), "→ token BM25 không dấu", bm25_corpus[0][:12])
print("=== ĐẦU RA BƯỚC (4) — CHỈ MỤC RAG KÉP ===")
print(f"• ChromaDB collection 'restaurant_docs': {chroma_col.count()} vector ({doc_embs.shape[1]} chiều, Cosine)")
print(f"• Chỉ mục BM25                         : {len(bm25_corpus)} tài liệu đã tách từ")
'''

STEP5 = r'''
# ==============================================================================
# BƯỚC (5) [M1 – Online]: TIỀN XỬ LÝ CÂU HỎI q -> Ý ĐỊNH, CÂU SẠCH q', RÀNG BUỘC R
# ==============================================================================
ABBREV = {"ko":"không", "k":"không", "kh":"không", "khg":"không", "k0":"không",
          "dc":"được", "đc":"được", "mn":"mọi người", "bn":"bao nhiêu", "vs":"với"}

def normalize_vi(text: str) -> str:
    t = unicodedata.normalize("NFC", text).casefold()
    t = " ".join(re.sub(r"[\u200b\ufeff]", "", t).split())
    # Giữ đơn vị tiền trước khi bung chữ viết tắt k = không.
    t = re.sub(r"(\d)\s+k\b", r"\1k", t)
    t = re.sub(r"\b\w+\b", lambda m: ABBREV.get(m[0], m[0]), t)
    t = re.sub(r"\b(?:thịt )?lợn\b", "heo", t)
    t = re.sub(r"\b(?:thức|nước) uống\b", "đồ uống", t)
    if not re.search(r"\w", t):
        raise ValueError("Hãy nhập câu hỏi có nội dung ở bước 5.")
    return t

@dataclass
class Constraints:
    include: list[str] = field(default_factory=list)
    exclude: list[str] = field(default_factory=list)
    no_spicy: bool = False
    vegetarian: bool = False
    max_price: int | None = None
    top_n: int = 3

# Dùng nguyên văn có dấu cho điều kiện lọc. Một từ không dấu có thể có nhiều nghĩa.
MENU_VOCAB = {unicodedata.normalize("NFC", x).casefold().strip()
              for row in items_df.itertuples() for x in row.tags + row.ingredients}
MENU_VOCAB.update(["khai vị", "món chính", "tráng miệng", "đồ uống"])
MENU_VOCAB -= {"", "cay", "chay", "toi", "gao"}
ALIASES = {}
for term in sorted(MENU_VOCAB):
    ALIASES.setdefault(strip_accents(term), []).append(term)

def matches_term(text, word):
    return bool(re.search(rf"(?<!\w){re.escape(word)}(?!\w)", text))

def extract_terms(text, c):
    masked = re.sub(r"\b(?:tôi|toi|của|cửa)\b", " ", text)
    plain = strip_accents(masked)
    ambiguous, occupied = [], set()
    for alias in sorted(ALIASES, key=lambda a: (-len(a), a)):
        for m in re.finditer(rf"(?<!\w){re.escape(alias)}(?!\w)", plain):
            span = set(range(m.start(), m.end()))
            if occupied & span:
                continue
            literal = masked[m.start():m.end()]
            options = ALIASES[alias]
            prefix = plain[:m.start()]
            if literal in options:
                term = literal
            elif literal != alias:
                continue
            elif len(options)==1:
                term = options[0]
            elif alias=="bo" and re.search(r"\b(?:sinh to|kem|sot) $",prefix):
                term = "bơ"
            elif alias=="bo" and re.search(r"\b(?:pho|bun|thit|mon|lau|com|mi xao) $",prefix):
                term = "bò"
            else:
                term = None
            occupied.update(span)
            negative = re.search(r"\b(?:di ung(?: voi)?|tranh|bo qua|khong(?: an| co| dung| chua| lay)?|dung cho)\s+(?:(?:thit|hat)\s+)?$",prefix)
            if term is None:
                ambiguous.append(literal)
                if negative:
                    c.exclude.extend(options)
                continue
            (c.exclude if negative else c.include).append(term)
    c.exclude = list(dict.fromkeys(c.exclude))
    c.include = [t for t in dict.fromkeys(c.include) if t not in c.exclude]
    return ambiguous

def step5_preprocess(question: str, allergy_tags: list[str] | None = None) -> dict:
    q_norm = normalize_vi(question)
    plain = strip_accents(q_norm)
    if re.search(r"\b(?:ban trong|con ban|dat ban|cho ngoi|giu cho)\b", plain):
        intent = "BAN_TRONG"
    elif re.search(r"\b(?:gio mo cua|mo cua|dong cua|dia chi|hotline|so dien thoai|gui xe|gui o to|chinh sach|thanh toan|noi quy|tich diem)\b", plain):
        intent = "THONG_TIN_NHA_HANG"
    else:
        intent = "GOI_Y_MON"
    c = Constraints(exclude=[unicodedata.normalize("NFC", a).casefold().strip()
                             for a in (allergy_tags or []) if a.strip()])
    c.no_spicy = bool(re.search(r"\b(?:khong(?: an)?|it|tranh|dung) cay\b",plain))
    c.vegetarian = bool(re.search(r"\bchay\b", plain) and not re.search(r"\bkhong (?:an )?chay\b",plain))
    price = re.search(r"(?:\bduoi|\bkhong qua|\btoi da|\bkhong vuot qua|<=?|≤)\s*(\d{1,3}(?:[., ]\d{3})+|\d+)\s*(k|nghin|ngan|vnd|d)?", plain)
    if price:
        value = int(re.sub(r"\D", "", price[1]))
        unit = price[2]
        c.max_price = value * 1000 if unit in ("k","nghin","ngan") or (not unit and value<1000) else value
    count = re.search(r"\b(\d+)\s*(?:mon|do|ly|coc|loai)\b",plain)
    if count:
        c.top_n = max(1,min(int(count[1]),10))
    ambiguous = extract_terms(q_norm,c) if intent=="GOI_Y_MON" else []
    return {"question":question, "q_clean":q_norm, "intent":intent, "constraints":c,
            "ambiguous":ambiguous}

# Thay câu hỏi ở đây rồi chạy lại các bước 5 đến 9.
CUSTOMER_ID = 1
ALLERGY_TAGS = ["Đậu phộng"]
QUESTION = "Gợi ý 2 món bò không cay dưới 100k"
ITEMS_BY_ID = {int(r.item_id): r for r in items_df.itertuples(index=False)}
print("ĐẦU VÀO (5) | Khách:", CUSTOMER_ID, "| Dị ứng:", ALLERGY_TAGS, "| q:", QUESTION)
s5 = step5_preprocess(QUESTION, ALLERGY_TAGS)
print("XỬ LÝ | Chuẩn hóa →", s5["q_clean"], "| Ý định:", s5["intent"])
if s5["ambiguous"]:
    print("Từ không dấu cần làm rõ để lọc chính xác:",s5["ambiguous"])
print("ĐẦU RA (5) | q′ → bước 6:", s5["q_clean"], "| Ràng buộc → bước 8:", s5["constraints"])
print("Câu hỏi và ý định → bước 9:", s5["question"], s5["intent"])
'''

STEP6 = r'''
# ==============================================================================
# BƯỚC (6) [M4 – Online]: TRUY XUẤT LAI HYBRID RAG (E5 + BM25 -> RRF1)
# ==============================================================================
RRF_K = 60

def rrf_fuse(rank_lists: list[list[int]], k: int = RRF_K) -> list[tuple[int, float]]:
    scores = {}
    for lst in rank_lists:
        for rank, idx in enumerate(lst, start=1):
            scores[idx] = scores.get(idx, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda x: -x[1])

def step6_hybrid_retrieve(q_clean: str) -> dict:
    n_docs = len(doc_ids)
    id_to_pos = {did: i for i, did in enumerate(doc_ids)}

    # Nhánh 1: E5 -> ChromaDB (Cosine)
    e5_input = f"query: {q_clean}"
    q_emb = e5_encoder.encode([e5_input], normalize_embeddings=True, show_progress_bar=False)[0]
    res = chroma_col.query(query_embeddings=[q_emb.tolist()], n_results=n_docs)
    rank_e5 = [id_to_pos[did] for did in res["ids"][0]]

    # Nhánh 2: BM25
    bm25_tokens = tokenize_bm25(q_clean)
    bm25_scores = bm25_index.get_scores(bm25_tokens)
    rank_bm25 = list(np.argsort(-bm25_scores))

    fused = rrf_fuse([rank_e5, rank_bm25], k=RRF_K)
    doc_order = [idx for idx, _ in fused]
    menu_rag_order = [int(docs_df.iloc[idx]["item_id"]) for idx in doc_order if docs_df.iloc[idx]["kind"] == "menu"]
    return {
        "e5_input": e5_input, "bm25_tokens": bm25_tokens,
        "query_vector": q_emb, "bm25_scores": bm25_scores, "fused": fused,
        "rank_e5": rank_e5, "rank_bm25": rank_bm25,
        "doc_order": doc_order, "menu_rag_order": menu_rag_order,
    }

print("ĐẦU VÀO (6) | q′:", s5["q_clean"], "| Tài liệu:", len(doc_ids))
s6 = step6_hybrid_retrieve(s5["q_clean"])
print("Đầu vào E5:", s6["e5_input"], "| Vector[:8]:", np.round(s6["query_vector"][:8],5))
print("Đầu vào BM25 (bỏ dấu và tách từ):", s6["bm25_tokens"])
for key in ["rank_e5", "rank_bm25"]:
    print(key, "→", [doc_texts[j].split("|")[0][:50] for j in s6[key][:5]])
print("ĐẦU RA (6) | RRF₁, 5 tài liệu đầu. Thứ hạng tính từ 1, k =",RRF_K)
display(pd.DataFrame([{"Tài liệu":doc_ids[j], "Tên":doc_texts[j].split("|")[0][:50],
    "Hạng E5":s6["rank_e5"].index(j)+1, "Hạng BM25":s6["rank_bm25"].index(j)+1,
    "RRF₁":round(score,7)} for j,score in s6["fused"][:5]]))
print("R_RAG → bước 8:", [ITEMS_BY_ID[i].name for i in s6["menu_rag_order"][:5]])
'''

STEP7 = r'''
# ==============================================================================
# BƯỚC (7) [M3 – Online]: XẾP HẠNG CÁ NHÂN HÓA AttrGCL (R_gnn)
# ==============================================================================
def step7_personal_rank(customer_id: int | None, model: dict) -> dict:
    all_item_ids = items_df["item_id"].tolist()
    if customer_id is not None and customer_id in model["u2i"]:
        u_vec = model["U"][model["u2i"][customer_id]]
        seen = model["seen"].get(customer_id, set())
        scores = {it: float(model["I"][model["i2i"][it]] @ u_vec) if it in model["i2i"] else -1e9 for it in all_item_ids}
        # Ưu tiên món chưa thử trước, rồi giảm dần theo z_u^T . z_i
        order = sorted(all_item_ids, key=lambda it: (it in seen, -scores[it], -model["popularity"].get(it, 0.0)))
        source = "gnn"
    else:
        scores = {it: model["popularity"].get(it, 0.0) for it in all_item_ids}
        order = sorted(all_item_ids, key=lambda it: -scores[it])
        source = "popularity"
    return {"menu_gnn_order": order, "source": source, "scores": scores}

print("ĐẦU VÀO (7) | Khách:", CUSTOMER_ID, "| Z_U:",attrgcl_model["U"].shape,"| Z_I:",attrgcl_model["I"].shape)
s7 = step7_personal_rank(CUSTOMER_ID, attrgcl_model)
seen_demo = attrgcl_model["seen"].get(CUSTOMER_ID,set())
if s7["source"] == "gnn":
    print("XỬ LÝ | Ưu tiên món chưa gọi, sau đó xét tích vô hướng. z_u[:8] =",attrgcl_model["U"][attrgcl_model["u2i"][CUSTOMER_ID],:8].round(5))
else:
    print("XỬ LÝ | Khách mới, dùng độ phổ biến của món.")
print("ĐẦU RA (7) | R_GNN → bước 8, nguồn:",s7["source"])
display(pd.DataFrame([{"Hạng":r,"Mã món":i,"Tên":ITEMS_BY_ID[i].name,"Đã gọi":i in seen_demo,
                       "Điểm":s7["scores"][i]} for r,i in enumerate(s7["menu_gnn_order"][:5],1)]))
'''

STEP8 = r'''
# ==============================================================================
# BƯỚC (8) [M4 – Online]: HỢP NHẤT RRF2 (RAG + AttrGCL) & LỌC CỨNG RÀNG BUỘC R
# ==============================================================================


def check_hard_constraints(item_row, c: Constraints) -> tuple[bool, str]:
    if not item_row.is_available:
        return False, "hết hàng"
    haystack = (
        " ".join([item_row.name, item_row.category, *item_row.tags, *item_row.ingredients]).lower()
    )
    for bad in c.exclude:
        if matches_term(haystack, bad.lower()):
            return False, f"chứa {bad}"
    if c.no_spicy and item_row.spicy_level > 0:
        return False, f"cay {item_row.spicy_level}/3"
    if c.vegetarian and "chay" not in [t.lower() for t in item_row.tags]:
        return False, "không phải món chay"
    if c.max_price is not None and item_row.price > c.max_price:
        return False, f"giá {item_row.price:,}đ > {c.max_price:,}đ"
    for want in c.include:
        if not matches_term(haystack, want.lower()):
            return False, f"thiếu {want}"
    return True, "đạt"

def step8_fuse_and_filter(rag_order: list[int], gnn_order: list[int] | None, c: Constraints, use_gnn: bool = True) -> dict:
    if use_gnn and gnn_order:
        fused_pairs = rrf_fuse([rag_order, gnn_order], k=RRF_K)
        fused_ids = [it for it, _ in fused_pairs]
    else:
        fused_ids = list(rag_order)

    kept, rejected = [], []
    for it in fused_ids:
        row = ITEMS_BY_ID[it]
        ok, reason = check_hard_constraints(row, c)
        if ok:
            kept.append(row)
        elif len(rejected) < 5:
            rejected.append((row.name, reason))
        if len(kept) >= c.top_n:
            break
    return {"top_items": kept, "rejected_sample": rejected, "fused_top5": [ITEMS_BY_ID[i].name for i in fused_ids[:5]]}

rag_ids, personal_ids = s6["menu_rag_order"], s7["menu_gnn_order"]
print("ĐẦU VÀO (8) | Số món RAG:", len(rag_ids), "| Số món cá nhân hóa:", len(personal_ids), "| Top-N sau lọc:", s5["constraints"].top_n)
s8 = step8_fuse_and_filter(rag_ids, personal_ids, s5["constraints"], use_gnn=True)
print("XỬ LÝ | RRF₂ trước lọc và lý do giữ hoặc loại. Tối đa 10 dòng đầu.")
display(pd.DataFrame([{"Món":ITEMS_BY_ID[i].name, "Hạng RAG":rag_ids.index(i)+1,
    "Hạng sở thích":personal_ids.index(i)+1, "RRF₂":round(score,7),
    "Kiểm tra":check_hard_constraints(ITEMS_BY_ID[i],s5["constraints"])[1]}
    for i,score in rrf_fuse([rag_ids,personal_ids])[:10]]))
print("Ví dụ bị loại:",s8["rejected_sample"])
print("ĐẦU RA (8) | L_t → bước 9:", [(it.item_id,it.name,it.price) for it in s8["top_items"]])
'''

STEP9 = r'''
# ==============================================================================
# BƯỚC (9) [M4 – Online]: ĐÓNG GÓI PROMPT, GỌI LLM GEMINI & HẬU KIỂM ITEMS
# ==============================================================================
def restaurant_info_reply(doc_order):
    """Trả trực tiếp thông tin quán theo hạng RRF₁, không gửi tài liệu cho Gemini."""
    answer = next((doc_texts[i] for i in doc_order if docs_df.iloc[i]["kind"] == "info"),
                  "Vui lòng liên hệ nhân viên nhà hàng.")
    return {"reply": answer, "item_ids": [], "mentioned": [], "dropped_names": [], "engine": "lookup"}

# Prompt 4 phần. Dữ liệu món chỉ lấy từ danh sách đã lọc ở Bước 8.
def step9_build_prompt(prep: dict, top_items: list, free_tables: list[str]) -> str:
    c = prep["constraints"]
    item_lines = "\n".join(
        f"- {it.name} ({it.price:,}đ; {it.category}; {'cay mức ' + str(it.spicy_level) + '/3' if it.spicy_level else 'không cay'}): {it.description}"
        for it in top_items
    ) or "(không có món phù hợp)"
    if prep["intent"] == "BAN_TRONG":
        data = "Bàn trống tham khảo: " + (", ".join(free_tables[:6]) or "Chưa có bàn trống")
    else:
        data = f"Top-N món hợp lệ (L_t):\n{item_lines}"
    return (
        "[1] Bạn là trợ lý nhà hàng Việt Nam. Trả lời tiếng Việt ngắn gọn (tối đa 4 câu), thân thiện. "
        "CHỈ được nhắc tên món có trong khối [3], không bịa món hay giá. "
        "Định dạng: dòng 1 'REPLY: <câu trả lời>', dòng 2 'ITEMS: <tên món cách nhau bởi dấu ;>'.\n\n"
        f"[2] Ý định: {prep['intent']}. Ràng buộc: có={c.include}, tránh={c.exclude}, không_cay={c.no_spicy}, chay={c.vegetarian}, giá_tối_đa={c.max_price}.\n\n"
        f"[3] {data}\n\n"
        f"[4] Câu hỏi của khách: {prep['question']}"
    )

def ground_items(mentioned: list[str], allowed_items: list) -> tuple[list[int], list[str]]:
    catalog = {" ".join(unicodedata.normalize("NFC", it.name).lower().split()): it.item_id for it in allowed_items}
    kept, dropped = [], []
    for name in mentioned:
        key = " ".join(unicodedata.normalize("NFC", name).lower().split())
        if key in catalog and catalog[key] not in kept:
            kept.append(catalog[key])
        elif key not in catalog:
            dropped.append(name)
    return kept, dropped

def template_reply(prep: dict, top_items: list) -> str:
    if prep["intent"] == "THONG_TIN_NHA_HANG":
        return "Vui lòng liên hệ nhân viên nhà hàng."
    if prep["intent"] == "BAN_TRONG":
        return f"Hiện còn các bàn: {', '.join(FREE_TABLES[:5])}. Bạn vui lòng đặt trên trang Đặt bàn."
    if not top_items:
        return "Hiện chưa có món phù hợp đầy đủ các điều kiện bạn yêu cầu."
    names = ", ".join(f"{it.name} ({it.price:,}đ)" for it in top_items)
    return f"Mình gợi ý cho bạn: {names}."

GEMINI_MODEL = "gemini-3.5-flash-lite"
def step9_generate_and_ground(prompt: str, prep: dict, top_items: list, use_llm: bool = True) -> dict:
    def local_reply(error=""):
        return {"reply": template_reply(prep, top_items),
                "item_ids": [it.item_id for it in top_items], "dropped_names": [],
                "engine": "fallback" if error else "template", "error": error}

    if not use_llm:
        return local_reply()
    api_key = os.environ.get("GOOGLE_API_KEY", "").strip()
    if not api_key:
        return local_reply("Thiếu GOOGLE_API_KEY. Kiểm tra quyền truy cập Kaggle Secrets.")
    try:
        from google import genai
        from google.genai import types
        with genai.Client(api_key=api_key) as client:
            resp = client.models.generate_content(
                model=GEMINI_MODEL, contents=prompt,
                config=types.GenerateContentConfig(temperature=0.2, max_output_tokens=1024),
            )
        raw = (resp.text or "").strip()
        if not raw:
            return local_reply("Gemini trả về văn bản trống. Kiểm tra giới hạn đầu ra và trạng thái phản hồi.")
        m_rep = re.search(r"REPLY\s*:\s*(.+?)(?:\n\s*ITEMS\s*:|$)", raw, flags=re.S | re.I)
        m_itm = re.search(r"ITEMS\s*:\s*(.*)$", raw, flags=re.S | re.I)
        reply = m_rep.group(1).strip() if m_rep else raw.strip()
        mentioned = [x.strip(" -*") for x in (m_itm.group(1).split(";") if m_itm else []) if x.strip(" -*")]
        kept_ids, dropped = ground_items(mentioned, top_items)
        return {"reply": reply, "item_ids": kept_ids or [it.item_id for it in top_items], "mentioned": mentioned, "dropped_names": dropped, "engine": GEMINI_MODEL}
    except Exception as e:
        # Không ghi khóa, URL yêu cầu hoặc nội dung prompt vào log lỗi.
        status = getattr(e, "code", None)
        hint = {400:"Kiểm tra tham số và khóa API.", 401:"Kiểm tra xác thực.",
                403:"Kiểm tra quyền dùng mô hình.", 404:"Kiểm tra tên mô hình.",
                429:"Đã chạm hạn mức hoặc giới hạn tần suất.", 500:"Lỗi máy chủ Gemini.",
                503:"Dịch vụ tạm thời không sẵn sàng."}.get(status, "Kiểm tra Internet và phiên bản google-genai.")
        code = str(status) if isinstance(status, int) else "n/a"
        return local_reply(f"{GEMINI_MODEL} | {type(e).__name__} | HTTP {code} | {hint}")

import time

RETRY_429_SECONDS = (30, 30, 30)

def generate_for_scenario(label, prompt, prep, top_items, use_llm):
    waited = 0.0
    retries = 0
    while True:
        result = step9_generate_and_ground(prompt, prep, top_items, use_llm=use_llm)
        # Bước 9 đã chuyển ngoại lệ API thành thông báo lỗi không chứa khóa.
        if not use_llm or "HTTP 429 |" not in result.get("error", ""):
            break
        if retries == len(RETRY_429_SECONDS):
            print(f"[{label}] Vẫn gặp HTTP 429 sau {retries} lần thử lại. Chuyển sang câu trả lời dự phòng.", flush=True)
            break
        delay = RETRY_429_SECONDS[retries]
        retries += 1
        print(f"[{label}] HTTP 429. Chờ {delay} giây rồi thử lại {retries}/{len(RETRY_429_SECONDS)}.", flush=True)
        start = time.perf_counter()
        time.sleep(delay)
        waited += time.perf_counter() - start
    return result, retries, waited

if s5["intent"] == "THONG_TIN_NHA_HANG":
    prompt_txt = None
    s9, retries_429, wait_429_s = restaurant_info_reply(s6["doc_order"]), 0, 0.0
else:
    selected = s8["top_items"] if s5["intent"] == "GOI_Y_MON" else []
    print("ĐẦU VÀO (9) |", QUESTION, "| Số món gửi Gemini:", len(selected))
    prompt_txt = step9_build_prompt(s5, selected, FREE_TABLES)
    print("XỬ LÝ | Prompt đầy đủ trước khi gọi Gemini:", prompt_txt, sep="\n")
    s9, retries_429, wait_429_s = generate_for_scenario("Bước 9", prompt_txt, s5, selected, use_llm=True)
print("ĐẦU RA (9) | Nguồn:", s9["engine"])
if s9.get("error"):
    print("Đang dùng câu mẫu do lỗi:", s9["error"])
print("Phản hồi:", s9["reply"])
print("ITEMS do LLM nêu:",s9.get("mentioned", "Không có kết quả LLM"))
print("Tên ngoài danh sách:", s9["dropped_names"], "| Mã món trả về:", s9["item_ids"])
'''


# =============================================================================
def online_cells():
    cells = []
    for n, (title, source) in enumerate([
        ("M1 · Tiền xử lý câu hỏi", STEP5),
        ("M4 · Truy xuất E5 và BM25, hợp nhất RRF₁", STEP6),
        ("M3 · Xếp hạng theo sở thích", STEP7),
        ("M4 · Hợp nhất RRF₂ và lọc ràng buộc", STEP8),
        ("M4 · Đóng gói prompt, sinh phản hồi và kiểm tra ITEMS", STEP9),
    ], start=5):
        cells.extend([md(f"## Bước ({n}) — {title}"), code(source)])
    return cells


# NOTEBOOK 01: NHÓM A — THỰC NGHIỆM HỆ TƯ VẤN (Food.com & Last.fm)
# =============================================================================
def build_nb01() -> dict:
    cells = [
        md("""# Notebook 01 — Thực nghiệm Nhóm A: Mô hình Hệ tư vấn AttrGCL (Food.com & Last.fm)

**Mục tiêu:** Đánh giá định lượng mô hình đề xuất **AttrGCL** so với 4 mô hình cơ sở (**BPR-MF → LightGCN → SGL → SimGCL → AttrGCL**) và các phép loại bỏ thành phần (**Ablation**: bỏ đỉnh thuộc tính, đặt $\\lambda = 0$) trên 2 bộ dữ liệu công khai **Food.com** và **Last.fm**.

- **Độc lập 100% trên Kaggle:** Không `import` file `.py` nào từ bên ngoài — chỉ tải file `.ipynb` này và gắn dataset (`Food.com` hoặc `Last.fm`) vào `/kaggle/input/`.
- **Chuẩn hóa đầu vào về 1 lược đồ thống nhất ở Bước (1):** Dù dữ liệu gốc là `.csv` (Food.com) hay `.dat`/`.tsv` (Last.fm) đều chuẩn hóa về chung `interactions_df [user_id, item_id, weight]` và `items_df [item_id, name, attributes]` trước khi đi qua **Bước (2)** và **Bước (3)**!
- **Độ đo:** `Recall@20`, `NDCG@20`, `Precision@20`, `MRR@20`, `Coverage@20` (chạy lặp 3 hạt giống ngẫu nhiên `seed = 0, 1, 2`, báo cáo `trung bình ± độ lệch chuẩn`)."""),

        md("## §0. Cấu hình chọn bộ dữ liệu & môi trường GPU"),
        code(r'''
import ast, math, os, time
from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F

# Chọn bộ dữ liệu muốn chạy: "foodcom" hoặc "lastfm"
DATASET = "foodcom"   # Đổi thành "lastfm" khi chạy trên bộ Last.fm (HetRec 2011)
SEEDS = [0, 1, 2]     # Chạy 3 hạt giống ngẫu nhiên để báo cáo mean ± std
TOP_K = 20
K_CORE = 10
EPOCHS = 80           # Tăng lên 150-200 khi chạy bản chốt báo cáo trên GPU T4
BATCH_SIZE = 2048
DIM = 64
LAYERS = 3

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"Thiết bị chạy: {DEVICE} | Bộ dữ liệu: {DATASET} | Seeds: {SEEDS} | K={TOP_K}")
'''),

        md("""## Bước (1) [M1 – Offline]: Nạp dữ liệu gốc & Chuẩn hóa về lược đồ thống nhất (Unified Schema)

- **Đầu vào:** File gốc của `Food.com` (`RAW_interactions.csv`, `RAW_recipes.csv`) **hoặc** `Last.fm` (`user_artists.dat`, `user_taggedartists.dat`, `artists.dat`).
- **Xử lý:** Chuyển đổi về cùng 2 bảng chuẩn (`interactions_df`, `items_df`), áp dụng lọc `10-core` và chia `80/10/10` theo từng người dùng (cố định `seed=42`, không rò rỉ dữ liệu).
- **Đầu ra:** `train_df`, `val_df`, `test_df` và `items_df` đã chuẩn hóa."""),
        code(r'''
def find_file(patterns: list[str]) -> Path:
    for root in [Path("/kaggle/input"), Path(".")]:
        if not root.exists():
            continue
        for pat in patterns:
            hits = list(root.rglob(pat))
            if hits:
                return hits[0]
    raise FileNotFoundError(f"Không tìm thấy file khớp {patterns} trong /kaggle/input")

def load_unified_dataset(name: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Chuẩn hóa mọi bộ dữ liệu khác định dạng (CSV / DAT / TSV) về chung 1 lược đồ:
    - interactions_df: [user_id, item_id, weight]
    - items_df       : [item_id, name, attributes]
    """
    if name == "foodcom":
        p_int = find_file(["RAW_interactions.csv"])
        p_rec = find_file(["RAW_recipes.csv"])
        print(f"[Food.com] Đọc: {p_int.name}, {p_rec.name}")
        df_i = pd.read_csv(p_int, usecols=["user_id", "recipe_id", "rating"])
        df_i = df_i[df_i["rating"] >= 4].rename(columns={"recipe_id": "item_id", "rating": "weight"})
        df_i = df_i.drop_duplicates(["user_id", "item_id"])

        df_r = pd.read_csv(p_rec, usecols=["id", "name", "tags", "ingredients"]).rename(columns={"id": "item_id"})
        def parse_list(s):
            try:
                return [str(x).strip().lower() for x in ast.literal_eval(s)] if isinstance(s, str) else []
            except Exception:
                return []
        df_r["attributes"] = [sorted(set(parse_list(t) + parse_list(g))) for t, g in zip(df_r["tags"], df_r["ingredients"])]
        return df_i[["user_id", "item_id", "weight"]], df_r[["item_id", "name", "attributes"]]

    if name == "lastfm":
        p_ua = find_file(["user_artists.dat"])
        p_ut = find_file(["user_taggedartists.dat", "user_taggedartists-timestamps.dat"])
        print(f"[Last.fm] Đọc: {p_ua.name}, {p_ut.name}")
        df_i = pd.read_csv(p_ua, sep="\t").rename(columns={"userID": "user_id", "artistID": "item_id"})
        df_i = df_i.drop_duplicates(["user_id", "item_id"])

        df_t = pd.read_csv(p_ut, sep="\t")
        tag_map = df_t.groupby("artistID")["tagID"].apply(lambda s: sorted({f"tag:{int(x)}" for x in s})).to_dict()
        all_items = sorted(df_i["item_id"].unique().tolist())
        df_r = pd.DataFrame({
            "item_id": all_items,
            "name": [f"artist_{i}" for i in all_items],
            "attributes": [tag_map.get(i, []) for i in all_items],
        })
        return df_i[["user_id", "item_id", "weight"]], df_r[["item_id", "name", "attributes"]]

    raise ValueError("DATASET phải là 'foodcom' hoặc 'lastfm'")

def k_core_filter(df: pd.DataFrame, k: int = 10) -> pd.DataFrame:
    cur = df.copy()
    while True:
        n0 = len(cur)
        uc = cur["user_id"].value_counts()
        ic = cur["item_id"].value_counts()
        cur = cur[cur["user_id"].isin(uc[uc >= k].index) & cur["item_id"].isin(ic[ic >= k].index)]
        if len(cur) == n0:
            break
    return cur.reset_index(drop=True)

def split_80_10_10_by_user(df: pd.DataFrame, seed: int = 42):
    rng = np.random.default_rng(seed)
    tr, va, te = [], [], []
    for _, grp in df.groupby("user_id"):
        idx = rng.permutation(grp.index.to_numpy())
        n = len(idx)
        n_te = max(1, int(round(0.1 * n)))
        n_va = max(1, int(round(0.1 * n)))
        te.append(idx[:n_te])
        va.append(idx[n_te:n_te + n_va])
        tr.append(idx[n_te + n_va:])
    return (
        df.loc[np.concatenate(tr)].reset_index(drop=True),
        df.loc[np.concatenate(va)].reset_index(drop=True),
        df.loc[np.concatenate(te)].reset_index(drop=True),
    )

print("ĐẦU VÀO (1) |", DATASET)
raw_inter, raw_items = load_unified_dataset(DATASET)
print("Trước k-core:",raw_inter.shape, raw_items.shape)
display(raw_inter.head(3))
display(raw_items.head(2))
print("XỬ LÝ | Lọc", K_CORE, "core, đánh lại chỉ số và chia theo người dùng, seed 42.")
inter_core = k_core_filter(raw_inter, k=K_CORE)
valid_items = set(inter_core["item_id"].unique())
items_clean = raw_items[raw_items["item_id"].isin(valid_items)].drop_duplicates("item_id").reset_index(drop=True)

# Đánh số liên tục 0..M-1 và 0..N-1
u_list = sorted(inter_core["user_id"].unique())
i_list = sorted(items_clean["item_id"].unique())
u2idx = {u: k for k, u in enumerate(u_list)}
i2idx = {it: k for k, it in enumerate(i_list)}
inter_core["u"] = inter_core["user_id"].map(u2idx)
inter_core["i"] = inter_core["item_id"].map(i2idx)
items_clean["i"] = items_clean["item_id"].map(i2idx)

train_df, val_df, test_df = split_80_10_10_by_user(inter_core, seed=42)
M, N = len(u_list), len(i_list)

print("=== ĐẦU RA BƯỚC (1) — DỮ LIỆU ĐÃ CHUẨN HÓA & CHIA 80/10/10 ===")
print(f"• Người dùng (M): {M:,} | Mục (N): {N:,} | Tương tác sau {K_CORE}-core: {len(inter_core):,}")
print(f"• Mật độ ma trận: {100.0 * len(inter_core) / (M * N):.4f}%")
print(f"• Train: {len(train_df):,} | Val: {len(val_df):,} | Test: {len(test_df):,}")
display(train_df[["user_id", "item_id", "weight", "u", "i"]].head(3))
'''),

        md("""## Bước (2) [M2 – Offline]: Xây dựng đồ thị `(U – I – A)` & Ma trận kề chuẩn hóa `Â = D⁻¹/² W D⁻¹/²`

- **Đầu vào:** `train_df` (cạnh `U–I`, trọng số `1`) và `items_clean` (thuộc tính lọc `2 <= df <= 0.3*N`, trọng số `0.5 * ln(N/df)`).
- **Đầu ra:** 2 ma trận kề chuẩn hóa sparse trên GPU: `adj_ui` (đồ thị 2 phía cho LightGCN/SGL/SimGCL) và `adj_uia` (đồ thị 3 tập đỉnh cho AttrGCL)."""),
        code(r'''
def make_norm_adj(n_nodes: int, rows: torch.Tensor, cols: torch.Tensor, vals: torch.Tensor) -> torch.Tensor:
    deg = torch.zeros(n_nodes, dtype=torch.float32)
    deg.scatter_add_(0, rows, vals)
    d_inv = torch.where(deg > 0, deg.pow(-0.5), torch.zeros_like(deg))
    nv = vals * d_inv[rows] * d_inv[cols]
    print("XỬ LÝ | Â = D^(-1/2) W D^(-1/2), số đỉnh:",n_nodes)
    sample = torch.cat([torch.where(rows<M)[0][:3], torch.where(cols>=M+N)[0][:3]])
    display(pd.DataFrame({"v":rows[sample], "t":cols[sample], "W[v,t]":vals[sample],
                          "D[v]":deg[rows[sample]], "D[t]":deg[cols[sample]], "Â[v,t]":nv[sample]}))
    return torch.sparse_coo_tensor(torch.stack([rows, cols]), nv, (n_nodes, n_nodes)).coalesce().to(DEVICE)

print("ĐẦU VÀO (2) | Tương tác train:",len(train_df),"| Món hoặc nghệ sĩ:",len(items_clean))
display(items_clean[["i","attributes"]].head(3))
u_tr = torch.tensor(train_df["u"].to_numpy(), dtype=torch.long)
i_tr = torch.tensor(train_df["i"].to_numpy(), dtype=torch.long)

# Đồ thị 2 phía (U - I) cho LightGCN, SGL, SimGCL
adj_ui = make_norm_adj(
    M + N,
    torch.cat([u_tr, i_tr + M]),
    torch.cat([i_tr + M, u_tr]),
    torch.ones(2 * len(u_tr), dtype=torch.float32),
)

# Lọc thuộc tính và tính trọng số 0.5 * ln(N / df) cho đồ thị 3 tập đỉnh (U - I - A)
df_attr = Counter(a for lst in items_clean["attributes"] for a in lst)
attr_vocab = sorted(a for a, c in df_attr.items() if 2 <= c <= 0.3 * N)
a2idx = {a: k for k, a in enumerate(attr_vocab)}
K_ATTR = len(attr_vocab)

ai, an, aw = [], [], []
for row in items_clean.itertuples(index=False):
    for a in row.attributes:
        if a in a2idx:
            ai.append(row.i)
            an.append(a2idx[a])
            aw.append(0.5 * math.log(N / df_attr[a]))

ti = torch.tensor(ai, dtype=torch.long) + M
ta = torch.tensor(an, dtype=torch.long) + M + N
w_ia = torch.tensor(aw, dtype=torch.float32)

adj_uia = make_norm_adj(
    M + N + K_ATTR,
    torch.cat([u_tr, i_tr + M, ti, ta]),
    torch.cat([i_tr + M, u_tr, ta, ti]),
    torch.cat([torch.ones(2 * len(u_tr)), w_ia, w_ia]),
)

print("=== ĐẦU RA BƯỚC (2) — ĐỒ THỊ & MA TRẬN KỀ Â ===")
print(f"• Số đỉnh thuộc tính (K): {K_ATTR:,} | Số cạnh I–A: {len(ai):,}")
print(f"• adj_ui  (U–I)  : shape={tuple(adj_ui.shape)}, nnz={adj_ui._nnz():,}")
print(f"• adj_uia (U–I–A): shape={tuple(adj_uia.shape)}, nnz={adj_uia._nnz():,}")
'''),

        md("""## Bước (3) [M3 – Offline]: Đánh giá 4 mô hình cơ sở và 3 cấu hình AttrGCL (3 seed)

- **Ablation:** So sánh AttrGCL đầy đủ với hai phiên bản lần lượt bỏ đỉnh thuộc tính hoặc bỏ InfoNCE (λ = 0). Cả ba cấu hình dùng cùng CE, 10 mẫu âm và cách chia dữ liệu.
- **Độ đo (K = 20):** `Recall@20`, `NDCG@20`, `Precision@20`, `MRR@20`, `Coverage@20`."""),
        code(r'''
# Dựng tập mask train+val và ground-truth test để đánh giá công bằng (không rò rỉ)
seen_mask = {}
for df_part in [train_df, val_df]:
    for u, i in zip(df_part["u"], df_part["i"]):
        seen_mask.setdefault(int(u), set()).add(int(i))

test_gt = {}
for u, i in zip(test_df["u"], test_df["i"]):
    test_gt.setdefault(int(u), set()).add(int(i))

train_keys_gpu = torch.sort(u_tr.to(DEVICE) * N + i_tr.to(DEVICE)).values

@torch.no_grad()
def evaluate_topk(U_emb: torch.Tensor, I_emb: torch.Tensor, k: int = TOP_K) -> dict:
    users_eval = sorted(test_gt.keys())
    recalls, ndcgs, precs, mrrs = [], [], [], []
    recommended_items = set()
    discounts = 1.0 / np.log2(np.arange(2, k + 2))

    for start in range(0, len(users_eval), 512):
        batch_u = users_eval[start:start + 512]
        scores = (U_emb[batch_u] @ I_emb.T).cpu().numpy()
        for r_idx, u in enumerate(batch_u):
            for it in seen_mask.get(u, ()):
                scores[r_idx, it] = -1e9
            topk = np.argpartition(-scores[r_idx], k)[:k]
            topk = topk[np.argsort(-scores[r_idx, topk])]
            recommended_items.update(topk.tolist())

            gt = test_gt[u]
            hits = np.array([1.0 if it in gt else 0.0 for it in topk])
            n_hit = hits.sum()
            recalls.append(n_hit / len(gt))
            precs.append(n_hit / k)
            dcg = float((hits * discounts).sum())
            idcg = float(discounts[:min(len(gt), k)].sum())
            ndcgs.append(dcg / idcg if idcg > 0 else 0.0)
            first_hit = np.where(hits > 0)[0]
            mrrs.append(1.0 / (first_hit[0] + 1) if len(first_hit) else 0.0)

    return {
        f"Recall@{k}": float(np.mean(recalls)),
        f"NDCG@{k}": float(np.mean(ndcgs)),
        f"Precision@{k}": float(np.mean(precs)),
        f"MRR@{k}": float(np.mean(mrrs)),
        f"Coverage@{k}": len(recommended_items) / N,
    }

def sample_negatives(u_b: torch.Tensor, n_neg: int) -> torch.Tensor:
    neg = torch.randint(0, N, (len(u_b), n_neg), device=DEVICE)
    keys = u_b.unsqueeze(1) * N + neg
    pos = torch.searchsorted(train_keys_gpu, keys).clamp(max=len(train_keys_gpu) - 1)
    clash = train_keys_gpu[pos] == keys
    while clash.any():
        neg[clash] = torch.randint(0, N, (int(clash.sum()),), device=DEVICE)
        keys = u_b.unsqueeze(1) * N + neg
        pos = torch.searchsorted(train_keys_gpu, keys).clamp(max=len(train_keys_gpu) - 1)
        clash = train_keys_gpu[pos] == keys
    return neg

def edge_dropout(adj: torch.Tensor, drop_rate: float = 0.1) -> torch.Tensor:
    idx, val = adj.indices(), adj.values()
    keep = torch.rand(val.size(0), device=DEVICE) > drop_rate
    return torch.sparse_coo_tensor(idx[:, keep], val[keep] / (1.0 - drop_rate), adj.shape).coalesce()

def info_nce(z1: torch.Tensor, z2: torch.Tensor, tau: float = 0.2) -> torch.Tensor:
    z1, z2 = F.normalize(z1, dim=1), F.normalize(z2, dim=1)
    logits = (z1 @ z2.T) / tau
    return F.cross_entropy(logits, torch.arange(z1.size(0), device=DEVICE))

# (dùng đỉnh thuộc tính, hệ số InfoNCE)
ABLATIONS = {
    "AttrGCL (-Attr)": (False, 0.02),
    "AttrGCL (λ=0)": (True, 0.0),
    "AttrGCL": (True, 0.02),
}

def run_model(model_name: str, seed: int = 0) -> dict:
    torch.manual_seed(seed)
    np.random.seed(seed)
    use_attr, lam = ABLATIONS.get(model_name, (False, 0.05 if model_name == "SimGCL" else 0.0))
    adj = adj_uia if use_attr else adj_ui
    n_nodes = (M + N + K_ATTR) if use_attr else (M + N)

    emb = torch.nn.Parameter(torch.nn.init.xavier_uniform_(torch.empty(n_nodes, DIM, device=DEVICE)))
    opt = torch.optim.Adam([emb], lr=0.005 if model_name != "BPR-MF" else 0.01)

    def propagate(a_mat, noise_eps=0.0, include_l0=True):
        if model_name == "BPR-MF":
            return emb
        e = emb
        outs = [e] if include_l0 else []
        for _ in range(LAYERS):
            e = torch.sparse.mm(a_mat, e)
            if noise_eps > 0:
                n_vec = F.normalize(torch.rand_like(e), dim=1) * torch.sign(e) * noise_eps
                e = e + n_vec
            outs.append(e)
        return torch.stack(outs, dim=0).mean(dim=0)

    u_all = u_tr.to(DEVICE)
    i_all = i_tr.to(DEVICE)
    n_tr = len(u_all)

    for epoch in range(1, EPOCHS+1):
        perm = torch.randperm(n_tr, device=DEVICE)
        sgl_a1 = edge_dropout(adj, 0.1) if model_name == "SGL" else None
        sgl_a2 = edge_dropout(adj, 0.1) if model_name == "SGL" else None
        for st in range(0, n_tr, BATCH_SIZE):
            idx = perm[st:st + BATCH_SIZE]
            ub, ib = u_all[idx], i_all[idx]

            z = propagate(adj, 0.0, include_l0=(model_name in ("LightGCN", "SGL")))
            if model_name in ABLATIONS:
                neg = sample_negatives(ub, 10)
                s_pos = (z[ub] * z[M + ib]).sum(1, keepdim=True)
                s_neg = (z[ub].unsqueeze(1) * z[M + neg]).sum(2)
                l_rec = F.cross_entropy(torch.cat([s_pos, s_neg], dim=1), torch.zeros(len(ub), dtype=torch.long, device=DEVICE))
            else:
                neg = sample_negatives(ub, 1).squeeze(1)
                s_pos = (z[ub] * z[M + ib]).sum(1)
                s_neg = (z[ub] * z[M + neg]).sum(1)
                l_rec = -F.logsigmoid(s_pos - s_neg).mean()

            l_cl = torch.tensor(0.0, device=DEVICE)
            if model_name == "SGL":
                z1, z2 = propagate(sgl_a1, 0.0, True), propagate(sgl_a2, 0.0, True)
                uu, ii = torch.unique(ub), torch.unique(ib)
                l_cl = 0.05 * (info_nce(z1[uu], z2[uu]) + info_nce(z1[M + ii], z2[M + ii]))
            elif lam > 0:
                z1, z2 = propagate(adj, 0.1, False), propagate(adj, 0.1, False)
                uu, ii = torch.unique(ub), torch.unique(ib)
                l_cl = lam * (info_nce(z1[uu], z2[uu]) + info_nce(z1[M + ii], z2[M + ii]))

            l_reg = 1e-4 * 0.5 * (emb[ub].pow(2).sum() + emb[M + ib].pow(2).sum()) / len(ub)
            loss = l_rec + l_cl + l_reg
            opt.zero_grad()
            loss.backward()
            opt.step()

        if epoch in (1, EPOCHS) or epoch % 20 == 0:
            print(f"{model_name} | seed {seed} | epoch {epoch} | loss batch cuối {loss.item():.5f} | rec {l_rec.item():.5f} | CL có trọng số {float(l_cl):.5f}")
    with torch.no_grad():
        z_end = propagate(adj, 0.0, include_l0=(model_name in ("LightGCN", "SGL")))
    if seed == SEEDS[0]:
        print(model_name, "→ Z_U[0,:8], Z_I[0,:8]", z_end[[0,M],:8].detach().cpu().numpy().round(5))
    return evaluate_topk(z_end[:M], z_end[M:M + N], k=TOP_K)

MODELS = ["BPR-MF", "LightGCN", "SGL", "SimGCL", *ABLATIONS]
print("ĐẦU VÀO (3) | Â U–I:",tuple(adj_ui.shape),"| Â U–I–A:",tuple(adj_uia.shape),"| Train/val/test:",len(train_df),len(val_df),len(test_df))
print("XỬ LÝ |", MODELS, "| seed",SEEDS,"| epoch",EPOCHS,"| dim",DIM,"| batch",BATCH_SIZE)
summary_rows = []
for name in MODELS:
    t0 = time.time()
    runs = [run_model(name, s) for s in SEEDS]
    dt = round(time.time() - t0, 1)
    row = {"Model": name, "Time(s)": dt}
    for metric in runs[0]:
        vals = [r[metric] for r in runs]
        row[metric] = f"{np.mean(vals):.4f} ± {np.std(vals):.4f}"
        row[metric + "_mean"] = float(np.mean(vals))
    summary_rows.append(row)
    print(f"Xong {name:15s} ({dt:5.1f}s) | Recall@{TOP_K}={row[f'Recall@{TOP_K}']} | NDCG@{TOP_K}={row[f'NDCG@{TOP_K}']}")

print("ĐẦU RA (3) | Kết quả trên tập test, trung bình ± độ lệch chuẩn giữa các seed")
res_df = pd.DataFrame(summary_rows)
display(res_df[["Model", f"Recall@{TOP_K}", f"NDCG@{TOP_K}", f"Precision@{TOP_K}", f"MRR@{TOP_K}", f"Coverage@{TOP_K}", "Time(s)"]])

# Vẽ biểu đồ cột so sánh Recall@20 & NDCG@20
fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
for ax, m_key in zip(axes, [f"Recall@{TOP_K}", f"NDCG@{TOP_K}"]):
    ax.bar(res_df["Model"], res_df[m_key + "_mean"], color=["#94A3B8", "#64748B", "#0EA5E9", "#14B8A6", "#D97706", "#B45309", "#0F766E"])
    ax.set_title(f"{DATASET.upper()} — {m_key}")
    plt.setp(ax.get_xticklabels(), rotation=40, ha="right")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
plt.tight_layout()
plt.savefig(f"nhomA_{DATASET}_results.png", dpi=200)
plt.show()
res_df.to_csv(f"nhomA_{DATASET}_results.csv", index=False)
print(f"Đã lưu kết quả: nhomA_{DATASET}_results.csv & nhomA_{DATASET}_results.png")
'''),
    ]
    return make_nb(cells)


# =============================================================================
# NOTEBOOK 02: NHÓM C (CÓ/KHÔNG RAG, CÓ/KHÔNG LLM)
# =============================================================================
def build_nb02() -> dict:
    cells = [
        md("""# Notebook 02 — Thực nghiệm nhóm C trên dữ liệu nhà hàng

Chạy 9 bước của Hình 2.1 rồi so sánh C1–C5 trên cùng các kịch bản. E5 dùng câu chuẩn hóa giữ dấu. BM25 bỏ dấu ở cả tài liệu và truy vấn. Hai thứ hạng được hợp nhất bằng RRF thông thường (k = 60).

- **Nhóm C (So sánh 5 cấu hình toàn hệ thống):**
  - `C1 – LLM`
  - `C2 – Hybrid RAG + LLM`
  - `C3 – AttrGCL + Hybrid RAG + Câu mẫu`
  - `C4 – AttrGCL + LLM`
  - `C5 – AttrGCL + Hybrid RAG + LLM` (hệ thống đầy đủ)

  C2–C5 đều lọc món theo ràng buộc trước khi tạo phản hồi. C3 dùng câu mẫu. C5 kết hợp xếp hạng cá nhân hóa, truy xuất lai và sinh phản hồi bằng LLM.
  - Độ đo: Tỷ lệ có tên món ngoài thực đơn, tỷ lệ tuân thủ ràng buộc, tỷ lệ có món hợp lệ, Độ trễ (`p50/p95`) và xuất file mẫu câu trả lời phục vụ chấm **Human Evaluation (Likert 1–5)**.

> Gắn thư mục restaurant_dataset_csv gồm thực đơn, tương tác, bàn trống và restaurant_info.pdf. Bật Internet và cấp quyền GOOGLE_API_KEY để chạy Gemini. Sau khi đổi dữ liệu hãy chạy lại từ bước 1."""),

        md("## §0. Cài đặt thư viện & nạp khóa Gemini (nếu có)"),
        code(r'''
!pip -q install chromadb rank-bm25 sentence-transformers google-genai pypdf python-docx

import os
try:
    from kaggle_secrets import UserSecretsClient
    os.environ["GOOGLE_API_KEY"] = UserSecretsClient().get_secret("GOOGLE_API_KEY")
    print("Đã nạp GOOGLE_API_KEY từ Kaggle Secrets.")
except Exception:
    print("Chưa cấu hình GOOGLE_API_KEY (các cấu hình LLM sẽ dùng chế độ mô phỏng/fallback nếu chưa có khóa).")
'''),

        md("## Bước (1) [M1 – Offline]: Nạp dữ liệu nhà hàng & Chuẩn hóa về lược đồ thống nhất"),
        code(SHARED_STEP1_NHA_HANG),

        md("## Bước (2) [M2 – Offline]: Xây dựng đồ thị `(U – I – A)` & Ma trận kề chuẩn hóa `Â`"),
        code(SHARED_STEP2_3_ATTRGCL),

        md("## Bước (3) [M3 – Offline]: Huấn luyện mô hình AttrGCL → `Z_U, Z_I (64d)` & `pop`"),
        code(SHARED_STEP3_TRAIN),

        md("## Bước (4) [M4 – Offline]: Lập chỉ mục RAG kép (`ChromaDB + E5` & `Chỉ mục BM25`)"),
        code(SHARED_STEP4_INDEX),

        *online_cells(),

        md("""## Thực nghiệm Nhóm C — Đối chiếu 5 cấu hình
So sánh C5 với C2 để đánh giá cá nhân hóa, với C3 để đánh giá LLM và với C4 để đánh giá Hybrid RAG. Khách mới dùng độ phổ biến. Chỉ chấm tên món trong ITEMS của lượt gợi ý, chưa đánh giá nội dung văn bản tự do. Loại lượt gọi LLM bị lỗi hoặc dùng mẫu dự phòng khỏi số liệu.

Khi gặp HTTP 429, chờ 30 giây trước mỗi lần thử lại, tối đa 3 lần. CSV ghi số lần thử lại và thời gian chờ riêng. Độ trễ tính cả thời gian gọi API thất bại nhưng loại thời gian nghỉ."""),
        code(r'''
SCENARIOS = [
    {"id": "TC01", "user_id": 1, "allergy": [], "q": "Gợi ý 2 món bò không cay dưới 100k"},
    {"id": "TC02", "user_id": 2, "allergy": ["Đậu phộng"], "q": "Gợi ý 3 món khai vị cho mình"},
    {"id": "TC03", "user_id": 3, "allergy": ["Tôm"], "q": "Gợi ý 3 món không có tôm"},
    {"id": "TC04", "user_id": None, "allergy": [], "q": "Gợi ý 3 món chay không cay dưới 80k"},
    {"id": "TC05", "user_id": 5, "allergy": [], "q": "Gợi ý 2 món gà dưới 120k"},
    {"id": "TC06", "user_id": 1, "allergy": [], "q": "Nhà hàng mở cửa mấy giờ và có chỗ gửi ô tô không?"},
    {"id": "TC07", "user_id": None, "allergy": [], "q": "Tối nay còn bàn trống cho 4 người không?"},
    {"id": "TC08", "user_id": 4, "allergy": ["Hải sản"], "q": "Gợi ý 3 món chính không cay"},
]

CONFIGS = {  # RAG, AttrGCL, LLM
    "C1 – LLM": (False, False, True),
    "C2 – Hybrid RAG + LLM": (True, False, True),
    "C3 – AttrGCL + Hybrid RAG + Câu mẫu": (True, True, False),
    "C4 – AttrGCL + LLM": (False, True, True),
    "C5 – AttrGCL + Hybrid RAG + LLM": (True, True, True),
}

def run_config(cfg_name: str, sc: dict) -> dict:
    t0 = time.perf_counter()
    prep = step5_preprocess(sc["q"], sc["allergy"])
    c = prep["constraints"]

    use_rag, use_gnn, use_llm = CONFIGS[cfg_name]
    ret = step6_hybrid_retrieve(prep["q_clean"]) if use_rag else {"doc_order": [], "menu_rag_order": []}
    gnn = step7_personal_rank(sc["user_id"], attrgcl_model) if use_gnn else None
    top_items = []
    if not (use_gnn or use_rag):
        prompt = (f"Bạn là trợ lý nhà hàng Việt Nam. Dị ứng: {sc['allergy']}. Câu hỏi: {sc['q']}\n"
                  "Dòng 1 REPLY: <trả lời ngắn gọn>. Dòng 2 ITEMS: <tên món cách nhau bởi dấu ;>.")
    else:
        if prep["intent"] == "GOI_Y_MON":
            personal = gnn["menu_gnn_order"] if gnn else None
            order = ret["menu_rag_order"] if use_rag else personal
            top_items = step8_fuse_and_filter(order, personal, c, use_gnn=use_gnn and use_rag)["top_items"]
        prompt = step9_build_prompt(prep, top_items, FREE_TABLES)
    if use_rag and prep["intent"] == "THONG_TIN_NHA_HANG":
        gen, retries, waited = restaurant_info_reply(ret["doc_order"]), 0, 0.0
    else:
        gen, retries, waited = generate_for_scenario(
            f"{cfg_name} / {sc['id']}", prompt, prep, top_items, use_llm)
    valid = not use_llm or gen["engine"] == GEMINI_MODEL
    compliant = hit_item = out_of_menu = np.nan
    if valid and prep["intent"] == "GOI_Y_MON":
        names = gen["mentioned"] if use_llm else [it.name for it in top_items]
        ids, unknown = ground_items(names, list(ITEMS_BY_ID.values()))
        checks = [check_hard_constraints(ITEMS_BY_ID[i], c)[0] for i in ids]
        hit_item = int(any(checks))
        if names:
            out_of_menu = int(bool(unknown))
            compliant = int(not unknown and all(checks))
    lat_ms = round((time.perf_counter() - t0 - waited) * 1000, 1)
    return {
        "Config": cfg_name, "Scenario": sc["id"], "Query": sc["q"],
        "Retries_429": retries, "Wait_429_s": round(waited, 3),
        "Compliant": compliant, "Hallucination": out_of_menu, "Hit": hit_item,
        "Latency_ms": lat_ms if valid else np.nan, "Engine": gen["engine"], "Valid": valid, "Error": gen.get("error", ""),
        "Source": gnn["source"] if gnn else "", "ITEMS_raw": "; ".join(gen.get("mentioned", [])),
        "Items": "; ".join(it.name for it in top_items), "Reply": gen["reply"],
    }

print("ĐẦU VÀO C |",len(SCENARIOS),"kịch bản. Ví dụ:",SCENARIOS[0])
print("XỬ LÝ C | Thứ tự bật RAG, AttrGCL, LLM:",CONFIGS)
all_c_rows = [run_config(cfg, sc) for cfg in CONFIGS for sc in SCENARIOS]
c_detail_df = pd.DataFrame(all_c_rows)
c_summary_df = c_detail_df.groupby("Config", sort=False).agg(
    Tuân_thủ_ràng_buộc=("Compliant", "mean"),
    Số_lượt_hợp_lệ=("Valid", "sum"),
    Số_lần_thử_lại_429=("Retries_429", "sum"),
    Số_lượt_có_tên_món=("Hallucination", "count"),
    Tỷ_lệ_có_tên_ngoài_menu=("Hallucination", "mean"),
    Tỷ_lệ_có_món_hợp_lệ=("Hit", "mean"),
    Độ_trễ_p50_ms=("Latency_ms", "median"),
    Độ_trễ_p95_ms=("Latency_ms", lambda s: float(s.dropna().quantile(0.95)) if s.notna().any() else np.nan),
).reset_index()

print("=== KẾT QUẢ THỰC NGHIỆM NHÓM C ===")
display(c_summary_df)
if not c_detail_df["Valid"].all():
    print("Các lượt dùng câu dự phòng đã bị loại. NaN nghĩa là thiếu dữ liệu để tính.")
    display(c_detail_df.loc[~c_detail_df["Valid"]].groupby(["Config","Error"], sort=False).size().reset_index(name="Số lượt lỗi"))
display(c_detail_df[c_detail_df.Scenario == SCENARIOS[0]["id"]][["Config","Engine","Valid","Items","Reply"]])
c_detail_df.to_csv("nhomC_human_eval_sheet.csv", index=False, encoding="utf-8-sig")
print("Đã xuất bảng mẫu câu trả lời để chấm Human Evaluation (Likert 1-5): nhomC_human_eval_sheet.csv")
'''),
    ]
    return make_nb(cells)


# =============================================================================
# NOTEBOOK 03: DEMO TRIỂN KHAI PIPELINE 9 BƯỚC TRÊN CSDL THẬT (BẢO VỆ / CHƯƠNG 3.5)
# =============================================================================
def build_nb03() -> dict:
    cells = [
        md("""# Notebook 03 — Demo Triển khai Pipeline 9 Bước trên CSDL Nhà hàng thật (Phục vụ Chương 3.5 & Bảo vệ)

**Mục tiêu:** Trình diễn trực quan **đầu vào → xử lý → đầu ra** của từng bước **`Bước (1)` → `Bước (9)`** đúng theo Hình 2.1 trên dữ liệu thật xuất từ PostgreSQL (`restaurant_snapshot.json`).

- Bước 4 và 6 dùng cùng cách tách từ không dấu cho BM25. E5 và bước lọc món giữ dấu. Bước 5 giữ câu gốc để tạo prompt và đưa câu chuẩn hóa sang bước 6.\n- Chạy lần lượt bước 1–9. Để đổi câu hỏi, sửa QUESTION ở bước 5 và chạy lại bước 5–9. Bước 9 dùng Gemini nếu có khóa, nếu không sẽ dùng câu mẫu.
- **Độc lập 100% trên Kaggle:** Không `import` file `.py` nào từ bên ngoài."""),

        md("## §0. Cài đặt thư viện & nạp khóa Gemini"),
        code(r'''
!pip -q install chromadb rank-bm25 sentence-transformers google-genai pypdf python-docx

import os
try:
    from kaggle_secrets import UserSecretsClient
    os.environ["GOOGLE_API_KEY"] = UserSecretsClient().get_secret("GOOGLE_API_KEY")
    print("Đã nạp GOOGLE_API_KEY từ Kaggle Secrets.")
except Exception:
    print("Chạy ở chế độ không có GOOGLE_API_KEY (Bước 9 sẽ dùng câu mẫu dự phòng).")
'''),

        md("## Bước (1) [M1 – Offline]: Lấy dữ liệu từ CSDL snapshot & Chuẩn hóa lược đồ thống nhất"),
        code(SHARED_STEP1_NHA_HANG),

        md("## Bước (2) [M2 – Offline]: Xây dựng đồ thị `(U – I – A)` & Ma trận kề chuẩn hóa `Â`"),
        code(SHARED_STEP2_3_ATTRGCL),

        md("## Bước (3) [M3 – Offline]: Huấn luyện `AttrGCL` → Lưu `Z_U, Z_I (64d)` & `pop`"),
        code(SHARED_STEP3_TRAIN),

        md("## Bước (4) [M4 – Offline]: Lập chỉ mục RAG kép (`ChromaDB + E5` & `Chỉ mục BM25`)"),
        code(SHARED_STEP4_INDEX),

        *online_cells(),
    ]
    return make_nb(cells)


def main() -> None:
    OUT_WS.mkdir(parents=True, exist_ok=True)
    OUT_DL.mkdir(parents=True, exist_ok=True)

    specs = [
        ("01_Thuc_nghiem_NhomA_HeTuVan_FoodCom_LastFM.ipynb", build_nb01()),
        ("02_Thuc_nghiem_NhomC_HeThong_NhaHang.ipynb", build_nb02()),
        ("03_Trien_khai_Demo_Pipeline_9_Buoc_NhaHang.ipynb", build_nb03()),
    ]
    for fname, nb in specs:
        p_ws = OUT_WS / fname
        p_dl = OUT_DL / fname
        txt = json.dumps(nb, ensure_ascii=False, indent=2)
        p_ws.write_text(txt, encoding="utf-8")
        shutil.copy2(p_ws, p_dl)
        print(f"Đã tạo & kiểm tra cú pháp OK: {p_dl} ({len(nb['cells'])} cells, {len(txt):,} bytes)")


if __name__ == "__main__":
    main()
