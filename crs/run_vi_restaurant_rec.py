"""Các mô hình gợi ý trên bộ nhà hàng Việt mô phỏng (crs/vi_restaurant.py), cùng quy trình với Food.com.

Tương tác: ViRestaurant_Dataset/interactions.csv, chia 80/10/10 theo từng khách (split_per_user, seed 2026).
Dò tham số: cùng lưới GRID với Food.com, trên tập val của bộ này, seed 0, tiêu chí val Recall@20. Sau đó chạy 5 seed trên test.
Đồ thị thuộc tính của mô hình đề xuất: nút nguyên liệu, danh mục, loại thịt, 'cay', 'chay' (trọng số idf);
cạnh Item–Item: 10 láng giềng cosine theo multilingual-e5-small (mô hình nhúng đã chọn cho tiếng Việt ở mục 2.6).
"Random": BPR-MF khởi tạo ngẫu nhiên, không huấn luyện (mốc đoán bừa).

Chạy: python -m crs.run_vi_restaurant_rec          (dò + chạy, ~vài chục phút trên GPU)
      python -m crs.run_vi_restaurant_rec --smoke  (2 epoch, kiểm tra đường chạy)
"""
from __future__ import annotations

import argparse
import collections
import json

import numpy as np
import pandas as pd
import torch

from .data import RESULTS_DIR, make_dataset, split_per_user
from .run_rec import BASE, CE, GRID, PROPOSED, START, expand_grid, get_logger, mean_std
from .train import run
from .vi_restaurant import DATA_DIR, MENU_FILE

METRICS = ("recall@20", "ndcg@20", "precision@20", "mrr@20", "coverage@20")
OUT = RESULTS_DIR / "vi_restaurant_rec.json"


def attribute_graph(menu: list[dict], device, knn: int = 10, max_df_ratio: float = 0.3) -> tuple[dict, dict]:
    n = len(menu)
    lists = [[f"nl:{x}" for x in m["ingredients"]] + [f"dm:{m['category']}", f"thit:{m['protein']}"]
             + (["cay"] if m["spicy_level"] else []) + (["chay"] if m["vegetarian"] else []) for m in menu]
    df = collections.Counter(a for lst in lists for a in set(lst))
    vocab = sorted(a for a, c in df.items() if 2 <= c <= max_df_ratio * n)
    index = {a: j for j, a in enumerate(vocab)}
    rows, cols, w = [], [], []
    for i, lst in enumerate(lists):
        for a in set(lst) & index.keys():
            rows.append(i), cols.append(index[a]), w.append(float(np.log(n / df[a])))
    from sentence_transformers import SentenceTransformer

    enc = SentenceTransformer("intfloat/multilingual-e5-small", device=str(device))
    text = [f"passage: {m['name']}. {m['category']}. Nguyên liệu: {', '.join(m['ingredients'])}" for m in menu]
    e = torch.as_tensor(enc.encode(text, normalize_embeddings=True), device=device)
    sc = e @ e.T
    sc.fill_diagonal_(-1)
    v, ix = sc.topk(knn, dim=1)
    t = lambda x, dt=None: torch.as_tensor(np.asarray(x), device=device, dtype=dt)
    graph = {"n_attr": len(vocab), "attr_item": t(rows, torch.long), "attr_node": t(cols, torch.long),
             "attr_weight": t(w, torch.float32), "sim_i": torch.arange(n, device=device).repeat_interleave(knn),
             "sim_j": ix.reshape(-1), "sim_w": v.reshape(-1).float()}
    kinds = collections.Counter(a.split(":")[0] if ":" in a else a for a in vocab)
    return graph, {"n_attr_nodes": len(vocab), "by_kind": dict(kinds), "n_item_attr_edges": len(rows), "n_item_item_edges": n * knn}


def load(device):
    inter = pd.read_csv(DATA_DIR / "interactions.csv")
    menu = json.loads(MENU_FILE.read_text(encoding="utf-8"))
    u = (inter.customer_id - 1).to_numpy(np.int64)
    i = (inter.item_id - 1).to_numpy(np.int64)
    n_u, n_i = int(u.max()) + 1, len(menu)
    s = split_per_user(u, 2026)
    graph, gstats = attribute_graph(menu, torch.device(device))
    stats = {"n_users": n_u, "n_items": n_i, "n_interactions": len(u), "density": len(u) / (n_u * n_i),
             "split": {k: int((s == v).sum()) for k, v in (("train", 0), ("val", 1), ("test", 2))},
             "items_without_train_edge": n_i - len(np.unique(i[s == 0])), "graph": gstats}
    return make_dataset("vi_restaurant", n_u, n_i, u, i, s, device, graph=graph), stats


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4])
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    ap.add_argument("--smoke", action="store_true")
    args = ap.parse_args()
    log = get_logger("vi_restaurant_rec" + ("_smoke" if args.smoke else ""))
    ds, stats = load(args.device)
    smoke = {"max_epochs": 2} if args.smoke else {}

    trials, best = [], {}
    for model, grid in GRID.items():
        for params in (expand_grid(grid)[:1] if args.smoke else expand_grid(grid)):
            r = run(BASE[model], ds, seed=0, overrides={**START[model], **params, "patience": 5, **smoke}, label=model, log=log, test=False)
            trials.append({"model": model, "params": params, "val_recall@20": r["val"]["recall@20"], "epochs": r["epochs_run"]})
            log.info("TUNE %s %s -> val R@20=%.4f", model, params, r["val"]["recall@20"])
        best[model] = max((t for t in trials if t["model"] == model), key=lambda t: t["val_recall@20"])["params"]

    runs = {}
    for name in ["Random", "Popularity", *GRID]:
        if name == "Random":
            base, over = "BPR-MF", {**START["BPR-MF"], **best["BPR-MF"], "max_epochs": 0}
        else:
            base, over = BASE[name], {**START[name], **best.get(name, {}), **smoke}
        for seed in ([0] if name == "Popularity" else args.seeds):
            r = run(base, ds, seed=seed, overrides=over, label=name, log=log)
            runs.setdefault(name, []).append({"seed": seed, "best_epoch": r["best_epoch"], **{m: r["test"][m] for m in METRICS}})
            log.info("KQ %s seed=%d R@20=%.4f N@20=%.4f", name, seed, r["test"]["recall@20"], r["test"]["ndcg@20"])

    summary = {n: {m: mean_std([x[m] for x in rs]) for m in METRICS} for n, rs in runs.items()}
    rec = {n: summary[n]["recall@20"]["mean"] for n in summary}
    baselines = [n for n in summary if n not in ("Random", PROPOSED, CE)]  # CE là biến thể U–I của mô hình đề xuất (ablation), không phải baseline
    best_base = max(baselines, key=rec.get)
    out = {"dataset": stats, "tuning": {"criterion": "val recall@20, seed 0", "best": best, "trials": trials},
           "summary": summary, "runs": runs, "best_baseline": best_base,
           "proposed_over_best_baseline_pct": 100 * (rec[PROPOSED] / rec[best_base] - 1),
           "proposed_over_ui_variant_pct": 100 * (rec[PROPOSED] / rec[CE] - 1),
           "best_over_random_pct": {n: 100 * (rec[n] / rec["Random"] - 1) for n in summary if n != "Random"}}
    from scipy.stats import mannwhitneyu  # 5 seed mỗi bên, kiểm định hai phía trên Recall@20

    x = [r["recall@20"] for r in runs[PROPOSED]]
    out["significance_recall@20_5seeds"] = {n: float(mannwhitneyu(x, [r["recall@20"] for r in runs[n]]).pvalue)
                                            for n in dict.fromkeys((best_base, CE, "SimGCL", "LightGCN"))}
    if not args.smoke:
        OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    for n in summary:
        s = summary[n]["recall@20"]
        log.info("%-16s Recall@20 %.4f ± %.4f  NDCG@20 %.4f", n, s["mean"], s["std"], summary[n]["ndcg@20"]["mean"])


if __name__ == "__main__":
    main()
