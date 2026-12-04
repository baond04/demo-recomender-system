"""Bước (1) trên Hình 2.1: MÔ HÌNH AttrGCL -> TOP-N MÓN CÁ NHÂN HÓA (khối M1–M3; rank() dùng ở bước 5).

Mô hình gợi ý đề xuất AttrGCL (họ GNN+GCL) trên đồ thị khách–món–thuộc tính.

AttrGCL xây trên SimGCL (lan truyền trên đồ thị, nhiễu vào vector, InfoNCE) với hai mở rộng của đồ án: (1) đồ thị có thêm
nút thuộc tính món (loại món, thẻ, nguyên liệu) = phần "ngữ cảnh" của món; (2) hàm mất mát cross-entropy với nhiều mẫu âm.
Đây là lớp AttrGCL trong crs/models.py, viết gọn cho đồ thị nhỏ của một nhà hàng: huấn luyện cả đồ thị mỗi bước
(không chia batch), chạy trên CPU. Mẫu âm, điều chuẩn và readout giống thực nghiệm (crs/train.py).

Đầu vào  (POST /admin/retrain từ Spring Boot):
  interactions: [{customerId, itemId, weight}] lấy từ view v_interactions (món đã thanh toán + đánh giá từ 4 sao).
  items:        [{id, category, tags, ingredients}] thực đơn hiện tại (tùy chọn; không có thì đồ thị chỉ khách–món).
Đầu ra:
  vector z_u cho mỗi khách, z_i cho mỗi món; rank() trả thứ tự món cho một khách.

Tham số mặc định = cấu hình chọn trên tập validation của bộ ViRestaurant (results/vi_restaurant_rec.json):
  λ (cl_weight) = 0,02; ε = 0,1; τ = 0,2; trọng số cạnh thuộc tính attr_w = 0,5; 10 mẫu âm; d = 64; L = 3 tầng.
"""
from __future__ import annotations

import math
from collections import Counter

import numpy as np
import torch

from crs.models import info_nce, simgcl_noise, weighted_adjacency
from types import SimpleNamespace

from crs.train import rec_loss, sample_negatives

MAX_DF_RATIO = 0.3  # thuộc tính có ở hơn 30% số món (ví dụ "Món chính") không phân biệt được món nên bỏ


def item_attributes(items: list[dict]) -> dict[int, list[str]]:
    """Thuộc tính của từng món: danh mục, thẻ, nguyên liệu. Tiền tố để "Bò" (thẻ) và "bò" (nguyên liệu) gộp làm một."""
    out = {}
    for it in items:
        names = [f"dm:{it.get('category') or ''}"] + [f"tt:{t.lower()}" for t in it.get("tags", [])]
        names += [f"tt:{g.lower()}" for g in it.get("ingredients", [])]  # nguyên liệu và thẻ cùng tiền tố: cùng một nút nếu trùng tên
        out[it["id"]] = sorted(set(names))
    return out


class Recommender:
    def __init__(self):
        self.user_index: dict[int, int] = {}
        self.item_index: dict[int, int] = {}
        self.U = self.I = None
        self.popularity: dict[int, float] = {}
        self.seen: dict[int, set[int]] = {}  # món mỗi khách đã gọi/đánh giá tốt: rank() đẩy món chưa thử lên trước
        self.meta: dict = {"trained": False}

    def fit(self, interactions: list[dict], items: list[dict] | None = None, dim: int = 64, layers: int = 3, epochs: int = 200,
            lam: float = 0.02, eps: float = 0.1, tau: float = 0.2, attr_w: float = 0.5, negatives: int = 10, seed: int = 0) -> dict:
        """Huấn luyện. Trả thống kê để BE và trang Trợ lý AI hiển thị."""
        torch.manual_seed(seed)
        items = items or []

        # Bước 1. Đánh số đỉnh: M khách, N món (gồm cả món chưa ai gọi nếu BE gửi thực đơn), K thuộc tính.
        users = sorted({r["customerId"] for r in interactions})
        item_ids = sorted({r["itemId"] for r in interactions} | {it["id"] for it in items})
        self.user_index = {u: k for k, u in enumerate(users)}
        self.item_index = {i: k for k, i in enumerate(item_ids)}
        # Độ phổ biến = tổng trọng số (số phần đã bán + đánh giá tốt): dùng cho khách mới, không dùng làm trọng số cạnh.
        self.popularity, self.seen = {}, {}
        for r in interactions:
            self.popularity[r["itemId"]] = self.popularity.get(r["itemId"], 0) + r["weight"]
            self.seen.setdefault(r["customerId"], set()).add(r["itemId"])
        if len(users) < 2 or len(item_ids) < 2:
            self.U = self.I = None
            self.meta = {"trained": False, "reason": "chưa đủ tương tác", "n_interactions": len(interactions)}
            return self.meta
        m, n = len(users), len(item_ids)
        u = torch.tensor([self.user_index[r["customerId"]] for r in interactions])
        i = torch.tensor([self.item_index[r["itemId"]] for r in interactions])

        # Bước 2. Nút thuộc tính, trọng số idf = ln(N / df): thuộc tính hiếm phân biệt món tốt hơn thuộc tính phổ biến.
        attrs = item_attributes(items)
        df = Counter(a for lst in attrs.values() for a in lst)
        vocab = sorted(a for a, c in df.items() if 2 <= c <= MAX_DF_RATIO * n)  # thuộc tính chỉ ở 1 món không nối được hai món
        a_index = {a: k for k, a in enumerate(vocab)}
        ai, an, aw = [], [], []
        for item_id, lst in attrs.items():
            for a in lst:
                if a in a_index:
                    ai.append(self.item_index[item_id])
                    an.append(a_index[a])
                    aw.append(math.log(n / df[a]))
        k = len(vocab)

        # Bước 3. Ma trận kề chuẩn hóa D^(-1/2) W D^(-1/2) của đồ thị vô hướng (khách–món trọng số 1, món–thuộc tính idf·attr_w).
        rows = [u, i + m]
        cols = [i + m, u]
        vals = [torch.ones(2 * len(u))]
        if k:
            ti, ta = torch.tensor(ai) + m, torch.tensor(an) + m + n
            w = torch.tensor(aw, dtype=torch.float32) * attr_w
            rows += [ti, ta]
            cols += [ta, ti]
            vals += [w, w]
        adj = weighted_adjacency(m + n + k, torch.cat(rows), torch.cat(cols), torch.cat(vals))

        # Bước 4. Vector khởi tạo ngẫu nhiên cho mọi đỉnh (khách, món, thuộc tính).
        emb = torch.nn.Parameter(torch.nn.init.xavier_uniform_(torch.empty(m + n + k, dim)))
        opt = torch.optim.Adam([emb], lr=0.01)

        def propagate(noise: float) -> torch.Tensor:
            """LightGCN: mỗi tầng lấy trung bình có trọng số các đỉnh kề (e = Â e). SimGCL: cộng nhiễu ε·normalize(rand)·sign(e)
            sau mỗi tầng khi tạo góc nhìn tương phản. Biểu diễn cuối = trung bình các tầng 1..L (SimGCL bỏ tầng 0)."""
            e, out = emb, []
            for _ in range(layers):
                e = adj @ e
                if noise:
                    e = e + simgcl_noise(e, noise)
                out.append(e)
            return torch.stack(out).mean(0)

        # Bước 5. Huấn luyện: L = L_rec (cross-entropy, 1 món đã gọi so với `negatives` món khách chưa gọi)
        #                         + λ · InfoNCE(hai góc nhìn có nhiễu, trên khách và trên món) + β · L_reg (vector của các khách, món trong lượt).
        # Mẫu âm: món khách CHƯA gọi (loại món đã gọi bằng tìm nhị phân trên khóa khách·N + món), giống crs/train.py
        seen = SimpleNamespace(n_items=n, device=torch.device("cpu"), train_keys=torch.sort(u * n + i).values)
        for _ in range(epochs):
            z = propagate(0)
            neg = sample_negatives(u, negatives, seen)
            s_pos = (z[u] * z[m + i]).sum(1)                      # điểm món khách đã gọi
            s_neg = (z[u].unsqueeze(1) * z[m + neg]).sum(2)       # điểm các món lấy ngẫu nhiên
            z1, z2 = propagate(eps), propagate(eps)               # hai góc nhìn, nhiễu rút độc lập
            loss = (rec_loss(s_pos, s_neg)
                    + lam * (info_nce(z1[:m], z2[:m], tau) + info_nce(z1[m:m + n], z2[m:m + n], tau))
                    + 1e-4 * 0.5 * (emb[u].pow(2).sum() + emb[m + i].pow(2).sum() + emb[m + neg].pow(2).sum()) / len(u))
            opt.zero_grad()
            loss.backward()
            opt.step()

        # Bước 6. Vector cuối (không nhiễu) để chấm điểm: s(u, i) = z_u · z_i.
        with torch.no_grad():
            z = propagate(0)
        self.U, self.I = z[:m].numpy(), z[m:m + n].numpy()
        self.meta = {"trained": True, "model": "AttrGCL: SimGCL + nút thuộc tính món + cross-entropy nhiều mẫu âm", "n_users": m, "n_items": n,
                     "n_attributes": k, "n_interactions": len(interactions), "epochs": epochs, "dim": dim, "layers": layers,
                     "lambda": lam, "negatives": negatives, "final_loss": float(loss)}
        return self.meta

    def rank(self, customer_id: int | None, context_items: list[int], candidates: list[int], exclude: set[int]) -> tuple[list[int], str]:
        """Thứ tự món cho một khách (Thuật toán 2.4 của báo cáo):
        - khách đã có vector  -> xếp theo z_u · z_i ("gnn"), món khách CHƯA thử đứng trước món đã gọi (để giới thiệu món mới;
          món quen vẫn có thể lên đầu danh sách cuối nhờ thứ tự liên quan câu hỏi khi trộn RRF ở M7);
        - khách mới nhưng đã nhắc món trong hội thoại -> dùng trung bình vector các món đó làm sở thích tạm ("context");
        - còn lại -> theo độ phổ biến ("popularity")."""
        pool = [c for c in candidates if c not in exclude]
        if self.U is not None and customer_id in self.user_index:
            q, how = self.U[self.user_index[customer_id]], "gnn"
        else:
            ctx = [self.I[self.item_index[c]] for c in context_items if self.I is not None and c in self.item_index]
            q, how = (np.mean(ctx, axis=0), "context") if ctx else (None, "popularity")
        if q is None:
            return sorted(pool, key=lambda c: -self.popularity.get(c, 0)), how
        score = lambda c: float(self.I[self.item_index[c]] @ q) if c in self.item_index else -1e9
        tried = self.seen.get(customer_id, set()) if how == "gnn" else set()
        return sorted(pool, key=lambda c: (c in tried, -score(c), -self.popularity.get(c, 0))), how
