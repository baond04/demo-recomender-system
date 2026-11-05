"""Kiểm tra công thức bằng ví dụ tính tay. Chạy: python tests/test_core.py"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
import torch

from pcrs.data import kcore, split_per_user
from pcrs.metrics import ranking_metrics, rows_to_mask
from pcrs.entities import Extractor, normalize
from pcrs.models import SimGCLGraph, info_nce, normalized_adjacency, simgcl_noise, weighted_adjacency
from pcrs.train import rec_loss


def close(a, b, tol=1e-5):
    return abs(float(a) - float(b)) < tol


def test_noise():
    e = torch.randn(1000, 64)
    d = simgcl_noise(e, 0.1)
    assert torch.allclose(d.norm(dim=1), torch.full((1000,), 0.1), atol=1e-5)
    assert ((d * e) >= 0).all(), "nhiễu phải cùng góc phần tư với embedding"


def test_adjacency():
    # u0-{i0,i1}, u1-{i1,i2}: phần tử (u0,i1) = 1/sqrt(2*2) = 0.5, (u0,i0) = 1/sqrt(2*1)
    u, i = torch.tensor([0, 0, 1, 1]), torch.tensor([0, 1, 1, 2])
    a = normalized_adjacency(u, i, 2, 3).to_dense()
    assert close(((normalized_adjacency(u, i, 2, 3) @ torch.ones(5, 1)) - a.sum(1, keepdim=True)).abs().max(), 0.0)
    assert close(a[0, 3], 0.5) and close(a[0, 2], 1 / math.sqrt(2)) and torch.allclose(a, a.T)


def test_bpr_equals_ce_one_negative():
    p, n = torch.tensor([2.0, -1.0, 0.3]), torch.tensor([[0.5], [1.0], [0.3]])
    bpr = -torch.log(torch.sigmoid(p - n.squeeze(1))).mean()
    assert close(rec_loss(p, n), bpr)


def test_infonce():
    z = torch.eye(2)
    t = 0.2
    want = -math.log(math.exp(1 / t) / (math.exp(1 / t) + 1))
    assert close(info_nce(z, z, t), want)
    assert close(info_nce(torch.ones(2, 2), torch.ones(2, 2), t), math.log(2))  # sụp đổ biểu diễn


def test_metrics():
    # Top-5 có Item đúng ở hạng 2 và 4, tổng 2 Item đúng
    hits = torch.tensor([[False, True, False, True, False]])
    r = ranking_metrics(hits, torch.tensor([2]), 5)
    assert close(r["precision"], 0.4) and close(r["recall"], 1.0) and close(r["mrr"], 0.5)
    dcg = 1 / math.log2(3) + 1 / math.log2(5)
    assert close(r["ndcg"], dcg / (1 + 1 / math.log2(3)))
    # Recall chia cho |R|, không phải min(|R|, K)
    r = ranking_metrics(torch.ones(1, 2, dtype=torch.bool), torch.tensor([10]), 2)
    assert close(r["recall"], 0.2) and close(r["ndcg"], 1.0)
    r = ranking_metrics(torch.zeros(1, 3, dtype=torch.bool), torch.tensor([2]), 3)
    assert close(r["mrr"], 0.0) and close(r["hit"], 0.0)


def test_mask():
    ptr = torch.tensor([0, 2, 2, 3])
    idx = torch.tensor([1, 3, 0])
    m = rows_to_mask((ptr, idx), torch.tensor([2, 0, 1]), 4)
    assert m.tolist() == [[True, False, False, False], [False, True, False, True], [False] * 4]


def test_split_and_kcore():
    u = np.repeat(np.arange(50), 20)
    s = split_per_user(u, seed=1)
    for x in range(50):
        assert np.bincount(s[u == x], minlength=3).tolist() == [16, 2, 2]
    assert (s == split_per_user(u, seed=1)).all()
    df = pd.DataFrame({"user_id": [0, 0, 1, 1, 2], "recipe_id": [0, 1, 0, 1, 0]})
    out, _ = kcore(df, 2)
    assert len(out) == 4


def test_weighted_adjacency():
    # u1 - i1 (1), i1 - a1 (w): bậc u1 = 1, i1 = 1 + w, a1 = w
    w = math.log(5)
    a = weighted_adjacency(3, torch.tensor([0, 1, 1, 2]), torch.tensor([1, 0, 2, 1]), torch.tensor([1.0, 1.0, w, w])).to_dense()
    assert close(a[0, 1], 1 / math.sqrt(1 + w))
    assert close(a[1, 2], w / math.sqrt((1 + w) * w))
    assert close(a[1, 0], a[0, 1]) and close(a[2, 1], a[1, 2])


def test_graph_model_shapes_and_attr_effect():
    from types import SimpleNamespace

    dev = torch.device("cpu")
    graph = {"n_attr": 2, "attr_item": torch.tensor([0, 1]), "attr_node": torch.tensor([0, 0]),
             "attr_weight": torch.tensor([1.0, 1.0]), "sim_i": torch.tensor([0]), "sim_j": torch.tensor([1]), "sim_w": torch.tensor([0.9])}
    ds = SimpleNamespace(n_users=2, n_items=3, train_u=torch.tensor([0, 1]), train_i=torch.tensor([0, 2]), device=dev, graph=graph)
    m = SimGCLGraph(ds, dim=8, n_layers=2, graph="attr+sim")
    U, I = m.encode()
    assert U.shape == (2, 8) and I.shape == (3, 8)
    # Item 0 và 1 chung nút thuộc tính 0 nên biểu diễn Item 1 (không có cạnh người dùng) vẫn nhận tín hiệu từ người dùng 0
    only_ui = SimGCLGraph(ds, dim=8, n_layers=2, graph="none")
    only_ui.load_state_dict({k: v for k, v in m.state_dict().items() if k in only_ui.state_dict()}, strict=False)
    _, I0 = only_ui.encode()
    assert not torch.allclose(I[1], I0[1])


def test_entities():
    ex = Extractor(["chicken", "saffron"], ["chicken salad for sandwiches"])
    out = ex("I made this spicy chicken salad for sandwiches at Christmas, ready in 30 minutes!")
    assert "chicken" in out["ingredient"] and "spicy" in out["taste"] and "christmas" in out["occasion"]
    assert out["time_minutes"] == [30] and out["dish"] == ["chicken salad for sandwiches"]
    assert normalize("<b>Hello</b>  WORLD!! http://x.y") == "hello world"


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("OK", name)
