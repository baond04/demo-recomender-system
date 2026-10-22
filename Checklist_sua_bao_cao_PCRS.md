# Checklist sửa báo cáo PCRS (theo yêu cầu email cô Đỗ Thị Liên, 4/10/2026)

Hạn: khoảng 18/10/2026. Gửi email báo tiến độ cho cô trước, xin thêm khoảng 1 tuần nếu cần.

**Bộ dữ liệu duy nhất: Food.com và ReDial.** Không dùng Yelp2018, MovieLens, Amazon, Last.fm, TripAdvisor, Zomato, Netflix, Taobao.

---

## 0. Nguyên tắc chung

- Phương pháp viết tổng quát, dùng thuật ngữ **Item** (món ăn chỉ là một ứng dụng cụ thể).
- Mỗi module: hình (input, process, output) trước, công thức sau, ví dụ số sau công thức.
- Công thức tự soạn, đánh số theo chương, ký hiệu nhất quán giữa bảng ký hiệu và thân bài.
- Không copy hình hay công thức từ bài báo mà không viết lại bằng ký hiệu của đề tài.
- Mọi số liệu trong báo cáo phải được chạy lại trên Food.com và ReDial. Không dùng số cũ.
- Mọi khẳng định phải đo được. Không dùng "100%", "triệt tiêu", "zero-hallucination" nếu không có số đo.

---

## 1. Vai trò của hai dataset

| Dataset | Dùng để | Dùng ở mục | Đặc thù |
|---|---|---|---|
| **Food.com** | Xếp hạng món ăn; dựng đồ thị Khách hàng – Món ăn – Thuộc tính (nguyên liệu, tag, calo); đánh giá GNN + GCL | 2.3, 2.4, 2.6 (xếp hạng) | Miền món ăn, đúng với Chương 2. Có tương tác người dùng – công thức, điểm và thời gian. Rất thưa (~99,98%). Không có hội thoại. |
| **ReDial** | Đánh giá phần hội thoại (RAG, sinh phản hồi, BLEU, ROUGE, gợi ý trong hội thoại) | 2.5, 2.6 (hội thoại) | Có hội thoại thật giữa người tìm phim và người gợi ý. Miền phim, không phải món ăn. |

**Hệ quả cần nêu rõ trong báo cáo:**
- Phần xếp hạng món ăn đánh giá trên Food.com.
- Phần hội thoại đánh giá trên ReDial (miền phim). Đây là hạn chế cần thừa nhận: chưa có bộ hội thoại về món ăn. Nêu hướng phát triển là tạo bộ hội thoại món ăn.

**Không dùng:** Zomato, bộ sentiment (chỉ có text và tên nhà hàng, không có user_id), Yelp2018, MovieLens và các bộ còn lại.

---

## 2. Chương 1

### 1.1 Bối cảnh
- [ ] Viết lại theo 3 ý cô yêu cầu: xu hướng AI trong dịch vụ khách hàng, nhu cầu cá nhân hóa gợi ý, hỗ trợ hội thoại.
- [ ] Bỏ mục 1.1.2 (c) về đặt bàn.
- [ ] Mỗi số liệu thị trường phải có nguồn kiểm chứng. Không có nguồn thì bỏ.

### 1.2 Mô tả bài toán
- [ ] Giữ Input, Process, Output. Cụ thể:
  - Input X = ⟨u, q_t, C_{t−1}, G, M⟩ (người dùng, câu hỏi, lịch sử hội thoại, đồ thị, thực đơn).
  - Process: truy xuất ngữ cảnh → gợi ý Top-K → sinh phản hồi.
  - Output Y = ⟨r_t, Î_K⟩ (phản hồi, danh sách gợi ý).
- [ ] **Bỏ S_action và CONFIRM_BOOKING** khỏi công thức (1.10) và Output.
- [ ] Sửa ký hiệu C_t: bảng ký hiệu ghi {(u1,r1),…,(ut)}, công thức (1.2) ghi {(q1,r1),…,qt}. Thống nhất một cách.
- [ ] Thêm ví dụ số: một lượt hội thoại đi qua từng bước Input → Process → Output.
- [ ] **Hình 1.1 (Input – Process – Output):** vẽ lại. Bỏ khối đặt bàn và các khẳng định "chính xác 100%", "Zero-Hallucination". Đánh số Hình 1.1, có chú thích.

### 1.3 Các hướng tiếp cận đã có
- [ ] Thêm bảng so sánh: ReDial, OpenDialKG, G-CRS, GraphRAG-IRL (cột: dữ liệu, đầu vào, đầu ra, phương pháp, hạn chế).
- [ ] Nguồn cho phần "tình hình tại Việt Nam". Không có nguồn thì bỏ.
- [ ] Mỗi hạn chế (rule-based, keyword, thiếu ngữ cảnh, thiếu sở thích cá nhân) phải nối với giải pháp ở chương 2.

### 1.4 Mục tiêu, phạm vi, hướng tiếp cận
- [ ] **1.4.1 Mục tiêu:** viết mục tiêu đo được (ví dụ: tăng Recall@10 so với LightGCN trên Food.com). Bỏ "triệt tiêu 100% ảo giác", "độ trễ 25 ms" nếu chưa đo.
- [ ] **1.4.2 Phạm vi:** bỏ đặt bàn. Nêu dataset: Food.com (xếp hạng món ăn) và ReDial (hội thoại).
- [ ] **1.4.3 Hướng tiếp cận:** mô hình lai GNN + GCL + RAG, viết tổng quát cho Item.

---

## 3. Chương 2

### 2.1 Kiến trúc tổng quát

**Hình 2.1 (bắt buộc vẽ lại):**
- [ ] Đủ 4 khối cô yêu cầu, theo thứ tự:
  1. Tiền xử lý dữ liệu hội thoại
  2. Xây dựng đồ thị quan hệ Khách hàng – Item – Thuộc tính – Ngữ cảnh
  3. Huấn luyện GNN + GCL
  4. Tích hợp RAG để sinh phản hồi
- [ ] Mỗi khối ghi ký hiệu toán học ở đầu ra (ví dụ: G = (V, E), z_u, ŷ_ui, P_prompt).
- [ ] Mũi tên có nhãn dữ liệu (ví dụ: C_{t−1}, Î_K, D_ctx).
- [ ] Bố cục: Input bên trái, module ở giữa, Output bên phải (theo mẫu hai bài báo).
- [ ] Bỏ chi tiết triển khai (Gemini, temperature, latency, tên thư viện) khỏi hình. Đưa sang phụ lục.
- [ ] Bỏ hộp dataset trong hình.
- [ ] Nếu giữ bố cục ba giai đoạn (giống Qiu et al.) hoặc hai nhánh song song (giống PersonaAgent): ghi chú "lấy cảm hứng từ [tài liệu]".
- [ ] Vẽ bằng Visio, draw.io hoặc TikZ. Không copy ảnh từ bài báo. Gửi kèm file gốc.

**Đoạn văn:**
- [ ] Giải thích lý do kết hợp GNN + GCL (biểu diễn quan hệ) với RAG (sinh phản hồi).
- [ ] Nêu mục tiêu: nâng độ chính xác gợi ý và khả năng hội thoại tự nhiên.

### 2.2 Tiền xử lý và trích xuất đặc trưng

**Hình 2.2 (thêm mới):** luồng tiền xử lý, input là câu hội thoại thô, output là embedding và thực thể.

**Công thức (thêm/kiểm tra):**
- [ ] Chuẩn hóa văn bản: hàm Norm(·).
- [ ] Trích xuất thực thể: tập E_t với loại thực thể (Item, khẩu vị, dịp, thời gian).
- [ ] Embedding ngữ nghĩa: e_q = Enc(q_t), mô tả mô hình (MiniLM 384-d).
- [ ] Trọng số tương tác lịch sử: công thức tần suất hoặc rating (dùng cho Food.com).

**Ví dụ số:** một câu hội thoại đi qua từng bước.

**Chỉnh sửa:**
- [ ] Bỏ "Culinary NER" trong tiêu đề. Dùng "Trích xuất thực thể" (tổng quát).
- [ ] Phần đặc thù món ăn (calo, nguyên liệu) giữ ở ví dụ, không đưa vào công thức chung.
- [ ] Phần đặc thù phim (ReDial) ghi rõ là đặc thù của dataset, không phải của phương pháp.

### 2.3 Xây dựng đồ thị quan hệ

Viết đúng bốn ý cô yêu cầu (áp dụng cho Food.com):

- [ ] **Node:** khách hàng u ∈ U, món ăn i ∈ I, thuộc tính a ∈ A (nguyên liệu, loại món, tag). Định nghĩa V = U ∪ I ∪ A.
- [ ] **Edge:** đặt món (u, i), sở thích (u, a), tương đồng khẩu vị (i, a). Định nghĩa E.
- [ ] **Trọng số cạnh:**
  - Cosine similarity giữa embedding: w_ij = cos(e_i, e_j).
  - Tần suất: w_ui = count(u, i) / max count.
  - Công thức hợp nhất nếu dùng cả hai.
- [ ] **Ma trận kề và chuẩn hóa:** A, D, Â = D^{−1/2} A D^{−1/2}. Ghi công thức.
- [ ] **Biểu diễn:** DGL hoặc NetworkX. Ghi rõ dùng cái nào, không liệt kê tên file.

**Hình 2.3 (vẽ lại):** đồ thị nhỏ có node khách hàng, món ăn, thuộc tính; cạnh có nhãn trọng số.

**Hình 2.4 (thêm mới, nếu cần):** minh họa multi-hop (u1 → i2 → u2 → i3) để giải thích lan truyền tín hiệu.

**Ví dụ số:** đồ thị 3 người dùng, 4 món, 3 thuộc tính, tính trọng số và ma trận kề.

**Chỉnh sửa:**
- [ ] Mô tả theo bước xây đồ thị, không liệt kê file (food_graph.pt, ...).
- [ ] Nêu rõ đồ thị này được xây trên Food.com.

### 2.4 GNN + GCL

**Hình 2.5 (vẽ lại):** lan truyền đa tầng của LightGCN (K tầng), mỗi tầng ghi công thức.

**Hình 2.6 (vẽ lại):** SimGCL, hai view nhiễu và contrastive loss.

**Công thức:**
- [ ] Lan truyền LightGCN: e^{(k+1)} = Â e^{(k)}, readout z = (1/(K+1)) Σ e^{(k)}.
- [ ] SimGCL nhiễu: z' = z + ε·sign(Δz), L_cl = InfoNCE.
- [ ] **Cross-entropy (thiếu, bắt buộc):** softmax trên tập ứng viên, L_CE. Cô yêu cầu cụ thể.
- [ ] Hàm mất mát tổng: L = L_CE + λ·L_cl + β‖Θ‖². Nếu giữ BPR thì ghi rõ vai trò và lý do giữ.
- [ ] Đánh số lại công thức (2.11), (2.12) trùng; sửa (2.3) trùng.

**Ví dụ số:** tính InfoNCE và cross-entropy trên một người dùng, 4 ứng viên.

**Bảng siêu tham số (2.4.4):** giữ d, K, τ, λ, β, batch size, learning rate, optimizer. Thống nhất K = 2 hoặc 3 ở mọi nơi.

### 2.5 Tích hợp RAG

**Hình 2.7 (thêm mới):** luồng RAG: câu hỏi → embedding → truy xuất ngữ cảnh (ChromaDB) → MMR → prompt có cấu trúc → LLM → phản hồi.

**Công thức:**
- [ ] Truy xuất: D_ctx = Top-M { d : cos(e_q, e_d) }.
- [ ] MMR: score = α·sim(q, d) − (1 − α)·max sim(d, d_selected). Ghi rõ α.
- [ ] Hợp nhất điểm gợi ý và ngữ cảnh nếu có.
- [ ] Prompt P_prompt = Template(D_ctx, Î_K, C_{t−1}, q_t).

**Ví dụ số:** một prompt điền giá trị thật (không để placeholder), lấy từ ReDial.

**Chỉnh sửa:**
- [ ] **Mục 2.5.2b (phân loại ý định và định tuyến cảm xúc):** giải thích hoặc bỏ. Nếu giữ, bỏ nhóm Reservation_Booking.
- [ ] Giải thích lý do chọn ChromaDB và MiniLM so với các phương án RAG khác.
- [ ] Bỏ Gemini khỏi phần mô tả cơ chế. Ghi là "LLM", tên cụ thể đưa sang phụ lục.
- [ ] Bỏ "Sinh phản hồi có kiểm soát" và "dự phòng hai cấp" nếu không đo được tác dụng.

### 2.6 Kiểm thử

#### 2.6.1 Dữ liệu thực nghiệm

**Bảng 2.0 (viết lại):** hai cột Food.com và ReDial, các dòng: nguồn, miền, số người dùng, số Item, số tương tác/hội thoại, độ thưa, cách lọc, vai trò.

**Mô tả từng dataset:**
- [ ] **Food.com:** nguồn (Majumder et al., 2019), nội dung (công thức, nguyên liệu, tag, calo, đánh giá), lọc người dùng và món dưới 5 tương tác (ghi ngưỡng), cách chia train/test (theo thời gian hoặc leave-last-out).
- [ ] **ReDial:** nguồn (Li et al., 2018), nội dung (hội thoại, đề xuất phim), cách tách lượt, cách chia train/test theo hội thoại, đặc thù miền phim.
- [ ] Ghi rõ không dùng các bộ khác và lý do.

**Hình 2.8 (tùy chọn):** phân bố số tương tác theo người dùng trên Food.com (dài đuôi).

#### 2.6.2.1 Môi trường thực nghiệm
- [ ] Phần cứng (GPU, RAM), phần mềm (Python, PyTorch, RecBole, ChromaDB, sentence-transformers), phiên bản.
- [ ] Ngắn gọn, không liệt kê file code.

#### 2.6.2.2 Chia dữ liệu và siêu tham số
- [ ] Food.com: giao thức chia (leave-last-two-out hoặc theo thời gian), số ứng viên khi đánh giá (ví dụ 100 hoặc toàn bộ), K = 10, 20.
- [ ] ReDial: chia theo hội thoại, cách tạo cặp (ngữ cảnh, phản hồi đúng).
- [ ] Số seed (3 seed), báo cáo trung bình ± độ lệch chuẩn.
- [ ] Bảng siêu tham số đồng bộ với mục 2.4.4.

#### 2.6.2.3 Độ đo
- [ ] Đếm lại số độ đo trong tiêu đề (đang ghi 11, cần đúng số thực tế).
- [ ] Công thức cho từng độ đo, đánh số:
  - Xếp hạng (Food.com): Precision@K, Recall@K, NDCG@K, MRR, HitRate@K, Item coverage.
  - Hội thoại (ReDial): BLEU-4, ROUGE-L.
- [ ] **Đánh giá của con người:** số người chấm, thang điểm 1–5, tiêu chí (tự nhiên, phù hợp, đúng danh sách gợi ý), số câu (khoảng 30), cách tổng hợp. Đang thiếu, cần thêm.

#### 2.6.2.4 Baseline
- [ ] Đánh số thống nhất B1 đến B7, đề xuất là PCRS (bỏ GP1–GP7, CRS-1).
- [ ] Mỗi baseline có một câu mô tả cơ chế và lý do chọn.
- [ ] **Chạy thực sự** trên Food.com (xếp hạng) và ReDial (hội thoại), cùng giao thức. Không dùng số từ bài báo khác nếu khác giao thức; nếu trích dẫn thì ghi rõ là không so sánh trực tiếp.
- [ ] Đề xuất baseline xếp hạng: MF-BPR, LightGCN, SGL, SimGCL, và một baseline RAG không có GNN để thấy đóng góp của GNN.
- [ ] Đề xuất baseline hội thoại: ví dụ một LLM không có RAG, và một RAG không có gợi ý đồ thị.

#### 2.6.2.5 Phân tích kết quả

**Bảng kết quả (chạy lại):**
- [ ] Bảng 2.1: Food.com, các baseline và PCRS, các độ đo xếp hạng.
- [ ] Bảng 2.2: ReDial, BLEU, ROUGE, và số liệu hội thoại khác nếu có.
- [ ] Bảng 2.3: ablation trên Food.com (bỏ GCL, bỏ CE, bỏ RAG, bỏ đồ thị). Bảng quan trọng để giải thích vì sao Hybrid tốt hơn.
- [ ] Bảng đánh giá con người trên ReDial.

**Biểu đồ (cô yêu cầu, đang thiếu):**
- [ ] Biểu đồ cột: Recall@K và NDCG@K theo mô hình, trên Food.com.
- [ ] Biểu đồ đường: NDCG theo K, hoặc ablation.

**Độ phức tạp (cô yêu cầu):**
- [ ] Bảng: thời gian huấn luyện mỗi epoch, thời gian suy luận mỗi truy vấn, bộ nhớ tối đa, cho từng mô hình.
- [ ] Công thức độ phức tạp theo số node, số cạnh, số tầng K, chiều d.

**Phân tích lỗi / explainability (cô yêu cầu):**
- [ ] Phân tích lỗi: liệt kê các loại lỗi thường gặp trên Food.com và ReDial, tỷ lệ mỗi loại, ví dụ cụ thể.
- [ ] Explainability: một hình minh họa đường đi trên đồ thị dẫn đến một gợi ý.

**Giải thích kết quả:**
- [ ] Vì sao Hybrid vượt trội: lan truyền tín hiệu đa bước, giảm mất ngữ nghĩa nhờ embedding, cải thiện nhờ contrastive learning. Mỗi lý do phải có số từ ablation.
- [ ] Không kết luận vượt trội nếu chênh lệch nằm trong độ lệch chuẩn.

**Chỉnh sửa:**
- [ ] Bỏ các khẳng định tuyệt đối: "triệt tiêu 100% ảo giác", "tuân thủ 100% thực đơn", "Ảo giác 0.0%", "Zero-Hallucination".
- [ ] Coverage: bảng và văn bản phải cùng một số (đang mâu thuẫn: 20.47% và 100%).
- [ ] Đồng bộ số giữa văn bản, bảng và hình.

---

## 4. Phụ lục

- [ ] **Cài đặt theo bước phương pháp,** không liệt kê file code. Gồm: (1) tải và lọc dữ liệu, (2) xây đồ thị, (3) huấn luyện GNN + GCL, (4) xây vector DB và truy xuất, (5) sinh phản hồi, (6) đánh giá.
- [ ] Mỗi bước: đầu vào, đầu ra, lệnh chạy.
- [ ] Hướng dẫn tải Food.com và ReDial.
- [ ] Phiên bản thư viện và cấu hình.
- [ ] **Link GitHub** (đang thiếu, cô yêu cầu).
- [ ] Chi tiết triển khai (Gemini, temperature, latency) đưa vào đây, không để trong thân bài.

---

## 5. Tài liệu tham khảo

- [ ] Food.com (Majumder et al., 2019).
- [ ] ReDial (Li et al., 2018).
- [ ] OpenDialKG.
- [ ] G-CRS (arXiv 2503.06430).
- [ ] GraphRAG-IRL (arXiv 2604.19128).
- [ ] Qiu et al. (nếu có trích dẫn hình).
- [ ] LightGCN, SGL, SimGCL, MF-BPR (Rendle et al., 2009).
- [ ] Sentence-transformers (MiniLM), ChromaDB, RecBole.

---

## 6. Trình bày

- [ ] Đặt lại số thứ tự danh sách (đang bị nối tiếp: "14.", "16.", "23.").
- [ ] Đánh số bảng và hình đúng chương: "Bảng 1.1", "Hình 2.3". Sửa "Bảng 2.0" và "Bảng 7" trong Chương 1.
- [ ] Mỗi hình và bảng có chú thích và được tham chiếu trong văn bản.
- [ ] Hình trước công thức của mỗi module.
- [ ] Thống nhất thuật ngữ: Item, khách hàng, phản hồi.
- [ ] Bỏ thuật ngữ quảng cáo: "chuyên sâu", "quy mô lớn", "toàn diện".
- [ ] Kiểm tra lỗi chính tả và ký tự đặc biệt.

---

## 7. Gửi cho cô

- [ ] Bản Word hoặc LaTeX chỉnh sửa được.
- [ ] File gốc của mọi hình (Visio, draw.io, TikZ, SVG).
- [ ] Link GitHub code thực nghiệm.
- [ ] Ghi chú ngắn các thay đổi chính so với báo cáo trước.

---

## 8. Phân công và tiến độ

| Việc | Người làm | Hạn | Trạng thái |
|---|---|---|---|
| Gửi email báo tiến độ cho cô | | Hôm nay | |
| Xóa đặt bàn | | | |
| Tải và lọc Food.com và ReDial | | | |
| Chạy baseline xếp hạng trên Food.com | | | |
| Chạy baseline hội thoại trên ReDial | | | |
| Chạy ablation trên Food.com | | | |
| Đo độ phức tạp | | | |
| Đánh giá con người (khoảng 30 câu, 3 người) | | | |
| Vẽ Hình 1.1, 2.1, 2.3–2.8 | | | |
| Viết lại Chương 1 | | | |
| Viết lại mục 2.1–2.5 | | | |
| Viết lại mục 2.6 | | | |
| Viết phụ lục và đưa link code | | | |
| Sửa công thức, đánh số, ký hiệu | | | |
| Rà soát trình bày, gửi cô | | | |

---

## 9. Thứ tự ưu tiên nếu thiếu thời gian

1. Xóa đặt bàn, sửa công thức (cross-entropy, số trùng).
2. Tải và chạy Food.com (baseline, ablation) và ReDial (hội thoại).
3. Viết lại mục 2.3 và vẽ lại Hình 2.1, 2.3.
4. Biểu đồ kết quả, phân tích lỗi, độ phức tạp.
5. Phụ lục, link code, trình bày.

Nếu thiếu thời gian, nêu rõ trong email cho cô rằng hội thoại chưa có bộ dữ liệu món ăn, và để việc đó sang bản sau.
