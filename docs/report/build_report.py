"""Tạo báo cáo Word từ results/*.json. Chạy: python docs/report/build_report.py"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.shared import Cm, Pt  # noqa: E402

from content_method import chapter1, chapter2_method  # noqa: E402
from content_results import results_section  # noqa: E402
from docx_lib import Report  # noqa: E402

RES = ROOT / "results"
FIG = ROOT / "docs" / "diagrams"
OUT = Path(os.environ["REPORT_OUT"]) if os.environ.get("REPORT_OUT") else ROOT / "docs" / "BAO_CAO_DEMO_TRO_LY_HOI_THOAI_AI.docx"
REPO_URL = "https://github.com/baond04/demo-recomender-system/tree/revise/pcrs-gpu"
DRAWIO_URL = "docs/diagrams/pcrs_diagrams.drawio"

REFERENCES = [
    "Z. Qiu, L. Luo, Z. Zhao, S. Pan, A. W.-C. Liew. Graph Retrieval-Augmented LLM for Conversational Recommendation Systems. PAKDD 2025. arXiv:2503.06430.",
    "S. Liang, X. Wang, Y. Zhang, J. Zhou. GraphRAG-IRL: Personalized Recommendation with Graph-Grounded Inverse Reinforcement Learning and LLM Re-ranking. arXiv:2604.19128, 2026.",
    "R. Li, S. E. Kahou, H. Schulz, V. Michalski, L. Charlin, C. Pal. Towards Deep Conversational Recommendations. NeurIPS 2018.",
    "S. Moon, P. Shah, A. Kumar, R. Subba. OpenDialKG: Explainable Conversational Reasoning with Attention-based Walks over Knowledge Graphs. ACL 2019.",
    "Q. Chen, J. Lin, Y. Zhang, M. Ding, Y. Cen, H. Yang, J. Tang. Towards Knowledge-Based Recommender Dialog System. EMNLP 2019.",
    "K. Zhou, W. X. Zhao, S. Bian, Y. Zhou, J.-R. Wen, J. Yu. Improving Conversational Recommender Systems via Knowledge Graph based Semantic Fusion. KDD 2020.",
    "N. Reimers, I. Gurevych. Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks. EMNLP 2019.",
    "X. He, K. Deng, X. Wang, Y. Li, Y. Zhang, M. Wang. LightGCN: Simplifying and Powering Graph Convolution Network for Recommendation. SIGIR 2020.",
    "J. Yu, H. Yin, X. Xia, T. Chen, L. Cui, Q. V. H. Nguyen. Are Graph Augmentations Necessary? Simple Graph Contrastive Learning for Recommendation. SIGIR 2022.",
    "J. Wu, X. Wang, F. Feng, X. He, L. Chen, J. Lian, X. Xie. Self-supervised Graph Learning for Recommendation. SIGIR 2021.",
    "S. Rendle, C. Freudenthaler, Z. Gantner, L. Schmidt-Thieme. BPR: Bayesian Personalized Ranking from Implicit Feedback. UAI 2009.",
    "Y. A. Malkov, D. A. Yashunin. Efficient and Robust Approximate Nearest Neighbor Search Using Hierarchical Navigable Small World Graphs. IEEE TPAMI, 2020.",
    "J. Carbonell, J. Goldstein. The Use of MMR, Diversity-Based Reranking for Reordering Documents and Producing Summaries. SIGIR 1998.",
    "PAR Technology. Khảo sát người tiêu dùng về AI trong nhà hàng, 2026 (khảo sát do doanh nghiệp thực hiện). https://www.qsrmagazine.com/news/par-technology-releases-industry-report-on-ai-in-restaurants/",
    "HungerRush. New HungerRush Data Reveals Diners Want AI to Enhance, Not Replace, the Human Touch, 2025 (khảo sát do doanh nghiệp thực hiện). https://www.businesswire.com/news/home/20251105341079/en",
    "Trường ĐH CNTT và Truyền thông Việt - Hàn, kho tài liệu số: khóa luận về website nhà hàng tích hợp gợi ý món ăn và chatbot. https://elib.vku.udn.vn/handle/123456789/6524",
    "B. P. Majumder, S. Li, J. Ni, J. McAuley. Generating Personalized Recipes from Historical User Preferences. EMNLP 2019 (bộ dữ liệu Food.com). Dữ liệu: https://www.kaggle.com/datasets/shuyangli94/food-com-recipes-and-user-interactions",
    "K. Papineni, S. Roukos, T. Ward, W.-J. Zhu. BLEU: a Method for Automatic Evaluation of Machine Translation. ACL 2002.",
    "C.-Y. Lin. ROUGE: A Package for Automatic Evaluation of Summaries. Text Summarization Branches Out, 2004.",
    "J. Li, M. Galley, C. Brockett, J. Gao, B. Dolan. A Diversity-Promoting Objective Function for Neural Conversation Models. NAACL 2016.",
    "Nguyễn Thái Nghe, Đoàn Hồ Hạnh Nguyên, Trần Trần Quốc Toanh, Nguyễn Hữu Hòa. Một giải pháp ứng dụng trí tuệ nhân tạo trong gợi ý món ăn cho các nhà hàng. Tạp chí Khoa học Trường Đại học Cần Thơ, tập 60, số SDMD, 2024, tr. 17-24. DOI: 10.22144/ctujos.2024.433.",
    "A. Tran, T. Dang, H. Dang, T. Huynh. A New Dataset and Empirical Evaluation for Vietnamese Food Recommendation System. PACLIC 38, 2024, tr. 35-45. https://aclanthology.org/2024.paclic-1.4/",
    "ReDial: bản chính thức redial_dataset.zip, https://redialdata.github.io/website (giấy phép CC BY 4.0).",
]


def load(name: str):
    p = RES / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def cover(r: Report) -> None:
    def line(text, size=14, bold=True, after=4):
        p = r.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(after)
        run = p.add_run(text)
        run.bold, run.font.size = bold, Pt(size)

    line("HỌC VIỆN CÔNG NGHỆ BƯU CHÍNH VIỄN THÔNG")
    line("KHOA CÔNG NGHỆ THÔNG TIN I", after=24)
    logo = Path(__file__).resolve().parent / "logo.jpeg"
    if logo.exists():
        p = r.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(logo), width=Cm(3.2))
    line("", after=20)
    line("BÁO CÁO DEMO TRỢ LÝ HỘI THOẠI AI", 20, after=8)
    line("Đề tài: Nghiên cứu xây dựng trợ lý hội thoại AI cá nhân hóa người dùng trong quản lý nhà hàng", 13, False, 50)
    for t in ("Giảng viên hướng dẫn: TS. Đỗ Thị Liên", "Sinh viên thực hiện:", "Nguyễn Đức Bảo - B22DCCN064", "Nguyễn Mạnh Cường - B22DCCN100", "Lớp: D22CNPM02"):
        line(t, 13, False, 2)
    line("", after=70)
    line("Hà Nội, tháng 11 năm 2026", 13, True)
    r.page_break()


def appendix(r: Report) -> None:
    r.h("PHỤ LỤC. CÀI ĐẶT VÀ THỰC THI THỰC NGHIỆM", 1)
    r.h("A. Yêu cầu môi trường", 3)
    r.p("Windows, Python 3.11, GPU NVIDIA có CUDA. Khóa GOOGLE_API_KEY đặt trong file .env, không đưa lên kho mã. Cài đặt:")
    r.code(["python -m venv .venv",
            ".venv\\Scripts\\python -m pip install torch==2.5.1 --index-url https://download.pytorch.org/whl/cu121",
            ".venv\\Scripts\\python -m pip install -r requirements.txt"])
    r.h("B. Lệnh chạy", 3)
    r.p("Chạy toàn bộ: kiểm tra GPU, kiểm thử công thức, chuẩn bị dữ liệu, dò tham số, huấn luyện, ReDial, vẽ biểu đồ:")
    r.code(["run_all.bat", "run_all.bat smoke        (chạy thử vài epoch)"])
    r.p("Chạy từng bước theo phương pháp:")
    r.table(["Bước", "Lệnh (sau .venv\\Scripts\\python)", "Kết quả"], [
        ["Tiền xử lý (2.2)", "-m pcrs.data --k 10", "data_processed/, results/dataset_foodcom_k10.json"],
        ["Dò tham số (2.4)", "-m pcrs.run_rec tune --k 10", "results/tuning_foodcom_k10.json"],
        ["Huấn luyện (2.4)", "-m pcrs.run_rec train --k 10 --seeds 0 1 2 3 4", "results/foodcom_k10/*.json"],
        ["Tắt InfoNCE (2.6.2.5)", "-m pcrs.run_rec ablation --k 10", "results/ablation_foodcom_k10.json"],
        ["Tổng hợp (2.6.2.5)", "-m pcrs.run_rec report --k 10", "results/summary_foodcom_k10.json"],
        ["Đồ thị hội thoại (2.5)", "-m pcrs.run_redial train", "results/redial/graph/"],
        ["Xếp hạng phim", "-m pcrs.run_redial offline", "results/redial/offline_recommendation.json"],
        ["Sinh phản hồi (2.5)", "-m pcrs.run_redial generate --n 200", "results/redial/responses/"],
        ["Đánh giá hội thoại", "-m pcrs.run_redial evaluate --n 200", "results/redial/conversation_metrics.json"],
        ["Biểu đồ", "-m pcrs.plots --k 10", "results/figures/"],
        ["Sơ đồ", "docs/diagrams/build_diagrams.py", "docs/diagrams/*.drawio, *.svg, *.png"],
    ], "Các bước thực nghiệm và file kết quả", widths=[3.6, 6.8, 5.6], size=10)
    r.h("C. Mã nguồn và hình gốc", 3)
    r.b([f"Mã nguồn: {REPO_URL}",
         f"Sơ đồ gốc sửa được (mở bằng draw.io): {DRAWIO_URL} trong kho mã",
         "Hình SVG, PNG: docs/diagrams/ ; biểu đồ: results/figures/"])
    r.h("TÀI LIỆU THAM KHẢO", 2)
    for j, ref in enumerate(REFERENCES, 1):
        p = r.doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.9)
        p.paragraph_format.first_line_indent = Cm(-0.9)
        p.paragraph_format.space_after = Pt(3)
        run = p.add_run(f"[{j}] {ref}")
        run.font.size = Pt(12)


def main() -> None:
    ds_food = load("dataset_foodcom_k10.json")
    ds_redial = load("dataset_redial.json")
    summary = load("summary_foodcom_k10.json")
    offline = load("redial/offline_recommendation.json")
    conv = load("redial/conversation_metrics.json")
    graph = load("redial/graph_meta.json")
    ents = load("entities_demo.json")
    gstats = load("graph_stats_foodcom_k10.json")
    tuning = load("tuning_foodcom_k10.json")
    ablation = load("ablation_foodcom_k10.json")
    from pcrs.train import DEFAULTS
    cfg = dict(DEFAULTS)
    if summary:
        cfg = summary["summary"]["GNN+GCL+Graph"]["config"]

    r = Report()
    cover(r)
    h = r.doc.add_paragraph()
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = h.add_run("MỤC LỤC")
    run.bold, run.font.size = True, Pt(14)
    r.toc()
    r.page_break()
    chapter1(r, FIG)
    chapter2_method(r, FIG, ds_food, ds_redial, cfg, ents, gstats)
    results_section(r, RES / "figures", summary, offline, conv, graph, tuning, ds_food, ablation)
    appendix(r)
    r.save(OUT)
    print("Đã ghi", OUT)


if __name__ == "__main__":
    main()
