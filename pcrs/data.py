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
RAW_DIR = ROOT / "Food_Com_Dataset"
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


def recipes_diagnostics(recipe_ids: np.ndarray) -> dict:
    """recipes.csv trong repo bị cắt và hỏng dòng nên chỉ dùng để báo cáo mức khớp, không dùng làm đặc trưng."""
    rec = pd.read_csv(RAW_DIR / "recipes.csv", usecols=["RecipeId"], low_memory=False)
    ids = rec["RecipeId"].dropna().unique()
    return {
        "recipes_csv_rows": len(rec),
        "recipes_csv_unique_ids": len(ids),
        "items_found_in_recipes_csv": int(np.isin(recipe_ids, ids).sum()),
    }


def item_factors(tu: np.ndarray, ti: np.ndarray, n_u: int, n_i: int, dim: int = 64, seed: int = 2026) -> np.ndarray:
    """Biểu diễn Item cố định cho mọi mô hình: SVD của ma trận tương tác train, dùng để đo Diversity."""
    r = sparse.csr_matrix((np.ones(len(tu), np.float32), (tu, ti)), shape=(n_u, n_i))
    _, s, vt = svds(r, k=dim, random_state=seed)
    return (vt.T * s).astype(np.float32)


def prepare(k: int = 10, min_rating: float = 4.0, split_seed: int = 2026) -> dict:
    df = pd.read_parquet(RAW_DIR / "interactions.parquet", columns=["user_id", "recipe_id", "rating", "date"])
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

    OUT_DIR.mkdir(exist_ok=True)
    np.savez_compressed(
        OUT_DIR / f"foodcom_k{k}.npz", n_users=len(users), n_items=len(items), u=u, i=i, split=labels,
        user_ids=users, item_ids=items, item_factors=factors,
    )
    n_inter = len(u)
    stats = {
        "dataset": "Food.com", "k_core": k, "min_rating": min_rating, "split_seed": split_seed,
        "raw": raw, "after_rating_filter": positive, "kcore_rounds": rounds,
        "n_users": len(users), "n_items": len(items), "n_interactions": n_inter,
        "n_train": int((labels == 0).sum()), "n_val": int((labels == 1).sum()), "n_test": int((labels == 2).sum()),
        "density_percent": 100 * n_inter / (len(users) * len(items)),
        "sparsity_percent": 100 * (1 - n_inter / (len(users) * len(items))),
        "avg_user_degree": n_inter / len(users), "avg_item_degree": n_inter / len(items),
        "items_without_train_edge": len(items) - len(np.unique(i[labels == 0])),
        **recipes_diagnostics(items),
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


def to_csr(u: np.ndarray, i: np.ndarray, n_users: int, device) -> tuple[torch.Tensor, torch.Tensor]:
    order = np.argsort(u, kind="stable")
    ptr = np.zeros(n_users + 1, dtype=np.int64)
    np.add.at(ptr, u + 1, 1)
    return torch.as_tensor(np.cumsum(ptr), device=device), torch.as_tensor(i[order], device=device)


def make_dataset(name, n_u, n_i, u, i, s, device, attrs=None) -> Dataset:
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
        attrs=attrs, device=device,
    )


def load_dataset(k: int = 10, device: str | torch.device = "cuda") -> Dataset:
    path = OUT_DIR / f"foodcom_k{k}.npz"
    if not path.exists():
        prepare(k)
    z = np.load(path)
    n_u, n_i = int(z["n_users"]), int(z["n_items"])
    dev = torch.device(device)
    a = torch.nn.functional.normalize(torch.as_tensor(z["item_factors"], device=dev), dim=1)
    return make_dataset(f"foodcom_k{k}", n_u, n_i, z["u"], z["i"], z["split"], dev, a)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=10)
    args = ap.parse_args()
    print(json.dumps(prepare(args.k), indent=2))
