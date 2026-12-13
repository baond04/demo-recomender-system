"""Bước 3: MÔ HÌNH AttrGCL -> TOP-N MÓN CÁ NHÂN HÓA (khối M1–M3; rank() dùng ở bước 7).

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

from types import SimpleNamespace

import torch

from service.attrgcl_ops import info_nce, rec_loss, sample_negatives, simgcl_noise
from service.step02_graph import build_graph
from service.step07_personal_rank import personal_rank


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
        graph = build_graph(interactions, items or [], attr_w)
        self.user_index, self.item_index = graph.user_index, graph.item_index
        self.popularity, self.seen = graph.popularity, graph.seen
        if graph.adj is None:
            self.U = self.I = None
            self.meta = {"trained": False, "reason": "chưa đủ tương tác", "n_interactions": len(interactions)}
            return self.meta
        m, n, k = len(self.user_index), len(self.item_index), graph.n_attributes
        u, i, adj = graph.u, graph.i, graph.adj

        # Vector khởi tạo ngẫu nhiên cho mọi đỉnh (khách, món, thuộc tính).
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

        # Huấn luyện: L = L_rec (cross-entropy, 1 món đã gọi so với `negatives` món khách chưa gọi)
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

        # Vector cuối (không nhiễu) để chấm điểm: s(u, i) = z_u · z_i.
        with torch.no_grad():
            z = propagate(0)
        self.U, self.I = z[:m].numpy(), z[m:m + n].numpy()
        self.meta = {"trained": True, "model": "AttrGCL: SimGCL + nút thuộc tính món + cross-entropy nhiều mẫu âm", "n_users": m, "n_items": n,
                     "n_attributes": k, "n_interactions": len(interactions), "epochs": epochs, "dim": dim, "layers": layers,
                     "lambda": lam, "negatives": negatives, "final_loss": float(loss.detach())}
        return self.meta

    def rank(self, customer_id, context_items, candidates, exclude):
        return personal_rank(self, customer_id, context_items, candidates, exclude)
