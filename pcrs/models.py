"""Popularity, BPR-MF, LightGCN, SGL, SimGCL.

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
    """Delta = eps * normalize(rand) * sign(e): cùng góc phần tư với e, chuẩn L2 đúng bằng eps."""
    return eps * F.normalize(torch.rand_like(e), dim=-1) * torch.sign(e)


def info_nce(z1: torch.Tensor, z2: torch.Tensor, tau: float) -> torch.Tensor:
    """Mỗi hàng: cặp dương nằm trên đường chéo, các phần tử còn lại trong batch là cặp âm."""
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
        adj = self.adj if adj is None else adj
        e = torch.cat([self.user.weight, self.item.weight])
        out = [e]
        for _ in range(self.n_layers):
            e = adj @ e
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


def weighted_adjacency(n: int, rows: torch.Tensor, cols: torch.Tensor, w: torch.Tensor) -> torch.Tensor:
    """D^(-1/2) W D^(-1/2) cho đồ thị vô hướng có trọng số; (rows, cols, w) đã chứa cả hai chiều."""
    degree = torch.zeros(n, device=w.device).scatter_add_(0, rows, w)
    values = w * degree[rows].clamp(min=1e-12).pow(-0.5) * degree[cols].clamp(min=1e-12).pow(-0.5)
    return torch.sparse_coo_tensor(torch.stack([rows, cols]), values, (n, n)).coalesce().to_sparse_csr()


class SimGCLGraph(SimGCL):
    """SimGCL trên đồ thị User–Item–Thuộc tính (nguyên liệu, thẻ) và cạnh Item–Item tương đồng khẩu vị.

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
          "SimGCL-Graph": SimGCLGraph}
