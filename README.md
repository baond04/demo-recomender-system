# Trợ lý hội thoại AI cá nhân hóa: phần AI (GNN + GCL + RAG)

Đồ án tốt nghiệp PTIT. Sinh viên: Nguyễn Đức Bảo, Nguyễn Mạnh Cường. GVHD: TS. Đỗ Thị Liên.

Repo này là phần AI của nền tảng quản lý nhà hàng. Nó gồm hai phần:
- `crs/`: code thực nghiệm trên ba bộ dữ liệu (Food.com, ReDial, ViRestaurant);
- `service/`: AI service (FastAPI) mà backend Spring Boot gọi khi khách chat.

Mô hình gợi ý đề xuất là **AttrGCL**: SimGCL trên đồ thị khách–món–thuộc tính (nguyên liệu, loại món, thẻ), học bằng cross-entropy với 10 mẫu âm cộng InfoNCE. Mọi con số trong báo cáo lấy từ các file `results/*.json` do code trong repo sinh ra.

## Cấu trúc thư mục

```
crs/                     code thực nghiệm (thư viện dùng chung + các lệnh chạy)
service/                 AI service FastAPI dùng trong hệ thống nhà hàng
tests/                   kiểm thử công thức, luật tiếng Việt và AI service
data_raw/redial_official/  ReDial bản chính thức (train 10.006 hội thoại, test 1.342)
data_processed/          Food.com đã lọc và chia sẵn (foodcom_k10.npz), thực đơn và kịch bản hội thoại tiếng Việt
ViRestaurant_Dataset/    bộ nhà hàng Việt tự xây: 300 món, 1.000 khách, đơn hàng, đánh giá
ViFoodRec_Dataset/       4.000 món Việt (nguồn món cho ViRestaurant, so sánh mô hình nhúng tiếng Việt)
results/                 kết quả JSON, biểu đồ (figures/) và log các lần chạy thật
requirements.txt         thư viện cho thực nghiệm (GPU)
run_all.bat              chạy lại toàn bộ thực nghiệm Food.com và ReDial
```

## Mục đích từng file code

### Mô hình gợi ý (Food.com, mục 2.4 và 2.6 của báo cáo)

| File | Làm gì |
|---|---|
| `crs/data.py` | Đọc Food.com, giữ đánh giá từ 4 sao, lọc 10-core, chia train/val/test 80/10/10 theo từng khách (seed 2026), dựng nút thuộc tính món. Đọc dữ liệu cho mọi mô hình |
| `crs/models.py` | Các mô hình: Popularity, BPR-MF, LightGCN, SGL, SimGCL, XSimGCL, LightGCL và mô hình đề xuất AttrGCL |
| `crs/train.py` | Một lần huấn luyện: lấy mẫu âm, hàm mất mát (cross-entropy + λ·InfoNCE + điều chuẩn), dừng sớm theo Recall@20 trên val |
| `crs/metrics.py` | Precision, Recall, NDCG, MRR, Coverage@K, tính theo từng nhóm khách để không tràn bộ nhớ GPU |
| `crs/run_rec.py` | Dò siêu tham số trên val, chạy 5 seed, ablation, tổng hợp mean±std và kiểm định Wilcoxon |
| `crs/plots.py` | Vẽ biểu đồ cột và đường vào `results/figures/` từ file JSON |
| `crs/graph_nx.py` | Thống kê đồ thị và vẽ một vùng nhỏ quanh một khách (minh họa mục 2.3) |
| `crs/entities.py` | Trích thực thể (món, nguyên liệu, khẩu vị) từ bình luận Food.com, chỉ để minh họa mục 2.2. Cần dữ liệu Kaggle gốc |

### Hội thoại trên ReDial (phim, tiếng Anh)

| File | Làm gì |
|---|---|
| `crs/redial.py` | Đọc ReDial, tách lượt gợi ý, dựng đồ thị hội thoại–phim |
| `crs/rag.py` | Kho tri thức ReDial: nhúng bằng multilingual-e5-small, lưu ChromaDB, chọn đoạn bằng MMR, hậu kiểm tên phim |
| `crs/run_redial.py` | Huấn luyện mô hình trên đồ thị hội thoại–phim, đo Recall@K không cần LLM, gọi Gemini cho 3 hệ thống, tính BLEU, ROUGE-L |
| `crs/human_eval.py` | Tạo phiếu chấm mù cho người chấm và tổng hợp điểm. Chưa có người chấm nên chưa có số liệu |

### Tiếng Việt và dữ liệu nhà hàng

| File | Làm gì |
|---|---|
| `crs/textnorm.py` | Chuẩn hóa câu: bung viết tắt kiểu chat, nhận câu gõ không dấu |
| `crs/intent.py` | Phân loại ý định (gợi ý món, hỏi giá, đặt bàn…) và cảm xúc bằng luật từ khóa |
| `crs/constraints.py` | Trích ràng buộc (dị ứng, kiêng, chay, không cay, ngân sách) và lọc cứng danh sách món |
| `crs/retrieval.py` | BM25 và trộn thứ hạng RRF, dùng chung cho thực nghiệm và AI service |
| `crs/vifood.py` | Đọc ViFoodRec, sinh bộ câu hỏi kiểm tra truy xuất |
| `crs/run_vi_rag.py` | So sánh truy xuất tiếng Việt: BM25, ba mô hình nhúng, bản lai BM25 + E5 |
| `crs/vi_dialog.py` | Sinh thực đơn và kịch bản hội thoại nhà hàng có nhãn (92 món, 420 kịch bản) |
| `crs/vi_restaurant.py` | Sinh bộ ViRestaurant: 300 món, 1.000 khách, đơn hàng và đánh giá |
| `crs/run_vi_restaurant_rec.py` | Chạy các mô hình gợi ý trên ViRestaurant, cùng quy trình với Food.com |
| `crs/run_vi_dialog.py` | Đánh giá trợ lý trên kịch bản hội thoại qua đúng endpoint `/chat` của AI service |
| `crs/run_vifood_rec.py` | Thử mô hình gợi ý trên điểm đánh giá ViFoodRec (kết quả: ngang ngẫu nhiên, nên không dùng để huấn luyện) |
| `crs/export_vi_restaurant_sql.py` | Xuất ViRestaurant thành migration dữ liệu demo cho backend, để hệ thống và thực nghiệm dùng chung thực đơn |

### AI service (`service/`)

| File | Làm gì |
|---|---|
| `service/main.py` | FastAPI: `/chat` (luồng M5–M9), `/admin/retrain`, `/health` |
| `service/schemas.py` | Định dạng JSON trao đổi với backend Spring Boot |
| `service/attrgcl_model.py` | AttrGCL bản chạy CPU: học lại từ lịch sử gọi món và đánh giá, xếp hạng món cho từng khách |
| `service/vector_index.py` | Bước (2): nhúng thực đơn và thông tin quán bằng E5, lưu ChromaDB (`CHROMA_DIR`, chỉ nhúng lại đoạn đổi), dựng BM25 |
| `service/prompt_builder.py` | Prompt 5 khối và câu trả lời dự phòng khi không gọi được LLM |
| `service/llm_client.py` | Gọi Gemini; lỗi hoặc không có khóa thì trả về dự phòng |
| `service/config.py` | Biến môi trường của service |
| `service/data/restaurant_info.md` | Thông tin nhà hàng (đặt bàn, gửi xe, thanh toán…) đưa vào kho truy xuất; giờ mở cửa, liên hệ, nội quy lấy theo trang Cài đặt khi BE gửi `restaurantInfo` |
| `service/Dockerfile`, `service/requirements.txt` | Đóng gói service chạy CPU trong Docker |

### Kiểm thử (`tests/`)

| File | Làm gì |
|---|---|
| `tests/test_core.py` | Kiểm tra công thức bằng ví dụ tính tay (lan truyền, nhiễu, InfoNCE, metric) |
| `tests/test_constraints.py`, `tests/test_intent.py` | Kiểm tra luật tiếng Việt |
| `tests/test_service.py` | Kiểm tra AI service, không gọi Gemini |
| `tests/e2e_chat_web.py` | Kiểm thử trợ lý qua giao diện web thật (Playwright, có Gemini): 50 lượt, đối chiếu từng món hiện ra với CSDL. Cần hệ thống Docker đang chạy và `pip install playwright`; kết quả `results/e2e_chat_web.json` |
| `tests/bench_sparse.py` | Đo tốc độ nhân ma trận thưa trên GPU (phân tích độ phức tạp) |

## Dữ liệu

- **Food.com** (Majumder et al., 2019; Kaggle `shuyangli94/food-com-recipes-and-user-interactions`): file gốc trên 100 MB nên không đưa lên. Repo có sẵn `data_processed/foodcom_k10.npz` (đã lọc, chia và có nút thuộc tính), đủ để huấn luyện lại. Muốn tạo lại từ đầu thì tải Kaggle vào `data_raw/foodcom_kaggle/` rồi chạy `python -m crs.data --k 10`.
- **ReDial** (Li et al., 2018; CC BY 4.0): bản chính thức trong `data_raw/redial_official/`.
- **ViRestaurant**: bộ mô phỏng tự xây, mô tả cách sinh trong `ViRestaurant_Dataset/README.md`.
- **ViFoodRec** (Tran et al., 2024): danh mục món Việt, xem `ViFoodRec_Dataset/README.md`.

## Cài đặt

Windows, Python 3.11, GPU NVIDIA có CUDA.

```bash
python -m venv .venv
.venv\Scripts\python -m pip install torch==2.5.1 --index-url https://download.pytorch.org/whl/cu121
.venv\Scripts\python -m pip install -r requirements.txt
```

Tạo file `.env` theo `.env.example`, điền `GOOGLE_API_KEY`. Không có khóa thì các phần gọi Gemini dùng câu trả lời dự phòng.

## Chạy

Kiểm thử:

```bash
.venv\Scripts\python tests\test_core.py
.venv\Scripts\python tests\test_constraints.py
.venv\Scripts\python tests\test_intent.py
.venv\Scripts\python tests\test_service.py
```

Toàn bộ thực nghiệm Food.com và ReDial (nhiều giờ trên RTX 3050 Laptop; kết quả đã có thì bỏ qua):

```bash
run_all.bat          # chạy đầy đủ
run_all.bat smoke    # chạy thử vài epoch
```

Từng bước:

```bash
.venv\Scripts\python -m crs.run_rec tune --k 10
.venv\Scripts\python -m crs.run_rec train --k 10 --seeds 0 1 2 3 4
.venv\Scripts\python -m crs.run_rec ablation --k 10
.venv\Scripts\python -m crs.run_rec report --k 10
.venv\Scripts\python -m crs.run_redial train
.venv\Scripts\python -m crs.run_redial offline
.venv\Scripts\python -m crs.run_redial generate --n 200
.venv\Scripts\python -m crs.run_redial evaluate --n 200
.venv\Scripts\python -m crs.run_vi_restaurant_rec
.venv\Scripts\python -m crs.run_vi_rag
.venv\Scripts\python -m crs.run_vi_dialog
.venv\Scripts\python -m crs.plots --k 10
```

`generate` lưu từng phản hồi Gemini vào `results/redial_e5/responses/`. Hết hạn mức thì lệnh dừng, chạy lại sẽ tiếp tục. Không có câu trả lời giả nào được dùng để tính metric.

AI service:

```bash
.venv\Scripts\python -m uvicorn service.main:app --port 8000
```

## Kết quả chính

| File | Nội dung |
|---|---|
| `results/summary_foodcom_k10.json` | Food.com, 7 mô hình + AttrGCL, 5 seed, mean±std, kiểm định |
| `results/ablation_foodcom_k10.json` | Ablation: tắt InfoNCE (λ = 0), các biến thể đồ thị (chỉ nút thuộc tính, chỉ cạnh Item–Item, cả hai) |
| `results/redial_e5/` | ReDial 200 lượt, ba hệ thống (Vanilla LLM, Vanilla RAG, GNN+GCL+RAG) |
| `results/vi_restaurant_rec.json` | Các mô hình gợi ý trên ViRestaurant |
| `results/vi_rag_vifood.json` | So sánh truy xuất tiếng Việt |
| `results/vi_dialog.json`, `results/vi_dialog_300.json` | Đánh giá trợ lý trên kịch bản hội thoại nhà hàng |
| `results/figures/` | Biểu đồ dùng trong báo cáo |
