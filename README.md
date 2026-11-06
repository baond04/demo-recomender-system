# Trợ lý hội thoại AI cá nhân hóa: phần AI (GNN + GCL + RAG)

Đồ án tốt nghiệp PTIT. Sinh viên: Nguyễn Đức Bảo, Nguyễn Mạnh Cường. GVHD: TS. Đỗ Thị Liên.

Repo này chỉ chứa phần AI. Phần web (Spring Boot, React) làm sau. Mọi con số trong báo cáo lấy từ `results/*.json` do các lệnh dưới đây sinh ra.

## Cài đặt

Windows, Python 3.11, GPU NVIDIA có CUDA.

```bash
python -m venv .venv
```

```bash
.venv\Scripts\python -m pip install torch==2.5.1 --index-url https://download.pytorch.org/whl/cu121
```

```bash
.venv\Scripts\python -m pip install -r requirements.txt
```

Tạo file `.env` theo `.env.example` với `GOOGLE_API_KEY`. Không commit file này.

## Chạy toàn bộ

```bash
run_all.bat
```

Lệnh này kiểm tra GPU, chuẩn bị dữ liệu, dò tham số, huấn luyện 5 seed, chạy ReDial và vẽ biểu đồ. Kết quả đã có sẽ được bỏ qua, nên chạy lại an toàn. Trên RTX 3050 Laptop, toàn bộ mất nhiều giờ.

Chạy thử vài epoch để kiểm tra môi trường:

```bash
run_all.bat smoke
```

## Chạy từng bước

```bash
.venv\Scripts\python tests\test_core.py
```

```bash
.venv\Scripts\python -m pcrs.data --k 10
```

```bash
.venv\Scripts\python -m pcrs.run_rec tune --k 10
```

```bash
.venv\Scripts\python -m pcrs.run_rec train --k 10 --seeds 0 1 2 3 4
```

```bash
.venv\Scripts\python -m pcrs.run_rec ablation --k 10
```

```bash
.venv\Scripts\python -m pcrs.run_rec report --k 10
```

```bash
.venv\Scripts\python -m pcrs.run_redial train
```

```bash
.venv\Scripts\python -m pcrs.run_redial offline
```

```bash
.venv\Scripts\python -m pcrs.run_redial generate --n 200
```

```bash
.venv\Scripts\python -m pcrs.run_redial evaluate --n 200
```

```bash
.venv\Scripts\python -m pcrs.plots --k 10
```

```bash
.venv\Scripts\python docs\report\build_report.py
```

`generate` gọi Gemini và lưu từng phản hồi vào `results/redial/responses/`. Khi hết quota, lệnh dừng và chạy lại sẽ tiếp tục từ chỗ dở. Không có câu trả lời giả nào được dùng để tính metric.

## Cấu trúc

| Đường dẫn | Nội dung |
|---|---|
| `pcrs/data.py` | Food.com: lọc rating, k-core, chia theo từng user, seed cố định |
| `pcrs/models.py` | Popularity, BPR-MF, LightGCN, SGL, SimGCL |
| `pcrs/train.py` | Một lần huấn luyện: lấy mẫu âm trên GPU, mất mát, dừng sớm, đo thời gian và VRAM |
| `pcrs/metrics.py` | Precision, Recall, NDCG, MRR, HitRate, Coverage, Novelty, Diversity |
| `pcrs/run_rec.py` | Dò tham số, chạy nhiều seed, tổng hợp mean±std, phân tích lỗi |
| `pcrs/redial.py` | ReDial: chuẩn hóa hội thoại, lấy lượt gợi ý, đồ thị hội thoại-phim, fold-in |
| `pcrs/rag.py` | SBERT + ChromaDB + MMR |
| `pcrs/run_redial.py` | Prompt 5 khối, gọi Gemini, BLEU, ROUGE-L, Distinct-n, Recall@K |
| `pcrs/plots.py` | Biểu đồ cột và đường vào `results/figures/` |
| `tests/test_core.py` | Kiểm tra công thức bằng ví dụ tính tay |
| `docs/diagrams/` | Sơ đồ `.drawio` sửa được, SVG, PNG; `build_diagrams.py` sinh lại toàn bộ |
| `docs/report/` | Mã tạo báo cáo Word từ JSON kết quả |
| `docs/GIAI_THICH_BAO_VE.md` | Giải thích ngắn các khái niệm để bảo vệ |
| `archive/legacy/` | Code cũ, giữ lại để đối chiếu, không dùng |

## Dữ liệu

- `Food_Com_Dataset/interactions.parquet`: thực nghiệm gợi ý. `recipes.csv` trong repo bị lỗi (chỉ khoảng 1.200 mã công thức khác nhau) nên không dùng làm đặc trưng.
- `ReDial_Dataset/`: thực nghiệm hội thoại. Item là phim, tiếng Anh. Repo chỉ có `valid.jsonl` và `test.jsonl`, không có file train, nên `valid.jsonl` làm kho tri thức và đồ thị.
