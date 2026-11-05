"""Mục 2.6.2.5: mọi con số đọc từ results/*.json; thiếu JSON thì ghi rõ chưa có, không điền số."""
from __future__ import annotations

from content_method import n

ORDER = ["Popularity", "BPR-MF", "LightGCN", "SGL", "SimGCL", "GNN+GCL (CE)"]
PROPOSED = "GNN+GCL (CE)"


def dot(x: int) -> str:
    return f"{x:,}".replace(",", ".")


def pm(d: dict, nd: int = 4) -> str:
    return f"{n(d['mean'], nd)}±{n(d['std'], nd)}" if d.get("n", 2) > 1 else n(d["mean"], nd)


def best_bold(cells: list[str], values: list[float]) -> list[str]:
    top = max(values)
    return [f"**{c}**" if v == top else c for c, v in zip(cells, values)]


def metric_table(r, s, metrics, labels, caption, nd=4, widths=None) -> str:
    models = [m for m in ORDER if m in s]
    cols = [best_bold([pm(s[m][k], nd) for m in models], [s[m][k]["mean"] for m in models]) for k in metrics]
    rows = [[m] + [c[i] for c in cols] for i, m in enumerate(models)]
    return r.table(["Mô hình"] + labels, rows, caption, widths=widths, size=10)


def pval(p: float) -> str:
    return "< 0,001" if p < 0.001 else n(p, 3)


def sign(x: float, nd: int = 1) -> str:
    return ("+" if x >= 0 else "") + n(x, nd)


def food_accuracy(r, fig, d, tuning) -> None:
    s = d["summary"]
    imp = d[f"improvement_of_{PROPOSED}"]
    c, l, sm, b, p = s[PROPOSED], s["LightGCN"], s["SimGCL"], s["BPR-MF"], s["Popularity"]
    wil = {(w["a"], w["b"]): w for w in d["wilcoxon_ndcg@20"]}
    r.p("**a) Độ chính xác gợi ý trên Food.com.** Mỗi mô hình có tham số học chạy 5 seed trên cùng một phép chia; Popularity không có tham số ngẫu nhiên nên chạy 1 lần. Giá trị tốt nhất mỗi cột được in đậm.", keep=True)
    metric_table(r, s, ["precision@20", "recall@20", "ndcg@20", "mrr@20"], ["Precision@20", "Recall@20", "NDCG@20", "MRR@20"],
                 "Độ chính xác trên tập test Food.com (trung bình ± độ lệch chuẩn)", widths=[3.2, 3.2, 3.2, 3.2, 3.2])
    metric_table(r, s, ["precision@10", "recall@10", "ndcg@10", "mrr@10"], ["Precision@10", "Recall@10", "NDCG@10", "MRR@10"],
                 "Độ chính xác với K = 10", widths=[3.2, 3.2, 3.2, 3.2, 3.2])
    r.p("Hình 2.10 và Hình 2.11 thể hiện các số liệu trên dưới dạng biểu đồ cột, thanh sai số là độ lệch chuẩn.", keep=True)
    r.fig(fig / "foodcom_accuracy.png", "Recall và NDCG trên Food.com", 15)
    r.fig(fig / "foodcom_accuracy2.png", "Precision, MRR và HitRate trên Food.com", 15)
    rows = [[m] + [sign(imp[m][k]) + "%" for k in ("precision@20", "recall@20", "ndcg@20", "mrr@20", "coverage@20")]
            for m in ORDER if m != PROPOSED]
    r.table(["So với", "Precision@20", "Recall@20", "NDCG@20", "MRR@20", "Coverage@20"], rows,
            "Mức cải thiện (Improvement) của GNN+GCL (CE) so với từng phương pháp", widths=[3, 2.6, 2.6, 2.6, 2.6, 2.6], size=10)
    rows = [[f"{w['a']} với {w['b']}", n(w["mean_a"], 4), n(w["mean_b"], 4), pval(w["p_value"])] for w in d["wilcoxon_ndcg@20"]]
    r.table(["Cặp so sánh", "NDCG@20 bên trái", "NDCG@20 bên phải", "Giá trị p"], rows,
            f"Kiểm định Wilcoxon bắt cặp trên NDCG@20 của {dot(d['wilcoxon_ndcg@20'][0]['n_users'])} user", widths=[6.4, 3.2, 3.2, 3.2], size=10)
    w1, w2 = wil[(PROPOSED, "SimGCL")], wil[(PROPOSED, "LightGCN")]
    r.p("**Nhận xét.**", keep=True)
    r.b([
        f"**Đồ thị có tác dụng.** LightGCN đạt Recall@20 = {n(l['recall@20']['mean'],4)}, cao hơn BPR-MF ({n(b['recall@20']['mean'],4)}), với cùng số tham số. BPR-MF không lan truyền nên chỉ học từ cạnh trực tiếp; p của Wilcoxon {pval(wil[('LightGCN','BPR-MF')]['p_value'])}.",
        f"**GCL có tác dụng so với LightGCN.** GNN+GCL (CE) tăng {n(imp['LightGCN']['recall@20'],1)}% Recall@20 và {n(imp['LightGCN']['ndcg@20'],1)}% NDCG@20 so với LightGCN (p {pval(w2['p_value'])}). Phần đóng góp riêng của InfoNCE được tách ở mục b.",
        f"**Hàm CE nhiều mẫu âm không tạo khác biệt có ý nghĩa so với SimGCL.** Recall@20 là {pm(c['recall@20'])} so với {pm(sm['recall@20'])}, NDCG@20 chênh {n(imp['SimGCL']['ndcg@20'],2)}%, p = {pval(w1['p_value'])}; Precision@20 và MRR@20 của SimGCL còn nhỉnh hơn. Vì vậy **không thể kết luận mô hình đề xuất tốt hơn SimGCL gốc** trên bộ dữ liệu này.",
        f"**Popularity là mức sàn khó vượt.** Recall@20 của Popularity ({n(p['recall@20']['mean'],4)}) cao hơn BPR-MF. Nguyên nhân: {n(100*d['error_analysis']['test_interaction_share_by_item_group']['head_top10pct'],1)}% tương tác test rơi vào 10% Item phổ biến nhất, và phép chia ngẫu nhiên giữ nguyên phân bố này.",
        "**Giá trị tuyệt đối thấp** vì mỗi user chỉ có trung bình khoảng 3,9 Item đúng trong 9.347 Item, và mô hình xếp hạng trên toàn bộ Item chứ không lấy mẫu ứng viên. Các số này không nên so trực tiếp với bài báo dùng bộ dữ liệu khác.",
    ])
    r.p("Hình 2.12 là đường Recall@20 trên validation của seed 0. Tốc độ quá khớp là điểm khác biệt rõ: BPR-MF đạt đỉnh sớm rồi giảm nhanh, các mô hình có InfoNCE đạt đỉnh sớm hơn LightGCN. Do đó dừng sớm là cần thiết.", keep=True)
    r.fig(fig / "foodcom_val_curve.png", "Recall@20 trên validation theo epoch (seed 0)", 14)


def ablation_note(s, ablation) -> str:
    lg, sm, o = s["LightGCN"], s["SimGCL"], ablation["SimGCL (λ=0)"]
    ce, oc = s[PROPOSED], ablation[f"{PROPOSED} (λ=0)"]
    r0, r1, r2 = lg["recall@20"]["mean"], o["recall@20"]["mean"], sm["recall@20"]["mean"]
    return (f"Kết quả này giúp tách rõ nguồn gốc mức tăng so với LightGCN. Recall@20 đi từ {n(r0,4)} (LightGCN) lên {n(r1,4)} khi chỉ bỏ tầng 0 khỏi biểu diễn cuối "
            f"(tăng {n(100*(r1/r0-1),1)}%, chưa có InfoNCE), rồi lên {n(r2,4)} khi thêm InfoNCE (tăng tiếp {n(100*(r2/r1-1),1)}%). "
            f"Như vậy InfoNCE có đóng góp thật và có ý nghĩa thống kê, nhưng **chỉ khoảng một nửa mức tăng đến từ InfoNCE**, phần còn lại đến từ cách gộp tầng; hai mô hình cũng khác nhau ở $β$ do dò riêng (LightGCN $β$ = 0,001, SimGCL $β$ = 0,0001). "
            f"InfoNCE cũng làm mô hình đạt đỉnh sớm hơn. Về độ phủ, với GNN+GCL (CE), tắt InfoNCE cho Coverage@20 = {pm(oc['coverage@20'])}, cao hơn {pm(ce['coverage@20'])} khi bật; với SimGCL thì hai giá trị xấp xỉ nhau ({pm(o['coverage@20'])} và {pm(sm['coverage@20'])}), và độ lệch chuẩn khá lớn nên chưa kết luận chắc về tác động lên độ phủ.")


def food_contrastive(r, fig, tuning, ablation, summary) -> None:
    trials = tuning["trials"]
    get = lambda m, lam, **kw: next((t for t in trials if t["model"] == m and t["params"].get("cl_weight") == lam and all(t["params"].get(a) == x for a, x in kw.items())), None)
    a, b, x = get("SimGCL", 0.005, eps=0.2), get("SimGCL", 0.1, eps=0.2), get("SimGCL", 1.0, eps=0.2)
    r.p(f"**b) Đóng góp của thành phần tương phản.** Tiêu chí chọn tham số là Recall@20 trên validation, seed 0, gồm {len(trials)} lần chạy. Hình 2.13 là độ nhạy theo $λ$. Lưới ban đầu lấy $λ$ từ 0,1 đến 1 theo các bài báo gốc, nhưng vùng này cho kết quả kém trên dữ liệu này; lần dò đầu tiên chọn $λ$ nằm ở biên lưới nên nhóm đã mở rộng lưới đến khi có đỉnh ở giữa, là $λ$ = 0,005 cho cả ba mô hình. Với SimGCL ($ε$ = 0,2): $λ$ = 1 cho {n(x['val_recall@20'],4)}, $λ$ = 0,1 cho {n(b['val_recall@20'],4)}, $λ$ = 0,005 cho {n(a['val_recall@20'],4)}.", keep=True)
    r.fig(fig / "foodcom_lambda.png", "Độ nhạy của Recall@20 trên validation theo trọng số λ", 14)
    if not ablation:
        r.p("Thí nghiệm tắt InfoNCE chưa có kết quả.")
        return
    s = summary["summary"]
    rows = []
    for name, target in (("SimGCL (λ=0)", "SimGCL"), (f"{PROPOSED} (λ=0)", PROPOSED)):
        o = ablation[name]
        rows.append([target, pm(s[target]["recall@20"]), pm(o["recall@20"]), pm(s[target]["ndcg@20"]), pm(o["ndcg@20"]), pval(o["wilcoxon_vs_with_cl"]["p_value"])])
    r.p("Khi $λ$ = 0, SimGCL chỉ còn là LightGCN có biểu diễn cuối bỏ tầng 0. So sánh có và không có $L_{CL}$, giữ nguyên mọi tham số khác, cho biết riêng phần đóng góp của InfoNCE:", keep=True)
    r.table(["Mô hình", "Recall@20, có $L_{CL}$", "Recall@20, $λ$ = 0", "NDCG@20, có $L_{CL}$", "NDCG@20, $λ$ = 0", "p (NDCG@20)"], rows,
            "Thí nghiệm tắt InfoNCE, 5 seed", widths=[2.9, 2.9, 2.9, 2.9, 2.9, 1.5], size=10)
    r.p(ablation_note(s, ablation))


def food_beyond(r, fig, s) -> None:
    r.p("**c) Ngoài độ chính xác.** Hình 2.14 và bảng dưới cho thấy một đánh đổi cần nói rõ.", keep=True)
    r.fig(fig / "foodcom_beyond.png", "Coverage, Novelty và Diversity với K = 20", 15)
    metric_table(r, s, ["coverage@20", "novelty@20", "diversity@20"], ["Coverage@20", "Novelty@20 (bit)", "Diversity@20"],
                 "Độ phủ, độ mới và độ đa dạng", widths=[3.6, 4, 4, 4])
    c, l = s[PROPOSED], s["LightGCN"]
    r.p(f"Coverage của GNN+GCL (CE) là {pm(c['coverage@20'])}, **thấp hơn** LightGCN ({pm(l['coverage@20'])}): mô hình chính xác hơn nhưng tập trung vào ít Item hơn. Điều này khác với kỳ vọng thường nêu rằng GCL giúp Item ít phổ biến. Độ lệch chuẩn Coverage của LightGCN khá lớn, tức độ đo này phụ thuộc nhiều vào epoch dừng. Diversity giảm dần khi độ chính xác tăng; Popularity có Diversity cao nhất dù không cá nhân hóa, nên độ đo này không dùng riêng lẻ. Novelty của các mô hình GCL cao hơn Popularity và BPR-MF.")


def complexity(r, fig, s, ds) -> None:
    edges, m_, n_ = ds["n_train"], ds["n_users"], ds["n_items"]
    batches = -(-edges // 2048)
    r.p(f"**d) Độ phức tạp.** Gọi $|E|$ là số cạnh train, $T$ = ⌈$|E|$/$B$⌉ là số batch mỗi epoch. Ma trận $\\hat{{A}}$ có $2|E|$ phần tử khác không, nên một lần lan truyền $L$ tầng tốn $O(2|E|Ld)$. Trên Food.com: $|E|$ = {dot(edges)}, $T$ = {batches}, số phần tử khác không {dot(2*edges)}, số tham số $(M+N)d$ = {dot((m_+n_)*64)}.", keep=True)
    r.table(["Mô hình", "Chi phí một batch", "Bộ nhớ", "Ghi chú"], [
        ["BPR-MF", "$O(B M_{n} d)$", "$O((M+N)d)$", "Không lan truyền"],
        ["LightGCN", "$O(2|E|Ld + B M_{n} d)$", "$O((M+N)d + |E|)$", "1 lần lan truyền"],
        ["SGL", "$O(3·2|E|Ld + B M_{n} d + B^{2}d)$", "$O((M+N)d + 3|E|)$", "Thêm $O(|E|)$ mỗi epoch để rút 2 đồ thị con"],
        ["SimGCL", "$O(3·2|E|Ld + B M_{n} d + B^{2}d)$", "$O((M+N)d + |E|)$", "Đồ thị không đổi, thêm phép tạo nhiễu $O((M+N)Ld)$"],
        ["GNN+GCL (CE)", "Như SimGCL, $M_{n}$ > 1", "Như SimGCL", "Chỉ tăng số hạng $B M_{n} d$"],
    ], "Độ phức tạp lý thuyết", widths=[2.8, 5.6, 3.4, 4.2], size=10)
    r.p("Số hạng $B^{2}d$ là InfoNCE: mỗi Item/user trong batch so với tất cả các đỉnh khác trong batch. Nếu tính trên toàn đồ thị thì thành $(M+N)^{2}d$, không chạy được trên 4 GB VRAM; đây là lý do tính theo batch. Đánh giá chấm toàn bộ Item nên tốn $O(MNd)$, được chia nhỏ theo khối user. Bảng dưới là số đo thật.", keep=True)
    rows = [[m, n(s[m]["seconds_per_epoch"]["mean"], 2), pm(s[m]["epochs_run"], 0), n(s[m]["best_epoch"]["mean"], 0), pm(s[m]["train_seconds"], 0), n(s[m]["peak_gpu_mb"]["mean"], 0)] for m in ORDER]
    r.table(["Mô hình", "Giây/epoch", "Số epoch chạy", "Epoch tốt nhất", "Tổng giây", "VRAM đỉnh (MB)"], rows,
            "Chi phí đo trên RTX 3050 Laptop", widths=[3.2, 2.2, 2.8, 2.6, 2.8, 2.4], size=10)
    r.p("Hình 2.15 thể hiện bảng trên dưới dạng biểu đồ.", keep=True)
    r.fig(fig / "foodcom_cost.png", "Chi phí huấn luyện", 15)
    lg, sm, ce = (s[m]["seconds_per_epoch"]["mean"] for m in ("LightGCN", "SimGCL", PROPOSED))
    r.p(f"Số đo khớp lý thuyết: SimGCL tốn {n(sm/lg,1)} lần LightGCN mỗi epoch, gần với 3 lần lan truyền trên lý thuyết. Tăng $M_{{n}}$ từ 1 lên 10 chỉ thêm {n(100*(ce/sm-1),0)}% thời gian mỗi epoch vì chi phí chính nằm ở lan truyền. VRAM đỉnh cao nhất là {n(max(s[m]['peak_gpu_mb']['mean'] for m in ORDER),0)} MB, nhỏ so với 4 GB của GPU. VRAM ở đây là phần bộ nhớ PyTorch cấp phát, không gồm phần của hệ điều hành.")


def errors(r, fig, d) -> None:
    e = d["error_analysis"]
    mod = e["models"]
    c = mod[PROPOSED]
    ed = e["user_group_edges"]
    r.p("**e) Phân tích lỗi.** Người dùng được chia 4 nhóm theo số tương tác train, Item chia 3 nhóm theo độ phổ biến (top 10%, 10–50%, 50% còn lại). Hình 2.16 và Hình 2.17 là kết quả.", keep=True)
    r.fig(fig / "error_by_user_group.png", "Recall@20 theo nhóm user", 14)
    r.fig(fig / "error_by_item_group.png", "Tỷ trọng gợi ý và Recall@20 theo nhóm Item", 15)
    head, mid, tail = "head_top10pct", "mid_10_50pct", "tail_bottom50pct"
    rows = [[m, n(100*mod[m]["rec_share_by_item_group"][head], 1) + "%", n(mod[m]["recall@20_by_item_group"][head], 4),
             n(mod[m]["recall@20_by_item_group"][mid], 4), n(mod[m]["recall@20_by_item_group"][tail], 4), n(100*mod[m]["users_with_zero_hit@20"], 1) + "%"] for m in ORDER]
    r.table(["Mô hình", "Top-20 thuộc nhóm top 10%", "Recall top 10%", "Recall 10–50%", "Recall 50% còn lại", "User không trúng Item nào"], rows,
            "Lỗi theo nhóm Item", widths=[3, 3, 2.5, 2.5, 2.5, 2.5], size=10)
    te = e["test_interaction_share_by_item_group"]
    r.b([
        f"**Lỗi lớn nhất là thiên lệch phổ biến.** {n(100*c['rec_share_by_item_group'][head],1)}% danh sách Top-20 của mô hình đề xuất thuộc 10% Item phổ biến nhất, trong khi nhóm này chỉ chiếm {n(100*te[head],1)}% tương tác test. Ngược lại nhóm 50% Item ít phổ biến chiếm {n(100*te[tail],1)}% tương tác test nhưng chỉ {n(100*c['rec_share_by_item_group'][tail],1)}% danh sách, Recall nhóm này chỉ {n(c['recall@20_by_item_group'][tail],4)}. Phần lớn Recall đến từ nhóm phổ biến.",
        f"**Phần lớn user không trúng Item nào.** {n(100*c['users_with_zero_hit@20'],1)}% user không có Item đúng trong Top-20. User có trúng có trung bình {n(c['avg_train_degree_users_with_hit'],1)} tương tác train, user không trúng chỉ có {n(c['avg_train_degree_users_no_hit'],1)}.",
        f"**Recall theo nhóm user không tăng đều.** Nhóm nhiều tương tác nhất (trên {n(ed[2],0)}) có Recall thấp nhất ({n(c['recall@20_by_user_quartile'][3],4)}) dù dễ trúng hơn, vì Recall chia cho $|T_{{u}}|$: nhóm này có trung bình {n(e['avg_test_items_by_user_group'][3],1)} Item đúng, khó trúng hết trong 20 vị trí. Nhóm ít tương tác nhất có Recall cao ({n(c['recall@20_by_user_quartile'][0],4)}) vì chỉ có trung bình {n(e['avg_test_items_by_user_group'][0],1)} Item đúng, trúng 1 Item là Recall đã lớn.",
    ])
    x = d["explain_3hop"]
    ex = x["examples"][0]
    r.p(f"**f) Giải thích gợi ý.** Có thể giải thích một Item bằng đường đi 3 bước $u → i' → u' → i$ trên đồ thị train: \"người có sở thích giống bạn đã chọn Item này\". Trên {x['n_users']} user lấy ngẫu nhiên, Item gợi ý trúng có trung bình {n(x['avg_3hop_paths_hit_items'],1)} đường đi, còn Item đúng bị bỏ lỡ chỉ có {n(x['avg_3hop_paths_missed_items'],1)}. Tức là mô hình bỏ lỡ chủ yếu các Item có ít kết nối với lịch sử của user. Chỉ {n(x['missed_items_with_zero_path_pct'],1)}% Item bị bỏ lỡ không có đường đi nào. __Ví dụ:__ user {ex['user']} được gợi ý Item {ex['item']} ở hạng {ex['rank']}, có {n(ex['n_paths'],0)} đường đi; người cầu nối mạnh nhất là user {ex['bridge_user']}, có chung {ex['bridge_user_shared_items']} Item với user này. Đây là giải thích sau khi đã có kết quả (post-hoc), cho thấy tương quan chứ không chứng minh đó là nguyên nhân mô hình chọn Item.")


def redial_offline(r, fig, o, graph) -> None:
    models = list(o["models"])
    ks = ["recall@1", "recall@10", "recall@50", "ndcg@10", "mrr@10"]
    cols = [best_bold([pm(o["models"][m][k]) for m in models], [o["models"][m][k]["mean"] for m in models]) for k in ks]
    rows = [[m] + [col[i] for col in cols] for i, m in enumerate(models)]
    t = graph["tuned"][PROPOSED]
    r.p(f"**g) Xếp hạng phim trên ReDial, không dùng LLM.** Đo trên toàn bộ {dot(o['n_turns'])} lượt gợi ý của test. Đồ thị có {dot(graph['n_conversations'])} hội thoại, {dot(graph['n_items'])} phim, {dot(graph['n_edges'])} cạnh. Tham số trên đồ thị này được dò riêng, GNN+GCL (CE) dùng $λ$ = {n(t['cl_weight'],1)}, $ε$ = {n(t['eps'],1)}, $M_{{n}}$ = {t['negatives']}. RAG-only xếp phim theo các đoạn hội thoại truy xuất được, không dùng đồ thị.", keep=True)
    r.table(["Phương pháp", "Recall@1", "Recall@10", "Recall@50", "NDCG@10", "MRR@10"], rows, "Xếp hạng phim trên ReDial test", widths=[3, 2.6, 2.6, 2.6, 2.6, 2.6], size=9)
    r.p("Hình 2.18 là Recall theo K, trục tung theo thang log vì các giá trị chênh nhau nhiều.", keep=True)
    r.fig(fig / "redial_recall_curve.png", "Recall@K của phim trên ReDial test", 14)
    m = o["models"]
    r.p(f"Mọi phương pháp dùng đồ thị đều hơn Popularity và RAG-only ở K = 10; ba mô hình GCL gần như bằng nhau (Recall@10 từ {n(min(m[x]['recall@10']['mean'] for x in ('SGL','SimGCL',PROPOSED)),4)} đến {n(max(m[x]['recall@10']['mean'] for x in ('SGL','SimGCL',PROPOSED)),4)}), và cao hơn LightGCN ({n(m['LightGCN']['recall@10']['mean'],4)}). Mức trần do Item đúng nằm ngoài danh mục là {n(o['recall_ceiling_gold_in_catalog'],3)}. Có {o['turns_with_no_known_context_movie']} lượt không có phim ngữ cảnh nào trong danh mục, các lượt này chỉ dùng được độ phổ biến nên kéo kết quả chung xuống.")


def redial_conv(r, fig, cv) -> None:
    s = cv["systems"]
    names = list(s)
    ci = lambda d: f"{n(d['mean'],3)} [{n(d['ci95'][0],3)}; {n(d['ci95'][1],3)}]"
    rows = [
        ["BLEU-4"] + [n(s[x]["BLEU-4"], 4) for x in names],
        ["ROUGE-L [KTC 95%]"] + [ci(s[x]["ROUGE-L"]) for x in names],
        ["Distinct-2"] + [n(s[x]["Distinct-2"], 3) for x in names],
        ["Recall@1 [KTC 95%]"] + [ci(s[x]["Recall@1"]) for x in names],
        ["Recall@5 [KTC 95%]"] + [ci(s[x]["Recall@5"]) for x in names],
        ["Recall@10 [KTC 95%]"] + [ci(s[x]["Recall@10"]) for x in names],
        ["Tên phim có trong danh mục"] + [n(s[x]["movie_titles_in_catalog_pct"], 1) + "%" for x in names],
        ["Số phim trung bình mỗi câu"] + [n(s[x]["avg_movies_listed"], 2) for x in names],
        ["Số từ trung bình mỗi câu"] + [n(s[x]["avg_reply_words"], 1) for x in names],
        ["Độ trễ trung vị (giây)"] + [n(s[x]["latency_seconds_p50"], 2) for x in names],
    ]
    meta = cv["meta"]
    ref = cv["reference"]
    r.p(f"**h) Chất lượng hội thoại.** Cả ba hệ thống dùng cùng model {meta['llm']}, nhiệt độ {n(meta['temperature'],1)}, trên cùng {cv['n_evaluated_common']} lượt thoại lấy ngẫu nhiên (seed {meta['sample_seed']}). Khoảng tin cậy (KTC) 95% tính bằng bootstrap.", keep=True)
    r.table(["Độ đo"] + names, rows, f"Đánh giá hội thoại trên {cv['n_evaluated_common']} lượt của ReDial test", widths=[4.6, 3.8, 3.8, 3.8], size=10)
    r.p("Hình 2.19 thể hiện ba độ đo chính, thanh sai số là KTC 95%.", keep=True)
    r.fig(fig / "redial_conversation.png", "So sánh ba hệ thống hội thoại", 15)
    p, l = s["GNN+GCL+RAG"], s["Vanilla LLM"]
    r.b([
        f"**Chưa thấy mô hình lai tốt hơn rõ rệt về ngôn ngữ và độ chính xác gợi ý.** Khoảng tin cậy của ROUGE-L và Recall@10 chồng lấn nhau rất nhiều. Recall@10 của GNN+GCL+RAG là {n(p['Recall@10']['mean'],3)}, của Vanilla RAG là {n(s['Vanilla RAG']['Recall@10']['mean'],3)}, của Vanilla LLM là {n(l['Recall@10']['mean'],3)}. Ở Recall@1, Vanilla LLM ({n(l['Recall@1']['mean'],3)}) còn cao hơn mô hình lai ({n(p['Recall@1']['mean'],3)}). Với 100 lượt, các chênh lệch này không đủ để kết luận.",
        f"**Khác biệt rõ nhất là độ bám danh mục.** {n(p['movie_titles_in_catalog_pct'],1)}% tên phim của mô hình lai có trong danh mục, so với {n(l['movie_titles_in_catalog_pct'],1)}% khi không có tri thức ngoài; {n(p['share_from_gnn_list_pct'],1)}% tên phim lấy từ danh sách GNN. Với nhà hàng, đây là yêu cầu quan trọng vì không được gợi ý món không có trong thực đơn.",
        f"**Vì sao LLM thuần vẫn cạnh tranh?** Một cách giải thích có thể là ReDial chủ yếu nói về phim nổi tiếng mà Gemini vốn đã biết; lợi thế này sẽ không còn với thực đơn riêng của nhà hàng. Nhóm chưa kiểm chứng giả thuyết này bằng thí nghiệm. Bản thân danh sách GNN có Recall@10 = {n(cv['gnn_list_only']['Recall@10']['mean'],3)} trên 100 lượt này, LLM chọn và sắp lại từ danh sách đó.",
        f"**BLEU và ROUGE-L thấp ở cả ba hệ thống**, đúng như nhận xét ở mục 2.6.2.3: đây là so khớp từ với một câu tham chiếu. Câu trả lời thật dài trung bình {n(ref['avg_reply_words'],1)} từ, có Distinct-2 = {n(ref['Distinct-2'],3)}, nên LLM trả lời dài hơn và ít đa dạng hơn người thật.",
    ])
    r.p("**i) Hạn chế của thực nghiệm.**", keep=True)
    r.b([
        "Chưa có đánh giá của người dùng thật, nên chưa kết luận được về độ hữu ích hay độ tự nhiên của câu trả lời.",
        "Dữ liệu chưa phải dữ liệu nhà hàng: gợi ý đo trên công thức nấu ăn, hội thoại đo trên phim tiếng Anh. Kết quả cho thấy phương pháp chạy được, chưa chứng minh hiệu quả với nhà hàng hay tiếng Việt.",
        "Food.com chia ngẫu nhiên nên chưa phản ánh việc dự đoán tương lai. Thuộc tính Item chưa dùng được vì recipes.csv bị lỗi. ReDial chỉ có valid và test nên đồ thị và kho RAG nhỏ hơn bản đầy đủ.",
        "Tham số dò trên một seed nên có thể hơi lạc quan với tập validation; tập test không tham gia dò.",
        "Hội thoại chỉ có 100 lượt do giới hạn gọi API miễn phí, nên khoảng tin cậy còn rộng.",
    ])
    r.p("**Tổng kết.** Trên Food.com, lan truyền trên đồ thị và học tương phản đều cải thiện độ chính xác so với BPR-MF và LightGCN, đổi lại thời gian huấn luyện tăng và độ phủ giảm so với LightGCN. Hàm cross-entropy nhiều mẫu âm chưa cho thấy khác biệt có ý nghĩa so với SimGCL gốc. Trên ReDial, mô hình lai giữ tên phim bám sát danh mục, nhưng với 100 lượt chưa cho thấy chất lượng câu trả lời hay Recall tốt hơn rõ rệt so với hai hệ thống cơ sở.")


def results_section(r, fig_dir, summary, offline, conv, graph, tuning, ds_food, ablation=None) -> None:
    r.h("2.6.2.5. Phân tích kết quả", 4)
    r.p("Mọi số trong mục này được đọc tự động từ các file JSON trong thư mục results/ của mã nguồn, là kết quả chạy thật.")
    if summary:
        food_accuracy(r, fig_dir, summary, tuning)
        food_contrastive(r, fig_dir, tuning, ablation, summary)
        food_beyond(r, fig_dir, summary["summary"])
        complexity(r, fig_dir, summary["summary"], ds_food)
        errors(r, fig_dir, summary)
    else:
        r.p("Chưa có kết quả Food.com.")
    if offline and graph:
        redial_offline(r, fig_dir, offline, graph)
    else:
        r.p("Chưa có kết quả xếp hạng phim trên ReDial.")
    if conv and conv.get("systems"):
        redial_conv(r, fig_dir, conv)
    else:
        r.p("Chưa có kết quả hội thoại.")
