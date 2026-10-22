# TỔNG QUAN TÀI LIỆU ĐÃ THỰC HIỆN — ĐỒ ÁN TỐT NGHIỆP PCRS

> **Đề tài:** Nghiên cứu xây dựng Trợ lý Hội thoại AI Cá nhân hóa Người dùng trong Quản lý Nhà hàng  
> **GVHD:** TS. Đỗ Thị Liên — Khoa CNTT, Học viện Công nghệ Bưu chính Viễn thông (PTIT)  
> **SVTH:** Nguyễn Đức Bảo (B22DCCN064) · Nguyễn Mạnh Cường (B22DCCN100)  
> **Cập nhật lần cuối:** 05/10/2026

---

## MỤC LỤC

1. [SƠ ĐỒ CẤU TRÚC TÀI LIỆU TOÀN BỘ DỰ ÁN](#1-sơ-đồ-cấu-trúc-tài-liệu-toàn-bộ-dự-án)
2. [TÀI LIỆU BÁO CÁO CHÍNH](#2-tài-liệu-báo-cáo-chính)
3. [TÀI LIỆU HƯỚNG DẪN VÀ KẾ HOẠCH](#3-tài-liệu-hướng-dẫn-và-kế-hoạch)
4. [TÀI LIỆU KIẾN TRÚC VÀ THIẾT KẾ](#4-tài-liệu-kiến-trúc-và-thiết-kế)
5. [MÃ NGUỒN THỰC NGHIỆM (SRC/)](#5-mã-nguồn-thực-nghiệm-src)
6. [DỮ LIỆU VÀ KẾT QUẢ THỰC NGHIỆM](#6-dữ-liệu-và-kết-quả-thực-nghiệm)
7. [BỘ DỮ LIỆU ĐÃ SỬ DỤNG](#7-bộ-dữ-liệu-đã-sử-dụng)
8. [TỔNG QUAN KỸ THUẬT HỆ THỐNG PCRS ĐÃ XÂY DỰNG](#8-tổng-quan-kỹ-thuật-hệ-thống-pcrs-đã-xây-dựng)
9. [KẾT QUẢ THỰC NGHIỆM QUAN TRỌNG ĐÃ ĐẠT ĐƯỢC](#9-kết-quả-thực-nghiệm-quan-trọng-đã-đạt-được)
10. [NHỮNG GÌ CÒN THIẾU / CẦN LÀM THEO YÊU CẦU MỚI](#10-những-gì-còn-thiếu--cần-làm-theo-yêu-cầu-mới)

---

## 1. SƠ ĐỒ CẤU TRÚC TÀI LIỆU TOÀN BỘ DỰ ÁN

```
demo-recomender-system/
│
├── 📄 TÀI LIỆU BÁO CÁO CHÍNH
│   ├── BAO_CAO_GNN_GCL_LLM_HOAN_CHINH.md       ← Bản báo cáo markdown đầy đủ (137KB, 1161 dòng)
│   ├── Bao Cao GNN_GCL_LLM3.docx                ← Bản Word đang chỉnh sửa chính (2.5MB)
│   ├── Bao Cao GNN_GCL_RAG.pdf                  ← Bản PDF đã xuất bản (1.5MB, ~29 trang)
│   ├── BaoCao_Recommender_system.pdf             ← Bản báo cáo phiên bản đầu (1.6MB)
│   └── bao_cao_ket_qua/
│       ├── BAO_CAO_GNN_GCL_LLM_HOAN_CHINH.md   ← Bản sao trong thư mục kết quả
│       ├── BAO_CAO_GNN_GCL_LLM_MUC_2_3_4.docx  ← Word riêng chương 2,3,4
│       ├── BAO_CAO_TOT_NGHIEP_PCRS.docx          ← Word bản tốt nghiệp PCRS
│       └── BANG_KET_QUA_THUC_NGHIEM.md          ← Bảng kết quả số liệu chi tiết
│
├── 📋 TÀI LIỆU HƯỚNG DẪN VÀ KẾ HOẠCH
│   ├── HUONG_DAN_CHINH_SUA_BAO_CAO_GNN_GCL_LLM.md    ← Hướng dẫn chỉnh sửa báo cáo
│   ├── HUONG_DAN_CHI_TIET_7_GIAI_PHAP_11_DO_DO_7_DATASET.md
│   ├── DANH_SACH_KHAI_NIEM_CAN_HOC.md                 ← Danh sách khái niệm cần học
│   ├── PHAN_TICH_YEU_CAU_CO_GIAO_VA_KE_HOACH_THUC_HIEN.md ← Phân tích YC mới nhất
│   ├── teacher_request.txt                             ← Lịch sử email với GVHD
│   └── bao_cao_ket_qua/HUONG_DAN_CHAY_CODE.md         ← Hướng dẫn cài đặt & chạy code
│
├── 🏗️ TÀI LIỆU KIẾN TRÚC & THIẾT KẾ
│   ├── architech-report.md                     ← Cấu trúc & chi tiết báo cáo (bản chuẩn)
│   ├── architech-report-pcrs.md                ← Kiến trúc báo cáo PCRS chuyên biệt
│   └── drawio_diagrams/
│       ├── PCRS_Architecture.drawio            ← Sơ đồ kiến trúc tổng thể PCRS (vector)
│       ├── Hinh_1_1_Bipartite_Graph.drawio     ← Đồ thị lưỡng phân
│       ├── Hinh_2_1_Collaborative_Signal_2hop.drawio  ← Tín hiệu cộng tác 2-hop
│       ├── Hinh_2_2_LightGCN_Architecture.drawio
│       ├── Hinh_3_1_GCL_Framework_Principle.drawio
│       └── Hinh_3_2_SimGCL_JointLoss_Architecture.drawio
│
├── 💻 MÃ NGUỒN THỰC NGHIỆM (src/)
│   ├── GP1_model_cb.py           ← Giải pháp 1: Content-Based Filtering
│   ├── GP2_model_mf.py           ← Giải pháp 2: Matrix Factorization (BPR)
│   ├── GP3_model_hybrid.py       ← Giải pháp 3: Hybrid (MF+CB)
│   ├── GP4_model_lightgcn.py     ← Giải pháp 4: LightGCN (GNN)
│   ├── GP5_model_lightgcn_gcl.py ← Giải pháp 5: SimGCL (GNN+GCL) ← TRỌNG TÂM
│   ├── GP6_model_rag.py          ← Giải pháp 6: Vanilla RAG
│   ├── GP7_model_gnn_gcl_rag.py  ← Giải pháp 7: GNN+GCL+RAG ← MÔ HÌNH ĐỀ XUẤT
│   ├── run_all_experiments.py    ← Chạy toàn bộ thực nghiệm so sánh
│   ├── evaluate_pcrs.py          ← Đánh giá độ trễ pipeline PCRS
│   ├── demo_conversation.py      ← Demo trợ lý hội thoại tương tác
│   ├── train_and_save_simgcl.py  ← Huấn luyện & lưu mô hình SimGCL
│   ├── metrics.py                ← 11 độ đo đánh giá chuẩn hóa
│   ├── data_loader.py            ← Data loader tổng quát
│   ├── data_loader_ml1m.py       ← MovieLens 1M loader
│   ├── data_loader_lastfm.py     ← Last.fm loader
│   ├── data_loader_amazon.py     ← Amazon Reviews loader
│   ├── data_loader_tripadvisor.py← TripAdvisor loader
│   ├── data_loader_yelp.py       ← Yelp Dataset loader
│   ├── data_loader_taobao.py     ← Taobao loader
│   ├── data_loader_netflix.py    ← Netflix loader
│   ├── data_loader_gowalla.py    ← Gowalla loader
│   └── rag_conversational/       ← Thư mục module RAG hội thoại
│
├── 📊 DỮ LIỆU & KẾT QUẢ
│   ├── experiment_results.json         ← Kết quả thực nghiệm JSON toàn bộ
│   ├── new_results_checkpoint.json     ← Checkpoint kết quả mới nhất
│   ├── checkpoints/simgcl_best.pth     ← Trọng số mô hình SimGCL tốt nhất
│   └── chroma_db/                      ← CSDL vector ChromaDB
│
└── 📁 BỘ DỮ LIỆU
    ├── ml-latest-small/      (MovieLens 100K)
    ├── hetrec2011-lastfm-2k/ (Last.fm)
    ├── reviews_Musical_Instruments_5.json/ (Amazon)
    ├── TripAdvisor_Dataset/
    ├── Yelp_Dataset/
    ├── Taobao_Dataset/
    ├── Netflix_Dataset/
    └── Amazon_Book_Dataset/
```

---

## 2. TÀI LIỆU BÁO CÁO CHÍNH

### 2.1. [BAO_CAO_GNN_GCL_LLM_HOAN_CHINH.md](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/BAO_CAO_GNN_GCL_LLM_HOAN_CHINH.md)
**Đây là bản báo cáo chính đầy đủ nhất.** Gồm **1.161 dòng / ~137KB**, được tổ chức thành 6 chương:

| Chương | Tiêu đề | Nội dung chính |
| :---: | :--- | :--- |
| **I** | Đặt vấn đề & Mục tiêu | Bối cảnh quá tải thông tin; Ưu/nhược điểm LLM thuần túy; Phạm vi 7 bộ dữ liệu; Công nghệ Python/ChromaDB/Gemini |
| **II** | Tổng quan bài toán & Kiến trúc tổng thể | Định nghĩa toán học PCRS; So sánh 4 thế hệ hệ tư vấn; Khung kiến trúc 2 nhánh song song (Hình 3) |
| **III** | Các phương pháp & Thành phần cốt lõi | Nhánh 1A (RAG/ChromaDB/MMR); Nhánh 1B (LightGCN 6 bước); Prompt Builder 5 khối; Cơ chế sinh phản hồi & fallback |
| **IV** | Cài đặt hệ thống & Kiến trúc mã nguồn | 5 module phần mềm; Pipeline 5 giai đoạn end-to-end; Bảng siêu tham số |
| **V** | Thực nghiệm & Đánh giá hiệu năng | 7 bộ dữ liệu; 11 độ đo; 7 giải pháp so sánh; Bảng kết quả 7 dataset; Latency Benchmark; 10 test cases; Ablation Study |
| **VI** | Kết luận & Hướng phát triển | 3 đóng góp chính; 4 hướng phát triển tiếp theo; 8 tài liệu tham khảo |

**Các hình vẽ đã có trong báo cáo:**

| Hình | Mô tả | Trạng thái |
| :---: | :--- | :---: |
| Hình 1 | Đồ thị lưỡng phân $\mathcal{G} = (\mathcal{U} \cup \mathcal{I}, \mathcal{E})$ | Có file `.drawio` |
| Hình 2 | Cơ chế lan truyền tín hiệu cộng tác 2-hop | Có file `.drawio` |
| Hình 3 | Khung kiến trúc tổng thể 2 nhánh PCRS | Có file `PCRS_Architecture.drawio` |
| Hình 4 | Quy trình RAG + MMR re-ranking (4 giai đoạn) | Mô tả trong text |
| Hình 5 | Kiến trúc LightGCN message passing $K=2$ tầng | Có file `.drawio` |
| Hình 6 | Nguyên lý GCL — kéo mẫu dương / đẩy mẫu âm | Có file `.drawio` |
| Hình 7 | Kiến trúc SimGCL + Joint Loss (BPR + InfoNCE) | Có file `.drawio` |
| Hình 8 | Prompt template 5 khối + Khóa ảo giác 3 tầng | Mô tả trong text |
| Hình 9 | Sơ đồ thiết kế lớp (Class Diagram) toàn hệ thống | Mô tả trong text |
| Hình 10 | Sơ đồ luồng pipeline điều phối end-to-end | Mô tả trong text |
| Hình 11 | Biểu đồ phân rã độ trễ (Latency Breakdown) | Mô tả trong text |

---

### 2.2. [bao_cao_ket_qua/BANG_KET_QUA_THUC_NGHIEM.md](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/bao_cao_ket_qua/BANG_KET_QUA_THUC_NGHIEM.md)
File chứa **toàn bộ bảng số liệu thực nghiệm** ở dạng markdown thuần, gồm:
- Bảng A–G: Kết quả 7 giải pháp (GP1–GP7) trên 7 bộ dữ liệu với 8 độ đo tóm tắt
- Bảng H: Tổng hợp Improvement (%) SimGCL vs LightGCN và GNN+GCL+RAG vs SimGCL trên 7 dataset
- Bảng I: Latency Benchmark chi tiết từng thành phần pipeline

---

### 2.3. Các bản Word & PDF đã có

| File | Mô tả | Kích thước |
| :--- | :--- | :--- |
| [Bao Cao GNN_GCL_LLM3.docx](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/Bao%20Cao%20GNN_GCL_LLM3.docx) | **Bản Word đang chỉnh sửa CHÍNH** | 2.5 MB |
| [Bao Cao GNN_GCL_RAG.pdf](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/Bao%20Cao%20GNN_GCL_RAG.pdf) | Bản PDF đã xuất (~29 trang) | 1.5 MB |
| [bao_cao_ket_qua/BAO_CAO_GNN_GCL_LLM_MUC_2_3_4.docx](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/bao_cao_ket_qua/BAO_CAO_GNN_GCL_LLM_MUC_2_3_4.docx) | Word riêng cho chương 2, 3, 4 | 87 KB |
| [bao_cao_ket_qua/BAO_CAO_TOT_NGHIEP_PCRS.docx](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/bao_cao_ket_qua/BAO_CAO_TOT_NGHIEP_PCRS.docx) | Word bản tốt nghiệp PCRS | 50 KB |
| [BaoCao_Recommender_system.pdf](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/BaoCao_Recommender_system.pdf) | Báo cáo giai đoạn đầu (phiên bản gốc) | 1.6 MB |

---

## 3. TÀI LIỆU HƯỚNG DẪN VÀ KẾ HOẠCH

### 3.1. [HUONG_DAN_CHINH_SUA_BAO_CAO_GNN_GCL_LLM.md](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/HUONG_DAN_CHINH_SUA_BAO_CAO_GNN_GCL_LLM.md)
Hướng dẫn chi tiết 3 điểm nâng cấp trọng tâm trước yêu cầu **cũ** của Cô (trước phản hồi mới nhất tháng 10/2026):
1. Mở rộng thực nghiệm đa miền → 7 bộ dữ liệu
2. Chuẩn hóa hệ thống 11 độ đo & so sánh 7 giải pháp
3. Đồng bộ hóa số liệu phân rã độ trễ (Bảng 5.1, Hình 11)

Bao gồm: Prompt template đầy đủ 5 khối (mẫu cụ thể), Bảng phân rã độ trễ chuẩn hóa.

---

### 3.2. [HUONG_DAN_CHI_TIET_7_GIAI_PHAP_11_DO_DO_7_DATASET.md](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/HUONG_DAN_CHI_TIET_7_GIAI_PHAP_11_DO_DO_7_DATASET.md)
Hướng dẫn kỹ thuật chi tiết về:
- 7 giải pháp tư vấn từ GP1 đến GP7
- 11 độ đo đánh giá Top-K và công thức tính
- 7 bộ dữ liệu chuẩn và cách đặc tả

---

### 3.3. [DANH_SACH_KHAI_NIEM_CAN_HOC.md](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/DANH_SACH_KHAI_NIEM_CAN_HOC.md)
Từ điển thuật ngữ kỹ thuật cần nắm vững: GNN, GCL, InfoNCE, BPR Loss, MMR, HNSW, Bi-Encoder, Hallucination, Popularity Bias, Representation Collapse, Long-tail Distribution...

---

### 3.4. [PHAN_TICH_YEU_CAU_CO_GIAO_VA_KE_HOACH_THUC_HIEN.md](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/PHAN_TICH_YEU_CAU_CO_GIAO_VA_KE_HOACH_THUC_HIEN.md) *(Mới tạo)*
Phân tích toàn diện yêu cầu mới nhất của GVHD (tháng 10/2026):
- Phân tích 2 bài báo khoa học chỉ định (PAKDD 2025 + GraphRAG-IRL 2026)
- Ma trận ánh xạ nội dung cũ → cấu trúc 2 chương mới
- Kế hoạch thực hiện 14 ngày với phân công nhiệm vụ
- Checklist 10 tiêu chí nghiệm thu

---

### 3.5. [teacher_request.txt](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/teacher_request.txt)
Lịch sử toàn bộ trao đổi email với GVHD từ tháng 6/2026 đến tháng 10/2026, ghi lại tiến trình định hướng nghiên cứu theo từng giai đoạn:

| Thời điểm | Nội dung GVHD yêu cầu |
| :---: | :--- |
| Tháng 6/2026 | Khảo sát hệ tư vấn, Precision/Recall/NDCG, thực nghiệm trên dataset chuẩn |
| Tháng 7/2026 | Vẽ kiến trúc LightGCN, nghiên cứu GNN+GCL |
| Tháng 8/2026 | Kết hợp GNN+GCL+RAG cho Personalized CRS |
| Tháng 9/2026 | Nộp báo cáo GNN+GCL+RAG |
| Tháng 10/2026 | **Tái cấu trúc theo khung 2 chương mới, học từ 2 bài báo quốc tế** |

---

### 3.6. [bao_cao_ket_qua/HUONG_DAN_CHAY_CODE.md](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/bao_cao_ket_qua/HUONG_DAN_CHAY_CODE.md)
Hướng dẫn cài đặt môi trường và chạy toàn bộ thực nghiệm:

```powershell
# Cài đặt dependencies
pip install -r requirements_rag.txt

# Chạy toàn bộ thực nghiệm so sánh 7 giải pháp
python src/run_all_experiments.py

# Demo trợ lý hội thoại (không cần API Key)
python src/demo_conversation.py --test-mode

# Huấn luyện riêng SimGCL
python src/train_and_save_simgcl.py

# Đánh giá độ trễ pipeline
python src/evaluate_pcrs.py
```

---

## 4. TÀI LIỆU KIẾN TRÚC VÀ THIẾT KẾ

### 4.1. [architech-report.md](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/architech-report.md)
Bản đặc tả cấu trúc báo cáo đồ án chuẩn theo từng chương, với từng mục nhỏ tuân thủ cấu trúc **5 ý chuẩn**: Ý tưởng → Input/Output → Sơ đồ → Công thức → Ví dụ số.

Gồm 4 chương đề xuất chuẩn: I (Đặt vấn đề), II (Tổng quan), III (Phương pháp), IV (Cài đặt), V (Thực nghiệm).

### 4.2. [architech-report-pcrs.md](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/architech-report-pcrs.md)
Bản cấu trúc báo cáo chuyên biệt cho hệ thống PCRS (GNN+GCL+RAG), mở rộng 6 chương.

### 4.3. Thư mục [drawio_diagrams/](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/drawio_diagrams)
Tất cả sơ đồ kiến trúc dạng **vector có thể chỉnh sửa** (`.drawio`):

| File | Hình số | Nội dung |
| :--- | :---: | :--- |
| [PCRS_Architecture.drawio](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/drawio_diagrams/PCRS_Architecture.drawio) | Hình 3 | Kiến trúc 2 nhánh song song tổng thể PCRS |
| [Hinh_1_1_Bipartite_Graph.drawio](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/drawio_diagrams/Hinh_1_1_Bipartite_Graph.drawio) | Hình 1 | Đồ thị lưỡng phân User–Item |
| [Hinh_2_1_Collaborative_Signal_2hop.drawio](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/drawio_diagrams/Hinh_2_1_Collaborative_Signal_2hop.drawio) | Hình 2 | Lan truyền tín hiệu cộng tác 2-hop |
| [Hinh_2_2_LightGCN_Architecture.drawio](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/drawio_diagrams/Hinh_2_2_LightGCN_Architecture.drawio) | Hình 5 | Kiến trúc LightGCN message passing |
| [Hinh_3_1_GCL_Framework_Principle.drawio](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/drawio_diagrams/Hinh_3_1_GCL_Framework_Principle.drawio) | Hình 6 | Nguyên lý GCL (kéo dương – đẩy âm) |
| [Hinh_3_2_SimGCL_JointLoss_Architecture.drawio](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/drawio_diagrams/Hinh_3_2_SimGCL_JointLoss_Architecture.drawio) | Hình 7 | Kiến trúc SimGCL + Joint Loss |

---

## 5. MÃ NGUỒN THỰC NGHIỆM (SRC/)

### 5.1. Bảy giải pháp tư vấn đã cài đặt

| File | Tên giải pháp | Bản chất kỹ thuật | Vai trò |
| :--- | :--- | :--- | :--- |
| [GP1_model_cb.py](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/src/GP1_model_cb.py) | Content-Based | TF-IDF + Cosine Similarity | Baseline cơ sở |
| [GP2_model_mf.py](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/src/GP2_model_mf.py) | Matrix Factorization | BPR Loss + SGD Optimization | Baseline lọc cộng tác |
| [GP3_model_hybrid.py](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/src/GP3_model_hybrid.py) | Hybrid MF+CB | Late Fusion ($\alpha = 0.6$) | Baseline lai |
| [GP4_model_lightgcn.py](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/src/GP4_model_lightgcn.py) | LightGCN | GNN Message Passing $K=2$ | GNN baseline |
| [GP5_model_lightgcn_gcl.py](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/src/GP5_model_lightgcn_gcl.py) | **SimGCL** | LightGCN + InfoNCE Loss + Noise Perturbation $\epsilon$ | **GNN+GCL đề xuất** |
| [GP6_model_rag.py](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/src/GP6_model_rag.py) | Vanilla RAG | ChromaDB + MMR ($\lambda=0.6$) | RAG baseline |
| [GP7_model_gnn_gcl_rag.py](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/src/GP7_model_gnn_gcl_rag.py) | **GNN+GCL+RAG (PCRS)** | SimGCL + ChromaDB + Gemini LLM | **Mô hình đề xuất cuối** |

### 5.2. Các script thực nghiệm & hỗ trợ

| File | Mô tả |
| :--- | :--- |
| [run_all_experiments.py](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/src/run_all_experiments.py) | Chạy so sánh 7 giải pháp trên tất cả dataset, xuất `experiment_results.json` |
| [evaluate_pcrs.py](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/src/evaluate_pcrs.py) | Đo lường latency từng bước pipeline (P50, P95) |
| [demo_conversation.py](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/src/demo_conversation.py) | Giao diện demo hội thoại tương tác người dùng |
| [train_and_save_simgcl.py](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/src/train_and_save_simgcl.py) | Huấn luyện và lưu checkpoint mô hình SimGCL tốt nhất |
| [metrics.py](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/src/metrics.py) | Thư viện 11 độ đo: Precision, Recall, NDCG, MRR, Coverage, HitRate, F1, MAP, Novelty, Diversity, Improvement |
| [run_testcase_multi_dataset.py](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/src/run_testcase_multi_dataset.py) | Chạy 10 test cases đại diện trên nhiều dataset |

### 5.3. Data Loaders chuyên biệt

| File | Dataset | Đặc điểm xử lý |
| :--- | :--- | :--- |
| [data_loader.py](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/src/data_loader.py) | Tổng quát | Auto-detect format, chuẩn hóa rating |
| [data_loader_ml1m.py](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/src/data_loader_ml1m.py) | MovieLens 1M | Xử lý rating cột, map userId→idx |
| [data_loader_lastfm.py](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/src/data_loader_lastfm.py) | Last.fm | Implicit feedback (play counts) |
| [data_loader_amazon.py](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/src/data_loader_amazon.py) | Amazon Reviews | JSON reviews với text metadata |
| [data_loader_tripadvisor.py](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/src/data_loader_tripadvisor.py) | TripAdvisor | Parquet format, hotel reviews |
| [data_loader_yelp.py](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/src/data_loader_yelp.py) | Yelp 2018 | Lọc 5-core interactions |
| [data_loader_taobao.py](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/src/data_loader_taobao.py) | Taobao | Ecommerce categories (17 items) |
| [data_loader_netflix.py](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/src/data_loader_netflix.py) | Netflix Prize | Large-scale collaborative filtering |
| [data_loader_gowalla.py](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/src/data_loader_gowalla.py) | Gowalla | Location-based social network |

---

## 6. DỮ LIỆU VÀ KẾT QUẢ THỰC NGHIỆM

### 6.1. [experiment_results.json](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/experiment_results.json)
File JSON (~37KB) chứa kết quả thực nghiệm đầy đủ của tất cả 7 giải pháp trên tất cả các dataset, được script `run_all_experiments.py` tự động xuất ra.

### 6.2. [new_results_checkpoint.json](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/new_results_checkpoint.json)
Checkpoint kết quả mới nhất (~13KB) sau lần chạy thực nghiệm gần đây nhất.

### 6.3. checkpoints/simgcl_best.pth
Trọng số mô hình SimGCL đã được huấn luyện và lưu lại, dùng cho inference trong GP7 và demo hội thoại.

### 6.4. chroma_db/
Cơ sở dữ liệu vector ChromaDB lưu trữ lịch sử hội thoại dưới dạng vector 384 chiều, sử dụng chỉ mục HNSW backend SQLite.

---

## 7. BỘ DỮ LIỆU ĐÃ SỬ DỤNG

| # | Bộ dữ liệu | Miền | Users | Items | Interactions | Sparsity | Loại Thực nghiệm |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| 1 | **MovieLens 100K** | Phim ảnh | 609 | 9,742 | 81,763 | 98.62% | ✅ Đo lường toàn diện |
| 2 | **Amazon Musical Inst.** | Thương mại điện tử | 1,429 | 900 | 9,794 | 99.24% | ✅ Đo lường toàn diện |
| 3 | **Last.fm HetRec 2011** | Âm nhạc | 1,892 | 17,632 | 92,834 | 99.72% | ✅ Đo lường toàn diện (Case Study) |
| 4 | TripAdvisor | Khách sạn | 500 | 14,206 | 13,624 | 99.81% | ⚡ Khảo sát tổng quan |
| 5 | Yelp 2018 | Nhà hàng | 31,668 | 38,048 | 1,561,406 | 99.87% | ⚡ Khảo sát quy mô lớn |
| 6 | Taobao Ecommerce | Mua sắm | 1,300 | 17 | 68,900 | 68.82% | ⚡ Khảo sát đồ thị dày |
| 7 | Netflix Prize | Phim ảnh | 400 | 8,807 | 8,800 | 99.75% | ⚡ Khảo sát lọc cộng tác |

> **Lý do chọn 3/7 bộ dữ liệu để đo lường định lượng toàn diện:**
> - Sẵn sàng dữ liệu văn bản (text metadata) cho nhánh RAG
> - Phù hợp tài nguyên tính toán cục bộ (không cần GPU chuyên dụng)
> - Đại diện đa dạng 3 hình thái tương tác: Explicit Rating, Purchase/Review, Implicit Listen Count

---

## 8. TỔNG QUAN KỸ THUẬT HỆ THỐNG PCRS ĐÃ XÂY DỰNG

### 8.1. Kiến trúc hệ thống (2 nhánh song song)

```
┌──────────────────────────────────────────────────────────────────────┐
│                    HỆ THỐNG PCRS ĐÃ XÂY DỰNG                        │
│                                                                      │
│  [Người dùng] ──→ Câu hỏi q_t + user_id                            │
│                           ↓                                          │
│        ┌─────────────────────────────────────┐                      │
│        ↓                                     ↓                      │
│  [Nhánh 1A: RAG]              [Nhánh 1B: GNN+GCL]                   │
│  ├─ MiniLM Encoder             ├─ LightGCN (K=2 tầng)              │
│  ├─ ChromaDB HNSW              ├─ SimGCL (Noise: ε=0.1)            │
│  └─ MMR Re-ranking (λ=0.6)    └─ Top-N Scoring + Masking          │
│        ↓                                     ↓                      │
│        └──────────────┬────────────────────┘                        │
│                        ↓                                             │
│            [Prompt Builder – 5 Khối]                                 │
│            ├─ Khối 1: System Persona + Anti-Hallucination           │
│            ├─ Khối 2: Lịch sử hội thoại gần nhất (3 lượt)         │
│            ├─ Khối 3: RAG Context (Liên quan xx%)                  │
│            ├─ Khối 4: GNN+GCL Top-N [Score: x.xxx]                 │
│            └─ Khối 5: Truy vấn + 3 Nhiệm vụ bắt buộc             │
│                        ↓                                             │
│            [LLM Generator]                                           │
│            ├─ Google Gemini Flash API (cloud)                       │
│            └─ Mock Rule-based Generator (offline fallback)          │
│                        ↓                                             │
│            [Phản hồi r_t] + [ChromaDB Update]                       │
└──────────────────────────────────────────────────────────────────────┘
```

### 8.2. Công thức toán học đã viết (Chương III)

| Công thức | Tên | Được sử dụng trong |
| :--- | :--- | :--- |
| $\mathbf{e}_{u}^{(k+1)} = \sum_{i \in \mathcal{N}_u} \frac{1}{\sqrt{|\mathcal{N}_u||\mathcal{N}_i|}} \mathbf{e}_i^{(k)}$ | LightGCN Message Passing | Bước 2, Mục 3.2 |
| $\mathbf{z}_u = \sum_{k=0}^K \frac{1}{K+1} \mathbf{e}_u^{(k)}$ | Multi-layer Readout (Mean Pooling) | Bước 3, Mục 3.2 |
| $\hat{y}_{u,i} = \mathbf{z}_u^\top \mathbf{z}_i$ | Dot-product Scoring | Bước 6, Mục 3.2 |
| $\mathbf{e}' = \mathbf{e} + \epsilon \cdot \frac{\boldsymbol{\delta}}{\|\boldsymbol{\delta}\|_2}$ | SimGCL Noise Perturbation | Bước 4, Mục 3.2 |
| $\mathcal{L}_{cl} = \sum_{u} -\log\frac{\exp(\mathbf{z}_u' \cdot \mathbf{z}_u''/\tau)}{\sum_v \exp(\mathbf{z}_u' \cdot \mathbf{z}_v''/\tau)}$ | InfoNCE Contrastive Loss | Bước 5, Mục 3.2 |
| $\mathcal{L}_{total} = \mathcal{L}_{BPR} + \lambda \mathcal{L}_{cl} + \beta\|\Theta\|_2^2$ | Joint Multi-task Objective | Bước 5, Mục 3.2 |
| $\text{MMR} = \arg\max_{d_i} [\lambda\text{Sim}(d_i,q) - (1-\lambda)\max_{d_j\in\mathcal{S}}\text{Sim}(d_i,d_j)]$ | MMR Diversification | Mục 3.1 |
| $r_t \sim P_\text{LLM}(r_t | \mathcal{P}_{prompt})$ | LLM Generation | Mục 3.4 |

### 8.3. Siêu tham số thực nghiệm đã thiết lập

| Siêu tham số | Giá trị | Vai trò |
| :---: | :---: | :--- |
| Embedding size $d$ | 64 | Kích thước vector biểu diễn |
| GNN layers $K$ | 2–3 | Số tầng lan truyền đồ thị |
| Noise level $\epsilon$ | 0.1 | Biên độ nhiễu SimGCL |
| Temperature $\tau$ | 0.2 | Nhiệt độ InfoNCE |
| CL weight $\lambda$ | 0.5 | Trọng số hàm mất mát tương phản |
| MMR $\lambda_{mmr}$ | 0.6 | Cân bằng liên quan/đa dạng RAG |
| Optimizer | Adam | $lr = 10^{-3}$ |
| Batch size | 1024–2048 | Mini-batch SGD |
| RAG embedding dim | 384 | all-MiniLM-L6-v2 |
| Train/Val/Test | 70/10/20% | Phân chia dữ liệu |

---

## 9. KẾT QUẢ THỰC NGHIỆM QUAN TRỌNG ĐÃ ĐẠT ĐƯỢC

### 9.1. Kết quả nổi bật trên tập dữ liệu Last.fm (Case Study tốt nhất)

> Last.fm là bộ dữ liệu đạt kết quả ấn tượng nhất, chứng minh hiệu quả của toàn bộ kiến trúc PCRS.

| Mô hình | Recall@20 | NDCG@20 | HitRate@20 | Coverage@20 | Diversity@20 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| LightGCN (GNN only) | 0.2289 | 0.1792 | 68.37% | **10.06%** | 1.000 |
| SimGCL (GNN+GCL) | 0.2239 | 0.1726 | 65.23% | 20.88% | 1.000 |
| Vanilla RAG | 0.1052 | 0.0724 | 36.84% | 24.02% | 0.662 |
| **GNN+GCL+RAG (Đề xuất)** | **0.2454** | **0.1889** | **70.59%** | **20.79%** | **0.837** |

**Tăng trưởng nổi bật:** GNN+GCL+RAG đạt HitRate 70.59% (kỷ lục cao nhất), Coverage tăng hơn gấp đôi so với LightGCN (+106.7%), và duy trì Diversity cao (0.837).

### 9.2. Improvement tổng hợp trên 7 dataset

| So sánh | Metric | Improvement trung bình |
| :--- | :--- | :---: |
| SimGCL vs LightGCN | Precision@10 | **+15.3%** |
| GNN+GCL+RAG vs SimGCL | Recall@10 | **+14.5%** |
| GNN+GCL+RAG vs LightGCN | Coverage@20 | **+106.7% đến +393.9%** |

### 9.3. Latency Benchmark Pipeline PCRS

| Thành phần | P50 (ms) | P95 (ms) |
| :--- | :---: | :---: |
| Vector Encoding (MiniLM) | 9.2 | 12.4 |
| ChromaDB HNSW Search | 14.9 | 18.5 |
| MMR Re-ranking | 2.1 | 3.6 |
| GNN+GCL Top-N Inference | 3.5 | 5.2 |
| Prompt Assembly (5 khối) | 0.8 | 1.2 |
| **Tổng Pipeline Nội bộ** | **~20.5** | **<25** |
| LLM Mock Generator | 0.2 | 0.4 |
| LLM Gemini Flash API | 650~1100 | ~1450 |

### 9.4. Ablation Study — Vai trò từng thành phần

| Cấu hình | Recall@20 (Last.fm) | Coverage@20 | HitRate@20 |
| :--- | :---: | :---: | :---: |
| Chỉ RAG | 0.1052 | 24.02% | 36.84% |
| Chỉ GNN | 0.2289 | 10.06% | 68.37% |
| GNN + GCL | 0.2239 | 20.88% | 65.23% |
| **GNN + GCL + RAG (PCRS)** | **0.2454** | **20.79%** | **70.59%** |

**Kết luận Ablation:** Cả 3 module (GNN, GCL, RAG) là thiết yếu và tạo hiệu ứng cộng hưởng khi kết hợp:
- GNN tạo nền móng cộng tác → Recall cao
- GCL phá vỡ Popularity Bias → Coverage tăng gấp đôi
- RAG tinh chỉnh ngữ cảnh → HitRate kỷ lục

---

## 10. NHỮNG GÌ CÒN THIẾU / CẦN LÀM THEO YÊU CẦU MỚI

Theo phản hồi mới nhất của GVHD (tháng 10/2026), cần **tái cấu trúc toàn bộ báo cáo** theo khung 2 chương mới. Dưới đây là ma trận đối chiếu nhanh:

| # | Yêu cầu của Cô | Trạng thái hiện tại |
| :---: | :--- | :---: |
| 1 | Cấu trúc lại theo Chương 1 (4 mục) + Chương 2 (6 mục + thực nghiệm) | ❌ Chưa có |
| 2 | Mô hình hóa toán học chuẩn Input-Process-Output (kiểu bài báo quốc tế) | ⚠️ Có nhưng cần mở rộng |
| 3 | Khảo sát chuyên sâu CRS thế giới (ReDial, OpenDialKG, G-CRS, GraphRAG-IRL) | ❌ Chưa có |
| 4 | Tập trung vào nghiệp vụ nhà hàng/ẩm thực (không phải phim, nhạc chung chung) | ⚠️ Có đề cập, chưa đủ sâu |
| 5 | Vẽ lại sơ đồ kiến trúc 4 khối tổng quát (tham khảo style 2 bài báo) | ⚠️ Có PCRS_Architecture.drawio, cần cập nhật |
| 6 | Công thức toán học tự gõ 100%, đánh số thứ tự `(2.1), (2.2),...` | ⚠️ Có công thức nhưng chưa đánh số chuẩn |
| 7 | Thêm độ đo chất lượng hội thoại (BLEU, ROUGE, Distinct, Human Evaluation) | ❌ Chưa có |
| 8 | Phân tích độ phức tạp tính toán (Time Complexity, Memory Footprint) | ❌ Chưa có |
| 9 | Phân tích lỗi (Error Analysis) + Biểu đồ Explainability | ❌ Chưa có |
| 10 | Biểu đồ trực quan (Bar chart, Line chart) so sánh kết quả | ❌ Chưa có |
| 11 | Dữ liệu CRS chuẩn: ReDial, OpenDialKG | ❌ Chưa tích hợp |
| 12 | Phụ lục + Link GitHub repository | ⚠️ Có hướng dẫn code nhưng chưa có link GitHub |
| 13 | Gửi bản Word/LaTeX chỉnh sửa được + thư mục hình ảnh vector gốc | ⚠️ Có .docx và .drawio, cần đóng gói đúng cách |

> **Tham khảo kế hoạch hành động 14 ngày chi tiết:** [PHAN_TICH_YEU_CAU_CO_GIAO_VA_KE_HOACH_THUC_HIEN.md](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/PHAN_TICH_YEU_CAU_CO_GIAO_VA_KE_HOACH_THUC_HIEN.md)

---

## PHỤ LỤC: THỐNG KÊ NHANH TÀI LIỆU

| Loại tài liệu | Số lượng | Tổng dung lượng |
| :--- | :---: | :---: |
| File báo cáo markdown (.md) | 9 file | ~250KB |
| File Word (.docx) | 7 file | ~3.0 MB |
| File PDF (.pdf) | 3 file | ~5.1 MB |
| Sơ đồ vector (.drawio) | 6 file | ~58 KB |
| File mã nguồn Python (.py) | ~30 file | ~350 KB |
| Bộ dữ liệu (tổng) | 7 dataset | ~5 GB |
| File kết quả JSON | 2 file | ~50 KB |

---

> **Lưu ý quan trọng:** File tổng quan này được tạo ngày 05/10/2026. Nội dung phản ánh trạng thái dự án tại thời điểm nhận phản hồi mới nhất của GVHD. Mọi cập nhật sau khi tái cấu trúc theo yêu cầu mới cần được cập nhật vào file này.
