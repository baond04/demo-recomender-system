"""Bước 2. Dựng đồ thị khách – món – thuộc tính và ma trận kề chuẩn hóa."""
import math
from collections import Counter
from dataclasses import dataclass

import torch

from service.attrgcl_ops import weighted_adjacency


@dataclass
class Graph:
    user_index: dict[int, int]
    item_index: dict[int, int]
    popularity: dict[int, float]
    seen: dict[int, set[int]]
    u: torch.Tensor | None = None
    i: torch.Tensor | None = None
    adj: torch.Tensor | None = None
    n_attributes: int = 0


MAX_DF_RATIO = 0.3  # thuộc tính có ở hơn 30% số món (ví dụ "Món chính") không phân biệt được món nên bỏ


def item_attributes(items: list[dict]) -> dict[int, list[str]]:
    """Thuộc tính của từng món: danh mục, thẻ, nguyên liệu. Tiền tố để "Bò" (thẻ) và "bò" (nguyên liệu) gộp làm một."""
    out = {}
    for it in items:
        names = [f"dm:{it.get('category') or ''}"] + [f"tt:{t.lower()}" for t in it.get("tags", [])]
        names += [f"tt:{g.lower()}" for g in it.get("ingredients", [])]  # nguyên liệu và thẻ cùng tiền tố: cùng một nút nếu trùng tên
        out[it["id"]] = sorted(set(names))
    return out


def build_graph(interactions: list[dict], items: list[dict], attr_w: float) -> Graph:
    # Đánh số đỉnh: M khách, N món, K thuộc tính.
    users = sorted({r["customerId"] for r in interactions})
    item_ids = sorted({r["itemId"] for r in interactions} | {it["id"] for it in items})
    user_index = {u: k for k, u in enumerate(users)}
    item_index = {i: k for k, i in enumerate(item_ids)}
    # Độ phổ biến = tổng trọng số (số phần đã bán + đánh giá tốt): dùng cho khách mới, không dùng làm trọng số cạnh.
    popularity, seen = {}, {}
    for r in interactions:
        popularity[r["itemId"]] = popularity.get(r["itemId"], 0) + r["weight"]
        seen.setdefault(r["customerId"], set()).add(r["itemId"])
    if len(users) < 2 or len(item_ids) < 2:
        return Graph(user_index, item_index, popularity, seen)
    m, n = len(users), len(item_ids)
    u = torch.tensor([user_index[r["customerId"]] for r in interactions])
    i = torch.tensor([item_index[r["itemId"]] for r in interactions])

    # Nút thuộc tính, trọng số idf = ln(N / df): thuộc tính hiếm phân biệt món tốt hơn thuộc tính phổ biến.
    attrs = item_attributes(items)
    df = Counter(a for lst in attrs.values() for a in lst)
    vocab = sorted(a for a, c in df.items() if 2 <= c <= MAX_DF_RATIO * n)  # thuộc tính chỉ ở 1 món không nối được hai món
    a_index = {a: k for k, a in enumerate(vocab)}
    ai, an, aw = [], [], []
    for item_id, lst in attrs.items():
        for a in lst:
            if a in a_index:
                ai.append(item_index[item_id])
                an.append(a_index[a])
                aw.append(math.log(n / df[a]))
    k = len(vocab)

    # Ma trận kề chuẩn hóa D^(-1/2) W D^(-1/2) của đồ thị vô hướng (khách–món trọng số 1, món–thuộc tính idf·attr_w).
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

    return Graph(user_index, item_index, popularity, seen, u, i, adj, k)
