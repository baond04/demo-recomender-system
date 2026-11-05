"""Biểu diễn đồ thị bằng NetworkX cho mục 2.3: thống kê toàn đồ thị và hình một vùng nhỏ quanh một user.

Huấn luyện dùng ma trận thưa CSR trên GPU (xem models.py); NetworkX chỉ dùng để kiểm tra, thống kê và vẽ.
Chạy: python -m pcrs.graph_nx
"""
from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import networkx as nx  # noqa: E402
import numpy as np  # noqa: E402

from .data import OUT_DIR, RESULTS_DIR  # noqa: E402


def build(k: int = 10, only_train: bool = True) -> nx.Graph:
    z = np.load(OUT_DIR / f"foodcom_k{k}.npz", allow_pickle=False)
    g = nx.Graph()
    m, n = int(z["n_users"]), int(z["n_items"])
    names, kinds = z["attr_names"], z["attr_kind"]
    for a, (nm, kd) in enumerate(zip(names, kinds)):
        g.add_node(("a", a), kind=str(kd), name=str(nm))
    for i in range(n):
        g.add_node(("i", i), kind="item", name=str(z["item_name"][i]))
    sel = z["split"] == 0 if only_train else np.ones(len(z["u"]), bool)
    for u, i in zip(z["u"][sel], z["i"][sel]):
        g.add_edge(("u", int(u)), ("i", int(i)), kind="order", weight=1.0)
    for i, a, w in zip(z["attr_item"], z["attr_node"], z["attr_weight"]):
        g.add_edge(("i", int(i)), ("a", int(a)), kind="has", weight=float(w))
    for i, j, w in zip(z["sim_i"], z["sim_j"], z["sim_w"]):
        g.add_edge(("i", int(i)), ("i", int(j)), kind="similar", weight=float(w))
    return g


def stats(g: nx.Graph) -> dict:
    kinds = {}
    for _, d in g.nodes(data=True):
        kinds[d.get("kind", "user")] = kinds.get(d.get("kind", "user"), 0) + 1
    edge_kinds = {}
    for _, _, d in g.edges(data=True):
        edge_kinds[d["kind"]] = edge_kinds.get(d["kind"], 0) + 1
    comps = sorted((len(c) for c in nx.connected_components(g)), reverse=True)
    return {"nodes": g.number_of_nodes(), "edges": g.number_of_edges(), "node_kinds": kinds, "edge_kinds": edge_kinds,
            "connected_components": len(comps), "largest_component_nodes": comps[0]}


def draw_neighbourhood(g: nx.Graph, path, seed: int = 2026, n_items: int = 4, n_attr: int = 3) -> dict:
    rng = np.random.default_rng(seed)
    users = [v for v in g if v[0] == "u" and 8 <= g.degree(v) <= 20]
    user = users[int(rng.integers(len(users)))]
    items = [v for v in g[user] if v[0] == "i"]
    items = [items[j] for j in rng.permutation(len(items))[:n_items]]
    sub = nx.Graph()
    sub.add_node(user, kind="user", name=f"user {user[1]}")
    for it in items:
        sub.add_edge(user, it, kind="order")
        sub.nodes[it].update(g.nodes[it])
        attrs = sorted(((d["weight"], a) for a, d in g[it].items() if a[0] == "a" and g.nodes[a]["kind"] == "ingredient"), reverse=True)[:n_attr]
        for w, a in attrs:
            sub.add_edge(it, a, kind="has")
            sub.nodes[a].update(g.nodes[a])
        sims = sorted(((d["weight"], j) for j, d in g[it].items() if j[0] == "i" and d["kind"] == "similar"), reverse=True)[:1]
        for w, j in sims:
            sub.add_edge(it, j, kind="similar")
            sub.nodes[j].update(g.nodes[j])
    pos = nx.spring_layout(sub, seed=seed, k=0.9)
    color = {"user": "#4C78A8", "item": "#F58518", "ingredient": "#54A24B", "tag": "#B279A2"}
    fig, ax = plt.subplots(figsize=(10, 6.2))
    style = {"order": ("#444444", "solid"), "has": ("#54A24B", "dashed"), "similar": ("#F58518", "dotted")}
    for kind, (c, ls) in style.items():
        nx.draw_networkx_edges(sub, pos, edgelist=[(a, b) for a, b, d in sub.edges(data=True) if d["kind"] == kind], edge_color=c, style=ls, width=1.8, ax=ax)
    for kind, c in color.items():
        nodes = [v for v, d in sub.nodes(data=True) if d.get("kind") == kind]
        nx.draw_networkx_nodes(sub, pos, nodelist=nodes, node_color=c, node_size=900 if kind in ("user", "item") else 500, ax=ax)
    labels = {v: (d["name"][:22] if d.get("kind") != "user" else d["name"]) for v, d in sub.nodes(data=True)}
    nx.draw_networkx_labels(sub, pos, labels, font_size=7, ax=ax)
    ax.axis("off")
    ax.legend(handles=[plt.Line2D([0], [0], marker="o", ls="", color=c, label=l) for l, c in
                       (("User", color["user"]), ("Item (món)", color["item"]), ("Nguyên liệu", color["ingredient"]))]
              + [plt.Line2D([0], [0], color=c, ls=ls, label=l) for l, (c, ls) in
                 zip(("Đặt/đánh giá tốt", "Có nguyên liệu", "Tương đồng khẩu vị"), style.values())], loc="lower right", fontsize=8)
    fig.tight_layout()
    fig.savefig(path.with_suffix(".png"), dpi=200)
    fig.savefig(path.with_suffix(".svg"))
    plt.close(fig)
    return {"user": int(user[1]), "items": [g.nodes[i]["name"] for i in items]}


if __name__ == "__main__":
    from pathlib import Path

    g = build()
    out = stats(g)
    fig_dir = RESULTS_DIR / "figures"
    fig_dir.mkdir(exist_ok=True, parents=True)
    out["example"] = draw_neighbourhood(g, fig_dir / "graph_neighbourhood")
    (RESULTS_DIR / "graph_stats_foodcom_k10.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False))
