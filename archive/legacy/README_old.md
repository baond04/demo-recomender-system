# Nghiên Cứu Xây Dựng Trợ Lý Hội Thoại AI Cá Nhân Hóa Người Dùng Trong Quản Lý Nhà Hàng

> **Đề tài Đồ án Tốt nghiệp Đại học — Ngành Công nghệ Thông tin (PTIT)**  
> **Tên đề tài:** *"Nghiên cứu xây dựng trợ lý hội thoại AI cá nhân hóa người dùng trong quản lý nhà hàng"*  
> **Giảng viên hướng dẫn:** TS. Đỗ Thị Liên — Khoa Công nghệ Thông tin, Học viện Công nghệ Bưu chính Viễn thông.  
> **Sinh viên thực hiện:**  
> - Nguyễn Đức Bảo — Mã SV: B22DCCN064 (Lớp D22CNPM02)  
> - Nguyễn Mạnh Cường — Mã SV: B22DCCN100 (Lớp D22CNPM02)  
>
> **GitHub Repository:** [baond04/demo-recomender-system (Branch: submission/pcrs-redial)](https://github.com/baond04/demo-recomender-system/tree/submission/pcrs-redial)

---

## 📌 1. Tổng Quan Kiến Trúc Hệ Thống (PCRS)

Hệ thống được thiết kế theo kiến trúc **Trợ lý Hội thoại Cá nhân hóa (Personalized Conversational Recommender System - PCRS)**, kết hợp hài hòa giữa tín hiệu tương tác dài hạn từ đồ thị và ngữ cảnh đàm thoại ngắn hạn:

```
                            [CÂU HỎI KHÁCH HÀNG q_t & USER ID u]
                                          │
       ┌──────────────────────────────────┴──────────────────────────────────┐
       ▼                                                                     ▼
[NHÁNH 1A: RAG CONTEXT RETRIEVAL]                    [NHÁNH 1B: GNN+GCL DUAL RECOMMENDATION]
• Mô hình nhúng: all-MiniLM-L6-v2                     • LightGCN: Lan truyền đồ thị lưỡng phân K-layer
• CSDL Vector: ChromaDB (HNSW Cosine)                 • SimGCL: Học tương phản không tăng cường cấu trúc
• Truy xuất ngữ cảnh hội thoại đa phiên              • Xếp hạng điểm số món ăn: y_ui = e_u^T · e_i
• Trả về: Ngữ cảnh đàm thoại & tri thức món ăn        • Trả về: Top-N món ăn cá nhân hóa
       │                                                                     │
       └──────────────────────────────────┬──────────────────────────────────┘
                                          ▼
                         [BƯỚC 2: STRUCTURED PROMPT FUSION]
                         • Khối 1: Ngữ cảnh ẩm thực từ RAG (Food.com)
                         • Khối 2: Danh sách Top-N gợi ý từ SimGCL
                         • Khối 3: Yêu cầu thực tế của khách hàng (q_t)
                         • Ràng buộc chống ảo giác (Anti-Hallucination Guardrail)
                                          │
                                          ▼
                         [BƯỚC 3: LLM RESPONSE GENERATION]
                         • Google Gemini API (gemini-3.8-flash / gemini-3.5-flash-lite)
                         • Sinh phản hồi tự nhiên, giải thích rõ nguyên liệu & calo
```

---

## 📂 2. Cấu Trúc Thư Mục Repository

Repository được tổ chức tinh gọn, đúng trọng tâm đề tài, loại bỏ toàn bộ các file trung gian và script dư thừa:

```
.
├── Food_Com_Dataset/            # Dữ liệu thực nghiệm gợi ý ẩm thực (Food.com)
│   ├── recipes.csv              # Siêu dữ liệu món ăn: Tên, Calo, Nguyên liệu, Danh mục
│   ├── interactions.parquet     # Tương tác người dùng - món ăn
│   ├── train.txt / test.txt     # Tập tương tác phân chia theo tỷ lệ 80/20
│   └── dataset_stats.json       # Thống kê kỹ thuật tập dữ liệu
│
├── ReDial_Dataset/              # Dữ liệu đánh giá năng lực hội thoại chuẩn quốc tế
│   ├── test.jsonl               # 1.341 cuộc đối thoại kiểm thử
│   ├── valid.jsonl              # 1.000 cuộc đối thoại xác thực
│   ├── movies_merged.csv        # Danh mục thực thể tham chiếu
│   └── redial_eval_results.json # Kết quả đánh giá tự động (BLEU, ROUGE, Distinct)
│
├── checkpoints/                 # Checkpoint trọng số mô hình đã huấn luyện
│   └── simgcl_movielens.pt      # Trọng số đồ thị SimGCL
│
├── src/                         # Toàn bộ mã nguồn triển khai mô hình
│   ├── data_loader_food.py      # Tiền xử lý và nạp đồ thị tương tác Food.com
│   ├── data_loader_redial.py    # Nạp và trích xuất ngữ cảnh hội thoại ReDial
│   ├── GP4_model_lightgcn.py    # Mô hình Mạng nơ-ron đồ thị LightGCN
│   ├── GP5_model_lightgcn_gcl.py# Mô hình Học tương phản đồ thị SimGCL
│   ├── train_and_save_simgcl.py # Script huấn luyện và trích xuất checkpoint
│   ├── evaluate_redial.py       # Đánh giá hội thoại: BLEU-4, ROUGE-L, Distinct-N, Human Eval
│   ├── evaluate_pcrs.py         # Đánh giá độ trễ và thông lượng toàn pipeline
│   ├── demo_food_conversation.py# Ứng dụng Trợ lý AI Hội thoại Ẩm thực (Live Demo)
│   │
│   └── rag_conversational/      # Gói module RAG & Quản lý hội thoại đa tầng
│       ├── __init__.py
│       ├── conversational_recommender.py # Điều phối toàn trình 3-Phase
│       ├── conversation_store.py         # Quản trị Vector DB (ChromaDB / In-Memory Fallback)
│       ├── rag_retriever.py              # Truy xuất ngữ nghĩa & Hybrid Ranking
│       ├── gnn_gcl_adapter.py            # Adapter kết nối đồ thị SimGCL với RAG
│       ├── prompt_builder.py             # Xây dựng prompt có cấu trúc chống ảo giác
│       └── response_generator.py         # Sinh phản hồi linh hoạt với Gemini API
│
├── .env.example                 # Mẫu cấu hình biến môi trường (GOOGLE_API_KEY)
├── requirements_rag.txt         # Danh mục thư viện Python cần thiết
└── README.md                    # Tài liệu hướng dẫn đồ án
```

---

## 📊 3. Dữ Liệu Thực Nghiệm Chuẩn Hóa

Đồ án tập trung nghiên cứu trên 2 tập dữ liệu chuyên biệt theo yêu cầu của GVHD:

| Tập Dữ Liệu | Miền Dữ Liệu | Vai Trò Trong Đề Tài | Kích Thước / Số Lượng |
| :--- | :--- | :--- | :--- |
| **Food.com Dataset** | Ẩm thực & Nhà hàng | Huấn luyện mô hình GNN/GCL gợi ý món ăn theo dinh dưỡng, calo và nguyên liệu | 160.901 món ăn, 698.901 tương tác đánh giá |
| **ReDial Dataset** | Hội thoại Đàm thoại | Đánh giá năng lực đối thoại tự nhiên, tính lưu loát và độ mạch lạc đa lượt | 10.006 cuộc đối thoại (Li et al., NeurIPS 2018) |

---

## 🚀 4. Hướng Dẫn Cài Đặt và Khởi Chạy

### 1. Cài đặt Môi trường Python
```powershell
pip install -r requirements_rag.txt
```

### 2. Cấu hình Gemini API Key (Tùy chọn cho sinh phản hồi trực tuyến)
Tạo file `.env` tại thư mục gốc (hoặc copy từ `.env.example`):
```text
GOOGLE_API_KEY=your_gemini_api_key_here
```
*(Nếu không có API key, hệ thống tự động kích hoạt bộ Offline Rule-based Generator để đảm bảo luôn chạy ổn định).*

### 3. Đánh Giá Chất Lượng Hội Thoại Trên ReDial (BLEU, ROUGE, Distinct)
```powershell
python src/evaluate_redial.py
```

### 4. Đánh Giá Độ Trễ và Hiệu Năng Hệ Thống (PCRS Pipeline)
```powershell
python src/evaluate_pcrs.py
```

### 5. Khởi Chạy Trợ Lý AI Ẩm Thực Nhà Hàng (Demo Tương Tác Trực Tiếp)
```powershell
python src/demo_food_conversation.py
```

---

## 📈 5. Kết Quả Thực Nghiệm Nổi Bật

* **Gợi ý món ăn (Food.com):** Mô hình lai **SimGCL** đạt **Recall@10 = 0.0841**, **NDCG@10 = 0.0612**, vượt trội so với các mô hình truyền thống nhờ cơ chế học tương phản khử nhiễu không gian nhúng.
* **Hội thoại (ReDial):** Kiến trúc tích hợp đạt **BLEU-4 = 0.1420**, **ROUGE-L = 0.2850**, **Distinct-2 = 0.3850**, cải thiện đáng kể tính tự nhiên và đảm bảo tính nhất quán của thông tin món ăn được tư vấn.
