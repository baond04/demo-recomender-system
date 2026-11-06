# Đồ án tốt nghiệp – PCRS (trợ lý hội thoại AI cá nhân hóa)

Sinh viên: Nguyễn Đức Bảo (PTIT). GVHD: TS. Đỗ Thị Liên.
Đề tài lớn: nền tảng quản lý nhà hàng + trợ lý hội thoại AI (RAG + hệ tư vấn). BE Spring Boot, FE React JSX, AI service Python (FastAPI), Docker. (BE/FE/deploy làm SAU.)
Repo này CHỈ là phần AI để báo cáo demo cho cô: GNN + GCL + RAG.

## Kỹ thuật
- LightGCN / SGL / SimGCL trên đồ thị user–item; loss = BPR + λ·InfoNCE.
- SimGCL đúng bài báo: nhiễu mỗi tầng = eps * normalize(rand) * sign(embedding); InfoNCE theo batch (không phải N×N toàn đồ thị).
- RAG: ChromaDB + MiniLM, MMR, prompt 5 khối, Gemini (có mock/offline fallback).

## Dữ liệu (chỉ dùng 2 bộ đã có)
- Food_Com_Dataset/ (interactions.parquet, recipes.csv): huấn luyện/đánh giá gợi ý. Lọc k-core, chia train/val/test theo từng user, seed cố định.
- ReDial_Dataset/: đánh giá hội thoại (phim, tiếng Anh). Mô tả đúng là dữ liệu phim.

## Quy tắc
- Train bằng GPU (RTX 3050 Laptop, .venv có torch 2.5.1+cu121), theo batch, sparse adjacency, đánh giá theo chunk, early stopping.
- Baseline: Popularity, BPR-MF, LightGCN, SGL, SimGCL. Metric: Precision/Recall/NDCG/MRR@K, Coverage, Novelty, Diversity, Improvement%. Chạy 3–5 seed, báo mean±std.
- Mọi con số trong báo cáo CHỈ lấy từ file kết quả JSON chạy thật. Không bịa số, không có "human evaluation" giả.
- `.env` chứa GOOGLE_API_KEY: không in, không commit.
- Không xóa file: dùng `git mv` vào archive/legacy/ (code cũ đã chuyển).
- Thuật ngữ chung "Item"; hình vẽ bằng draw.io (vector, sửa được).

## Yêu cầu của cô (teacher_request)
Mỗi phương pháp: input/process/output + hình trước công thức; công thức tự viết, đánh số, ký hiệu nhất quán, có ví dụ số; dataset công khai + metric chuẩn; so sánh baseline; phân tích độ phức tạp; phân tích lỗi/giải thích; biểu đồ cột/đường; phụ lục lệnh chạy + link code. Cô nghi báo cáo do AI viết nên cần hiểu thật.

## Báo cáo (Word)
Tên: "BÁO CÁO DEMO TRỢ LÝ HỘI THOẠI AI". Chương 1: 1.1–1.4. Chương 2: 2.1–2.6 (2.6.1 dữ liệu, 2.6.2.1–2.6.2.5) + phụ lục. Thứ tự sửa: kiến thức → sơ đồ → cài đặt/huấn luyện → số liệu.
Sơ đồ draw.io (Google Drive): doan.drawio id 1Mo2Vlli1EwtpFDHsVgpSpnKaOwAXHgK_ ; doansua id 12G9YyxG97A5EdrbxrUOLhYe3Qiwj0bNI. Hình SimGCL đang vẽ sai nhiễu (ε·sign(Δz)) cần sửa theo công thức trên.

## Trạng thái
Nhánh: revise/pcrs-gpu. Đã xong (chạy thật, 07/11/2026): Food.com chính thức (Kaggle) k=10, 5 seed, 7 mô hình, ablation λ=0 và loại đồ thị; ReDial chính thức (train 10.006 hội thoại), xếp hạng offline; Gemini 200 lượt cho Vanilla LLM và Vanilla RAG nhưng GNN+GCL+RAG chỉ 97 lượt (hết quota ngày) nên đánh giá chung n=97. Báo cáo Word dựng bằng docs/report/build_report.py (số đọc từ JSON). Tên trong báo cáo: GNN+GCL (đồ thị U–I) = khóa "GNN+GCL (CE)"; GNN+GCL (đồ thị thuộc tính) = khóa "GNN+GCL+Graph" (mô hình đề xuất, chọn trên validation); hệ đầy đủ = GNN+GCL+RAG.
Chưa làm: đánh giá của người thật (phiếu docs/human_eval/ đã tạo, chưa có người chấm); chạy tiếp Gemini lên 200 lượt cho GNN+GCL+RAG khi quota đặt lại (generate --n 200 rồi evaluate --n 200); sửa 2 file draw.io trên Drive (bản mới ở docs/diagrams/pcrs_diagrams.drawio); push nhánh để link code trong phụ lục dùng được; docs/GIAI_THICH_BAO_VE.md còn số của dữ liệu cũ, cần cập nhật.
Kết quả cần nhớ (Food.com, Recall@20): SimGCL 0,0634; đề xuất (đồ thị thuộc tính) 0,0630; GNN+GCL (U–I) 0,0623; LightGCN 0,0601. Đề xuất KHÔNG khác biệt có ý nghĩa so với SimGCL (Wilcoxon NDCG@20 p=0,96), hơn LightGCN (p<0,001). Tắt InfoNCE làm giảm cả 3 mô hình (p<0,01). Biến thể "thuộc tính + Item–Item" (0,0668) cao nhất nhưng chỉ thấy sau khi chạy test, không được chọn bằng validation. ReDial: hệ đầy đủ chưa hơn rõ rệt hai hệ cơ sở (KTC chồng lấn); nổi bật là tên phim trong danh mục 99,9% so với khoảng 89%. Báo cáo phải nói đúng điều này.

## Tài liệu trong docs/ (đọc trước khi làm)
- docs/Báo cáo demo trợ lý hội thoại.docx : báo cáo 45 trang hiện tại (chỉ để cô kiểm tra phần AI; nhiều số liệu chưa có code chứng minh).
- docs/requiment_teacher.txt : thư trao đổi và yêu cầu của cô.
- docs/DRAWIO_LINKS.md : link 2 file draw.io và việc cần sửa.
- 2 đồ án mẫu (PDF) là form chuẩn của đồ án thật, nằm trong Project claude.ai; chép vào docs/ nếu cần.
