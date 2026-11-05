"""Tiền xử lý Food.com: phản hồi ngầm -> k-core -> chia train/val/test theo từng user.

Chạy: python -m pcrs.data --k 10
"""
from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from scipy import sparse
from scipy.sparse.linalg import svds

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data_raw" / "foodcom_kaggle"   # Kaggle: shuyangli94/food-com-recipes-and-user-interactions (Majumder et al., 2019)
OUT_DIR = ROOT / "data_processed"
RESULTS_DIR = ROOT / "results"


def kcore(df: pd.DataFrame, k: int) -> tuple[pd.DataFrame, int]:
    """Lặp đến khi mọi user và mọi Item đều có ít nhất k tương tác."""
    rounds = 0
    while True:
        rounds += 1
        keep = (df.groupby("user_id")["recipe_id"].transform("size") >= k) & (
            df.groupby("recipe_id")["user_id"].transform("size") >= k
        )
        if keep.all():
            return df, rounds
        df = df[keep]


def split_per_user(u: np.ndarray, seed: int, val: float = 0.1, test: float = 0.1) -> np.ndarray:
    """Nhãn 0/1/2 (train/val/test) cho mỗi tương tác; mỗi user có ít nhất 1 val và 1 test."""
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(u))
    frame = pd.DataFrame({"u": u[order], "pos": order})
    rank = frame.groupby("u").cumcount().to_numpy()
    size = frame.groupby("u")["u"].transform("size").to_numpy()
    n_test = np.maximum(1, np.rint(size * test).astype(int))
    n_val = np.maximum(1, np.rint(size * val).astype(int))
    labels = np.zeros(len(u), dtype=np.int8)
    labels[frame["pos"].to_numpy()[rank < n_test]] = 2
    labels[frame["pos"].to_numpy()[(rank >= n_test) & (rank < n_test + n_val)]] = 1
    return labels


def build_attributes(item_ids: np.ndarray, min_df: int = 5, max_df_ratio: float = 0.3, knn: int = 10) -> dict:
    """Thuộc tính Item từ RAW_recipes.csv: nguyên liệu và thẻ (tag).

    Cạnh Item–thuộc tính có trọng số idf = ln(N / df), thuộc tính xuất hiện ở hơn max_df_ratio số Item bị bỏ vì không phân biệt.
    Cạnh Item–Item (tương đồng khẩu vị): top-knn láng giềng theo cosine của embedding MiniLM trên "tên + nguyên liệu".
    """
    import ast
    import collections

    rec = pd.read_csv(RAW_DIR / "RAW_recipes.csv", usecols=["id", "name", "tags", "ingredients", "minutes", "nutrition"])
    rec = rec.drop_duplicates("id").set_index("id").reindex(item_ids)
    found = int(rec["name"].notna().sum())
    n = len(item_ids)
    ings = [ast.literal_eval(x) if isinstance(x, str) else [] for x in rec["ingredients"]]
    tags = [ast.literal_eval(x) if isinstance(x, str) else [] for x in rec["tags"]]

    names, kinds, rows, cols, weights = [], [], [], [], []
    for kind, lists in (("ingredient", ings), ("tag", tags)):
        df = collections.Counter(a for lst in lists for a in set(lst))
        vocab = sorted(a for a, c in df.items() if min_df <= c <= max_df_ratio * n)
        index = {a: len(names) + j for j, a in enumerate(vocab)}
        names += vocab
        kinds += [kind] * len(vocab)
        for i, lst in enumerate(lists):
            for a in set(lst):
                if a in index:
                    rows.append(i)
                    cols.append(index[a])
                    weights.append(float(np.log(n / df[a])))

    text = [f"{nm}. ingredients: {', '.join(g)}" for nm, g in zip(rec["name"].fillna(""), ings)]
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", device="cuda" if torch.cuda.is_available() else "cpu")
    emb = model.encode(text, batch_size=256, normalize_embeddings=True, show_progress_bar=False).astype(np.float32)
    e = torch.as_tensor(emb, device=model.device)
    sim_i, sim_j, sim_w = [], [], []
    for s0 in range(0, n, 2048):
        sc = e[s0 : s0 + 2048] @ e.T
        sc[torch.arange(sc.shape[0]), torch.arange(s0, s0 + sc.shape[0])] = -1
        v, ix = sc.topk(knn, dim=1)
        sim_i.append(np.repeat(np.arange(s0, s0 + sc.shape[0]), knn))
        sim_j.append(ix.cpu().numpy().ravel())
        sim_w.append(v.cpu().numpy().ravel())
    return {
        "attr_names": np.array(names), "attr_kind": np.array(kinds),
        "attr_item": np.array(rows, dtype=np.int64), "attr_node": np.array(cols, dtype=np.int64),
        "attr_weight": np.array(weights, dtype=np.float32),
        "sim_i": np.concatenate(sim_i), "sim_j": np.concatenate(sim_j), "sim_w": np.concatenate(sim_w).astype(np.float32),
        "item_name": rec["name"].fillna("").to_numpy().astype(str), "item_text": np.array(text),
        "items_found_in_recipes": found,
    }


def item_factors(tu: np.ndarray, ti: np.ndarray, n_u: int, n_i: int, dim: int = 64, seed: int = 2026) -> np.ndarray:
    """Biểu diễn Item cố định cho mọi mô hình: SVD của ma trận tương tác train, dùng để đo Diversity."""
    r = sparse.csr_matrix((np.ones(len(tu), np.float32), (tu, ti)), shape=(n_u, n_i))
    _, s, vt = svds(r, k=dim, random_state=seed)
    return (vt.T * s).astype(np.float32)


def prepare(k: int = 10, min_rating: float = 4.0, split_seed: int = 2026) -> dict:
    df = pd.read_csv(RAW_DIR / "RAW_interactions.csv", usecols=["user_id", "recipe_id", "rating", "date"])
    raw = {"users": int(df.user_id.nunique()), "items": int(df.recipe_id.nunique()), "interactions": len(df)}
    df = df.drop_duplicates(["user_id", "recipe_id"])
    df = df[df.rating >= min_rating]
    positive = {"users": int(df.user_id.nunique()), "items": int(df.recipe_id.nunique()), "interactions": len(df)}
    df, rounds = kcore(df, k)
    users = np.sort(df.user_id.unique())
    items = np.sort(df.recipe_id.unique())
    u = np.searchsorted(users, df.user_id.to_numpy())
    i = np.searchsorted(items, df.recipe_id.to_numpy())
    labels = split_per_user(u, split_seed)
    factors = item_factors(u[labels == 0], i[labels == 0], len(users), len(items), seed=split_seed)

    attrs = build_attributes(items)
    OUT_DIR.mkdir(exist_ok=True)
    np.savez_compressed(
        OUT_DIR / f"foodcom_k{k}.npz", n_users=len(users), n_items=len(items), u=u, i=i, split=labels,
        user_ids=users, item_ids=items, item_factors=factors,
        **{key: v for key, v in attrs.items() if key != "items_found_in_recipes"},
    )
    kinds = attrs["attr_kind"]
    n_inter = len(u)
    stats = {
        "dataset": "Food.com (Majumder et al., 2019)", "k_core": k, "min_rating": min_rating, "split_seed": split_seed,
        "raw": raw, "after_rating_filter": positive, "kcore_rounds": rounds,
        "n_users": len(users), "n_items": len(items), "n_interactions": n_inter,
        "n_train": int((labels == 0).sum()), "n_val": int((labels == 1).sum()), "n_test": int((labels == 2).sum()),
        "density_percent": 100 * n_inter / (len(users) * len(items)),
        "sparsity_percent": 100 * (1 - n_inter / (len(users) * len(items))),
        "avg_user_degree": n_inter / len(users), "avg_item_degree": n_inter / len(items),
        "items_without_train_edge": len(items) - len(np.unique(i[labels == 0])),
        "items_found_in_recipes": attrs["items_found_in_recipes"],
        "n_ingredient_nodes": int((kinds == "ingredient").sum()), "n_tag_nodes": int((kinds == "tag").sum()),
        "n_item_attribute_edges": int(len(attrs["attr_item"])), "n_item_item_edges": int(len(attrs["sim_i"])),
        "source": "Kaggle shuyangli94/food-com-recipes-and-user-interactions (RAW_interactions.csv, RAW_recipes.csv)",
    }
    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / f"dataset_foodcom_k{k}.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    return stats


@dataclass
class Dataset:
    """Dữ liệu đã nằm trên thiết bị tính toán; CSR dùng để tạo mặt nạ theo từng chunk user."""
    name: str
    n_users: int
    n_items: int
    train_u: torch.Tensor
    train_i: torch.Tensor
    train: tuple
    val: tuple
    test: tuple
    train_keys: torch.Tensor      # khóa u*n_items+i đã sắp xếp, để loại mẫu âm trùng
    item_degree: torch.Tensor
    attrs: torch.Tensor | None    # biểu diễn SVD cố định của Item, đã chuẩn hóa L2
    device: torch.device
    graph: dict | None = None     # cạnh Item–thuộc tính và Item–Item (chỉ mô hình dùng đồ thị thuộc tính cần)


def to_csr(u: np.ndarray, i: np.ndarray, n_users: int, device) -> tuple[torch.Tensor, torch.Tensor]:
    order = np.argsort(u, kind="stable")
    ptr = np.zeros(n_users + 1, dtype=np.int64)
    np.add.at(ptr, u + 1, 1)
    return torch.as_tensor(np.cumsum(ptr), device=device), torch.as_tensor(i[order], device=device)


def make_dataset(name, n_u, n_i, u, i, s, device, attrs=None, graph=None) -> Dataset:
    device = torch.device(device)
    tu, ti = u[s == 0], i[s == 0]
    keys = torch.as_tensor(np.sort(tu.astype(np.int64) * n_i + ti), device=device)
    return Dataset(
        name=name, n_users=n_u, n_items=n_i,
        train_u=torch.as_tensor(tu, device=device), train_i=torch.as_tensor(ti, device=device),
        train=to_csr(tu, ti, n_u, device),
        val=to_csr(u[s == 1], i[s == 1], n_u, device),
        test=to_csr(u[s == 2], i[s == 2], n_u, device),
        train_keys=keys,
        item_degree=torch.bincount(torch.as_tensor(ti, device=device), minlength=n_i),
        attrs=attrs, device=device, graph=graph,
    )


def load_dataset(k: int = 10, device: str | torch.device = "cuda") -> Dataset:
    path = OUT_DIR / f"foodcom_k{k}.npz"
    if not path.exists():
        prepare(k)
    z = np.load(path)
    n_u, n_i = int(z["n_users"]), int(z["n_items"])
    dev = torch.device(device)
    a = torch.nn.functional.normalize(torch.as_tensor(z["item_factors"], device=dev), dim=1)
    graph = None
    if "attr_item" in z.files:
        t = lambda key, dt=None: torch.as_tensor(z[key], device=dev) if dt is None else torch.as_tensor(z[key], device=dev, dtype=dt)
        graph = {"n_attr": len(z["attr_names"]), "attr_item": t("attr_item"), "attr_node": t("attr_node"),
                 "attr_weight": t("attr_weight"), "sim_i": t("sim_i"), "sim_j": t("sim_j"), "sim_w": t("sim_w")}
    return make_dataset(f"foodcom_k{k}", n_u, n_i, z["u"], z["i"], z["split"], dev, a, graph)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=10)
    args = ap.parse_args()
    print(json.dumps(prepare(args.k), indent=2))
