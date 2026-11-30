"""Metric Top-K: đánh giá theo chunk user, luôn loại Item đã thấy khi chấm điểm."""
from __future__ import annotations

import torch


def rows_to_mask(csr, users: torch.Tensor, n_items: int) -> torch.Tensor:
    """Tạo ma trận bool (len(users), n_items) từ CSR mà không dùng vòng lặp Python theo user."""
    ptr, idx = csr
    starts, ends = ptr[users], ptr[users + 1]
    lengths = ends - starts
    mask = torch.zeros(len(users), n_items, dtype=torch.bool, device=users.device)
    total = int(lengths.sum())
    if total == 0:
        return mask
    rows = torch.repeat_interleave(torch.arange(len(users), device=users.device), lengths)
    offset = torch.arange(total, device=users.device) - torch.repeat_interleave(
        torch.cumsum(lengths, 0) - lengths, lengths
    )
    mask[rows, idx[torch.repeat_interleave(starts, lengths) + offset]] = True
    return mask


def ranking_metrics(hits: torch.Tensor, n_rel: torch.Tensor, k: int) -> dict[str, torch.Tensor]:
    """hits: (B, >=k), bool theo thứ tự xếp hạng. n_rel: số Item đúng của từng user. Trả về giá trị theo user."""
    h = hits[:, :k].float()
    pos = torch.arange(1, k + 1, device=h.device, dtype=torch.float32)
    discount = 1.0 / torch.log2(pos + 1)
    idcg_table = torch.cat([torch.zeros(1, device=h.device), torch.cumsum(discount, 0)])
    idcg = idcg_table[n_rel.clamp(max=k)]
    first = (h * (1.0 / pos)).max(dim=1).values   # 1/rank của Item đúng đầu tiên, 0 nếu không có
    n_hit = h.sum(1)
    return {
        "precision": n_hit / k,
        "recall": n_hit / n_rel.float(),
        "ndcg": (h * discount).sum(1) / idcg,
        "mrr": first,
        "hit": (n_hit > 0).float(),
    }


@torch.no_grad()
def evaluate(user_emb, item_emb, ds, split: str = "val", ks=(5, 10, 20), chunk: int = 1024, per_user: bool = False) -> dict:
    """split='val': loại train. split='test': loại train+val (Item ở val không còn là Item mới)."""
    device = ds.device
    target = getattr(ds, split)
    masks = [ds.train] if split == "val" else [ds.train, ds.val]
    ptr = target[0]
    all_users = torch.nonzero(ptr[1:] > ptr[:-1]).squeeze(1)
    max_k = max(ks)
    user_emb, item_emb = user_emb.to(device), item_emb.to(device)
    item_t = item_emb.T
    shared_user = user_emb.shape[0] == 1      # Popularity: cùng điểm cho mọi user
    sums = {k: {m: 0.0 for m in ("precision", "recall", "ndcg", "mrr", "hit")} for k in ks}
    novelty = {k: 0.0 for k in ks}
    diversity = {k: 0.0 for k in ks}
    seen = {k: torch.zeros(ds.n_items, dtype=torch.bool, device=device) for k in ks}
    info = -torch.log2(ds.item_degree.float().clamp(min=1) / ds.n_users)
    per = {"ndcg": [], "recall": [], "top": []}
    for b in range(0, len(all_users), chunk):
        users = all_users[b : b + chunk]
        u = user_emb if shared_user else user_emb[users]
        scores = (u @ item_t).expand(len(users), -1).clone()
        for csr in masks:
            scores[rows_to_mask(csr, users, ds.n_items)] = -torch.inf
        top = torch.topk(scores, max_k, dim=1).indices
        truth = rows_to_mask(target, users, ds.n_items)
        hits = truth.gather(1, top)
        n_rel = truth.sum(1)
        for k in ks:
            for m, v in ranking_metrics(hits, n_rel, k).items():
                sums[k][m] += float(v.sum())
            topk = top[:, :k]
            seen[k][topk.flatten()] = True
            novelty[k] += float(info[topk].mean(1).sum())
            if ds.attrs is not None and k > 1:
                a = ds.attrs[topk]
                sim = a @ a.transpose(1, 2)
                offdiag = (sim.sum((1, 2)) - sim.diagonal(dim1=1, dim2=2).sum(1)) / (k * (k - 1))
                diversity[k] += float((1 - offdiag).sum())
        if per_user:
            r = ranking_metrics(hits, n_rel, max_k)
            per["ndcg"].append(r["ndcg"].cpu())
            per["recall"].append(r["recall"].cpu())
            per["top"].append(top.cpu())
    n = len(all_users)
    out = {}
    for k in ks:
        for m, v in sums[k].items():
            out[f"{m}@{k}"] = v / n
        out[f"coverage@{k}"] = float(seen[k].float().mean())
        out[f"novelty@{k}"] = novelty[k] / n
        out[f"diversity@{k}"] = diversity[k] / n
    if per_user:
        out["_users"] = all_users.cpu().numpy()
        out["_ndcg"] = torch.cat(per["ndcg"]).numpy()
        out["_recall"] = torch.cat(per["recall"]).numpy()
        out["_top"] = torch.cat(per["top"]).numpy()
    return out
