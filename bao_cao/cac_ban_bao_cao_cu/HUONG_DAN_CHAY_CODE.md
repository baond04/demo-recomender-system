# HUONG DAN CHAY CODE VA CAI DAT MOI TRUONG

---

## 1. YEU CAU HE THONG

| Thanh phan | Phien ban yeu cau |
|:---|:---|
| Python | 3.9+ (khuyen nghi 3.11) |
| PyTorch | 2.0+ |
| CUDA (tuy chon) | 11.8+ (neu co GPU) |
| RAM | Toi thieu 8GB (khuyen nghi 16GB cho Yelp) |
| Dung luong dia | ~5GB (bao gom tat ca dataset) |

---

## 2. CAI DAT MOI TRUONG PYTHON

```powershell
# Cai dat tat ca thu vien can thiet
pip install -r requirements_rag.txt
```

**Noi dung requirements_rag.txt:**
```
torch>=2.0.0
numpy>=1.24.0
scikit-learn>=1.3.0
chromadb>=0.4.0
sentence-transformers>=2.2.2
google-genai>=0.3.0
pandas>=2.0.0
pyarrow>=12.0.0
```

---

## 3. CAU TRUC DU LIEU

Cac bo du lieu can duoc dat dung thu muc:

```
demo-recomender-system/
├── ml-latest-small/          (MovieLens 100K)
│   ├── movies.csv
│   ├── ratings.csv
│   └── tags.csv
│
├── hetrec2011-lastfm-2k/     (Last.fm)
│   ├── user_artists.dat
│   └── artists.dat
│
├── reviews_Musical_Instruments_5.json/  (Amazon)
│   └── Musical_Instruments_5.json
│
├── TripAdvisor_Dataset/       (neu co)
│   └── *.parquet
│
└── checkpoints/               (trong so mo hinh da huan luyen)
    └── simgcl_best.pth
```

---

## 4. CHAY TOAN BO THUC NGHIEM

### 4.1. Chay so sanh 6 mo hinh tren 3 dataset chinh

```powershell
python src/run_all_experiments.py
```

Ket qua se duoc in ra console va luu vao `experiment_results.json`.

### 4.2. Huan luyen rieng mo hinh SimGCL

```powershell
python src/train_and_save_simgcl.py
```

Mo hinh se duoc luu tai `checkpoints/simgcl_best.pth`.

---

## 5. DEMO TRO LY HOI THOAI PCRS

### 5.1. Che do kiem thu nhanh (khong can API Key)

```powershell
python src/demo_conversation.py --test-mode
```

- Do tre: < 25ms
- Khong can ket noi internet
- Su dung Local Rule-based Generator

### 5.2. Che do tuong tac truc tiep

```powershell
python src/demo_conversation.py
```

- Tuong tac truc tiep voi mo hinh
- Ho tro tieng Viet va tieng Anh

### 5.3. Su dung Gemini API (tuy chon)

```powershell
# Dat bien moi truong
$env:GOOGLE_API_KEY = "your-api-key-here"

# Chay voi Gemini Flash
python src/demo_conversation.py
```

---

## 6. DANH GIA DO TRE PIPELINE PCRS

```powershell
python src/evaluate_pcrs.py
```

Ket qua do tre theo tung buoc se duoc in chi tiet.

---

## 7. CAC LENH HAY DUNG

```powershell
# Kiem tra cai dat PyTorch
python -c "import torch; print(torch.__version__, torch.cuda.is_available())"

# Kiem tra cai dat ChromaDB
python -c "import chromadb; print('ChromaDB OK')"

# Kiem tra cai dat Sentence Transformers
python -c "from sentence_transformers import SentenceTransformer; print('OK')"

# Chay thu mo hinh GP7 don le
python src/GP7_model_gnn_gcl_rag.py
```

---

## 8. XU LY LOI THUONG GAP

### Loi: "ModuleNotFoundError: No module named 'torch'"
```powershell
pip install torch --index-url https://download.pytorch.org/whl/cpu
```

### Loi: "ChromaDB connection error"
```powershell
pip install chromadb --upgrade
```

### Loi: "OutOfMemoryError" khi chay Yelp dataset
Giam batch_size trong run_all_experiments.py:
```python
BATCH_SIZE = 1024  # Giam tu 4096 xuong 1024
```

### Loi: UTF-8 encoding tren Windows
Mo dau moi file Python:
```python
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
```
