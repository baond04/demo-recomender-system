"""Vẽ biểu đồ cột/đường vào results/figures/ từ các file JSON kết quả. Không có JSON thì bỏ qua, không vẽ số giả.

Chạy: python -m pcrs.plots --k 10
"""
from __future__ import annotations

import argparse
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FuncFormatter

from .train import RESULTS

FIG = RESULTS / "figures"
plt.rcParams.update({"font.family": "Times New Roman", "font.size": 11, "axes.spines.top": False,
                     "axes.spines.right": False, "svg.fonttype": "none", "hatch.linewidth": 0.6})
HATCH = ["", "///", "...", "xxx", "\\\\\\", "++", "oo"]
GRAY = ["#d9d9d9", "#bdbdbd", "#969696", "#737373", "#525252", "#252525", "#f0f0f0"]
MARKS = ["", "s", "^", "v", "D", "o", "x"]
ORDER = ["Popularity", "BPR-MF", "LightGCN", "SGL", "SimGCL", "GNN+GCL (CE)", "GNN+GCL+Graph"]
# Tên hiển thị trên hình; khóa trong JSON giữ nguyên
DISP = {"GNN+GCL (CE)": "GNN+GCL (U–I)", "GNN+GCL+Graph": "GNN+GCL (thuộc tính)"}


def save(fig, name: str) -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    for ax in fig.axes:  # báo cáo tiếng Việt: dấu phẩy thập phân
        if ax.get_yscale() == "linear":
            ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",")))
    fig.tight_layout()
    fig.savefig(FIG / f"{name}.png", dpi=220)
    fig.savefig(FIG / f"{name}.svg")
    plt.close(fig)
    print("Đã vẽ", name)


def grouped_bars(summary: dict, metrics: list[str], labels: list[str], name: str, ylabel: str) -> None:
    models = [m for m in ORDER if m in summary]
    x = np.arange(len(metrics))
    w = 0.8 / len(models)
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    for j, m in enumerate(models):
        means = [summary[m][k]["mean"] for k in metrics]
        stds = [summary[m][k]["std"] for k in metrics]
        ax.bar(x + (j - (len(models) - 1) / 2) * w, means, w, yerr=stds, label=DISP.get(m, m), color="white" if j == 0 else GRAY[j],
               edgecolor="black", linewidth=0.7, hatch=HATCH[j], capsize=2, error_kw={"linewidth": 0.7})
    ax.set_xticks(x, labels)
    ax.set_ylabel(ylabel)
    ax.legend(ncol=3, frameon=False, fontsize=9, loc="upper center", bbox_to_anchor=(0.5, 1.2))
    save(fig, name)


def single_panel_bars(summary: dict, metrics: list[tuple[str, str]], name: str) -> None:
    models = [m for m in ORDER if m in summary]
    fig, axes = plt.subplots(1, len(metrics), figsize=(7.4, 3.0))
    for ax, (key, title) in zip(np.atleast_1d(axes), metrics):
        means = [summary[m][key]["mean"] for m in models]
        stds = [summary[m][key]["std"] for m in models]
        ax.bar(range(len(models)), means, yerr=stds, color=[GRAY[j] if j else "white" for j in range(len(models))],
               edgecolor="black", linewidth=0.7, capsize=2)
        ax.set_xticks(range(len(models)), models, rotation=40, ha="right", fontsize=8)
        ax.set_title(title, fontsize=10)
    save(fig, name)


def curves(k: int) -> None:
    fig, ax = plt.subplots(figsize=(6.8, 3.4))
    styles = ["-", "--", ":", "-.", (0, (3, 1, 1, 1)), "-", (0, (5, 1))]
    for j, m in enumerate(ORDER):
        path = RESULTS / f"foodcom_k{k}" / f"{m.replace('+', '_').replace(' ', '_').replace('(', '').replace(')', '')}_seed0.json"
        if not path.exists():
            continue
        c = json.loads(path.read_text(encoding="utf-8"))["curve"]
        if c:
            ax.plot([p["epoch"] for p in c], [p["val_recall@20"] for p in c], label=DISP.get(m, m), color="black", linestyle=styles[j], linewidth=1.1,
                    marker=MARKS[j], markersize=4, markevery=2, markerfacecolor="white")
    ax.set_xlabel("Epoch")
    ax.set_ylabel("Recall@20 trên tập validation")
    ax.set_xscale("log")
    ax.legend(frameon=False, fontsize=9)
    save(fig, "foodcom_val_curve")


def lambda_curve(k: int) -> None:
    """Độ nhạy theo λ trên val, seed 0, lấy từ các lần dò tham số thật. Mỗi điểm là giá trị tốt nhất trên các tham số còn lại của lưới."""
    p = RESULTS / f"tuning_foodcom_k{k}.json"
    if not p.exists():
        return
    trials = json.loads(p.read_text(encoding="utf-8"))["trials"]
    fig, ax = plt.subplots(figsize=(6.8, 3.2))
    for m, mark, style in zip(["SGL", "SimGCL", "GNN+GCL (CE)", "GNN+GCL+Graph"], ["v", "D", "o", "s"], ["-.", "--", ":", "-"]):
        best = {}
        for t in trials:
            if t["model"] == m:
                lam = t["params"]["cl_weight"]
                best[lam] = max(best.get(lam, 0.0), t["val_recall@20"])
        if best:
            pts = sorted(best.items())
            ax.plot(*zip(*pts), label=DISP.get(m, m), color="black", linestyle=style, marker=mark, markersize=4.5, markerfacecolor="white", linewidth=1)
    ax.set_xscale("log")
    ax.set_xlabel("Trọng số tương phản λ (thang log)")
    ax.set_ylabel("Recall@20 trên tập validation")
    ax.legend(frameon=False, fontsize=9)
    save(fig, "foodcom_lambda")


def ablation_fig(k: int) -> None:
    """Các biến thể của mô hình đề xuất: tắt InfoNCE và đổi loại cạnh. Mọi số lấy từ ablation_*.json và summary_*.json."""
    pa, ps = RESULTS / f"ablation_foodcom_k{k}.json", RESULTS / f"summary_foodcom_k{k}.json"
    if not (pa.exists() and ps.exists()):
        return
    ab = json.loads(pa.read_text(encoding="utf-8"))
    sm = json.loads(ps.read_text(encoding="utf-8"))["summary"]
    items = [("LightGCN", sm["LightGCN"]), ("SimGCL, λ=0", ab["SimGCL (λ=0)"]), ("SimGCL", sm["SimGCL"]),
             ("U–I, λ=0", ab["GNN+GCL (CE) (λ=0)"]), ("U–I", sm["GNN+GCL (CE)"]),
             ("Thuộc tính, λ=0", ab["GNN+GCL+Graph (λ=0)"]), ("Chỉ thuộc tính", ab["GNN+GCL+Graph: chỉ nút thuộc tính"]),
             ("Chỉ Item–Item", ab["GNN+GCL+Graph: chỉ cạnh Item–Item"]), ("Thuộc tính + Item–Item", ab["GNN+GCL+Graph: thuộc tính + Item–Item"]),
             ("Mô hình đề xuất", sm["GNN+GCL+Graph"])]
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    means = [v["recall@20"]["mean"] for _, v in items]
    stds = [v["recall@20"]["std"] for _, v in items]
    ax.bar(range(len(items)), means, yerr=stds, color=["white"] + ["#bdbdbd"] * (len(items) - 2) + ["#525252"], edgecolor="black", linewidth=0.7, capsize=2)
    ax.set_xticks(range(len(items)), [n for n, _ in items], rotation=40, ha="right", fontsize=8)
    ax.set_ylabel("Recall@20")
    lo = min(means) - 3 * max(stds)
    ax.set_ylim(max(0, lo), max(means) + 3 * max(stds))
    save(fig, "foodcom_ablation")


def foodcom(k: int) -> None:
    path = RESULTS / f"summary_foodcom_k{k}.json"
    if not path.exists():
        print("Chưa có", path)
        return
    d = json.loads(path.read_text(encoding="utf-8"))
    s = d["summary"]
    grouped_bars(s, ["recall@10", "recall@20", "ndcg@10", "ndcg@20"], ["Recall@10", "Recall@20", "NDCG@10", "NDCG@20"], "foodcom_accuracy", "Giá trị")
    grouped_bars(s, ["precision@20", "mrr@20", "hit@20"], ["Precision@20", "MRR@20", "HitRate@20"], "foodcom_accuracy2", "Giá trị")
    single_panel_bars(s, [("coverage@20", "Coverage@20"), ("novelty@20", "Novelty@20"), ("diversity@20", "Diversity@20")], "foodcom_beyond")
    single_panel_bars(s, [("seconds_per_epoch", "Giây / epoch"), ("train_seconds", "Tổng thời gian train (giây)"), ("peak_gpu_mb", "VRAM đỉnh (MB)")], "foodcom_cost")
    curves(k)
    lambda_curve(k)
    ablation_fig(k)
    e = d["error_analysis"]
    models = [m for m in ORDER if m in e["models"]]
    fig, ax = plt.subplots(figsize=(6.8, 3.2))
    edges = e["user_group_edges"]
    labels = [f"≤{edges[0]:.0f}", f"{edges[0]:.0f}–{edges[1]:.0f}", f"{edges[1]:.0f}–{edges[2]:.0f}", f">{edges[2]:.0f}"]
    w = 0.8 / len(models)
    for j, m in enumerate(models):
        ax.bar(np.arange(4) + (j - (len(models) - 1) / 2) * w, e["models"][m]["recall@20_by_user_quartile"], w, label=DISP.get(m, m),
               color="white" if j == 0 else GRAY[j], edgecolor="black", linewidth=0.7, hatch=HATCH[j])
    ax.set_xticks(range(4), labels)
    ax.set_xlabel("Số tương tác train của user")
    ax.set_ylabel("Recall@20")
    ax.legend(ncol=3, frameon=False, fontsize=9, loc="upper center", bbox_to_anchor=(0.5, 1.22))
    save(fig, "error_by_user_group")
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.2))
    names = ["head_top10pct", "mid_10_50pct", "tail_bottom50pct"]
    show = ["Top 10%", "10–50%", "Dưới 50%"]
    for ax, key, title in ((axes[0], "rec_share_by_item_group", "Tỷ trọng trong danh sách Top-20"), (axes[1], "recall@20_by_item_group", "Recall@20 theo nhóm Item")):
        for j, m in enumerate(models):
            ax.bar(np.arange(3) + (j - (len(models) - 1) / 2) * w, [e["models"][m][key][n] for n in names], w, label=DISP.get(m, m),
                   color="white" if j == 0 else GRAY[j], edgecolor="black", linewidth=0.7, hatch=HATCH[j])
        ax.set_xticks(range(3), show)
        ax.set_title(title, fontsize=10)
    axes[1].legend(frameon=False, fontsize=7.5)
    save(fig, "error_by_item_group")


def redial() -> None:
    p = RESULTS / "redial" / "offline_recommendation.json"
    if p.exists():
        d = json.loads(p.read_text(encoding="utf-8"))
        ks = [1, 5, 10, 20, 50]
        fig, ax = plt.subplots(figsize=(6.8, 3.3))
        marks = ["x", "+", "s", "^", "v", "D", "o"]
        for j, (m, r) in enumerate(d["models"].items()):
            ax.plot(ks, [r[f"recall@{k}"]["mean"] for k in ks], marker=marks[j % 7], markersize=4.5, markerfacecolor="white",
                    color="black", linewidth=0.8, label=DISP.get(m, m))
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xticks(ks, ks)
        ax.set_yticks([0.02, 0.05, 0.1, 0.2, 0.3], ["0,02", "0,05", "0,1", "0,2", "0,3"])
        ax.minorticks_off()
        ax.set_xlabel("K")
        ax.set_ylabel("Recall@K (thang log)")
        ax.legend(frameon=False, fontsize=8, ncol=2)
        save(fig, "redial_recall_curve")
    p = RESULTS / "redial" / "conversation_metrics.json"
    if p.exists():
        d = json.loads(p.read_text(encoding="utf-8"))
        if d["systems"]:
            systems = list(d["systems"])
            fig, axes = plt.subplots(1, 3, figsize=(7.4, 3.0))
            panels = [("ROUGE-L", True, "ROUGE-L"), ("Distinct-2", False, "Distinct-2"), ("Recall@10", True, "Recall@10")]
            for ax, (key, has_ci, title) in zip(axes, panels):
                vals = [d["systems"][s][key]["mean"] if has_ci else d["systems"][s][key] for s in systems]
                err = None
                if has_ci:
                    err = np.array([[v - d["systems"][s][key]["ci95"][0], d["systems"][s][key]["ci95"][1] - v] for v, s in zip(vals, systems)]).T
                ax.bar(range(3), vals, yerr=err, color=["white", "#bdbdbd", "#525252"], edgecolor="black", linewidth=0.7, capsize=3)
                ax.set_xticks(range(3), systems, rotation=25, ha="right", fontsize=8)
                ax.set_title(title, fontsize=10)
            save(fig, "redial_conversation")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=10)
    args = ap.parse_args()
    foodcom(args.k)
    redial()
