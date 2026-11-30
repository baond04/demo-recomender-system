"""Vẽ biểu đồ cột/đường vào results/figures/ từ các file JSON kết quả. Không có JSON thì bỏ qua, không vẽ số giả.

Chạy: python -m crs.plots --k 10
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
HATCH = ["", "///", "...", "xxx", "\\\\\\", "++", "oo", "--", "||"]
GRAY = ["#d9d9d9", "#bdbdbd", "#969696", "#737373", "#525252", "#252525", "#f0f0f0", "#e0e0e0", "#a0a0a0"]
ORDER = ["Popularity", "BPR-MF", "LightGCN", "SGL", "SimGCL", "XSimGCL", "LightGCL", "GNN+GCL+Graph"]
# Tên hiển thị trên hình; khóa trong JSON giữ nguyên
DISP = {"GNN+GCL (CE)": "SimGCL-CE", "GNN+GCL+Graph": "AttrGCL (đề xuất)"}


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










def foodcom(k: int) -> None:
    path = RESULTS / f"summary_foodcom_k{k}.json"
    if not path.exists():
        print("Chưa có", path)
        return
    d = json.loads(path.read_text(encoding="utf-8"))
    s = d["summary"]
    grouped_bars(s, ["precision@20", "recall@20", "ndcg@20", "mrr@20"], ["Precision@20", "Recall@20", "NDCG@20", "MRR@20"], "foodcom_accuracy", "Giá trị")
    e = d["error_analysis"]
    models = [m for m in ORDER if m in e["models"]]
    w = 0.8 / len(models)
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
    p = RESULTS / "redial_e5" / "offline_recommendation.json"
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
    p = RESULTS / "redial_e5" / "conversation_metrics.json"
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


def vi_rag() -> None:
    """RAG tiếng Việt (results/vi_rag_vifood.json): Recall@10 theo loại câu hỏi trên tập test, và tác dụng của lọc ràng buộc."""
    p = RESULTS / "vi_rag_vifood.json"
    if not p.exists():
        return
    d = json.loads(p.read_text(encoding="utf-8"))
    rt = d["retrieval_test"]
    names = list(rt)  # BM25, ba mô hình nhúng, bản lai
    types = [("name_attr", "Tra theo tên"), ("description", "Theo mô tả"), ("ingredient", "Theo nguyên liệu"), ("constraint", "Có ràng buộc")]
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    w = 0.8 / len(names)
    for j, m in enumerate(names):
        ax.bar(np.arange(4) + (j - (len(names) - 1) / 2) * w, [rt[m][t]["recall@10"] for t, _ in types], w, label=m,
               color="white" if j == 0 else GRAY[j], edgecolor="black", linewidth=0.7, hatch=HATCH[j])
    ax.set_xticks(range(4), [lab for _, lab in types])
    ax.set_ylabel("Recall@10 (tập test)")
    ax.legend(ncol=3, frameon=False, fontsize=7, loc="upper center", bbox_to_anchor=(0.5, 1.28))
    save(fig, "vi_rag_recall")
    v = d["constraint_filter"]["variants"]
    keys = list(v)
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.9))
    for ax, (key, title, ci) in zip(axes, [("violation_rate@10", "Không thuộc đáp án", "violation_ci95"),
                                           ("semantic_violation_rate@10", "Vi phạm ràng buộc", "semantic_violation_ci95"),
                                           ("recall@10", "Recall@10", None)]):
        vals = [v[k][key] for k in keys]
        err = np.array([[x - v[k][ci][0], v[k][ci][1] - x] for x, k in zip(vals, keys)]).T if ci else None
        ax.bar(range(2), vals, yerr=err, color=["white", "#737373"], edgecolor="black", linewidth=0.7, capsize=3)
        ax.set_xticks(range(2), ["Top-10", "Lọc cứng"], fontsize=9)
        ax.set_title(title, fontsize=10)
    save(fig, "vi_constraint_filter")


def vi_dialog() -> None:
    """Hội thoại tiếng Việt trên thực đơn 300 món (results/vi_dialog_300.json, vi_dialog_300_before_fix.json): trước/sau khi sửa luật
    theo kiểu gõ, tập test, chỉ 7 loại tình huống có ở cả hai lần chạy (test_core) để so cùng kịch bản."""
    a, b = RESULTS / "vi_dialog_300.json", RESULTS / "vi_dialog_300_before_fix.json"
    if not (a.exists() and b.exists()):
        return
    da, db = (json.loads(p.read_text(encoding="utf-8")) for p in (a, b))
    after, before = da.get("test_core", da["test"])["by_noise"], db["test"]["by_noise"]
    noise = [("sach", "Gõ chuẩn"), ("viet_tat", "Viết tắt"), ("khong_dau", "Không dấu")]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.0))
    for ax, (key, title) in zip(axes, [("intent_accuracy", "Ý định đúng"), ("rec_violation", "Món gợi ý vi phạm")]):
        x = np.arange(len(noise))
        for j, (src, lab) in enumerate([(before, "Trước khi sửa"), (after, "Sau khi sửa")]):
            ax.bar(x + (j - 0.5) * 0.38, [src[k][key] for k, _ in noise], 0.38, label=lab, color=["white", "#737373"][j],
                   edgecolor="black", linewidth=0.7, hatch=HATCH[j])
        ax.set_xticks(x, [lab for _, lab in noise], fontsize=9)
        ax.set_title(title, fontsize=10)
    axes[1].legend(frameon=False, fontsize=8, loc="upper left")
    save(fig, "vi_dialog_noise")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=10)
    args = ap.parse_args()
    foodcom(args.k)
    redial()
    vi_rag()
    vi_dialog()
