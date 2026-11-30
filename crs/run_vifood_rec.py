"""Thử các mô hình gợi ý trên lịch sử chấm điểm tiếng Việt ViFoodRec (ratings.csv), cùng cách làm với Food.com.

Mục đích: trả lời câu hỏi "vì sao không huấn luyện gợi ý trên dữ liệu tiếng Việt". Cùng tiền xử lý (rating >= 4 là tương tác
dương, chia 80/10/10 theo từng người dùng), cùng mã huấn luyện, cùng cấu hình đã chọn trên Food.com (không dò lại),
5 seed. "Random" là mô hình BPR-MF khởi tạo ngẫu nhiên, không huấn luyện epoch nào: mốc đoán bừa.
Nếu các mô hình học được không hơn Random thì dữ liệu không có tín hiệu cộng tác để học.

Chạy: python -m crs.run_vifood_rec
"""
from __future__ import annotations

import argparse
import json

import numpy as np
import pandas as pd
import torch

from .data import RESULTS_DIR, make_dataset, split_per_user
from .run_rec import BASE, CE, load_configs, mean_std
from .train import run
from .vifood import DATA_DIR

MODELS = ["Random", "Popularity", "BPR-MF", "LightGCN", "SimGCL", CE]
METRICS = ("recall@20", "ndcg@20", "precision@20", "mrr@20")


def load(device: str, min_rating: float = 4.0, split_seed: int = 2026):
    r = pd.read_csv(DATA_DIR / "ratings.csv")
    pos = r[r.rating >= min_rating]
    users, items = np.unique(pos.userId), np.unique(r.foodId)
    u = np.searchsorted(users, pos.userId.to_numpy())
    i = np.searchsorted(items, pos.foodId.to_numpy())
    s = split_per_user(u, split_seed)
    stats = {"n_ratings": len(r), "min_rating": min_rating, "n_positive": len(pos), "n_users": len(users), "n_items": len(items),
             "density_positive": len(pos) / (len(users) * len(items)), "split": {k: int((s == v).sum()) for k, v in (("train", 0), ("val", 1), ("test", 2))}}
    return make_dataset("vifoodrec", len(users), len(items), u.astype(np.int64), i.astype(np.int64), s, device), stats


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4])
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    args = ap.parse_args()
    ds, stats = load(args.device)
    cfgs = load_configs(10)  # cấu hình đã chọn trên Food.com k=10
    runs = {}
    for name in MODELS:
        base, over = ("BPR-MF", {**cfgs["BPR-MF"], "max_epochs": 0}) if name == "Random" else (BASE[name], dict(cfgs[name]))
        for seed in ([0] if name == "Popularity" else args.seeds):
            res = run(base, ds, seed=seed, overrides=over, label=name)
            runs.setdefault(name, []).append({"seed": seed, "best_epoch": res["best_epoch"], **{m: res["test"][m] for m in METRICS}})
            print(f"{name:14s} seed={seed} R@20={res['test']['recall@20']:.4f} N@20={res['test']['ndcg@20']:.4f}")
    summary = {name: {m: mean_std([x[m] for x in rs]) for m in METRICS} for name, rs in runs.items()}
    rnd = summary["Random"]["recall@20"]["mean"]
    best = max((n for n in MODELS if n != "Random"), key=lambda n: summary[n]["recall@20"]["mean"])
    out = {"dataset": stats, "config_source": "results/tuning_foodcom_k10.json (không dò lại trên ViFoodRec)",
           "summary": summary, "runs": runs, "random_recall@20": rnd, "best_model": best,
           "best_over_random_pct": 100 * (summary[best]["recall@20"]["mean"] / rnd - 1)}
    (RESULTS_DIR / "vifood_rec.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    for n in MODELS:
        s = summary[n]["recall@20"]
        print(f"{n:14s} Recall@20 {s['mean']:.4f} ± {s['std']:.4f}")
    print(f"tốt nhất {best}: hơn Random {out['best_over_random_pct']:.1f}%")


if __name__ == "__main__":
    main()
