"""C?c ph?p to?n AttrGCL d?ng trong AI service."""

from __future__ import annotations

import torch
import torch.nn.functional as F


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


def weighted_adjacency(n: int, rows: torch.Tensor, cols: torch.Tensor, w: torch.Tensor) -> torch.Tensor:
    """D^(-1/2) W D^(-1/2) cho đồ thị vô hướng có trọng số; (rows, cols, w) đã chứa cả hai chiều."""
    degree = torch.zeros(n, device=w.device).scatter_add_(0, rows, w)
    values = w * degree[rows].clamp(min=1e-12).pow(-0.5) * degree[cols].clamp(min=1e-12).pow(-0.5)
    return torch.sparse_coo_tensor(torch.stack([rows, cols]), values, (n, n)).coalesce().to_sparse_csr()


def sample_negatives(users: torch.Tensor, m: int, ds) -> torch.Tensor:
    """Lấy mẫu đều (B, M) trên GPU, loại Item đã train bằng tìm nhị phân trên khóa đã sắp xếp."""
    neg = torch.randint(0, ds.n_items, (len(users), m), device=ds.device)
    u = users.unsqueeze(1).expand_as(neg)
    for _ in range(10):
        keys = u * ds.n_items + neg
        pos = torch.searchsorted(ds.train_keys, keys).clamp(max=len(ds.train_keys) - 1)
        bad = ds.train_keys[pos] == keys
        if not bad.any():
            break
        neg[bad] = torch.randint(0, ds.n_items, (int(bad.sum()),), device=ds.device)
    return neg


def rec_loss(s_pos: torch.Tensor, s_neg: torch.Tensor) -> torch.Tensor:
    """s_pos: (B,), s_neg: (B, M). Cross-entropy với nhãn đúng ở cột 0."""
    logits = torch.cat([s_pos.unsqueeze(1), s_neg], dim=1)
    return F.cross_entropy(logits, torch.zeros(len(s_pos), dtype=torch.long, device=s_pos.device))
