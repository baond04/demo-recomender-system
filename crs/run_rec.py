"""Thực nghiệm gợi ý trên Food.com: dò siêu tham số trên val, chạy nhiều seed, tổng hợp mean±std, phân tích lỗi.

Chạy:
    python -m crs.run_rec tune   --k 10
    python -m crs.run_rec train  --k 10 --seeds 0 1 2 3 4
    python -m crs.run_rec ablation --k 10
    python -m crs.run_rec report --k 10
Thêm --smoke để chạy thử vài epoch (kết quả ghi vào results/smoke/).
"""
from __future__ import annotations

import argparse
import itertools
import json
import logging
import sys
import time
from pathlib import Path

import numpy as np
import torch
from scipy import sparse, stats

from .data import load_dataset
from .train import RESULTS, run, save_result, slug

CE = "GNN+GCL (CE)"            # SimGCL + cross-entropy nhiều mẫu âm, đồ thị chỉ User–Item
PROPOSED = "GNN+GCL+Graph"     # như CE nhưng đồ thị có thêm nút nguyên liệu, thẻ và cạnh Item–Item tương đồng
BASE = {"Popularity": "Popularity", "BPR-MF": "BPR-MF", "LightGCN": "LightGCN", "SGL": "SGL", "SimGCL": "SimGCL",
        "XSimGCL": "XSimGCL", "LightGCL": "LightGCL", CE: "SimGCL", PROPOSED: "AttrGCL"}
# Giá trị khởi đầu theo các bài báo gốc; bản chính thức lấy từ results/tuning_*.json
START = {
    "Popularity": {},
    "BPR-MF": {"reg": 1e-4},
    "LightGCN": {"reg": 1e-4},
    "SGL": {"reg": 1e-4, "cl_weight": 0.1, "edge_drop": 0.1},
    "SimGCL": {"reg": 1e-4, "cl_weight": 0.5, "eps": 0.1},
    "XSimGCL": {"reg": 1e-4, "cl_weight": 0.2, "eps": 0.2, "l_star": 1},
    "LightGCL": {"reg": 1e-4, "cl_weight": 0.2, "svd_q": 5},
    CE: {"reg": 1e-4, "cl_weight": 0.5, "eps": 0.1, "negatives": 10},
    PROPOSED: {"reg": 1e-4, "cl_weight": 0.5, "eps": 0.1, "negatives": 10, "graph": "attr+sim", "attr_w": 1.0, "sim_w": 1.0},
}
# Mọi mô hình có tham số học được dò trên cùng tập val, cùng seed 0, cùng tiêu chí Recall@20.
# Lưới dựa trên kết quả dò sơ bộ ở bản dữ liệu mẫu nhỏ trước đó: mở quanh vùng tốt, không mở rộng thêm cho riêng mô hình nào.
REGS = (1e-4, 1e-3)
GRID = {
    "BPR-MF": {"reg": [1e-5, 1e-4, 1e-3]},
    "LightGCN": {"reg": [1e-4, 1e-3, 1e-2]},
    "SGL": {"cl_weight": [0.002, 0.005, 0.01, 0.05], "reg": list(REGS)},
    "SimGCL": {"cl_weight": [0.005, 0.02, 0.1], "eps": [0.1, 0.2], "reg": list(REGS)},
    "XSimGCL": {"cl_weight": [0.005, 0.02, 0.1], "eps": [0.1, 0.2], "reg": list(REGS)},
    "LightGCL": {"cl_weight": [0.005, 0.02, 0.1], "reg": list(REGS)},
    CE: {"cl_weight": [0.005, 0.02, 0.1], "negatives": [10, 50], "reg": list(REGS)},
    PROPOSED: [{"cl_weight": c, "graph": g, "attr_w": w, "reg": r} for c in (0.005, 0.02) for g in ("attr", "attr+sim")
               for w in (0.5, 1.0) for r in REGS],
}
KS = (5, 10, 20)
METRICS = ["precision", "recall", "ndcg", "mrr", "hit", "coverage", "novelty", "diversity"]


def get_logger(name: str) -> logging.Logger:
    (RESULTS / "logs").mkdir(parents=True, exist_ok=True)
    log = logging.getLogger("crs")
    log.setLevel(logging.INFO)
    log.handlers.clear()
    fmt = logging.Formatter("%(asctime)s %(message)s")
    for h in (logging.StreamHandler(sys.stdout), logging.FileHandler(RESULTS / "logs" / f"{name}.log", encoding="utf-8")):
        h.setFormatter(fmt)
        log.addHandler(h)
    return log


def tuning_path(k: int) -> Path:
    return RESULTS / f"tuning_foodcom_k{k}.json"


def load_configs(k: int) -> dict:
    cfg = {m: dict(v) for m, v in START.items()}
    if tuning_path(k).exists():
        best = json.loads(tuning_path(k).read_text(encoding="utf-8"))["best"]
        for m, b in best.items():
            cfg[m].update(b)
    return cfg


def expand_grid(grid) -> list[dict]:
    if isinstance(grid, list):
        return grid
    return [dict(zip(grid, v)) for v in itertools.product(*grid.values())]


def tune(args) -> None:
    log = get_logger(f"tune_k{args.k}" + ("_smoke" if args.smoke else ""))
    ds = load_dataset(args.k, args.device)
    path = tuning_path(args.k)
    trials = json.loads(path.read_text(encoding="utf-8"))["trials"] if path.exists() and not args.smoke else []
    done = {(t["model"], json.dumps(t["params"], sort_keys=True)) for t in trials}

    def write() -> None:
        best = {}
        for model in GRID:
            cand = [t for t in trials if t["model"] == model]
            if cand:
                best[model] = max(cand, key=lambda t: t["val_recall@20"])["params"]
        if not args.smoke:
            path.write_text(json.dumps({"criterion": "val recall@20, seed 0", "best": best, "trials": trials}, indent=2), encoding="utf-8")
        return best

    for model, grid in GRID.items():
        if args.models and model not in args.models:
            continue
        for params in expand_grid(grid):
            if (model, json.dumps(params, sort_keys=True)) in done:
                continue
            over = {**START[model], **params, "patience": 5}
            if args.smoke:
                over["max_epochs"] = 2
            r = run(BASE[model], ds, seed=0, overrides=over, label=model, log=log, test=False)
            trials.append({"model": model, "params": params, "val_recall@20": r["val"]["recall@20"],
                           "val_ndcg@20": r["val"]["ndcg@20"], "epochs": r["epochs_run"], "seconds": r["train_seconds"]})
            log.info("TUNE %s %s -> val_recall@20=%.4f (%.0fs)", model, params, r["val"]["recall@20"], r["train_seconds"])
            write()
    log.info("Tốt nhất: %s", write())


def train(args) -> None:
    log = get_logger(f"train_k{args.k}" + ("_smoke" if args.smoke else ""))
    ds = load_dataset(args.k, args.device)
    cfgs = load_configs(args.k)
    sub = "smoke" if args.smoke else f"foodcom_k{args.k}"
    arrays = RESULTS.parent / "data_processed" / f"runs_k{args.k}"
    arrays.mkdir(parents=True, exist_ok=True)
    for model in args.models or list(BASE):
        for seed in ([0] if BASE[model] == "Popularity" else args.seeds):
            if not args.smoke and not args.force and (RESULTS / sub / f"{slug(model)}_seed{seed}.json").exists():
                log.info("Bỏ qua %s seed=%d (đã có kết quả)", model, seed)
                continue
            over = dict(cfgs[model])
            if args.smoke:
                over["max_epochs"] = 3
            r = run(BASE[model], ds, seed=seed, overrides=over, label=model, log=log, per_user=True)
            save_result(r, sub)
            per = r["_per_user"]
            np.savez_compressed(arrays / f"{slug(model)}_seed{seed}.npz", users=per["_users"], ndcg=per["_ndcg"],
                                recall=per["_recall"], top=per["_top"])
            if model == PROPOSED and seed == args.seeds[0]:
                torch.save({"U": r["_emb"][0], "I": r["_emb"][1]}, arrays / f"{slug(model)}_seed{seed}_emb.pt")
            t = r["test"]
            log.info("KQ %s seed=%d epoch*=%d %.0fs %.2fs/epoch VRAM=%.0fMB R@20=%.4f N@20=%.4f Cov@20=%.4f", model, seed,
                     r["best_epoch"], r["train_seconds"], r["seconds_per_epoch"], r["peak_gpu_mb"],
                     t["recall@20"], t["ndcg@20"], t["coverage@20"])


def ablation(args) -> None:
    """Tắt InfoNCE (λ=0), giữ mọi tham số khác: đo riêng đóng góp của thành phần tương phản."""
    log = get_logger(f"ablation_k{args.k}" + ("_smoke" if args.smoke else ""))
    ds = load_dataset(args.k, args.device)
    cfgs = load_configs(args.k)
    sub = "smoke" if args.smoke else f"ablation_k{args.k}"
    out: dict = {}
    cases = [("SimGCL (λ=0)", "SimGCL", {"cl_weight": 0.0}), (f"{CE} (λ=0)", CE, {"cl_weight": 0.0}),
             (f"{PROPOSED} (λ=0)", PROPOSED, {"cl_weight": 0.0}),
             (f"{PROPOSED}: chỉ nút thuộc tính", PROPOSED, {"graph": "attr"}),
             (f"{PROPOSED}: chỉ cạnh Item–Item", PROPOSED, {"graph": "sim"}),
             (f"{PROPOSED}: thuộc tính + Item–Item", PROPOSED, {"graph": "attr+sim"})]
    for name, target, change in cases:
        rows, ndcg = [], []
        for seed in args.seeds:
            over = {**cfgs[target], **change}
            if args.smoke:
                over["max_epochs"] = 3
            r = run(BASE[target], ds, seed=seed, overrides=over, label=name, log=log, per_user=True)
            ndcg.append(r["_per_user"]["_ndcg"])
            save_result(r, sub)
            rows.append(r)
        res = {f"{m}@20": mean_std([r["test"][f"{m}@20"] for r in rows]) for m in METRICS}
        res["epochs_run"] = mean_std([r["epochs_run"] for r in rows])
        res["seconds_per_epoch"] = mean_std([r["seconds_per_epoch"] for r in rows])
        res["config"] = rows[0]["config"]
        res["seeds"] = args.seeds
        if not args.smoke:
            full = np.mean([x["ndcg"] for x in per_user_arrays(args.k, target, args.seeds).values()], axis=0)
            diff = full - np.mean(ndcg, axis=0)
            if np.any(diff != 0):
                t = stats.wilcoxon(full, np.mean(ndcg, axis=0))
                res["wilcoxon_vs_full_model"] = {"full_model": target, "statistic": float(t.statistic), "p_value": float(t.pvalue)}
        out[name] = res
        log.info("ABLATION %s R@20=%.4f N@20=%.4f", name, res["recall@20"]["mean"], res["ndcg@20"]["mean"])
    if not args.smoke:
        (RESULTS / f"ablation_foodcom_k{args.k}.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")


def load_runs(k: int) -> dict[str, list[dict]]:
    runs: dict[str, list[dict]] = {}
    for path in sorted((RESULTS / f"foodcom_k{k}").glob("*_seed*.json")):
        d = json.loads(path.read_text(encoding="utf-8"))
        runs.setdefault(d["model"], []).append(d)
    return runs


def mean_std(values) -> dict:
    a = np.asarray(values, dtype=float)
    return {"mean": float(a.mean()), "std": float(a.std(ddof=1)) if len(a) > 1 else 0.0, "n": len(a)}


def summarize(runs: dict) -> dict:
    out = {}
    for model, rs in runs.items():
        res = {f"{m}@{k}": mean_std([r["test"][f"{m}@{k}"] for r in rs]) for m in METRICS for k in KS}
        res["train_seconds"] = mean_std([r["train_seconds"] for r in rs])
        res["seconds_per_epoch"] = mean_std([r["seconds_per_epoch"] for r in rs])
        res["epochs_run"] = mean_std([r["epochs_run"] for r in rs])
        res["best_epoch"] = mean_std([r["best_epoch"] for r in rs])
        res["peak_gpu_mb"] = mean_std([r["peak_gpu_mb"] for r in rs])
        res["encode_seconds"] = mean_std([r["encode_seconds"] for r in rs])
        res["test_eval_seconds"] = mean_std([r["test_eval_seconds"] for r in rs])
        res["n_params"] = rs[0]["n_params"]
        res["config"] = rs[0]["config"]
        res["seeds"] = [r["seed"] for r in rs]
        out[model] = res
    return out


def improvement(summary: dict, target: str) -> dict:
    """Improvement% = 100 * (target - baseline) / baseline, theo trung bình các seed."""
    out = {}
    for base in summary:
        if base == target:
            continue
        out[base] = {}
        for m in ("precision@20", "recall@20", "ndcg@20", "mrr@20", "hit@20", "coverage@20", "novelty@20", "diversity@20"):
            b = summary[base][m]["mean"]
            out[base][m] = 100 * (summary[target][m]["mean"] - b) / b if b else None
    return out


def per_user_arrays(k: int, model: str, seeds: list[int]) -> dict[int, dict]:
    base = RESULTS.parent / "data_processed" / f"runs_k{k}"
    return {s: dict(np.load(base / f"{slug(model)}_seed{s}.npz")) for s in seeds}


def significance(k: int, runs: dict, a: str, b: str) -> dict:
    """Wilcoxon bắt cặp trên NDCG@20 từng user, lấy trung bình qua các seed."""
    seeds_a, seeds_b = [r["seed"] for r in runs[a]], [r["seed"] for r in runs[b]]
    va = np.mean([x["ndcg"] for x in per_user_arrays(k, a, seeds_a).values()], axis=0)
    vb = np.mean([x["ndcg"] for x in per_user_arrays(k, b, seeds_b).values()], axis=0)
    t = stats.wilcoxon(va, vb)
    return {"a": a, "b": b, "statistic": float(t.statistic), "p_value": float(t.pvalue), "n_users": len(va),
            "mean_a": float(va.mean()), "mean_b": float(vb.mean())}


def error_analysis(k: int, runs: dict) -> dict:
    """Theo nhóm user (số tương tác train) và nhóm Item (độ phổ biến): mô hình sai ở đâu, vì sao."""
    z = np.load(RESULTS.parent / "data_processed" / f"foodcom_k{k}.npz")
    u, i, s = z["u"], z["i"], z["split"]
    n_u, n_i = int(z["n_users"]), int(z["n_items"])
    train_deg = np.bincount(u[s == 0], minlength=n_u)
    item_deg = np.bincount(i[s == 0], minlength=n_i)
    edges = np.quantile(train_deg, [0.25, 0.5, 0.75])
    user_group = np.digitize(train_deg, edges, right=True)
    order = np.argsort(-item_deg)
    item_group = np.full(n_i, 2)
    item_group[order[: int(0.5 * n_i)]] = 1
    item_group[order[: int(0.1 * n_i)]] = 0
    names_i = ["head_top10pct", "mid_10_50pct", "tail_bottom50pct"]
    test_u, test_i = u[s == 2], i[s == 2]
    test_share = np.bincount(item_group[test_i], minlength=3) / len(test_i)
    out = {
        "user_group_edges": edges.tolist(),
        "user_group_sizes": np.bincount(user_group, minlength=4).tolist(),
        "avg_test_items_by_user_group": [float(np.bincount(test_u, minlength=n_u)[user_group == g].mean()) for g in range(4)],
        "test_interaction_share_by_item_group": dict(zip(names_i, test_share.tolist())),
        "train_interaction_share_by_item_group": dict(zip(names_i, (np.bincount(item_group[i[s == 0]], weights=None, minlength=3) / (s == 0).sum()).tolist())),
        "models": {},
    }
    r_test = sparse.csr_matrix((np.ones(len(test_u), bool), (test_u, test_i)), shape=(n_u, n_i))
    for model, rs in runs.items():
        seeds = [r["seed"] for r in rs]
        per_seed = per_user_arrays(k, model, seeds)
        by_user, rec_share, item_recall, zero_hit, deg_hit, deg_miss = [], [], [], [], [], []
        for x in per_seed.values():
            users, top = x["users"], x["top"][:, :20]
            by_user.append([float(x["recall"][user_group[users] == g].mean()) for g in range(4)])
            rec_share.append((np.bincount(item_group[top.ravel()], minlength=3) / top.size).tolist())
            rows = np.repeat(users, 20)
            hit = np.asarray(r_test[rows, top.ravel()]).ravel().astype(bool)
            hits_by_group = np.bincount(item_group[top.ravel()[hit]], minlength=3)
            item_recall.append((hits_by_group / np.bincount(item_group[test_i], minlength=3)).tolist())
            user_hit = hit.reshape(-1, 20).any(1)
            zero_hit.append(float(1 - user_hit.mean()))
            deg_hit.append(float(train_deg[users[user_hit]].mean()))
            deg_miss.append(float(train_deg[users[~user_hit]].mean()))
        out["models"][model] = {
            "recall@20_by_user_quartile": np.mean(by_user, axis=0).tolist(),
            "rec_share_by_item_group": dict(zip(names_i, np.mean(rec_share, axis=0).tolist())),
            "recall@20_by_item_group": dict(zip(names_i, np.mean(item_recall, axis=0).tolist())),
            "users_with_zero_hit@20": float(np.mean(zero_hit)),
            "avg_train_degree_users_with_hit": float(np.mean(deg_hit)),
            "avg_train_degree_users_no_hit": float(np.mean(deg_miss)),
        }
    return out


def explain_paths(k: int, runs: dict, model: str, n_users: int = 500, seed: int = 2026) -> dict:
    """Giải thích bằng đường đi 3 bước u -> i' -> u' -> i trên đồ thị train."""
    z = np.load(RESULTS.parent / "data_processed" / f"foodcom_k{k}.npz")
    u, i, s = z["u"], z["i"], z["split"]
    n_u, n_i = int(z["n_users"]), int(z["n_items"])
    r = sparse.csr_matrix((np.ones((s == 0).sum(), np.float32), (u[s == 0], i[s == 0])), shape=(n_u, n_i))
    test = sparse.csr_matrix((np.ones((s == 2).sum(), bool), (u[s == 2], i[s == 2])), shape=(n_u, n_i))
    x = per_user_arrays(k, model, [runs[model][0]["seed"]])[runs[model][0]["seed"]]
    rng = np.random.default_rng(seed)
    pick = rng.choice(len(x["users"]), size=min(n_users, len(x["users"])), replace=False)
    hit_paths, miss_paths, examples = [], [], []
    for j in pick:
        user = int(x["users"][j])
        paths = np.asarray((r[user] @ r.T @ r).todense()).ravel()
        truth = test[user].indices
        top = x["top"][j][:20]
        hits = np.intersect1d(top, truth)
        hit_paths.extend(paths[hits].tolist())
        miss_paths.extend(paths[np.setdiff1d(truth, top)].tolist())
        if len(hits) and len(examples) < 3:
            target = int(hits[0])
            own = r[user].indices
            sharers = r[:, target].tocoo().row
            shared = r[sharers][:, own].sum(axis=1).A1
            best = int(np.argmax(shared))
            examples.append({"user": user, "item": target, "rank": int(np.where(top == target)[0][0]) + 1,
                             "n_paths": float(paths[target]), "bridge_user": int(sharers[best]),
                             "bridge_user_shared_items": int(shared[best])})
    return {"model": model, "n_users": len(pick), "avg_3hop_paths_hit_items": float(np.mean(hit_paths)),
            "avg_3hop_paths_missed_items": float(np.mean(miss_paths)),
            "missed_items_with_zero_path_pct": float(100 * np.mean(np.asarray(miss_paths) == 0)),
            "n_hit_items": len(hit_paths), "n_missed_items": len(miss_paths), "examples": examples}


def report(args) -> None:
    runs = load_runs(args.k)
    summary = summarize(runs)
    out = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "dataset": json.loads((RESULTS / f"dataset_foodcom_k{args.k}.json").read_text(encoding="utf-8")),
        "summary": summary,
    }
    for target in (PROPOSED, CE, "SimGCL"):
        if target in summary:
            out[f"improvement_of_{target}"] = improvement(summary, target)
    tests = []
    for a, b in ((PROPOSED, "LightGCN"), (PROPOSED, "SimGCL"), (PROPOSED, "XSimGCL"), (PROPOSED, "LightGCL"), (PROPOSED, CE),
                 (CE, "SimGCL"), ("SimGCL", "LightGCN"), ("LightGCN", "BPR-MF")):
        if a in runs and b in runs:
            tests.append(significance(args.k, runs, a, b))
    out["wilcoxon_ndcg@20"] = tests
    out["error_analysis"] = error_analysis(args.k, runs)
    if PROPOSED in runs:
        out["explain_3hop"] = explain_paths(args.k, runs, PROPOSED)
    path = RESULTS / f"summary_foodcom_k{args.k}.json"
    path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("Đã ghi", path)
    print(f"{'Model':16s} {'Recall@20':>18s} {'NDCG@20':>18s} {'Cov@20':>8s} {'Nov@20':>7s} {'Div@20':>7s} {'s/ep':>6s} {'VRAM':>6s}")
    for m, r in summary.items():
        print(f"{m:16s} {r['recall@20']['mean']:.4f}±{r['recall@20']['std']:.4f}   {r['ndcg@20']['mean']:.4f}±{r['ndcg@20']['std']:.4f}"
              f"   {r['coverage@20']['mean']:.4f} {r['novelty@20']['mean']:7.2f} {r['diversity@20']['mean']:7.3f}"
              f" {r['seconds_per_epoch']['mean']:6.2f} {r['peak_gpu_mb']['mean']:6.0f}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["tune", "train", "ablation", "report"])
    ap.add_argument("--k", type=int, default=10)
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4])
    ap.add_argument("--models", nargs="+")
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--force", action="store_true", help="chạy lại cả seed đã có kết quả")
    args = ap.parse_args()
    {"tune": tune, "train": train, "ablation": ablation, "report": report}[args.command](args)


if __name__ == "__main__":
    main()
