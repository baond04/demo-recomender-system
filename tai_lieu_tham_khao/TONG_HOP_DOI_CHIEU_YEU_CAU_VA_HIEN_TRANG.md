# BẢN TỔNG HỢP ĐỐI CHIẾU: YÊU CẦU CÔ GIÁO vs. NỘI DUNG ĐÃ CÓ

> **Đề tài:** Nghiên cứu xây dựng Trợ lý Hội thoại AI Cá nhân hóa Người dùng trong Quản lý Nhà hàng  
> **GVHD:** TS. Đỗ Thị Liên — PTIT  
> **Ngày đối chiếu:** 05/10/2026

---

## I. SƠ ĐỒ TỔNG QUAN NHANH (TRAFFIC LIGHT)

```
🟢 ĐÃ CÓ & ĐÁP ỨNG TỐT    ⚠️ CÓ NHƯNG CẦN BỔ SUNG/SỬA    🔴 CHƯA CÓ, PHẢI VIẾT MỚI
```

| # | Mục theo yêu cầu Cô | Trạng thái | Nguồn đã có | Việc cần làm |
|:---:|:---|:---:|:---|:---|
| **CHƯƠNG 1** | | | | |
| 1.1 | Bối cảnh & nhu cầu thực tế ngành nhà hàng | ⚠️ | Mục 1.1 cũ (bối cảnh chung chung) | Cụ thể hóa vào F&B: khẩu vị, đặt bàn, dịp tiệc |
| 1.2 | Mô tả bài toán + Toán học hóa Input/Process/Output | ⚠️ | Mục 2.1 cũ (có toán học nhưng thiếu ký hiệu chuẩn) | Mô hình hóa lại theo style bài báo PAKDD 2025 |
| 1.3 | Khảo sát CRS thế giới (ReDial, OpenDialKG, G-CRS, GraphRAG-IRL) | 🔴 | Không có | Viết mới hoàn toàn |
| 1.3 | Tình hình nghiên cứu tại Việt Nam | 🔴 | Không có | Viết mới hoàn toàn |
| 1.3 | Hạn chế phương pháp cũ (rule-based, keyword matching) | 🔴 | Có đề cập ngắn trong mục 2.2 cũ | Mở rộng & làm sâu hơn |
| 1.4 | Mục tiêu, phạm vi, hướng tiếp cận đề tài | ⚠️ | Rải rác ở mục 1.2 & 2.3 cũ | Tập hợp lại thành mục riêng, gắn vào nhà hàng |
| **CHƯƠNG 2** | | | | |
| 2.1 | Kiến trúc tổng quát (sơ đồ 4 khối module) | ⚠️ | `PCRS_Architecture.drawio` (2 nhánh) | Vẽ lại theo style 2 bài báo, đủ 4 khối rõ ràng |
| 2.2 | Tiền xử lý & trích xuất đặc trưng | ⚠️ | Có nhánh 1A (RAG embedding) nhưng sơ sài | Thêm: NER ẩm thực, text normalization TV, rating |
| 2.3 | Xây dựng đồ thị quan hệ | ⚠️ | Có mục 3.2 (đồ thị lưỡng phân + chuẩn hóa) | Thêm: Node thuộc tính, Edge quan hệ món ăn, DGL/NetworkX |
| 2.4 | Thiết kế GNN + GCL | 🟢 | Đầy đủ trong mục 3.2 (6 bước, LightGCN, SimGCL, Loss) | Đánh số công thức chuẩn (2.1), (2.2),... |
| 2.5 | Tích hợp RAG cho hội thoại | 🟢 | Đầy đủ trong mục 3.1, 3.3, 3.4 (ChromaDB, MMR, Prompt 5 khối) | Đánh số công thức chuẩn |
| 2.6.1 | Dữ liệu thực nghiệm (ReDial, OpenDialKG + đặc tả chi tiết) | ⚠️ | Có 7 dataset nhưng thiếu ReDial & OpenDialKG | Thêm đặc tả 2 bộ CRS chuẩn, bảng thống kê đầy đủ |
| 2.6.2.1 | Môi trường thực nghiệm (HW + SW) | 🟢 | Có trong `HUONG_DAN_CHAY_CODE.md` | Đưa vào báo cáo chính thức |
| 2.6.2.2 | Chia dữ liệu, siêu tham số | 🟢 | Có trong báo cáo (70/10/20%, bảng HParam) | Chuẩn hóa định dạng |
| 2.6.2.3 | Độ đo chất lượng hội thoại (BLEU, ROUGE, Human Eval) | 🔴 | Chỉ có 11 độ đo gợi ý, không có BLEU/ROUGE | Thêm mới + thiết kế bảng Human Evaluation |
| 2.6.2.4 | Baselines CRS chuyên dụng (ReDial, KGSF, Prompt-only) | ⚠️ | Có 7 GP nhưng thiếu CRS baseline chuyên biệt | Bổ sung so sánh với CRS-specific methods |
| 2.6.2.5 | Phân tích độ phức tạp (Time/Memory complexity) | 🔴 | Không có | Viết phân tích $O(K|\mathcal{E}|d)$ |
| 2.6.2.5 | Phân tích lỗi (Error Analysis) | 🔴 | Không có | Viết phân tích Cold-start, ambiguous queries |
| 2.6.2.5 | Biểu đồ trực quan (bar/line charts) | 🔴 | Không có hình ảnh biểu đồ | Tạo biểu đồ từ số liệu đã có |
| 2.6.2.5 | Phân tích lý do Hybrid vượt trội | 🟢 | Có trong mục 5.7 (Ablation Study chi tiết) | Di chuyển và mở rộng |
| **Hình thức** | | | | |
| F1 | Công thức tự gõ 100%, đánh số thứ tự | ⚠️ | Có công thức nhưng chưa đánh số `(2.1)...` | Đánh số toàn bộ |
| F2 | Sơ đồ vector nội bộ (.drawio), có file gốc | ⚠️ | Có 6 file .drawio nhưng cần cập nhật 1 hình chính | Cập nhật PCRS_Architecture.drawio |
| F3 | Phụ lục cài đặt + link GitHub | ⚠️ | Có `HUONG_DAN_CHAY_CODE.md` nhưng chưa có GitHub | Tạo GitHub repo + đưa link vào |
| F4 | File Word/LaTeX chỉnh sửa được + thư mục ảnh gốc | ⚠️ | Có .docx và .drawio nhưng chưa đóng gói đúng | Đóng gói hoàn chỉnh để nộp |

---

## II. CHI TIẾT ĐỐI CHIẾU TỪNG MỤC

---

### CHƯƠNG 1 — XÁC ĐỊNH YÊU CẦU CỦA TRỢ LÝ HỘI THOẠI AI

---

#### MỤC 1.1 — Bối cảnh và nhu cầu thực tế của ngành nhà hàng

| Tiêu chí Cô yêu cầu | Đã có trong báo cáo cũ | Còn thiếu | Hành động cần làm |
|:---|:---|:---|:---|
| Xu hướng ứng dụng AI trong dịch vụ khách hàng F&B | Mục 1.1 — Viết chung về "kỷ nguyên bùng nổ thông tin số", LLM trong gợi ý | Số liệu thị trường F&B, xu hướng digital dining, chatbot nhà hàng tại VN | Thêm dữ liệu cụ thể ngành F&B và các ứng dụng thực tế |
| Nhu cầu cá nhân hóa gợi ý món ăn | Đề cập trong phần mở đầu nhưng viết về phim/nhạc | Không có ví dụ về khẩu vị/dịp ăn/đặt bàn | Viết lại tập trung vào: khẩu vị, ăn kiêng, dịp tiệc, đặt bàn thông minh |
| Nhu cầu quản lý đặt bàn | ❌ Không có | Toàn bộ | Thêm mới |
| Hỗ trợ hội thoại đa lượt | Có trong phần kiến trúc nhưng không phân tích nhu cầu | Phân tích vấn đề "một lượt" hiện tại | Mô tả bài toán multi-turn cụ thể |

> **Tóm tắt Mục 1.1:** Nội dung cũ quá chung chung, chưa gắn vào ngành nhà hàng. Cần **viết lại** với số liệu F&B thực tế và ba nhu cầu cụ thể: gợi ý món — đặt bàn — hội thoại đa lượt.

---

#### MỤC 1.2 — Mô tả bài toán + Mô hình hóa toán học

| Tiêu chí Cô yêu cầu | Đã có | Còn thiếu | Hành động |
|:---|:---|:---|:---|
| Làm rõ **Input**: câu hỏi, lịch sử hội thoại, dữ liệu menu | Mục 2.1 có định nghĩa $U, I, \mathcal{G}$ và kho hội thoại $\mathcal{D}$ | Chưa đưa vào dữ liệu menu $\mathcal{M}$ như một thành phần Input | Cập nhật: $\mathcal{X} = \langle u, q_t, C_{t-1}, \mathcal{G}, \mathcal{M} \rangle$ |
| Làm rõ **Process**: RAG → GNN → Sinh phản hồi | Mục 2.3 mô tả 2 nhánh song song | Chưa có ký hiệu toán học chuẩn cho từng bước Process | Viết dạng: $\hat{\mathcal{I}}_K = \arg\max...$ và $\mathcal{P}_{prompt} = \text{Template}(...)$ |
| Làm rõ **Output**: phản hồi + gợi ý + action hệ thống | Mục 2.1 đề cập $r_t$ và danh sách gợi ý | Chưa có tác vụ hành động hệ thống $\mathcal{S}_{action}$ (đặt bàn, gọi món) | Bổ sung thành phần Output thứ 3 |
| **Mô hình hóa bằng ký hiệu toán học** (theo style 2 bài báo) | Có công thức nhưng ký hiệu không nhất quán ($e$, $z$, $v$ lẫn lộn) | Chưa định nghĩa rõ ràng, nhất quán từ đầu | Xây dựng Notation Table thống nhất, đặt ngay đầu Chương 1 |

**Ký hiệu cần thống nhất (Notation Table):**

| Ký hiệu | Ý nghĩa | Ghi chú |
|:---:|:---|:---|
| $\mathcal{U}$ | Tập khách hàng | $|\mathcal{U}| = M$ |
| $\mathcal{I}$ | Tập món ăn | $|\mathcal{I}| = N$ |
| $\mathcal{A}$ | Tập thuộc tính món (loại, nguyên liệu, giá) | |
| $\mathcal{G} = (\mathcal{V}, \mathcal{E})$ | Đồ thị quan hệ | $\mathcal{V} = \mathcal{U} \cup \mathcal{I} \cup \mathcal{A}$ |
| $\mathcal{M}$ | Cơ sở dữ liệu thực đơn nhà hàng | |
| $C_t$ | Lịch sử hội thoại đến lượt $t$ | $C_t = \{(u_1,r_1),...,(u_t)\}$ |
| $q_t$ | Câu hỏi hiện tại của khách | |
| $\mathbf{z}_u, \mathbf{z}_i$ | Vector biểu diễn người dùng / món ăn sau GNN | $\in \mathbb{R}^d$ |
| $\hat{\mathcal{I}}_K$ | Danh sách Top-$K$ món gợi ý | |
| $r_t$ | Phản hồi hội thoại tự nhiên của hệ thống | |

> **Tóm tắt Mục 1.2:** Nội dung cũ có cơ sở nhưng ký hiệu không chuẩn và thiếu nhất quán. Cần **viết lại** theo chuẩn bài báo quốc tế với Notation Table rõ ràng và 3 thành phần I-P-O mô hình hóa đầy đủ.

---

#### MỤC 1.3 — Các hướng tiếp cận đã có (Phải viết mới hoàn toàn)

**Hiện trạng:** Mục 2.2 cũ chỉ so sánh 4 thế hệ công nghệ gợi ý theo tiêu chí kỹ thuật (latency, accuracy), **không có khảo sát hệ CRS cụ thể**.

**Cần viết mới:**

| Nội dung cần thêm | Nguồn tham khảo |
|:---|:---|
| **ReDial** (NeurIPS 2018) — Bộ dữ liệu + mô hình CRS đầu tiên, kiến trúc RNN+VAE | Papers With Code, arXiv:1812.07617 |
| **OpenDialKG** (ACL 2019) — Đồ thị tri thức kết hợp đối thoại tự nhiên | arXiv:1906.01082 |
| **G-CRS / Graph Retrieval-Augmented LLM** (PAKDD 2025) — Bài báo cô chỉ định | Qiu et al., PAKDD 2025 |
| **GraphRAG-IRL** (arXiv 2026) — IRL pre-ranking + LLM re-ranking | Liang et al., arXiv:2604.19128 |
| Tình hình nghiên cứu tại Việt Nam | Tìm tài liệu từ các hội thảo RIVF, KSE, FPT.AI, VNPT |
| Hạn chế rule-based: không hiểu ngữ cảnh, thiên kiến popularity | Phân tích từ 2 bài báo chỉ định |

---

#### MỤC 1.4 — Mục tiêu, phạm vi và hướng tiếp cận

**Hiện trạng:** Thông tin rải rác ở mục 1.1, 1.2 cũ và phần giới thiệu Chương 2.

**Cần tập hợp và viết thành mục riêng**, nhấn mạnh:
- Phạm vi nghiệp vụ cụ thể: nhà hàng → gợi ý món + đặt bàn
- Hướng tiếp cận lai: GNN+GCL (cấu trúc) + RAG (ngữ nghĩa) + LLM (hội thoại)
- Lý do chọn hướng này thay vì các phương án khác (so với ReDial, KGSF...)

---

### CHƯƠNG 2 — ĐỀ XUẤT MÔ HÌNH LAI GNN – GCL – RAG

---

#### MỤC 2.1 — Kiến trúc tổng quát

| Tiêu chí | Đã có | Còn thiếu | Hành động |
|:---|:---|:---|:---|
| Hình kiến trúc 4 khối kết nối với nhau | `PCRS_Architecture.drawio` (có 2 nhánh song song) | Cần 4 khối rõ ràng: (1) Tiền xử lý, (2) Đồ thị, (3) GNN+GCL, (4) RAG+LLM | **Cập nhật lại** sơ đồ theo style 2 bài báo cô chỉ định |
| Vẽ bằng công cụ vector nội bộ | ✅ Có file `.drawio` | Cần export PNG/SVG chất lượng cao để đưa vào Word | Export ảnh chất lượng cao từ draw.io |
| Diễn giải từng module (từ 2.2 trở đi) | ✅ Có đầy đủ trong Chương 3 cũ | Cần đánh số công thức theo chuẩn `(2.1),...` | Đánh số lại toàn bộ |
| Quy trình tổng thể end-to-end | ✅ Mục 4.2 (Pipeline 5 giai đoạn) | | Di chuyển và tóm tắt vào mục 2.1 |

---

#### MỤC 2.2 — Tiền xử lý và trích xuất đặc trưng

**Đã có:** Phần mã hóa vector (MiniLM Encoder) trong mục 3.1 cũ.

**Cần bổ sung:**
- Text Normalization tiếng Việt (teencode, viết tắt ẩm thực: "ko cay" → "không cay")
- NER trích xuất thực thể ẩm thực: tên món, khẩu vị, dịp, thời gian, số lượng
- Tích hợp dữ liệu định lượng: tần suất $f_{u,i}$ và rating $r_{u,i} \in [1,5]$

---

#### MỤC 2.3 — Xây dựng đồ thị quan hệ

**Đã có:** Đồ thị lưỡng phân $\mathcal{G} = (\mathcal{U} \cup \mathcal{I}, \mathcal{E})$ trong mục 3.2 cũ và file `Hinh_1_1_Bipartite_Graph.drawio`.

**Cần bổ sung:**
- Node thuộc tính $a \in \mathcal{A}$ (nguyên liệu, loại món, mức giá)
- Edge đa loại: `ordered`, `preferred`, `has_attribute`, `co_ordered`
- Công thức trọng số cạnh: $w_{u,i} = 1 + \log(1+\text{freq}_{u,i})$ và $w_{i,j} = \cos(\mathbf{e}_i, \mathbf{e}_j)$
- Cách biểu diễn bằng DGL/NetworkX/PyG

---

#### MỤC 2.4 — Thiết kế GNN + GCL ✅ (Đã đầy đủ nhất)

**Đã có hoàn chỉnh** trong mục 3.2 cũ (6 bước chi tiết):
- Bước 1: Chuẩn bị ma trận kề chuẩn hóa $\hat{\mathbf{A}}$
- Bước 2: LightGCN Message Passing công thức chuẩn
- Bước 3: Mean Pooling đa tầng
- Bước 4: SimGCL Noise Perturbation $\mathbf{e}' = \mathbf{e} + \epsilon\delta/\|\delta\|_2$
- Bước 5: Joint Loss $\mathcal{L}_{total} = \mathcal{L}_{BPR} + \lambda\mathcal{L}_{cl}$
- Bước 6: Top-N Scoring + Train Masking

**Chỉ cần:** Đánh số công thức chuẩn `(2.1)`, `(2.2)`,... và xác nhận không còn lỗi ký hiệu.

---

#### MỤC 2.5 — Tích hợp RAG cho hội thoại ✅ (Đã đầy đủ)

**Đã có hoàn chỉnh** trong mục 3.1, 3.3, 3.4 cũ:
- ChromaDB HNSW vector store
- MMR Diversification $\lambda_{mmr} = 0.6$
- Prompt 5 khối kỹ thuật + Khóa ảo giác 3 tầng
- Cơ chế Fallback (Gemini Flash → Mock Generator)
- Bản mẫu Prompt nguyên văn hoàn chỉnh

**Chỉ cần:** Đánh số công thức và kiểm tra ký hiệu nhất quán.

---

#### MỤC 2.6 — Kiểm thử phương pháp đề xuất

---

##### 2.6.1 — Dữ liệu thực nghiệm

| Dataset | Đặc tả trong báo cáo cũ | Tình trạng |
|:---|:---|:---:|
| MovieLens 100K | ✅ Đầy đủ (609U, 9742I, 81763R) | 🟢 |
| Amazon Musical Inst. | ✅ Đầy đủ (1429U, 900I, 9794R) | 🟢 |
| Last.fm HetRec 2011 | ✅ Đầy đủ (1892U, 17632I, 92834R) | 🟢 |
| TripAdvisor | ⚠️ Có sơ lược | ⚠️ |
| Yelp 2018 | ⚠️ Có sơ lược | ⚠️ |
| Taobao | ⚠️ Có sơ lược | ⚠️ |
| Netflix Prize | ⚠️ Có sơ lược | ⚠️ |
| **ReDial** | ❌ Chưa có | 🔴 |
| **OpenDialKG** | ❌ Chưa có | 🔴 |

**→ Cần bổ sung:** Đặc tả 2 bộ dữ liệu CRS chuẩn quốc tế (ReDial, OpenDialKG) vì đây là benchmark tiêu chuẩn của bài toán Conversational Recommender System mà đề tài hướng tới.

---

##### 2.6.2.3 — Độ đo thực nghiệm (🔴 Thiếu quan trọng)

**Đã có (11 độ đo gợi ý):**

| Nhóm | Độ đo đã có |
|:---|:---|
| Độ chính xác gợi ý | Precision@K, Recall@K, NDCG@K, MRR@K, Coverage@K, HitRate@K, F1@K, MAP@K, Novelty@K, Diversity@K, Improvement% |

**Chưa có (Cô yêu cầu bổ sung):**

| Nhóm | Độ đo cần thêm | Mô tả |
|:---|:---|:---|
| **Chất lượng hội thoại** | BLEU-1, BLEU-2, BLEU-4 | Đo n-gram overlap với câu trả lời chuẩn của con người |
| **Chất lượng hội thoại** | ROUGE-1, ROUGE-2, ROUGE-L | Đo độ bao phủ thông tin |
| **Chất lượng hội thoại** | Distinct-1, Distinct-2 | Đo đa dạng từ vựng, chống lặp từ |
| **Human Evaluation** | Fluency, Informativeness, Relevance, Safety | Đánh giá 5 điểm Likert bởi 3 chuyên gia |

> ⚡ **Vấn đề kỹ thuật:** Để đo BLEU/ROUGE cần có bộ câu trả lời chuẩn (reference responses). Cần xây dựng một tập test nhỏ ~100 câu hội thoại có ground truth để đánh giá.

---

##### 2.6.2.4 — Baselines so sánh

**Đã có (7 giải pháp GP1–GP7):**

| GP | Tên | Phân loại |
|:---:|:---|:---|
| GP1 | Content-Based | Traditional |
| GP2 | Matrix Factorization (BPR) | Traditional |
| GP3 | Hybrid MF+CB | Traditional |
| GP4 | LightGCN | GNN |
| GP5 | SimGCL | GNN+GCL |
| GP6 | Vanilla RAG | RAG-only |
| GP7 | **GNN+GCL+RAG (PCRS)** | **Đề xuất** |

**Cần bổ sung (CRS-specific baselines):**

| Phương pháp | Mô tả | Tại sao cần |
|:---|:---|:---|
| **ReDial (REDIAL)** | CRS đầu tiên với RNN + VAE (NeurIPS 2018) | Baseline chuẩn cho bài toán CRS |
| **KGSF** | Knowledge Graph + Seq2Seq (KDD 2020) | CRS dùng đồ thị tri thức |
| **Prompt-only LLM** | ChatGPT/Gemini không có GNN, không có RAG | Chứng minh vượt trội LLM thuần túy |

---

##### 2.6.2.5 — Phân tích kết quả (🔴 Ba nội dung thiếu)

**Đã có:**
- Phân tích định lượng 7 bảng kết quả (Bảng 5.2–5.8)
- Ablation Study 4 cấu hình trên Last.fm & MovieLens
- Bảng Latency Breakdown (Bảng 5.8, Hình 11)
- Phân tích tại sao Hybrid vượt trội (mục 5.7, chi tiết 4 luận điểm)

**Chưa có — cần bổ sung:**

```
🔴 1. Phân tích độ phức tạp tính toán
   ├── Time Complexity: O(K·|E|·d) cho GNN vs O(L·N²·d) cho LLM fine-tune
   └── Memory Footprint: kích thước model, VRAM yêu cầu, ChromaDB size

🔴 2. Phân tích lỗi (Error Analysis)
   ├── Cold-start: khách hàng mới không có lịch sử
   ├── Ambiguous query: "Muốn ăn nhẹ" → không đủ thông tin để gợi ý
   ├── Conflict request: "Lẩu nhưng không cay" → hiểu được không?
   └── Out-of-menu hallucination test (đã xử lý qua khóa ảo giác, cần báo cáo số liệu)

🔴 3. Biểu đồ trực quan hóa
   ├── Bar chart: So sánh Precision@K, Recall@K, NDCG@K giữa 7+3 giải pháp
   ├── Line chart: Đường cong Loss/NDCG theo epoch (learning curve)
   └── Biểu đồ Explainability: đường suy luận trên đồ thị U→Order→Ingredient→Food
```

---

## III. BẢNG ƯU TIÊN THỰC HIỆN (THEO ĐỘ KHÓ & THỜI GIAN)

| Ưu tiên | Việc cần làm | Thời gian ước tính | Người phụ trách |
|:---:|:---|:---:|:---:|
| 🔥 Rất cao | Viết lại Mục 1.2: Toán học hóa Input-Process-Output chuẩn bài báo | 1 ngày | Bảo |
| 🔥 Rất cao | Viết mới Mục 1.3: Khảo sát CRS (ReDial, OpenDialKG, G-CRS, GraphRAG-IRL) | 2 ngày | Cường |
| 🔥 Rất cao | Cập nhật sơ đồ kiến trúc 4 khối (draw.io) theo style 2 bài báo | 1 ngày | Bảo |
| 🔥 Rất cao | Đánh số toàn bộ công thức theo `(2.1), (2.2),...` | 0.5 ngày | Bảo & Cường |
| 🔴 Cao | Thêm độ đo hội thoại (BLEU/ROUGE) + Thiết kế Human Evaluation | 2 ngày | Cường |
| 🔴 Cao | Viết phân tích độ phức tạp tính toán (Time/Memory) | 1 ngày | Bảo |
| 🔴 Cao | Viết phân tích lỗi (Error Analysis) — 4 trường hợp | 1 ngày | Cường |
| 🔴 Cao | Vẽ biểu đồ trực quan (Bar chart, Line chart) từ dữ liệu đã có | 1.5 ngày | Bảo |
| 🟡 Trung bình | Viết lại Mục 1.1: Bối cảnh F&B cụ thể | 0.5 ngày | Cường |
| 🟡 Trung bình | Bổ sung Mục 2.2: NER ẩm thực + Text Normalization TV | 0.5 ngày | Cường |
| 🟡 Trung bình | Bổ sung Mục 2.3: Node thuộc tính, Edge đa loại, DGL/NetworkX | 0.5 ngày | Bảo |
| 🟡 Trung bình | Bổ sung đặc tả ReDial và OpenDialKG vào mục 2.6.1 | 1 ngày | Cường |
| 🟡 Trung bình | Thêm CRS baselines (ReDial, KGSF, Prompt-only LLM) vào so sánh | 1.5 ngày | Bảo & Cường |
| 🟢 Thấp | Viết Mục 1.4: Mục tiêu, phạm vi, hướng tiếp cận | 0.5 ngày | Cường |
| 🟢 Thấp | Phụ lục: GitHub repo + link code thực nghiệm | 0.5 ngày | Bảo |
| 🟢 Thấp | Đóng gói file Word + thư mục ảnh vector để nộp cô | 0.5 ngày | Bảo & Cường |

**Tổng ước tính: 15.5 ngày-người** (2 người × 8 ngày = vừa đủ trong deadline 14 ngày)

---

## IV. THỐNG KÊ TỈ LỆ HOÀN THÀNH

```
CHƯƠNG 1 (Xác định yêu cầu)
────────────────────────────────────────────────
Mục 1.1  [▓▓▓░░░░░░░] 30%  — Cần viết lại tập trung vào F&B
Mục 1.2  [▓▓▓▓▓░░░░░] 50%  — Có cơ sở, cần chuẩn hóa ký hiệu
Mục 1.3  [░░░░░░░░░░]  0%  — Viết mới hoàn toàn
Mục 1.4  [▓▓░░░░░░░░] 20%  — Tập hợp và viết lại

CHƯƠNG 2 (Đề xuất mô hình lai)
────────────────────────────────────────────────
Mục 2.1  [▓▓▓▓▓▓░░░░] 60%  — Có sơ đồ, cần cập nhật style
Mục 2.2  [▓▓▓░░░░░░░] 30%  — Có RAG embedding, cần thêm NER/Normalization
Mục 2.3  [▓▓▓▓░░░░░░] 40%  — Có đồ thị lưỡng phân, cần thêm đa loại node/edge
Mục 2.4  [▓▓▓▓▓▓▓▓▓░] 90%  — Đầy đủ, chỉ cần đánh số công thức
Mục 2.5  [▓▓▓▓▓▓▓▓▓░] 90%  — Đầy đủ, chỉ cần đánh số công thức
Mục 2.6.1[▓▓▓▓▓▓░░░░] 60%  — Có 7 dataset, cần thêm ReDial & OpenDialKG
Mục 2.6.2[▓▓▓▓▓▓░░░░] 60%  — Có môi trường, chia data, 11 độ đo; thiếu BLEU/ROUGE
Mục 2.6.3[▓▓▓▓▓░░░░░] 50%  — Có 7 GP, thiếu 3 CRS baseline chuyên biệt
Mục 2.6.4[▓▓▓▓▓▓░░░░] 60%  — Có số liệu & ablation study; thiếu 3 phân tích mới

HÌNH THỨC
────────────────────────────────────────────────
Công thức [▓▓▓▓▓▓░░░░] 60%  — Có nhưng chưa đánh số chuẩn
Sơ đồ    [▓▓▓▓▓▓▓░░░] 70%  — Có 6 file .drawio, cần cập nhật hình chính
Biểu đồ  [░░░░░░░░░░]  0%  — Chưa có bar/line chart
GitHub   [░░░░░░░░░░]  0%  — Chưa có
Đóng gói  [▓▓▓▓░░░░░░] 40%  — Có .docx và .drawio, chưa đóng gói đúng
────────────────────────────────────────────────
TỔNG THỂ [▓▓▓▓▓░░░░░] ~52%  HOÀN THÀNH
```

---

## V. NHỮNG ĐIỂM MẠNH CỦA BÁO CÁO CŨ (CẦN GIỮ LẠI)

> ✅ Những nội dung này đã tốt — **chỉ cần di chuyển và chuẩn hóa hình thức**, không phải viết lại.

1. **Mô hình GNN+GCL chi tiết** (Mục 3.2 cũ → Mục 2.4 mới): 6 bước chi tiết với đầy đủ công thức LightGCN, SimGCL, BPR + InfoNCE Joint Loss — đây là phần kỹ thuật tốt nhất.

2. **Cơ chế RAG + Prompt 5 khối** (Mục 3.1, 3.3 cũ → Mục 2.5 mới): ChromaDB HNSW, MMR, khóa ảo giác 3 tầng, prompt template nguyên văn — rất cụ thể và thực tiễn.

3. **Kết quả thực nghiệm Ablation Study** (Mục 5.7 cũ → Mục 2.6.2.5 mới): 4 cấu hình phân tích, luận điểm khoa học rõ ràng về vai trò từng module — đây là nội dung có chiều sâu nhất.

4. **Bảng kết quả 7 bộ dữ liệu**: Số liệu thực nghiệm phong phú, được chạy thực tế — không cần làm lại.

5. **Latency Benchmark**: Đo lường chi tiết từng thành phần pipeline, đạt $<25\text{ ms}$ — rất có giá trị thực tiễn.

6. **Sơ đồ vector .drawio**: 6 sơ đồ kiến trúc đã vẽ bằng công cụ vector, có thể chỉnh sửa — đúng yêu cầu của cô.

---

## VI. CẢNH BÁO QUAN TRỌNG

> [!WARNING]
> **Cô nhắc đặc biệt:** *"Các công thức trình bày còn lỗi ký hiệu rất nhiều (Có vẻ khi các em copy), giải thích chưa chi tiết"*

Trước khi nộp, nhóm phải kiểm tra kỹ:
- [ ] Tất cả ký hiệu toán học trong công thức có đúng LaTeX không? (không có ký tự lạ, không bị vỡ font)
- [ ] Mỗi công thức có được giải thích bằng lời ngay sau đó không?
- [ ] Ký hiệu có nhất quán xuyên suốt tài liệu không? ($\mathbf{e}$ vs $\mathbf{z}$ vs $\mathbf{v}$?)
- [ ] Không có hình nào bị copy-paste từ PDF/Web?

> [!IMPORTANT]
> **Nguyên tắc vàng:** Chỉ giao nộp khi nhóm **hiểu chắc chắn** từng công thức và từng kết quả. Cô sẽ hỏi sâu khi bảo vệ!

---

## VII. FILE THAM CHIẾU NHANH

| Tài liệu | Link | Dùng khi nào |
|:---|:---|:---|
| Báo cáo chính đầy đủ | [BAO_CAO_GNN_GCL_LLM_HOAN_CHINH.md](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/BAO_CAO_GNN_GCL_LLM_HOAN_CHINH.md) | Nguồn copy nội dung cũ |
| Bảng số liệu thực nghiệm | [BANG_KET_QUA_THUC_NGHIEM.md](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/bao_cao_ket_qua/BANG_KET_QUA_THUC_NGHIEM.md) | Tham chiếu số liệu kết quả |
| Phân tích YC Cô + Kế hoạch 14 ngày | [PHAN_TICH_YEU_CAU_CO_GIAO.md](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/PHAN_TICH_YEU_CAU_CO_GIAO_VA_KE_HOACH_THUC_HIEN.md) | Kế hoạch tổng thể |
| Tổng quan tài liệu đã có | [TONG_QUAN_TAI_LIEU_DA_THUC_HIEN.md](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/TONG_QUAN_TAI_LIEU_DA_THUC_HIEN.md) | Tra cứu nhanh |
| Sơ đồ kiến trúc chính | [drawio_diagrams/PCRS_Architecture.drawio](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/drawio_diagrams/PCRS_Architecture.drawio) | Cập nhật hình vẽ |
| Hướng dẫn chạy code | [HUONG_DAN_CHAY_CODE.md](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/bao_cao_ket_qua/HUONG_DAN_CHAY_CODE.md) | Phụ lục thực nghiệm |
