"""Mục 2.6.2.5: mọi con số đọc từ results/*.json; thiếu JSON thì ghi rõ chưa có, không điền số."""
from __future__ import annotations

import csv
from pathlib import Path

from content_method import n

ROOT = Path(__file__).resolve().parents[2]
CE = "GNN+GCL (CE)"
PROPOSED = "GNN+GCL+Graph"
ORDER = ["Popularity", "BPR-MF", "LightGCN", "SGL", "SimGCL", CE, PROPOSED]
# Khóa trong JSON giữ nguyên; trong báo cáo dùng tên theo cô: GNN+GCL là khối xếp hạng, GNN+GCL+RAG là cả hệ thống
LABEL = {CE: "GNN+GCL (đồ thị U–I)", PROPOSED: "GNN+GCL (đồ thị thuộc tính)"}


def lab(m: str) -> str:
    return LABEL.get(m, m)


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
    rows = [[lab(m)] + [c[i] for c in cols] for i, m in enumerate(models)]
    return r.table(["Mô hình"] + labels, rows, caption, widths=widths, size=10)


def pval(p: float) -> str:
    return "< 0,001" if p < 0.001 else n(p, 3)


def sign(x: float, nd: int = 1) -> str:
    return ("+" if x >= 0 else "") + n(x, nd)


def overlap(a: dict, b: dict) -> bool:
    return a["ci95"][0] <= b["ci95"][1] and b["ci95"][0] <= a["ci95"][1]


def food_accuracy(r, fig, d, tuning) -> None:
    s = d["summary"]
    ds = d["dataset"]
    imp = d[f"improvement_of_{PROPOSED}"]
    c, ce, l, sm, b, p = s[PROPOSED], s[CE], s["LightGCN"], s["SimGCL"], s["BPR-MF"], s["Popularity"]
    wil = {(w["a"], w["b"]): w for w in d["wilcoxon_ndcg@20"]}
    r.p("**a) Độ chính xác gợi ý trên Food.com.** Mỗi mô hình có tham số học chạy 5 seed (0 đến 4) trên cùng một phép chia dữ liệu; Popularity không có tham số ngẫu nhiên nên chạy 1 lần. Giá trị tốt nhất mỗi cột được in đậm. Mô hình đề xuất là GNN+GCL trên đồ thị thuộc tính; GNN+GCL trên đồ thị U–I (chỉ khách hàng và món) là biến thể để tách tác dụng của nút thuộc tính.", keep=True)
    metric_table(r, s, ["precision@20", "recall@20", "ndcg@20", "mrr@20"], ["Precision@20", "Recall@20", "NDCG@20", "MRR@20"],
                 "Độ chính xác trên tập test Food.com (trung bình ± độ lệch chuẩn)", widths=[4.4, 2.9, 2.9, 2.9, 2.9])
    metric_table(r, s, ["precision@10", "recall@10", "ndcg@10", "mrr@10"], ["Precision@10", "Recall@10", "NDCG@10", "MRR@10"],
                 "Độ chính xác với K = 10", widths=[4.4, 2.9, 2.9, 2.9, 2.9])
    r.p("Hình 2.10 và Hình 2.11 thể hiện các số liệu trên dưới dạng biểu đồ cột, thanh sai số là độ lệch chuẩn qua 5 seed.", keep=True)
    r.fig(fig / "foodcom_accuracy.png", "Recall và NDCG trên Food.com", 15)
    r.fig(fig / "foodcom_accuracy2.png", "Precision, MRR và HitRate trên Food.com", 15)
    rows = [[lab(m)] + [sign(imp[m][k]) + "%" for k in ("precision@20", "recall@20", "ndcg@20", "mrr@20", "coverage@20")]
            for m in ORDER if m != PROPOSED]
    r.table(["So với", "Precision@20", "Recall@20", "NDCG@20", "MRR@20", "Coverage@20"], rows,
            "Mức cải thiện (Improvement) của GNN+GCL (đồ thị thuộc tính) so với từng phương pháp", widths=[4.4, 2.5, 2.5, 2.5, 2.5, 2.5], size=10)
    rows = [[f"{lab(w['a'])} với {lab(w['b'])}", n(w["mean_a"], 4), n(w["mean_b"], 4), pval(w["p_value"])] for w in d["wilcoxon_ndcg@20"]]
    r.table(["Cặp so sánh", "NDCG@20 bên trái", "NDCG@20 bên phải", "Giá trị p"], rows,
            f"Kiểm định Wilcoxon bắt cặp trên NDCG@20 của {dot(d['wilcoxon_ndcg@20'][0]['n_users'])} user", widths=[7.6, 3, 3, 2.6], size=10)
    w_sim, w_lgcn, w_ce, w_cs = wil[(PROPOSED, "SimGCL")], wil[(PROPOSED, "LightGCN")], wil[(PROPOSED, CE)], wil[(CE, "SimGCL")]
    per_user = ds["n_test"] / ds["n_users"]
    r.p("**Nhận xét.**", keep=True)
    r.b([
        f"**Đồ thị có tác dụng.** LightGCN đạt Recall@20 = {n(l['recall@20']['mean'],4)}, cao hơn BPR-MF ({n(b['recall@20']['mean'],4)}) với cùng số tham số. BPR-MF không lan truyền nên chỉ học từ cạnh trực tiếp; Wilcoxon cho p {pval(wil[('LightGCN','BPR-MF')]['p_value'])}.",
        f"**Học tương phản có tác dụng so với LightGCN.** Mô hình đề xuất tăng {n(imp['LightGCN']['recall@20'],1)}% Recall@20 và {n(imp['LightGCN']['ndcg@20'],1)}% NDCG@20 so với LightGCN (p {pval(w_lgcn['p_value'])}). Phần đóng góp riêng của InfoNCE được tách ở mục b.",
        f"**Mô hình đề xuất không khác biệt có ý nghĩa so với SimGCL.** Recall@20 là {pm(c['recall@20'])} so với {pm(sm['recall@20'])} (SimGCL nhỉnh hơn {n(abs(imp['SimGCL']['recall@20']),2)}%), NDCG@20 là {n(c['ndcg@20']['mean'],4)} so với {n(sm['ndcg@20']['mean'],4)} (p = {pval(w_sim['p_value'])}). Các chênh lệch Precision, NDCG, MRR đều dưới 2% và có chiều khác nhau tùy độ đo. Vì vậy **không thể kết luận mô hình đề xuất tốt hơn SimGCL gốc** trên bộ dữ liệu này. Cũng không thấy khác biệt có ý nghĩa giữa đồ thị thuộc tính và đồ thị U–I (p = {pval(w_ce['p_value'])}), giữa đồ thị U–I và SimGCL (p = {pval(w_cs['p_value'])}).",
        f"**Popularity là mức sàn khó vượt.** Recall@20 của Popularity ({n(p['recall@20']['mean'],4)}) thấp hơn SimGCL khoảng {n(100*(1-p['recall@20']['mean']/sm['recall@20']['mean']),0)}%, tức một danh sách không cá nhân hóa đã đạt phần lớn mức của mô hình tốt nhất. Nguyên nhân: {n(100*d['error_analysis']['test_interaction_share_by_item_group']['head_top10pct'],1)}% tương tác test rơi vào 10% Item phổ biến nhất, và phép chia ngẫu nhiên giữ nguyên phân bố này.",
        f"**Giá trị tuyệt đối thấp** vì mỗi user chỉ có trung bình khoảng {n(per_user,1)} Item đúng trong test giữa {dot(ds['n_items'])} Item, và mô hình xếp hạng trên toàn bộ Item chứ không lấy mẫu ứng viên. Các số này không nên so trực tiếp với bài báo dùng bộ dữ liệu khác.",
    ])
    r.p("Hình 2.12 là đường Recall@20 trên validation của seed 0. Dừng sớm là cần thiết vì các mô hình đạt đỉnh ở epoch khác nhau rồi giảm do quá khớp.", keep=True)
    r.fig(fig / "foodcom_val_curve.png", "Recall@20 trên validation theo epoch (seed 0)", 14)


def lambda_sentence(trials, model, eps=None) -> str:
    best = {}
    for t in trials:
        if t["model"] == model and (eps is None or t["params"].get("eps") == eps):
            lam = t["params"]["cl_weight"]
            best[lam] = max(best.get(lam, 0.0), t["val_recall@20"])
    return ", ".join(f"$λ$ = {n(k, 3)} cho {n(v, 4)}" for k, v in sorted(best.items()))


def food_contrastive(r, fig, tuning, ablation, summary) -> None:
    trials = tuning["trials"]
    best = tuning["best"]
    s = summary["summary"]
    rows = [[lab(m), ", ".join(f"{k} = {v}" for k, v in best[m].items())] for m in ("BPR-MF", "LightGCN", "SGL", "SimGCL", CE, PROPOSED)]
    r.p(f"**b) Đóng góp của thành phần tương phản.** Tham số được chọn theo Recall@20 trên tập validation với seed 0, qua {len(trials)} lần chạy; tập test không tham gia. Lưới dò: $λ$ ∈ {{0,005; 0,02; 0,1}} cho SimGCL và mô hình CE, {{0,002; 0,005; 0,01; 0,05}} cho SGL, {{0,005; 0,02}} cho mô hình đề xuất; $β$ ∈ {{0,0001; 0,001}}. Bảng dưới là cấu hình được chọn.", keep=True)
    r.table(["Mô hình", "Cấu hình chọn trên validation"], rows, "Tham số tốt nhất theo validation (Food.com)", widths=[6, 10], size=10)
    r.p(f"Hình 2.13 là độ nhạy theo $λ$ (mỗi điểm là giá trị tốt nhất trên các tham số còn lại). Với SimGCL ($ε$ = 0,1): {lambda_sentence(trials, 'SimGCL', 0.1)}. Giá trị $λ$ được chọn nằm trong khoảng 0,002 đến 0,02; lưới dừng ở 0,1 nên chưa thử $λ$ lớn hơn. Trọng số tương phản vì vậy cần dò lại trên mỗi bộ dữ liệu.", keep=True)
    r.fig(fig / "foodcom_lambda.png", "Độ nhạy của Recall@20 trên validation theo trọng số λ", 14)
    if not ablation:
        r.p("Thí nghiệm tắt InfoNCE chưa có kết quả.")
        return
    rows = []
    for name, target in (("SimGCL (λ=0)", "SimGCL"), (f"{CE} (λ=0)", CE), (f"{PROPOSED} (λ=0)", PROPOSED)):
        o = ablation[name]
        rows.append([lab(target), pm(s[target]["recall@20"]), pm(o["recall@20"]), pm(s[target]["ndcg@20"]), pm(o["ndcg@20"]), pval(o["wilcoxon_vs_full_model"]["p_value"])])
    r.p("**Tắt InfoNCE** nghĩa là đặt $λ$ = 0: chỉ bỏ hạng tử $L_{CL}$, vẫn giữ cross-entropy $L_{CE}$ và điều chuẩn $L_{reg}$, mọi tham số khác giữ nguyên. So sánh có và không có $L_{CL}$ cho biết riêng phần đóng góp của InfoNCE:", keep=True)
    r.table(["Mô hình", "Recall@20, có $L_{CL}$", "Recall@20, $λ$ = 0", "NDCG@20, có $L_{CL}$", "NDCG@20, $λ$ = 0", "p (NDCG@20)"], rows,
            "Thí nghiệm tắt InfoNCE, 5 seed", widths=[4.4, 2.5, 2.5, 2.5, 2.5, 1.9], size=10)
    lg, sm_, o = s["LightGCN"], s["SimGCL"], ablation["SimGCL (λ=0)"]
    r0, r1, r2 = lg["recall@20"]["mean"], o["recall@20"]["mean"], sm_["recall@20"]["mean"]
    share = 100 * (r2 - r1) / (r2 - r0)
    cov = lambda m, key=None: (ablation[key] if key else s[m])["coverage@20"]["mean"]
    r.p(f"Cả ba mô hình đều giảm có ý nghĩa thống kê khi tắt InfoNCE (mọi p < 0,01), nên InfoNCE đóng góp thật. Với SimGCL, Recall@20 đi từ {n(r0,4)} (LightGCN) lên {n(r1,4)} khi chỉ bỏ tầng 0 khỏi biểu diễn cuối và tắt InfoNCE (tăng {n(100*(r1/r0-1),1)}%), rồi lên {n(r2,4)} khi bật InfoNCE (tăng tiếp {n(100*(r2/r1-1),1)}%). Hai mô hình dùng cùng $β$ = 0,001, nên so sánh này sạch. Như vậy **gần như toàn bộ mức tăng của SimGCL so với LightGCN ({n(share,0)}%) đến từ InfoNCE**, không phải từ cách gộp tầng. Lưu ý độ lệch chuẩn của SimGCL ($λ$ = 0) khá lớn ({n(o['recall@20']['std'],4)}). Về độ phủ, InfoNCE kéo Coverage@20 của SimGCL từ {n(cov('SimGCL','SimGCL (λ=0)'),3)} lên {n(cov('SimGCL'),3)}, nhưng với mô hình đồ thị U–I ({n(cov(CE,f'{CE} (λ=0)'),3)} lên {n(cov(CE),3)}) và đồ thị thuộc tính ({n(cov(PROPOSED,f'{PROPOSED} (λ=0)'),3)} xuống {n(cov(PROPOSED),3)}) tác động nhỏ và không cùng chiều.")
    full = s[PROPOSED]
    wil = {(w["a"], w["b"]): w for w in summary["wilcoxon_ndcg@20"]}
    names = [(f"{PROPOSED} (λ=0)", "Đồ thị thuộc tính, $λ$ = 0"), (f"{PROPOSED}: chỉ nút thuộc tính", "Chỉ nút thuộc tính (cấu hình của mô hình đề xuất, chạy lại)"),
             (f"{PROPOSED}: chỉ cạnh Item–Item", "Chỉ cạnh Item–Item"), (f"{PROPOSED}: thuộc tính + Item–Item", "Nút thuộc tính + cạnh Item–Item")]
    rows = [["Đồ thị U–I, không nút thuộc tính", pm(ce_ := s[CE]["recall@20"]), n(s[CE]["ndcg@20"]["mean"], 4), n(s[CE]["coverage@20"]["mean"], 3), pval(wil[(PROPOSED, CE)]["p_value"])]]
    for key, text in names:
        v = ablation[key]
        rows.append([text, pm(v["recall@20"]), n(v["ndcg@20"]["mean"], 4), n(v["coverage@20"]["mean"], 3), pval(v["wilcoxon_vs_full_model"]["p_value"])])
    rows.append(["**Mô hình đề xuất (nút thuộc tính)**", pm(full["recall@20"]), n(full["ndcg@20"]["mean"], 4), n(full["coverage@20"]["mean"], 3), "—"])
    r.p("Các biến thể loại cạnh của đồ thị mở rộng, 5 seed. Cột p là Wilcoxon trên NDCG@20 của từng user so với mô hình đề xuất:", keep=True)
    r.table(["Biến thể", "Recall@20", "NDCG@20", "Coverage@20", "p so với đề xuất"], rows, "Ablation về cấu trúc đồ thị (Food.com)", widths=[6.4, 2.8, 2.2, 2.4, 2.4], size=10)
    r.fig(fig / "foodcom_ablation.png", "Recall@20 của các biến thể (trục tung không bắt đầu từ 0, thanh sai số là độ lệch chuẩn)", 15)
    top = ablation[f"{PROPOSED}: thuộc tính + Item–Item"]
    same = ablation[f"{PROPOSED}: chỉ nút thuộc tính"]
    r.b([
        f"**Mô hình đề xuất được chọn trước khi chạy test.** Cấu hình \"chỉ nút thuộc tính\" thắng trên validation (mục b). Biến thể \"nút thuộc tính + cạnh Item–Item\" có Recall@20 cao nhất ({pm(top['recall@20'])}) nhưng **chỉ được thấy sau khi chạy test, không được chọn bằng validation**, nên báo cáo không dùng nó làm mô hình chính; đây là hướng cần kiểm lại bằng validation trên một lần chia khác trước khi kết luận.",
        f"**Mức dao động giữa các lần chạy.** Biến thể \"chỉ nút thuộc tính\" dùng đúng cấu hình của mô hình đề xuất nhưng cho Recall@20 {pm(same['recall@20'])} so với {pm(full['recall@20'])}, và p = {pval(same['wilcoxon_vs_full_model']['p_value'])}. Phần lệch này do GPU không tất định giữa các lần chạy, và cho biết chênh lệch cỡ 0,001 Recall@20 nằm trong mức nhiễu.",
        "**Đồ thị thuộc tính chưa chứng minh được lợi ích ổn định.** Khi bật InfoNCE, đồ thị thuộc tính và đồ thị U–I cho kết quả không khác biệt có ý nghĩa (bảng trên). Cạnh Item–Item riêng lẻ không tăng so với mô hình đề xuất (p lớn); chỉ khi kết hợp với nút thuộc tính mới thấy mức tăng.",
    ])


def food_beyond(r, fig, s) -> None:
    r.p("**c) Ngoài độ chính xác.** Hình 2.14 và bảng dưới cho thấy một đánh đổi cần nói rõ.", keep=True)
    r.fig(fig / "foodcom_beyond.png", "Coverage, Novelty và Diversity với K = 20", 15)
    metric_table(r, s, ["coverage@20", "novelty@20", "diversity@20"], ["Coverage@20", "Novelty@20 (bit)", "Diversity@20"],
                 "Độ phủ, độ mới và độ đa dạng", widths=[4.6, 3.8, 3.8, 3.8])
    c, l = s[PROPOSED], s["LightGCN"]
    r.p(f"Coverage của mô hình đề xuất là {pm(c['coverage@20'])}, **thấp hơn** LightGCN ({pm(l['coverage@20'])}): mô hình chính xác hơn LightGCN nhưng tập trung vào ít Item hơn. Điều này khác với kỳ vọng thường nêu rằng GCL giúp Item ít phổ biến. Diversity giảm dần khi độ chính xác tăng; Popularity có Diversity cao nhất dù không cá nhân hóa, nên độ đo này không dùng riêng lẻ. Novelty của các mô hình GCL cao hơn Popularity và BPR-MF.")


def param_count(v) -> float:
    return v["mean"] if isinstance(v, dict) else v


def complexity(r, fig, s, ds) -> None:
    edges, m_, n_ = ds["n_train"], ds["n_users"], ds["n_items"]
    batches = -(-edges // 2048)
    ea = ds["n_item_attribute_edges"]
    r.p(f"**d) Độ phức tạp.** Gọi $|E|$ là số cạnh train, $T$ = ⌈$|E|$/$B$⌉ là số batch mỗi epoch, $|E_{{A}}|$ là số cạnh Item–thuộc tính. Ma trận $\\hat{{A}}$ có $2|E|$ phần tử khác không (cộng $2|E_{{A}}|$ khi có nút thuộc tính), nên một lần lan truyền $L$ tầng tốn $O(2|E|Ld)$. Trên Food.com: $|E|$ = {dot(edges)}, $|E_{{A}}|$ = {dot(ea)}, $T$ = {batches}, số tham số của mô hình không có nút thuộc tính $(M+N)d$ = {dot((m_+n_)*64)}.", keep=True)
    r.table(["Mô hình", "Chi phí một batch", "Bộ nhớ", "Ghi chú"], [
        ["BPR-MF", "$O(B M_{n} d)$", "$O((M+N)d)$", "Không lan truyền"],
        ["LightGCN", "$O(2|E|Ld + B M_{n} d)$", "$O((M+N)d + |E|)$", "1 lần lan truyền"],
        ["SGL", "$O(3·2|E|Ld + B M_{n} d + B^{2}d)$", "$O((M+N)d + 3|E|)$", "Thêm $O(|E|)$ mỗi epoch để rút 2 đồ thị con"],
        ["SimGCL", "$O(3·2|E|Ld + B M_{n} d + B^{2}d)$", "$O((M+N)d + |E|)$", "Đồ thị không đổi, thêm phép tạo nhiễu $O((M+N)Ld)$"],
        ["GNN+GCL (đồ thị U–I)", "Như SimGCL, $M_{n}$ > 1", "Như SimGCL", "Chỉ tăng số hạng $B M_{n} d$"],
        ["GNN+GCL (đồ thị thuộc tính)", "$O(3·2(|E|+|E_{A}|)Ld + B M_{n} d + B^{2}d)$", "$O((M+N+|A|)d + |E| + |E_{A}|)$", "Thêm $|A|$ nút thuộc tính và $|E_{A}|$ cạnh"],
    ], "Độ phức tạp lý thuyết", widths=[3.6, 5.2, 4, 3.4], size=10)
    r.p("Số hạng $B^{2}d$ là InfoNCE: mỗi Item/user trong batch so với tất cả các đỉnh khác trong batch. Nếu tính trên toàn đồ thị thì thành $(M+N)^{2}d$, không chạy được trên 4 GB VRAM; đây là lý do tính theo batch. Đánh giá chấm toàn bộ Item nên tốn $O(MNd)$, được chia nhỏ theo khối user. Bảng dưới là số đo thật.", keep=True)
    rows = [[lab(m), n(s[m]["seconds_per_epoch"]["mean"], 2), pm(s[m]["epochs_run"], 0), n(s[m]["best_epoch"]["mean"], 0), pm(s[m]["train_seconds"], 0), n(s[m]["peak_gpu_mb"]["mean"], 0), dot(int(param_count(s[m]["n_params"])))] for m in ORDER]
    r.table(["Mô hình", "Giây/epoch", "Số epoch chạy", "Epoch tốt nhất", "Tổng giây", "VRAM đỉnh (MB)", "Số tham số"], rows,
            "Chi phí đo trên RTX 3050 Laptop", widths=[4.2, 1.9, 2.4, 2.1, 2.4, 2.1, 2.4], size=9)
    r.p("Hình 2.15 thể hiện bảng trên dưới dạng biểu đồ.", keep=True)
    r.fig(fig / "foodcom_cost.png", "Chi phí huấn luyện", 15)
    lg, sm, ce, pr, sg = (s[m]["seconds_per_epoch"]["mean"] for m in ("LightGCN", "SimGCL", CE, PROPOSED, "SGL"))
    r.p(f"Số đo khớp lý thuyết: SimGCL tốn {n(sm/lg,1)} lần LightGCN mỗi epoch, gần với 3 lần lan truyền trên lý thuyết. Tăng $M_{{n}}$ từ 1 lên 10 chỉ thêm {n(100*(ce/sm-1),0)}% thời gian mỗi epoch vì chi phí chính nằm ở lan truyền. Thêm nút thuộc tính làm mỗi epoch chậm hơn {n(pr/ce,1)} lần so với đồ thị U–I, và thêm {dot(int(param_count(s[PROPOSED]['n_params']) - param_count(s[CE]['n_params'])))} tham số (các vector của nút thuộc tính). SGL chậm nhất mỗi epoch ({n(sg,1)} giây, gấp {n(sg/sm,1)} lần SimGCL), phù hợp với việc phải dựng lại hai đồ thị con sau mỗi epoch; nhóm chưa đo riêng thời gian dựng đồ thị con. VRAM đỉnh cao nhất là {n(max(s[m]['peak_gpu_mb']['mean'] for m in ORDER),0)} MB, nhỏ so với 4 GB của GPU. VRAM ở đây là phần bộ nhớ PyTorch cấp phát, không gồm phần của hệ điều hành.")


def errors(r, fig, d) -> None:
    e = d["error_analysis"]
    mod = e["models"]
    c = mod[PROPOSED]
    ed = e["user_group_edges"]
    models = [m for m in ORDER if m in mod]
    r.p("**e) Phân tích lỗi.** Người dùng được chia 4 nhóm theo số tương tác train, Item chia 3 nhóm theo độ phổ biến (top 10%, 10–50%, 50% còn lại). Hình 2.16 và Hình 2.17 là kết quả.", keep=True)
    r.fig(fig / "error_by_user_group.png", "Recall@20 theo nhóm user", 14)
    r.fig(fig / "error_by_item_group.png", "Tỷ trọng gợi ý và Recall@20 theo nhóm Item", 15)
    head, mid, tail = "head_top10pct", "mid_10_50pct", "tail_bottom50pct"
    rows = [[lab(m), n(100*mod[m]["rec_share_by_item_group"][head], 1) + "%", n(mod[m]["recall@20_by_item_group"][head], 4),
             n(mod[m]["recall@20_by_item_group"][mid], 4), n(mod[m]["recall@20_by_item_group"][tail], 4), n(100*mod[m]["users_with_zero_hit@20"], 1) + "%"] for m in models]
    r.table(["Mô hình", "Top-20 thuộc nhóm top 10%", "Recall top 10%", "Recall 10–50%", "Recall 50% còn lại", "User không trúng Item nào"], rows,
            "Lỗi theo nhóm Item", widths=[4.2, 2.6, 2.3, 2.3, 2.3, 2.3], size=10)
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
    rows = [[lab(m)] + [col[i] for col in cols] for i, m in enumerate(models)]
    t = graph["tuned"][CE]
    r.p(f"**g) Xếp hạng phim trên ReDial, không dùng LLM.** Đo trên toàn bộ {dot(o['n_turns'])} lượt gợi ý của tập test. Đồ thị huấn luyện dựng từ tập train chính thức: {dot(graph['n_conversations'])} hội thoại, {dot(graph['n_items'])} phim, {dot(graph['n_edges'])} cạnh. ReDial không có thuộc tính phim nên dùng bản đồ thị U–I của mô hình đề xuất; tham số được dò riêng trên đồ thị này, dùng $λ$ = {n(t['cl_weight'],1)}, $ε$ = {n(t['eps'],1)}, $M_{{n}}$ = {t['negatives']}. RAG-only xếp phim theo các đoạn hội thoại truy xuất được, không dùng đồ thị.", keep=True)
    r.table(["Phương pháp", "Recall@1", "Recall@10", "Recall@50", "NDCG@10", "MRR@10"], rows, "Xếp hạng phim trên ReDial test", widths=[4.2, 2.4, 2.4, 2.4, 2.4, 2.4], size=9)
    r.p("Hình 2.18 là Recall theo K, trục tung theo thang log vì các giá trị chênh nhau nhiều.", keep=True)
    r.fig(fig / "redial_recall_curve.png", "Recall@K của phim trên ReDial test", 14)
    m = o["models"]
    gcl = [m[x]["recall@10"]["mean"] for x in ("SGL", "SimGCL", CE)]
    r.p(f"Mọi phương pháp dùng đồ thị đều hơn Popularity và RAG-only ở K = 10; ba mô hình GCL gần như bằng nhau (Recall@10 từ {n(min(gcl),4)} đến {n(max(gcl),4)}), và cao hơn LightGCN ({n(m['LightGCN']['recall@10']['mean'],4)}). Mức trần do Item đúng nằm ngoài danh mục là {n(o['recall_ceiling_gold_in_catalog'],3)}. Có {o['turns_with_no_known_context_movie']} lượt không có phim ngữ cảnh nào trong danh mục, các lượt này chỉ dùng được độ phổ biến nên kéo kết quả chung xuống.")


def redial_conv(r, fig, cv) -> None:
    s = cv["systems"]
    names = list(s)
    N = cv["n_evaluated_common"]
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
        ["Độ trễ phân vị 95 (giây)"] + [n(s[x]["latency_seconds_p95"], 2) for x in names],
    ]
    meta = cv["meta"]
    ref = cv["reference"]
    ok = cv["n_success_per_system"]
    note = (f"Cả ba hệ thống đều sinh đủ {N} lượt." if N == cv["n_requested"] and all(v == N for v in ok.values()) else
            f"**Số lượt là {N}, không phải {cv['n_requested']} như dự định:** số lượt sinh được của từng hệ thống là {ok}; bảng chỉ so các lượt mà cả ba hệ thống đều có.")
    r.p(f"**h) Chất lượng hội thoại.** Cả ba hệ thống dùng cùng model {meta['llm']}, nhiệt độ {n(meta['temperature'],1)}, trên cùng {N} lượt thoại lấy ngẫu nhiên (seed {meta['sample_seed']}). {note} Khoảng tin cậy (KTC) 95% tính bằng bootstrap.", keep=True)
    r.table(["Độ đo"] + names, rows, f"Đánh giá hội thoại trên {N} lượt của ReDial test", widths=[4.6, 3.8, 3.8, 3.8], size=10)
    r.p("Hình 2.19 thể hiện ba độ đo chính, thanh sai số là KTC 95%.", keep=True)
    r.fig(fig / "redial_conversation.png", "So sánh ba hệ thống hội thoại", 15)
    p, rag, l = s["GNN+GCL+RAG"], s["Vanilla RAG"], s["Vanilla LLM"]
    g = cv["gnn_list_only"]
    olap = overlap(p["Recall@10"], rag["Recall@10"]) and overlap(p["Recall@10"], l["Recall@10"]) and overlap(p["ROUGE-L"], rag["ROUGE-L"]) and overlap(p["ROUGE-L"], l["ROUGE-L"])
    r.b([
        f"**Chưa có bằng chứng để kết luận hệ đầy đủ tốt hơn về độ chính xác gợi ý trong hội thoại.** Recall@10 của GNN+GCL+RAG là {n(p['Recall@10']['mean'],3)}, của Vanilla RAG là {n(rag['Recall@10']['mean'],3)}, của Vanilla LLM là {n(l['Recall@10']['mean'],3)}" + (" (hệ đầy đủ thấp hơn một chút); " if p['Recall@10']['mean'] < min(rag['Recall@10']['mean'], l['Recall@10']['mean']) else "; ") + f"ROUGE-L lần lượt {n(p['ROUGE-L']['mean'],3)}, {n(rag['ROUGE-L']['mean'],3)}, {n(l['ROUGE-L']['mean'],3)}. " + ("Khoảng tin cậy 95% của các giá trị này chồng lấn nhau nhiều, " if olap else "Có ít nhất một cặp khoảng tin cậy không chồng lấn, ") + f"nên với {N} lượt các chênh lệch này không đủ để kết luận ai hơn ai.",
        f"**So với danh sách GNN thuần.** Danh sách top-N của GNN đơn thuần có Recall@1 = {n(g['Recall@1']['mean'],3)}, Recall@5 = {n(g['Recall@5']['mean'],3)}, Recall@10 = {n(g['Recall@10']['mean'],3)}; hệ có LLM chọn và sắp lại từ danh sách đó đạt {n(p['Recall@1']['mean'],3)}, {n(p['Recall@5']['mean'],3)}, {n(p['Recall@10']['mean'],3)}. Chênh lệch lớn nhất ở Recall@1 và nhỏ dần khi K tăng, nên LLM chủ yếu giúp xếp lại phần đầu danh sách; đây là mô tả số đo, nhóm chưa kiểm định riêng.",
        f"**Khác biệt rõ nhất là độ bám danh mục.** {n(p['movie_titles_in_catalog_pct'],1)}% tên phim của GNN+GCL+RAG có trong danh mục, so với {n(l['movie_titles_in_catalog_pct'],1)}% (Vanilla LLM) và {n(rag['movie_titles_in_catalog_pct'],1)}% (Vanilla RAG); {n(p['share_from_gnn_list_pct'],1)}% tên phim lấy từ danh sách GNN. Với nhà hàng, đây là yêu cầu quan trọng vì không được gợi ý món không có trong thực đơn. Cần lưu ý đây là phim trong danh mục ReDial, chưa phải món trong thực đơn.",
        f"**Vì sao LLM thuần vẫn cạnh tranh?** Một cách giải thích có thể là ReDial chủ yếu nói về phim nổi tiếng mà Gemini vốn đã biết; lợi thế này sẽ không còn với thực đơn riêng của nhà hàng. Nhóm chưa kiểm chứng giả thuyết này bằng thí nghiệm.",
        f"**BLEU và ROUGE-L thấp ở cả ba hệ thống**, đúng như nhận xét ở mục 2.6.2.3: đây là so khớp từ với một câu tham chiếu. Câu trả lời thật dài trung bình {n(ref['avg_reply_words'],1)} từ, có Distinct-2 = {n(ref['Distinct-2'],3)}; các hệ thống trả lời dài {n(min(s[x]['avg_reply_words'] for x in names),1)} đến {n(max(s[x]['avg_reply_words'] for x in names),1)} từ.",
    ])
    r.p("**i) Hạn chế của thực nghiệm.**", keep=True)
    hp = ROOT / "docs" / "human_eval" / "phieu_cham.csv"
    rows_h = sum(1 for _ in csv.DictReader(open(hp, encoding="utf-8-sig"))) if hp.exists() else 0
    r.b([
        f"**Chưa có đánh giá của người thật.** Nhóm đã chuẩn bị phiếu chấm mù ({rows_h} dòng, {rows_h // 3} lượt, ba tiêu chí tự nhiên, phù hợp ngữ cảnh, hữu ích, thang 1 đến 5) nhưng chưa có người chấm nên không có số liệu human evaluation; chưa kết luận được về độ hữu ích hay độ tự nhiên.",
        f"**Hội thoại chỉ có {N} lượt** và một lần lấy mẫu (seed {meta['sample_seed']}), một model LLM, nhiệt độ 0,2; khoảng tin cậy còn rộng nên các chênh lệch nhỏ không kết luận được.",
        "Dữ liệu chưa phải dữ liệu nhà hàng: gợi ý đo trên công thức nấu ăn, hội thoại đo trên phim tiếng Anh. Kết quả cho thấy phương pháp chạy được, chưa chứng minh hiệu quả với nhà hàng hay tiếng Việt.",
        "Food.com chia ngẫu nhiên theo từng user nên chưa phản ánh việc dự đoán tương lai. Đồ thị thuộc tính chỉ có nguyên liệu và thẻ; chưa có thuộc tính khẩu vị hay dịp ăn do dữ liệu không có.",
        "Tham số dò trên một seed nên có thể hơi lạc quan với tập validation; tập test không tham gia dò. Kiểm định Wilcoxon lấy mẫu theo user trên điểm trung bình của các seed, không phải theo seed.",
        "Biến thể đồ thị có Recall@20 cao nhất được thấy sau khi chạy test, chưa được chọn bằng validation, nên không được xem là kết quả chính.",
    ])
    r.p("**j) Vì sao mô hình lai có (và chưa có) lợi thế.** Từ các số liệu trên, có thể nói ba điều có bằng chứng và một điều chưa có. Thứ nhất, lan truyền trên đồ thị cải thiện so với phân rã ma trận (LightGCN hơn BPR-MF), vì tín hiệu từ người dùng giống nhau được chuyển qua các Item chung. Thứ hai, InfoNCE là phần đóng góp chính so với LightGCN trong thí nghiệm tắt $λ$ = 0. Thứ ba, ở khối hội thoại, danh sách GNN làm tên phim bám sát danh mục. Điều chưa có bằng chứng là việc mô hình đề xuất vượt SimGCL về độ chính xác, hay hệ đầy đủ vượt hai hệ cơ sở về chất lượng câu trả lời: các chênh lệch đo được nằm trong khoảng sai số.")
    r.p("**Tổng kết.** Trên Food.com, lan truyền trên đồ thị và học tương phản đều cải thiện độ chính xác so với BPR-MF và LightGCN, đổi lại thời gian huấn luyện tăng và độ phủ giảm so với LightGCN. GNN+GCL, kể cả khi thêm nút thuộc tính, chưa cho thấy khác biệt có ý nghĩa so với SimGCL gốc. Trên ReDial, hệ GNN+GCL+RAG giữ tên phim bám sát danh mục, nhưng với số lượt đã đo chưa cho thấy chất lượng câu trả lời hay Recall tốt hơn rõ rệt so với hai hệ thống cơ sở.")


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
