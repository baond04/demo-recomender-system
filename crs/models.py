"""Popularity, BPR-MF, LightGCN, SGL, SimGCL, XSimGCL, LightGCL và mô hình đề xuất AttrGCL.

Ký hiệu: E0 là ma trận nhúng ban đầu, A_norm = D^(-1/2) A D^(-1/2) tiền tính sẵn dạng thưa trên GPU.
"""
from __future__ import annotations

import warnings

import torch
import torch.nn as nn
import torch.nn.functional as F

warnings.filterwarnings("ignore", message="Sparse CSR tensor support is in beta")


def normalized_adjacency(u: torch.Tensor, i: torch.Tensor, n_users: int, n_items: int) -> torch.Tensor:
    """A_norm của đồ thị hai phía, kích thước (M+N)x(M+N); đỉnh bậc 0 không có cạnh nên không chia cho 0."""
    n = n_users + n_items
    rows = torch.cat([u, i + n_users])
    cols = torch.cat([i + n_users, u])
    degree = torch.bincount(rows, minlength=n).float()
    values = degree[rows].pow(-0.5) * degree[cols].pow(-0.5)
    # CSR nhanh hơn COO khi nhân với ma trận dày trên GPU (đo được ở tests/bench_sparse.py)
    return torch.sparse_coo_tensor(torch.stack([rows, cols]), values, (n, n)).coalesce().to_sparse_csr()


def simgcl_noise(e: torch.Tensor, eps: float) -> torch.Tensor:
    """Delta = eps * normalize(rand) * sign(e): cùng góc phần tư với e, chuẩn L2 đúng bằng eps.

    Ví dụ e = [0,5; -0,7], eps = 0,1, rand = [0,3; 0,4] -> normalize = [0,6; 0,8] -> nhân dấu của e = [0,6; -0,8]
    -> Delta = [0,06; -0,08] (độ dài 0,1): vector chỉ lệch một góc nhỏ, không đổi hướng.
    """
    return eps * F.normalize(torch.rand_like(e), dim=-1) * torch.sign(e)


def info_nce(z1: torch.Tensor, z2: torch.Tensor, tau: float) -> torch.Tensor:
    """InfoNCE. z1, z2: hai góc nhìn (B, d) của cùng B đỉnh. Ma trận B x B cosine / tau; hàng k: cặp dương là (k, k) trên
    đường chéo, B - 1 phần tử còn lại là cặp âm. Cross-entropy ép mỗi đỉnh "nhận ra chính mình" giữa các đỉnh khác,
    nên biểu diễn được trải đều, không dồn về một hướng."""
    logits = F.normalize(z1, dim=1) @ F.normalize(z2, dim=1).T / tau
    return F.cross_entropy(logits, torch.arange(len(z1), device=z1.device))


class Popularity(nn.Module):
    """Chấm điểm mọi user như nhau theo bậc của Item trong tập train; không có tham số học."""
    trainable = False

    def __init__(self, ds, **_):
        super().__init__()
        self.register_buffer("score", ds.item_degree.float())

    def encode(self):
        return torch.ones(1, 1, device=self.score.device), self.score.unsqueeze(1)


class BPRMF(nn.Module):
    """Phân rã ma trận: không lan truyền trên đồ thị."""
    trainable = True

    def __init__(self, ds, dim=64, **_):
        super().__init__()
        self.ds = ds
        self.user = nn.Embedding(ds.n_users, dim)
        self.item = nn.Embedding(ds.n_items, dim)
        nn.init.xavier_uniform_(self.user.weight)
        nn.init.xavier_uniform_(self.item.weight)

    def on_epoch_start(self):
        pass

    def encode(self):
        return self.user.weight, self.item.weight

    def cl_loss(self, users, items):
        return torch.zeros((), device=self.user.weight.device)


class LightGCN(BPRMF):
    """E^(l+1) = A_norm E^(l); readout là trung bình các tầng 0..L với trọng số đều (He et al., 2020)."""

    def __init__(self, ds, dim=64, n_layers=3, **_):
        super().__init__(ds, dim)
        self.n_layers = n_layers
        self.register_buffer("adj", normalized_adjacency(ds.train_u, ds.train_i, ds.n_users, ds.n_items), persistent=False)

    def layers(self, adj=None, eps: float = 0.0) -> list[torch.Tensor]:
        """Vector của mọi đỉnh ở các tầng 0..L. Mỗi tầng: e_u = sum_i e_i / sqrt(bậc u * bậc i) (nhân với A_norm).
        Ví dụ An gọi Phở (bậc 2) và Gỏi (bậc 1), An bậc 2: e_An = 0,5 * e_Phở + 0,707 * e_Gỏi.
        eps > 0 (SimGCL): cộng nhiễu sau mỗi tầng để tạo góc nhìn tương phản."""
        adj = self.adj if adj is None else adj
        e = torch.cat([self.user.weight, self.item.weight])
        out = [e]
        for _ in range(self.n_layers):
            e = adj @ e  # lan truyền một bước: lấy trung bình có trọng số các đỉnh kề
            if eps > 0:
                e = e + simgcl_noise(e, eps)
            out.append(e)
        return out

    def split(self, e: torch.Tensor):
        return e[: self.ds.n_users], e[self.ds.n_users :]

    def readout(self, layers: list[torch.Tensor]) -> torch.Tensor:
        return torch.stack(layers).mean(0)

    def encode(self):
        return self.split(self.readout(self.layers()))


class SGL(LightGCN):
    """Hai góc nhìn bằng Edge Dropout, rút lại mỗi epoch (Wu et al., 2021)."""

    def __init__(self, ds, dim=64, n_layers=3, tau=0.2, edge_drop=0.1, **_):
        super().__init__(ds, dim, n_layers)
        self.tau, self.edge_drop = tau, edge_drop
        self.view1 = self.view2 = None

    def _subgraph(self):
        keep = torch.rand(len(self.ds.train_u), device=self.ds.device) >= self.edge_drop
        return normalized_adjacency(self.ds.train_u[keep], self.ds.train_i[keep], self.ds.n_users, self.ds.n_items)

    def on_epoch_start(self):
        self.view1, self.view2 = self._subgraph(), self._subgraph()

    def cl_loss(self, users, items):
        u1, i1 = self.split(self.readout(self.layers(self.view1)))
        u2, i2 = self.split(self.readout(self.layers(self.view2)))
        return info_nce(u1[users], u2[users], self.tau) + info_nce(i1[items], i2[items], self.tau)


class SimGCL(LightGCN):
    """Góc nhìn tạo bằng nhiễu ở mỗi tầng, không đổi đồ thị (Yu et al., 2022).

    Khác LightGCN: biểu diễn cuối bỏ tầng 0, lấy trung bình các tầng 1..L cho cả nhánh gợi ý lẫn nhánh tương phản.
    """

    def __init__(self, ds, dim=64, n_layers=3, tau=0.2, eps=0.1, **_):
        super().__init__(ds, dim, n_layers)
        self.tau, self.eps = tau, eps

    def readout(self, layers):
        return torch.stack(layers[1:]).mean(0)

    def cl_loss(self, users, items):
        u1, i1 = self.split(self.readout(self.layers(eps=self.eps)))
        u2, i2 = self.split(self.readout(self.layers(eps=self.eps)))
        return info_nce(u1[users], u2[users], self.tau) + info_nce(i1[items], i2[items], self.tau)


class XSimGCL(SimGCL):
    """Tương phản xuyên tầng (Yu et al., TKDE 2023): một lượt lan truyền có nhiễu dùng cho cả gợi ý lẫn tương phản.

    Góc nhìn 1 là biểu diễn cuối (trung bình tầng 1..L), góc nhìn 2 là tầng l* (mặc định 1) của cùng lượt lan truyền.
    Lúc đánh giá (model.eval()) không thêm nhiễu.
    """

    def __init__(self, ds, dim=64, n_layers=3, tau=0.2, eps=0.1, l_star=1, **_):
        super().__init__(ds, dim, n_layers, tau, eps)
        self.l_star = l_star
        self._views = None

    def encode(self):
        if not self.training:
            return super().encode()
        layers = self.layers(eps=self.eps)
        self._views = (self.readout(layers), layers[self.l_star])
        return self.split(self._views[0])

    def cl_loss(self, users, items):
        (u1, i1), (u2, i2) = self.split(self._views[0]), self.split(self._views[1])
        return info_nce(u1[users], u2[users], self.tau) + info_nce(i1[items], i2[items], self.tau)


class LightGCL(LightGCN):
    """Góc nhìn toàn cục từ SVD hạng thấp (Cai et al., ICLR 2023).

    R_norm = D_u^(-1/2) R D_i^(-1/2) ~ U_q S_q V_q^T. Ở mỗi tầng l, góc nhìn toàn cục của user là
    G_u^(l) = U_q S_q V_q^T E_i^(l-1) (của Item tương tự), so với góc nhìn cục bộ E^(l) bằng InfoNCE.
    Bản này bỏ edge dropout trên góc nhìn cục bộ của bài gốc để cùng đồ thị với các mô hình khác.
    """

    def __init__(self, ds, dim=64, n_layers=3, tau=0.2, svd_q=5, **_):
        super().__init__(ds, dim, n_layers)
        self.tau = tau
        degree = torch.bincount(torch.cat([ds.train_u, ds.train_i + ds.n_users]), minlength=ds.n_users + ds.n_items).float()
        vals = degree[ds.train_u].pow(-0.5) * degree[ds.train_i + ds.n_users].pow(-0.5)
        r = torch.sparse_coo_tensor(torch.stack([ds.train_u, ds.train_i]), vals, (ds.n_users, ds.n_items)).coalesce()
        u, s, v = torch.svd_lowrank(r, q=svd_q, niter=4)
        self.register_buffer("us", u * s, persistent=False)   # U_q S_q, (M, q)
        self.register_buffer("vs", v * s, persistent=False)   # V_q S_q, (N, q)
        self.register_buffer("u_", u, persistent=False)
        self.register_buffer("v_", v, persistent=False)

    def cl_loss(self, users, items):
        layers = self.layers()
        loss = torch.zeros((), device=self.us.device)
        for prev, cur in zip(layers[:-1], layers[1:]):
            eu, ei = self.split(prev)
            gu = self.us @ (self.v_.T @ ei)   # U S V^T E_i
            gi = self.vs @ (self.u_.T @ eu)   # V S U^T E_u
            zu, zi = self.split(cur)
            loss = loss + info_nce(gu[users], zu[users], self.tau) + info_nce(gi[items], zi[items], self.tau)
        return loss


def weighted_adjacency(n: int, rows: torch.Tensor, cols: torch.Tensor, w: torch.Tensor) -> torch.Tensor:
    """D^(-1/2) W D^(-1/2) cho đồ thị vô hướng có trọng số; (rows, cols, w) đã chứa cả hai chiều."""
    degree = torch.zeros(n, device=w.device).scatter_add_(0, rows, w)
    values = w * degree[rows].clamp(min=1e-12).pow(-0.5) * degree[cols].clamp(min=1e-12).pow(-0.5)
    return torch.sparse_coo_tensor(torch.stack([rows, cols]), values, (n, n)).coalesce().to_sparse_csr()


class AttrGCL(SimGCL):
    """Mô hình đề xuất AttrGCL (Attribute-aware Graph Contrastive Learning): SimGCL trên đồ thị User–Item–Thuộc tính
    (nguyên liệu, loại món, thẻ). Biến thể graph="attr+sim" thêm cạnh Item–Item tương đồng khẩu vị (không được chọn trên val).

    Node: M user, N Item, K thuộc tính. Cạnh: User–Item (trọng số 1), Item–thuộc tính (idf * attr_w),
    Item–Item (cosine của embedding văn bản * sim_w). Nhiễu và InfoNCE giữ nguyên như SimGCL, chỉ tính InfoNCE trên User và Item.
    """

    def __init__(self, ds, dim=64, n_layers=3, tau=0.2, eps=0.1, graph="attr", attr_w=1.0, sim_w=1.0, **_):
        super().__init__(ds, dim, n_layers, tau, eps)
        g = ds.graph
        dev = ds.device
        self.n_attr = g["n_attr"]
        self.attr = nn.Embedding(self.n_attr, dim)
        nn.init.xavier_uniform_(self.attr.weight)
        m, n = ds.n_users, ds.n_items
        rows = [ds.train_u, ds.train_i + m]
        cols = [ds.train_i + m, ds.train_u]
        vals = [torch.ones(2 * len(ds.train_u), device=dev)]
        if graph in ("attr", "attr+sim"):
            ai, an, aw = g["attr_item"] + m, g["attr_node"] + m + n, g["attr_weight"] * attr_w
            rows += [ai, an]
            cols += [an, ai]
            vals += [aw, aw]
        if graph in ("sim", "attr+sim"):
            si, sj, sw = g["sim_i"] + m, g["sim_j"] + m, g["sim_w"] * sim_w
            rows += [si, sj]
            cols += [sj, si]
            vals += [sw, sw]
        adj = weighted_adjacency(m + n + self.n_attr, torch.cat(rows), torch.cat(cols), torch.cat(vals))
        self.register_buffer("adj", adj, persistent=False)

    def layers(self, adj=None, eps: float = 0.0):
        adj = self.adj if adj is None else adj
        e = torch.cat([self.user.weight, self.item.weight, self.attr.weight])
        out = [e]
        for _ in range(self.n_layers):
            e = adj @ e
            if eps > 0:
                e = e + simgcl_noise(e, eps)
            out.append(e)
        return out

    def split(self, e: torch.Tensor):
        m, n = self.ds.n_users, self.ds.n_items
        return e[:m], e[m : m + n]


MODELS = {"Popularity": Popularity, "BPR-MF": BPRMF, "LightGCN": LightGCN, "SGL": SGL, "SimGCL": SimGCL,
          "XSimGCL": XSimGCL, "LightGCL": LightGCL, "AttrGCL": AttrGCL}
