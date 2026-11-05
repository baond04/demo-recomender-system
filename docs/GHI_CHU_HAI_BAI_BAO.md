# Ghi chú hai bài cô gửi (để học cách đặt bài toán và ký hiệu)

Chỉ ghi lại cách trình bày, diễn đạt lại bằng lời của mình. Số liệu lấy từ chính hai bài, không phải kết quả của đồ án.

## 1. G-CRS (Qiu và cộng sự, arXiv 2503.06430, tháng 3/2025)

Bài toán. Hội thoại là dãy C = [c_1, ..., c_T], mỗi c_t là lời của người dùng hoặc của hệ thống. Tại lượt t, lịch sử là H_t = [c_1 : c_t]. Hệ thống chọn tập gợi ý I_{t+1} ⊆ I (I là toàn bộ Item) để sinh câu trả lời c_{t+1}. Nếu chưa cần gợi ý thì I_{t+1} rỗng.

Đồ thị tri thức G = (E, R, A): E gồm Item và thuộc tính (diễn viên, thể loại), R là tập loại quan hệ, A là ma trận kề. E_t ⊆ E là các thực thể được nhắc trong H_t. Bước truy xuất và sinh viết gọn:

    I_k, C_n = G-retriever(H_t, G)            (1)
    I_{t+1} = LLM(H_t, I_k, C_n)              (2)

với I_k là k Item ứng viên và C_n là n hội thoại tương tự trong kho lịch sử.

Phương pháp có ba giai đoạn (hình 1 của bài):
1. Lập chỉ mục ngoại tuyến. NER liên kết thực thể trong kho hội thoại vào đồ thị tri thức. Dựng ma trận tần suất P ∈ R^{|E|×|M|}, p_ij là số lần thực thể e_i xuất hiện trong lịch sử hội thoại H_j. Đồ thị hội thoại–thực thể có ba loại cạnh: thực thể được nhắc trong hội thoại, hai thực thể đồng xuất hiện, hội thoại dẫn tới Item đã được gợi ý.
2. Truy xuất trực tuyến. Mở rộng thực thể E'_t = G-Reasoner(E_t, G), tập hạt giống Ẽ_t = E_t ∪ E'_t. Vector cá nhân hóa p_i = 1 nếu i ∈ Ẽ_t, ngược lại 0. Personalized PageRank: r = αp + (1−α)A'r với A' = AD^{-1}, α là xác suất quay về hạt giống. Lấy I_k = arg top-k r_{1:|I|} và C_n = arg top-n r^T P.
3. Suy luận và xếp hạng lại. Ghép prompt P_t gồm lịch sử H_t, ví dụ hội thoại C_n và ứng viên I_k, rồi (I_{t+1}, R_t) = LLM(P_t), trong đó R_t là lời giải thích.

Thực nghiệm: ReDial (11.348 hội thoại) và INSPIRED (999 hội thoại), độ đo HR@K và MRR@K với K = 10 và 50. Không huấn luyện LLM.

## 2. GraphRAG-IRL (Liang và cộng sự, arXiv 2604.19128, tháng 4/2026)

Bài toán. Người dùng u có lịch sử H_u = {(i_1, r_1, t_1), ..., (i_k, r_k, t_k)} gồm Item, tín hiệu phản hồi và thời điểm. Nhiệm vụ là dự đoán Item tích cực kế tiếp: xếp hạng tập ứng viên C gồm một Item đúng và 99 Item âm lấy mẫu ngẫu nhiên.

Mô hình hóa MDP. Chuỗi Item tích cực của mỗi người là một quỹ đạo mẫu τ_u. Trạng thái s_t là ngữ cảnh người dùng ở thời điểm t, hành động a_t là chọn một Item trong C_t, phần thưởng R_θ(s_t, a_t) được học từ dữ liệu.

Phương pháp (mục 4):
1. Đồ thị tri thức không đồng nhất G = (V, E) với ba loại nút: Item, thể loại, khái niệm (thẻ do người dùng gắn). Cạnh Item–thể loại, Item–khái niệm, và Item–Item nếu chung ít nhất hai khái niệm.
2. Truy xuất GraphRAG hai mức: theo người dùng (K Item tích cực gần nhất, vector sở thích thể loại) và toàn cục (M láng giềng gần nhất theo cosine của hồ sơ thể loại).
3. Đặc trưng φ(s, a) ∈ R^d gồm đặc trưng hành vi và bốn đặc trưng lấy từ đồ thị.
4. Phần thưởng là MLP hai tầng: R_θ(s, a) = w_2^T ReLU(W_1 φ(s, a) + b_1) + b_2. Chính sách Boltzmann π_θ(a | s) = exp(R_θ(s, a)) / Σ_{a' ∈ C} exp(R_θ(s, a')). Mất mát là −Σ log π_θ(a*_t | s_t), tức cross-entropy trên tập ứng viên.
5. LLM xếp hạng lại danh sách top-N, prompt gồm persona người dùng, ngữ cảnh cộng đồng, mô tả ứng viên. Hợp nhất theo thứ hạng: score(c) = α·rank_LLM(c) + (1−α)·rank_IRL(c).

Thực nghiệm: MovieLens và KuaiRand, độ đo HR@K, NDCG@K, MRR trên 100 ứng viên.

## 3. Điều rút ra cho đồ án

- Cả hai bài mở đầu bằng định nghĩa hình thức của dữ liệu vào và ra, rồi mới đến phương pháp. Mục 1.2 của báo cáo làm tương tự.
- Cả hai dùng đồ thị có nút thuộc tính ngoài người dùng và Item. Đồ thị của đồ án có nút nguyên liệu và thẻ, cùng cạnh Item–Item theo độ tương đồng văn bản.
- Mất mát cross-entropy trên tập ứng viên của GraphRAG-IRL trùng với phần cross-entropy lấy M mẫu âm của đồ án (M = 1 là BPR).
- G-CRS dùng PageRank cá nhân hóa, đồ án dùng GNN học embedding. Hai cách khác nhau, báo cáo không nói là cùng một phương pháp.
- Mỗi bài có giao thức riêng (G-CRS dùng HR@10 trên ReDial, GraphRAG-IRL dùng 100 ứng viên) nên không đặt số của đồ án cạnh số của hai bài như so sánh trực tiếp.
