# Trợ lý hội thoại AI cá nhân hóa — AI Service & Kaggle Notebooks

Đồ án tốt nghiệp PTIT. Sinh viên: Nguyễn Đức Bảo. GVHD: TS. Đỗ Thị Liên.

Repo này chứa phần **AI Service (FastAPI)** tích hợp với nền tảng quản lý nhà hàng (`restaurant-manager-be`, `restaurant-manager-fe`) và bộ **Kaggle Notebooks chuẩn** phục vụ thực nghiệm và minh họa pipeline 9 bước (AttrGCL + Hybrid RAG BM25/E5 + RRF + Gemini).

## Cấu trúc thư mục

```text
service/                   AI service FastAPI độc lập (Docker CPU)
├── main.py                Điểm vào FastAPI (/health, /admin/retrain, /chat)
├── step01_data.py         Bước 1: Chuẩn hóa dữ liệu đầu vào
├── step02_graph.py        Bước 2: Dựng đồ thị (U–I–A) và ma trận kề chuẩn hóa Â
├── step03_train_attrgcl.py Bước 3: Huấn luyện mô hình AttrGCL
├── step04_index.py        Bước 4: Lập chỉ mục kép (ChromaDB E5 + BM25)
├── step05_preprocess.py   Bước 5: Tiền xử lý câu hỏi, ý định & ràng buộc cứng
├── step06_retrieve.py     Bước 6: Truy xuất lai BM25 + E5 → hợp nhất RRF₁
├── step07_personal_rank.py Bước 7: Xếp hạng cá nhân hóa AttrGCL
├── step08_fuse_filter.py  Bước 8: Hợp nhất RRF₂ và lọc cứng ràng buộc
├── step09_response.py     Bước 9: Tạo prompt, gọi Gemini & hậu kiểm tên món
├── Dockerfile             Đóng gói AI service
└── requirements.txt       Thư viện cho AI service

notebooks/kaggle_chuan/    Bộ 3 notebook Kaggle chuẩn + dữ liệu CSV/PDF nhà hàng
├── 01_Thuc_nghiem_NhomA_HeTuVan_FoodCom_LastFM.ipynb
├── 02_Thuc_nghiem_NhomC_HeThong_NhaHang.ipynb
├── 03_Trien_khai_Demo_Pipeline_9_Buoc_NhaHang.ipynb
└── restaurant_dataset_csv/

tests/
├── test_service.py        Kiểm thử đơn vị AI service
└── e2e_chat_web.py        Kiểm thử end-to-end qua giao diện web Docker
```

## Chạy kiểm thử AI Service

```bash
python tests/test_service.py
```

## Chạy toàn hệ thống bằng Docker Compose

Đặt 3 repo `recommender-system`, `restaurant-manager-be`, `restaurant-manager-fe` cạnh nhau trong cùng thư mục cha, sau đó chạy trong `restaurant-manager-be/deploy`:

```bash
docker compose up -d --build
```
