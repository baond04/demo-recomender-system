# BẢN PHÂN TÍCH YÊU CẦU CỦA GIẢNG VIÊN HƯỚNG DẪN VÀ KẾ HOẠCH TÁI CẤU TRÚC BÁO CÁO ĐỒ ÁN TỐT NGHIỆP

> **Đề tài tốt nghiệp:** "Nghiên cứu xây dựng trợ lý hội thoại AI cá nhân hóa người dùng trong quản lý nhà hàng"  
> **Giảng viên hướng dẫn:** TS. Đỗ Thị Liên — Khoa CNTT, Học viện Công nghệ Bưu chính Viễn thông (PTIT)  
> **Sinh viên thực hiện:**  
> 1. Nguyễn Đức Bảo – MSV: B22DCCN064  
> 2. Nguyễn Mạnh Cường – MSV: B22DCCN100  
> **Thời hạn hoàn thành:** 1 – 2 tuần (Mục tiêu hoàn thành trong 10 – 12 ngày để rà soát chất lượng)

---

## MỤC LỤC TỔNG QUAN

1. [TỔNG QUAN Ý KIẾN CHỈ ĐẠO VÀ ĐÁNH GIÁ CỦA CÔ GIÁO](#1-tổng-quan-ý-kiến-chỉ-đạo-và-đánh-giá-của-cô-giáo)
2. [PHÂN TÍCH CHIỀU SÂU 2 BÀI BÁO KHOA HỌC THAM CHIẾU CHỈ ĐỊNH](#2-phân-tích-chiều-sâu-2-bài-báo-khoa-học-tham-chiếu-chỉ-định)
3. [MA TRẬN ĐỐI CHIẾU VÀ ÁNH XẠ NỘI DUNG (MAPPING MATRIX)](#3-ma-trận-đối-chiếu-và-ánh-xạ-nội-dung-mapping-matrix)
4. [ĐẶC TẢ CHI TIẾT TỪNG MỤC CẦN VIẾT THEO CẤU TRÚC MỚI](#4-đặc-tả-chi-tiết-từng-mục-cần-viết-theo-cấu-trúc-mới)
   - [CHƯƠNG 1: Xác định yêu cầu của Trợ lý hội thoại AI trong Quản lý nhà hàng](#chương-1-xác-định-yêu-cầu-của-trợ-lý-hội-thoại-ai-trong-quản-lý-nhà-hàng)
   - [CHƯƠNG 2: Đề xuất Mô hình lai GNN – GCL – RAG cho Trợ lý hội thoại AI nhà hàng](#chương-2-đề-xuất-mô-hình-lai-gnn--gcl--rag-cho-trợ-lý-hội-thoại-ai-nhà-hàng)
5. [CÁC QUY TẮC BẮT BUỘC VỀ HÌNH THỨC VÀ HỌC THUẬT](#5-các-quy-tắc-bắt-buộc-về-hình-thức-và-học-thuật)
6. [KẾ HOẠCH THỰC HIỆN CHI TIẾT 14 NGÀY VÀ PHÂN CÔNG NHIỆM VỤ](#6-kế-hoạch-thực-hiện-chi-tiết-14-ngày-và-phân-công-nhiệm-vụ)
7. [CHECKLIST TỰ ĐÁNH GIÁ VÀ NGHIỆM THU TRƯỚC KHI NỘP BÁO CÁO](#7-checklist-tự-đánh-giá-và-nghiệm-thu-trước-khi-nộp-báo-cáo)

---

## 1. TỔNG QUAN Ý KIẾN CHỈ ĐẠO VÀ ĐÁNH GIÁ CỦA CÔ GIÁO

### 1.1. Bản chất sự chuyển dịch học thuật trong yêu cầu của Cô
Trong phản hồi mới nhất, TS. Đỗ Thị Liên yêu cầu nhóm chuyển đổi báo cáo từ cấu trúc mô tả hệ thống tản mạn sang **cấu trúc nghiên cứu học thuật chuẩn mực** dành cho đề tài tốt nghiệp đại học / định hướng xuất bản khoa học. 

Khung nội dung mới tập trung hoàn toàn vào 2 chương trọng tâm:
*   **Chương 1: Xác định yêu cầu của Trợ lý hội thoại AI trong Quản lý nhà hàng** (Formalize problem, Math modeling, Literature Survey, Benchmarking).
*   **Chương 2: Đề xuất Mô hình lai GNN – GCL – RAG cho Trợ lý hội thoại AI nhà hàng** (Architecture, Mathematical Formulation, Component Modules, Experimental Evaluation).

### 1.2. Những điểm cốt tử Cô nhắc nhở nhóm
1.  **Về hình thức & Công thức toán học:**
    *   *Tuyệt đối không copy ảnh công thức*: Toàn bộ công thức phải tự gõ (bằng LaTeX equation hoặc Microsoft Equation), có đánh số thứ tự `(1), (2), ...` bên phải lề trang.
    *   *Ký hiệu toán học phải nhất quán*: Tránh tình trạng copy từ nhiều tài liệu dẫn đến xung đột ký hiệu (ví dụ lúc thì dùng $u$ cho user, lúc dùng $c$ cho customer, lúc dùng $v$ cho vertex).
2.  **Về hình vẽ & Kiến trúc:**
    *   *Không chụp ảnh màn hình hoặc copy hình từ bài báo khác*.
    *   *Phải vẽ sơ đồ vector nội bộ*: Dùng draw.io, Visio, hoặc LaTeX TikZ. Nhóm phải lưu trữ và gửi kèm link / file gốc (`.drawio`, `.vsdx`) để cô và hội đồng có thể rà soát chỉnh sửa.
3.  **Về độ sâu khoa học & Tránh phụ thuộc AI:**
    *   Cô nhận xét từ các bản trước: *"Có vẻ báo cáo này các em dùng AI để viết, chưa có độ sâu hiểu về phương pháp và đọc rất rời rạc, không logic... cần làm rõ Dữ liệu đầu vào, đầu ra, bản chất quá trình xử lý..."*.
    *   Nhóm phải giải thích cặn kẽ cơ chế toán học phía sau: Tại sao GNN lại học được sở thích bậc cao? Tại sao SimGCL lại chống được suy giảm biểu diễn (representation collapse) tốt hơn InfoNCE truyền thống? Tại sao RAG lại cần kết hợp danh sách gợi ý từ GNN thay vì để LLM tự suy diễn?
4.  **Về thực nghiệm và dữ liệu:**
    *   Phải sử dụng các bộ dữ liệu công khai chuẩn của bài toán CRS: **ReDial**, **OpenDialKG**, kết hợp với các tập dữ liệu ẩm thực/dịch vụ như **Yelp Food**, **TripAdvisor**, **Taobao**.
    *   Đo lường đa chiều: Độ chính xác gợi ý (*Precision@K, Recall@K, NDCG@K, MRR*), chất lượng đối thoại (*BLEU, ROUGE, Distinct*), và kiểm thử người dùng (*Human Evaluation*).
    *   Phải bổ sung: Phân tích độ phức tạp tính toán (Time Complexity, Memory Footprint), Phân tích lỗi (Error Analysis), và Biểu đồ giải thích (Explainability).

---

## 2. PHÂN TÍCH CHIỀU SÂU 2 BÀI BÁO KHOA HỌC THAM CHIẾU CHỈ ĐỊNH

Cô yêu cầu nhóm học tập cách trình bày, cách phát biểu bài toán, ký hiệu toán học và cấu trúc phần Method từ 2 bài báo quốc tế:

### 2.1. Bài báo 1: "Graph Retrieval-Augmented LLM for Conversational Recommendation Systems" (PAKDD 2025)
*   **Tác giả:** Zhangchi Qiu, Linhao Luo, Zicheng Zhao, Shirui Pan, Alan Wee-Chung Liew (Monash University, Griffith University).
*   **Vấn đề nghiên cứu:** 
    *   Hệ thống gợi ý hội thoại (Conversational Recommender Systems - CRS) đối mặt với thách thức nghiêm trọng về **sự thưa thớt dữ liệu (Data Sparsity)**: Trong một phiên hội thoại, người dùng chỉ nhắc đến rất ít thực thể hoặc sở thích ngắn hạn, khiến các mô hình ngôn ngữ lớn (LLMs) dễ bị ảo giác (hallucination) hoặc gợi ý các món ăn mang tính chung chung, thiếu tính cá nhân hóa sâu sắc.
    *   LLM mạnh về ngôn ngữ tự nhiên nhưng thiếu khả năng nắm bắt thông tin cấu trúc (structural/collaborative signals) giữa các thực thể trong mạng lưới người dùng - sản phẩm.
*   **Khung giải pháp bài báo đề xuất:**
    1.  *Offline Indexing:* Xây dựng đồ thị tri thức/đồ thị tương tác biểu diễn liên kết giữa người dùng, sản phẩm và thuộc tính. Đánh chỉ mục cấu trúc đồ thị và chỉ mục vector ngữ nghĩa.
    2.  *Online Graph Retrieval:* Khi có câu hỏi của người dùng trong phiên hội thoại, hệ thống trích xuất thực thể, sau đó truy xuất đồ thị con cục bộ (local subgraph) hoặc sử dụng GNN để lan truyền thông tin tìm các ứng viên tiềm năng có liên quan nhất.
    3.  *Retrieval-Augmented Reasoning (LLM):* Đưa thông tin cấu trúc đồ thị đã được mã hóa vào context prompt của LLM để sinh lời khuyên và phản hồi tự nhiên.
*   **Bài học rút ra cho nhóm ứng dụng vào Chương 1 và Chương 2:**
    *   *Cách phát biểu Input/Output chuẩn mực:* Biểu diễn phiên hội thoại $C_t = \{u_1, r_1, \dots, u_t\}$, đồ thị tương tác $\mathcal{G} = (\mathcal{V}, \mathcal{E})$.
    *   *Tách bạch 2 bài toán con:* Nhiệm vụ gợi ý (Recommendation Task) và Nhiệm vụ sinh ngôn ngữ (Dialogue Generation Task), sau đó hợp nhất qua cơ chế Graph-grounded Prompting.

### 2.2. Bài báo 2: "GraphRAG-IRL: Personalized Recommendation with Graph-Grounded Inverse Reinforcement Learning and LLM Re-ranking" (2026)
*   **Tác giả:** Siqi Liang, Xiawei Wang, Yuxiang Zhang, Jian Zhou (arXiv:2604.19128).
*   **Vấn đề nghiên cứu:**
    *   Việc sử dụng LLM như một công cụ xếp hạng (standalone ranking engine) có 3 nhược điểm lớn:
        1.  *Hiệu chuẩn kém (Poor Calibration):* Điểm xác suất sinh từ LLM không phản ánh đúng mức độ ưu tiên xác thực.
        2.  *Nhạy cảm với thứ tự ứng viên (Sensitivity to Candidate Ordering):* Đổi vị trí món ăn trong prompt làm đảo lộn kết quả gợi ý.
        3.  *Thiên kiến độ phổ biến (Popularity Bias):* LLM có xu hướng chỉ gợi ý những món ăn nổi tiếng xuất hiện nhiều trong dữ liệu pre-train (như Pizza, Phở, Hamburger), bỏ qua sở thích ngách độc đáo của từng khách hàng.
*   **Khung giải pháp 2 giai đoạn (Two-Stage Framework):**
    1.  *Stage 1 — Graph-Grounded Feature Construction & Pre-ranking:* Xây dựng đồ thị không đồng nhất (Heterogeneous Graph). Sử dụng mô hình học biểu diễn đồ thị (IRL/GNN) để tính điểm ưu tiên cơ sở, trích xuất danh sách ứng viên cô đọng (Top-$K$ Candidate Shortlist).
    2.  *Stage 2 — Persona-Guided LLM Re-ranking & Response Generation:* Đưa danh sách rút gọn kết hợp với persona/ngữ cảnh hội thoại vào LLM để tinh chỉnh thứ hạng và sinh câu trả lời giải thích tự nhiên.
*   **Hiện tượng "Superadditive":** Sự kết hợp giữa biểu diễn đồ thị (Graph Structure) và hiểu ngữ nghĩa (LLM Semantics) tạo ra hiệu năng vượt trội hơn hẳn tổng của từng thành phần hoạt động riêng lẻ ($Gain(Graph + LLM) > Gain(Graph) + Gain(LLM)$).
*   **Bài học rút ra cho nhóm:**
    *   Học cách thiết kế pipeline 2 giai đoạn: GNN+GCL đóng vai trò **Bộ lọc ứng viên cấu trúc (Structural Candidate Filter/Ranker)**, còn RAG+LLM đóng vai trò **Bộ tinh chỉnh ngữ cảnh & sinh phản hồi (Contextual Refiner & Conversational Generator)**.
    *   Học cách phân tích kết quả thực nghiệm: Phân tích tại sao mô hình lai lại vượt trội, phân tích sự tương tác giữa các thành phần thông qua Ablation Study.

---

## 3. MA TRẬN ĐỐI CHIẾU VÀ ÁNH XẠ NỘI DUNG (MAPPING MATRIX)

Để tận dụng tối đa tài nguyên báo cáo hiện tại (file `BAO_CAO_GNN_GCL_LLM_HOAN_CHINH.md`, `Bao Cao GNN_GCL_RAG.pdf`) và không làm mất các kết quả đã nghiên cứu, nhóm ánh xạ toàn bộ nội dung cũ sang khung 2 chương mới như sau:

| Mục mới theo yêu cầu của Cô | Nguồn nội dung có sẵn trong Báo cáo hiện tại | Những phần CẦN VIẾT MỚI / CHỈNH SỬA BỔ SUNG | Trách nhiệm chính |
| :--- | :--- | :--- | :--- |
| **CHƯƠNG 1** | | | |
| **1.1. Bối cảnh và nhu cầu thực tế** | Mục 1.1 cũ (Bối cảnh và động lực) | Bổ sung phân tích nghiệp vụ nhà hàng (thực đơn, khẩu vị, dịp tiệc, quản lý đặt bàn thông minh). | Cường |
| **1.2. Mô tả bài toán trợ lý hội thoại cá nhân hóa** | Mục 2.1 cũ (Định nghĩa toán học bài toán PCRS) | Mô hình hóa Input, Process, Output bằng hệ ký hiệu toán học chuẩn theo 2 bài báo PAKDD 2025 & GraphRAG-IRL. | Bảo |
| **1.3. Các hướng tiếp cận đã có** | Mục 2.2 cũ (So sánh các thế hệ hệ tư vấn) | Khảo sát sâu các hệ thống CRS thế giới (ReDial, OpenDialKG, G-CRS, GraphRAG-IRL), tình hình tại VN, chỉ rõ hạn chế rule-based/keyword. | Cường |
| **1.4. Mục tiêu, phạm vi và hướng tiếp cận** | Mục 1.2 cũ & Phần mở đầu Chương 2 cũ | Cụ thể hóa bài toán vào hệ thống quản lý nhà hàng: gợi ý món, tư vấn thực đơn, hỗ trợ đặt bàn thông minh. | Cường |
| **CHƯƠNG 2** | | | |
| **2.1. Mô hình kiến trúc tổng quát** | Mục 2.3 cũ (Khung kiến trúc 2 nhánh) | Vẽ lại sơ đồ vector tổng quát (draw.io) với 4 khối module kết nối chặt chẽ; viết diễn giải quy trình end-to-end; đánh số công thức. | Bảo |
| **2.2. Tiền xử lý và trích xuất đặc trưng** | Mục 3.1 & 3.2 cũ (RAG Embedding, Tiền xử lý) | Viết chi tiết Text Normalization tiếng Việt, NER trích xuất thực thể món/khẩu vị/dịp/thời gian, tích hợp tần suất và rating. | Cường |
| **2.3. Xây dựng đồ thị quan hệ** | Mục 3.2 cũ (Đồ thị nhị phân / dị thể) | Đặc tả toán học tập Node, Edge, Trọng số cạnh (Cosine, Frequency); cách hiện thực đồ thị qua DGL / PyG / NetworkX. | Bảo |
| **2.4. Thiết kế mô hình GNN + GCL** | Mục 3.2 cũ (LightGCN, SimGCL, Loss Function) | Trình bày chuẩn hóa: Graph Conv, Readout đa tầng, SimGCL Noise-based augmentation, hàm mất mát liên hợp $\mathcal{L}_{total}$, siêu tham số. | Bảo |
| **2.5. Tích hợp RAG cho hội thoại** | Mục 3.1, 3.3, 3.4 cũ (ChromaDB, Prompt 5 khối, LLM) | Chuẩn hóa quy trình: ChromaDB vector retrieval, lọc đa dạng MMR, Prompt cấu trúc 5 khối, cơ chế khóa ảo giác và sinh ngôn ngữ LLM. | Cường |
| **2.6. Kiểm thử phương pháp đề xuất** | Toàn bộ Chương 5 cũ (Thực nghiệm) | Tái cấu trúc lại thành 5 tiểu mục chuẩn mực từ 2.6.1 đến 2.6.2.5. | Bảo & Cường |
| *2.6.1. Dữ liệu thực nghiệm* | Mục 5.1 cũ (7 bộ dữ liệu) | Bổ sung đặc tả bộ dữ liệu chuẩn CRS: ReDial, OpenDialKG, đối sánh với dữ liệu nhà hàng/ẩm thực (Yelp, TripAdvisor). | Bảo |
| *2.6.2. Môi trường & PP thực nghiệm* | Mục 4.3 & 5.1 cũ | Mô tả chi tiết phần cứng, phần mềm, chia tập Train/Val/Test, siêu tham số thực nghiệm. | Bảo |
| *2.6.2.3. Độ đo thực nghiệm* | Mục 5.2 cũ (11 độ đo) | Bổ sung các độ đo chất lượng hội thoại (BLEU, ROUGE, Distinct) và thiết kế bảng khảo sát Human Evaluation. | Cường |
| *2.6.2.4. Các phương pháp cơ sở (Baselines)* | Mục 5.2 cũ (7 giải pháp GP1 - GP7) | Mở rộng so sánh với các baseline CRS chuyên dụng (ReDial, KGSF, Prompt-only, RAG-only). | Bảo |
| *2.6.2.5. Phân tích kết quả* | Mục 5.3, 5.4, 5.7 cũ | Bổ sung: Phân tích độ phức tạp thời gian & bộ nhớ; Phân tích lỗi (Error Analysis); Biểu đồ trực quan so sánh. | Bảo & Cường |
| **Phụ lục & Bàn giao** | Mã nguồn repo hiện tại | Hướng dẫn cài đặt, chạy thực nghiệm, link repo GitHub, file Word/LaTeX edit được kèm thư mục ảnh gốc vector. | Bảo & Cường |

---

## 4. ĐẶC TẢ CHI TIẾT TỪNG MỤC CẦN VIẾT THEO CẤU TRÚC MỚI

### CHƯƠNG 1: XÁC ĐỊNH YÊU CẦU CỦA TRỢ LÝ HỘI THOẠI AI TRONG QUẢN LÝ NHÀ HÀNG

#### 1.1. Bối cảnh và nhu cầu thực tế của ngành nhà hàng
*   **Xu hướng ứng dụng AI trong dịch vụ khách hàng F&B:**
    *   Chuyển đổi từ mô hình phục vụ truyền thống sang mô hình dịch vụ số (Digital Dining Experience).
    *   Áp lực về tối ưu hóa chi phí nhân sự, nâng cao tốc độ phản hồi và phục vụ khách hàng đa kênh 24/7 (Website, Messenger, Zalo, App đặt bàn).
*   **Nhu cầu cá nhân hóa gợi ý món ăn, quản lý đặt bàn và hỗ trợ hội thoại:**
    *   *Cá nhân hóa thực đơn (Menu Personalization):* Khách hàng không chỉ muốn xem danh mục món ăn chung chung mà cần gợi ý phù hợp với khẩu vị (thích cay, ngọt, thanh đạm), hạn chế ăn kiêng (ăn chay, dị ứng đậu phộng/hải sản), và dịp ăn uống (tiệc gia đình, hẹn hò lãng mạn, họp đối tác).
    *   *Quản lý đặt bàn thông minh (Smart Reservation):* Hiểu ý định của khách qua ngôn ngữ tự nhiên (số lượng người, khung giờ, vị trí bàn view đẹp) và tự động đối soát với cơ sở dữ liệu nhà hàng.
    *   *Hỗ trợ hội thoại đa lượt (Multi-turn Conversational Support):* Khả năng ghi nhớ ngữ cảnh đàm thoại xuyên suốt, giải thích rõ ràng lý do gợi ý món ăn thay vì chỉ trả về một danh sách đơn thuần.

#### 1.2. Mô tả bài toán trợ lý hội thoại cá nhân hóa
Phát biểu bài toán theo phong cách toán học chuẩn quốc tế (tham khảo từ bài báo PAKDD 2025 và GraphRAG-IRL):

*   **Không gian bài toán (Problem Formulation):**
    *   Tập hợp khách hàng: $\mathcal{U} = \{u_1, u_2, \dots, u_{|\mathcal{U}|}\}$.
    *   Tập hợp món ăn/sản phẩm: $\mathcal{I} = \{i_1, i_2, \dots, i_{|\mathcal{I}|}\}$.
    *   Tập hợp thuộc tính món ăn (nguyên liệu, thể loại món, mức giá): $\mathcal{A} = \{a_1, a_2, \dots, a_{|\mathcal{A}|}\}$.
    *   Đồ thị quan hệ nhà hàng: $\mathcal{G} = (\mathcal{V}, \mathcal{E})$, trong đó $\mathcal{V} = \mathcal{U} \cup \mathcal{I} \cup \mathcal{A}$ là tập đỉnh, $\mathcal{E}$ là tập cạnh thể hiện tương tác đặt món, đánh giá, hoặc sở thích.
    *   Lịch sử phiên hội thoại tại lượt $t$: $C_t = \{ (u_1, r_1), (u_2, r_2), \dots, (u_t) \}$, trong đó $u_k$ là câu nói của người dùng và $r_k$ là phản hồi của trợ lý tại lượt $k$.
*   **Ba thành phần cốt lõi (Input – Process – Output):**
    1.  **Đầu vào (Input $\mathcal{X}$):**
        $$\mathcal{X} = \langle u, q_t, C_{t-1}, \mathcal{G}, \mathcal{M} \rangle$$
        Trong đó: $u \in \mathcal{U}$ là định danh khách hàng; $q_t$ là câu hỏi/yêu cầu hiện tại; $C_{t-1}$ là ngữ cảnh hội thoại các lượt trước; $\mathcal{G}$ là đồ thị quan hệ tương tác; $\mathcal{M}$ là cơ sở dữ liệu thực đơn nhà hàng (tên món, giá, mô tả, tình trạng bàn trống).
    2.  **Quá trình xử lý (Process $\mathcal{P}$):** Gồm 2 pha liên hợp:
        *   *Pha 1 — Truy xuất song song (Parallel Retrieval):*
            *   Nhánh ngữ cảnh RAG: Truy xuất tập hội thoại tương đồng $\mathcal{D}_{ctx} = \text{Top-M}(\text{CosineSim}(\mathbf{e}_{q_t}, \mathbf{e}_{d}))$.
            *   Nhánh cấu trúc GNN+GCL: Tính toán vector biểu diễn người dùng $\mathbf{z}_u$ và món ăn $\mathbf{z}_i$ qua mô hình lan truyền đồ thị tương phản, từ đó sinh danh sách món ăn gợi ý tối ưu:
                $$\hat{\mathcal{I}}_K = \arg\max_{i \in \mathcal{I} \setminus \mathcal{I}_u}^{K} (\mathbf{z}_u^\top \mathbf{z}_i)$$
        *   *Pha 2 — Hợp nhất Prompt và Sinh phản hồi (Fusion & Generation):*
            *   Đóng gói cấu trúc: $\mathcal{P}_{prompt} = \text{Template}(\mathcal{D}_{ctx}, \hat{\mathcal{I}}_K, C_{t-1}, q_t)$.
            *   Sinh phản hồi tự nhiên qua LLM: $r_t \sim P_{\text{LLM}}(r_t \mid \mathcal{P}_{prompt})$.
    3.  **Đầu ra (Output $\mathcal{Y}$):**
        $$\mathcal{Y} = \langle r_t, \hat{\mathcal{I}}_K, \mathcal{S}_{action} \rangle$$
        Trong đó: $r_t$ là văn bản phản hồi tự nhiên, thân thiện; $\hat{\mathcal{I}}_K$ là danh sách Top-$K$ món ăn cá nhân hóa chính xác kèm lý do đề xuất; $\mathcal{S}_{action}$ là trạng thái hành động hệ thống (xác nhận giữ bàn, gửi đơn vào bếp, hoặc yêu cầu làm rõ thêm sở thích).

```
========================================================================================
                          MÔ HÌNH HÓA TOÁN HỌC BÀI TOÁN PCRS
========================================================================================

     [INPUT X]
     • Khách hàng: u ∈ U
     • Truy vấn hiện tại: q_t
     • Lịch sử đàm thoại: C_{t-1}
     • Đồ thị tương tác: G = (V, E)
     • Dữ liệu thực đơn: M
                  │
                  ▼
     [PROCESS P: DUAL-STREAM HYBRID]
     ┌───────────────────────────────┬───────────────────────────────┐
     │   Nhánh 1A: Ngữ cảnh RAG      │   Nhánh 1B: Cấu trúc GNN+GCL  │
     │   D_ctx = Retriever(q_t)      │   I_K = argmax (z_u^T · z_i)  │
     └───────────────┬───────────────┴───────────────┬───────────────┘
                     └───────────────┬───────────────┘
                                     ▼
                      [Khối hợp nhất Prompt Fusion]
                      P_prompt = Template(D_ctx, I_K, q_t)
                                     │
                                     ▼
                      [Sinh ngôn ngữ tự nhiên LLM]
                      r_t ~ P_LLM(r_t | P_prompt)
                                     │
                                     ▼
     [OUTPUT Y]
     • Phản hồi đàm thoại tự nhiên: r_t
     • Danh sách gợi ý Top-K món ăn cá nhân hóa: I_K
     • Tác vụ hành động hệ thống (Đặt bàn / Gọi món): S_action
========================================================================================
```

#### 1.3. Các hướng tiếp cận đã có
*   **Khảo sát các thế hệ CRS trên thế giới:**
    *   *Thế hệ 1 (Rule-based & Slot-filling):* Sử dụng cây quyết định hoặc mẫu câu cố định (ví dụ: Eliza, AIML). Cực kỳ cứng nhắc, gãy đổ ngay khi khách hàng hỏi ngoài kịch bản.
    *   *Thế hệ 2 (Lọc cộng tác & Học sâu kết hợp NLP):* Sử dụng Matrix Factorization, RNN/Transformer để gợi ý (ví dụ: ReDial - NeurIPS 2018, OpenDialKG - ACL 2019). Bắt đầu hiểu hội thoại nhưng biểu diễn người dùng và sản phẩm bị tách rời, không tận dụng được tri thức cấu trúc liên kết.
    *   *Thế hệ 3 (Đồ thị tri thức trong CRS):* Sử dụng GNN kết hợp Knowledge Graph (KGSF - KDD 2020, CRSLab - SIGIR 2021, G-CRS - PAKDD 2025). Khai thác tốt quan hệ ngữ nghĩa nhưng gặp khó khăn khi sinh lời thoại tự nhiên linh hoạt.
    *   *Thế hệ 4 (LLM + Graph RAG):* Xu hướng mới nhất (GraphRAG-IRL 2026, Graph Retrieval-Augmented LLM). Kết hợp sức mạnh lập luận đa bước của LLM với độ chính xác cấu trúc của GNN/GCL.
*   **Tình hình nghiên cứu và ứng dụng tại Việt Nam:**
    *   Hầu hết các chatbot nhà hàng tại Việt Nam hiện nay chỉ dừng lại ở mức kịch bản (FPT.AI, Chatfuel, Hana Chatbot) hoặc gọi API OpenAI/ChatGPT thuần túy.
    *   *Hạn chế lớn:* Chưa tích hợp được mô hình học sâu đồ thị tương tác lịch sử người dùng; các mô hình ChatGPT tự do dễ bị ảo giác (bịa ra các món ăn nhà hàng không hề phục vụ, báo sai giá, hoặc nhầm lẫn thực đơn).
*   **Hạn chế cốt lõi của các phương pháp cũ:**
    1.  *Gợi ý dựa trên luật hoặc từ khóa:* Không nhận diện được sở thích tiềm ẩn (implicit preference).
    2.  *Thiếu năng lực hiểu ngữ cảnh sâu:* Khi khách nói *"Món này hơi cay, đổi cho tôi món tương tự nhưng thanh đạm hơn"*, các giải pháp cũ hoàn toàn bất lực.
    3.  *Thiên kiến độ phổ biến của LLM thuần túy:* LLM độc lập luôn ưu tiên gợi ý các món ăn phổ thông toàn cầu, triệt tiêu tính cá nhân hóa bản địa của từng nhà hàng.

#### 1.4. Mục tiêu, phạm vi và hướng tiếp cận của đề tài
*   **Mục tiêu đề tài:**
    *   Xây dựng mô hình lai hoàn chỉnh **GNN + GCL + RAG** (PCRS) kết hợp tối ưu giữa biểu diễn quan hệ cấu trúc đồ thị và sinh phản hồi ngôn ngữ tự nhiên.
    *   Loại bỏ hoàn toàn hiện tượng ảo giác (hallucination) trong gợi ý thực đơn nhà hàng.
    *   Đạt thời gian đáp ứng thời gian thực (Internal Latency $< 25\text{ ms}$).
*   **Phạm vi nghiên cứu:**
    *   *Miền nghiệp vụ:* Tư vấn thực đơn ẩm thực cá nhân hóa, gợi ý combo món ăn, quản lý và xác nhận đặt bàn thông minh.
    *   *Dữ liệu thực nghiệm:* Thử nghiệm đa miền trên các tập dữ liệu công khai chuẩn (ReDial, OpenDialKG, Yelp, TripAdvisor, Taobao, MovieLens, Last.fm) để chứng minh tính tổng quát và độ bền vững của phương pháp luận.
*   **Hướng tiếp cận chủ đạo:**
    *   Mô hình hai nhánh song song (Dual-Stream Pipeline): Nhánh GNN+GCL học biểu diễn tương tác; Nhánh RAG truy xuất ngữ cảnh; LLM đóng vai trò tổng hợp và đàm thoại.

---

### CHƯƠNG 2: ĐỀ XUẤT MÔ HÌNH LAI GNN – GCL – RAG CHO TRỢ LÝ HỘI THOẠI AI NHÀ HÀNG

#### 2.1. Mô hình kiến trúc tổng quát
*   **Triết lý thiết kế mô hình lai:**
    *   *Nhánh cấu trúc (Structural Stream):* Dùng GNN (LightGCN) và GCL (SimGCL) để khai thác liên kết tương tác tiềm ẩn nhiều bậc giữa khách hàng và món ăn, giải quyết triệt để vấn đề dữ liệu thưa.
    *   *Nhánh ngữ nghĩa (Semantic Stream):* Dùng Vector DB (ChromaDB) và RAG để lưu giữ và truy xuất ngữ cảnh đàm thoại lịch sử theo độ đo Cosine.
    *   *Cơ chế hợp nhất (Fusion Mechanism):* Ràng buộc LLM trong một Prompt có cấu trúc nghiêm ngặt (Closed-world Grounding), biến LLM thành một chuyên viên tư vấn duyên dáng nhưng tuân thủ tuyệt đối thực đơn nhà hàng.
*   **Sơ đồ kiến trúc tổng thể (Vector Diagram):**
    *   Nhóm sử dụng sơ đồ vẽ nội bộ dạng vector trong file [`drawio_diagrams/PCRS_Architecture.drawio`](file:///d:/dowload/aidoan/demo-recomender-system/demo/demo-recomender-system/drawio_diagrams/PCRS_Architecture.drawio) (có thể export sang PDF/SVG để đưa vào Word/LaTeX với độ nét vô hạn).
    *   Sơ đồ gồm 4 khối chức năng chính:
        1.  *Khối 1: Tiền xử lý dữ liệu hội thoại và thực thể.*
        2.  *Khối 2: Đồ thị quan hệ khách hàng – món ăn – ngữ cảnh.*
        3.  *Khối 3: Động cơ huấn luyện & Gợi ý GNN + GCL (LightGCN + SimGCL).*
        4.  *Khối 4: Khối tích hợp RAG, Đóng gói Prompt và LLM Generation.*
*   **Quy trình xử lý tổng thể end-to-end:**
    *   Trình bày từng bước tuần tự từ khi nhận truy vấn $q_t$ đến khi trả về lời đáp $r_t$.
    *   Toàn bộ công thức toán học phải tự soạn thảo và có đánh số thứ tự từ `(2.1)` đến `(2.n)`.

#### 2.2. Tiền xử lý và trích xuất đặc trưng
*   **Chuẩn hóa dữ liệu hội thoại (Text Normalization):**
    *   Chuyển đổi chữ thường, khử nhiễu ký tự đặc biệt, xử lý từ lóng, teencode, viết tắt phổ biến trong ẩm thực (vd: "ko cay" $\to$ "không cay", "bbq" $\to$ "thịt nướng BBQ").
    *   Tách từ tiếng Việt (Vietnamese Word Segmentation) sử dụng thư viện chuyên dụng.
*   **Trích xuất thực thể có cấu trúc (Named Entity Recognition - NER):**
    *   *Thực thể món ăn:* Tên món, nhóm món (khai vị, món chính, tráng miệng, đồ uống).
    *   *Thực thể khẩu vị/nhu cầu:* Cay, ít ngọt, chua, ăn kiêng, ăn chay (vegan), kiêng hải sản.
    *   *Thực thể dịp ăn uống:* Tiệc sinh nhật, họp mặt công ty, hẹn hò lãng mạn, ăn nhanh buổi trưa.
    *   *Thực thể thời gian & số lượng:* 19h tối nay, trưa mai, bàn 4 người, phòng riêng VIP.
*   **Sinh embedding ngữ nghĩa (Semantic Embedding):**
    *   Sử dụng mô hình Bi-Encoder Sentence-Transformers (`all-MiniLM-L6-v2` hoặc tương đương) để ánh xạ câu hỏi $q_t$ thành vector dense 384 chiều:
        $$\mathbf{e}_{q_t} = \text{Encoder}(q_t) \in \mathbb{R}^{d}$$
*   **Tích hợp dữ liệu định lượng:**
    *   Chuẩn hóa tần suất gọi món $f_{u, i}$ và điểm đánh giá $r_{u, i} \in [1, 5]$ thành trọng số tương tác định lượng trên đồ thị.

#### 2.3. Xây dựng đồ thị quan hệ (Graph Construction)
*   **Định nghĩa tập Đỉnh (Nodes):**
    *   Đỉnh Khách hàng: $u \in \mathcal{U}$
    *   Đỉnh Món ăn: $i \in \mathcal{I}$
    *   Đỉnh Thuộc tính: $a \in \mathcal{A}$ (Cuisine type, Flavor profile, Price range).
*   **Định nghĩa tập Cạnh (Edges) & Ý nghĩa quan hệ:**
    *   $(u, \text{ordered}, i)$: Khách hàng $u$ đã từng đặt món $i$.
    *   $(u, \text{preferred}, a)$: Khách hàng $u$ yêu thích thuộc tính/khẩu vị $a$.
    *   $(i, \text{has\_attribute}, a)$: Món ăn $i$ sở hữu thuộc tính/nguyên liệu $a$.
    *   $(i, \text{co\_ordered}, j)$: Hai món ăn $i$ và $j$ thường được gọi cùng nhau trong một bữa ăn.
*   **Xác định trọng số cạnh (Edge Weights):**
    *   Trọng số theo tần suất: $w_{u, i} = 1 + \log(1 + \text{freq}_{u, i})$.
    *   Trọng số tương đồng ngữ nghĩa: $w_{i, j} = \cos(\mathbf{e}_i, \mathbf{e}_j) = \frac{\mathbf{e}_i^\top \mathbf{e}_j}{\|\mathbf{e}_i\| \|\mathbf{e}_j\|}$.
*   **Hiện thực hóa đồ thị:**
    *   Mô hình hóa dưới dạng Đồ thị hai phía (Bipartite Graph) hoặc Đồ thị không đồng nhất (Heterogeneous Graph).
    *   Lập trình và lưu trữ bằng `PyTorch Geometric` / `DGL` / `NetworkX`, biểu diễn qua ma trận kề thưa $\mathbf{A} \in \mathbb{R}^{(|\mathcal{U}| + |\mathcal{I}|) \times (|\mathcal{U}| + |\mathcal{I}|)}$.

#### 2.4. Thiết kế mô hình GNN + GCL
*   **Kiến trúc mạng nơ-ron đồ thị LightGCN:**
    *   *Loại bỏ biến đổi phi tuyến và trọng số ma trận:* Để tránh hiện tượng over-smoothing và giảm tải tính toán, LightGCN chỉ giữ lại cơ chế truyền tin láng giềng đối xứng:
        $$\mathbf{e}_u^{(k+1)} = \sum_{i \in \mathcal{N}_u} \frac{1}{\sqrt{|\mathcal{N}_u| |\mathcal{N}_i|}} \mathbf{e}_i^{(k)}$$
        $$\mathbf{e}_i^{(k+1)} = \sum_{u \in \mathcal{N}_i} \frac{1}{\sqrt{|\mathcal{N}_i| |\mathcal{N}_u|}} \mathbf{e}_u^{(k)}$$
    *   *Khối Readout đa tầng (Layer-combination Readout):* Tổng hợp biểu diễn ở tất cả $K$ tầng lan truyền để bắt trọn cả thông tin cục bộ lẫn tín hiệu hợp tác bậc cao:
        $$\mathbf{z}_u = \sum_{k=0}^K \alpha_k \mathbf{e}_u^{(k)}, \quad \mathbf{z}_i = \sum_{k=0}^K \alpha_k \mathbf{e}_i^{(k)}, \quad \text{với } \alpha_k = \frac{1}{K+1}$$
    *   *Dự đoán điểm xếp hạng món ăn:*
        $$\hat{y}_{u, i} = \mathbf{z}_u^\top \mathbf{z}_i$$
*   **Học tương phản đồ thị không cần tăng cường cấu trúc (SimGCL):**
    *   *Cơ chế thêm nhiễu không gian nhúng:* Thay vì xóa cạnh hoặc thả nút (Graph Augmentation tốn chi phí và làm mất liên kết ngữ nghĩa), SimGCL tạo ra 2 góc nhìn tăng cường (augmented views) bằng cách thêm nhiễu ngẫu nhiên vào vector biểu diễn:
        $$\mathbf{e}' = \mathbf{e} + \Delta, \quad \text{với } \Delta = \epsilon \cdot \frac{\mathbf{\delta}}{\|\mathbf{\delta}\|_2}, \quad \mathbf{\delta} \sim \mathcal{N}(0, \mathbf{I})$$
    *   *Hàm mất mát tương phản InfoNCE:*
        $$\mathcal{L}_{cl} = \sum_{u \in \mathcal{U}} -\log \frac{\exp(\mathbf{z}_u'^\top \mathbf{z}_u'' / \tau)}{\sum_{v \in \mathcal{U}} \exp(\mathbf{z}_u'^\top \mathbf{z}_v'' / \tau)}$$
*   **Hàm mất mát tối ưu liên hợp (Joint Multi-task Objective):**
    $$\mathcal{L}_{total} = \mathcal{L}_{BPR} + \lambda \mathcal{L}_{cl} + \beta \|\Theta\|_2^2$$
    Trong đó hàm mất mát BPR xếp hạng cặp món ăn được định nghĩa:
    $$\mathcal{L}_{BPR} = \sum_{(u, i, j) \in \mathcal{O}} -\ln \sigma(\hat{y}_{u, i} - \hat{y}_{u, j})$$
    Với $\mathcal{O} = \{(u, i, j) \mid (u, i) \in \mathcal{R}^+, (u, j) \in \mathcal{R}^-\}$ là bộ ba mẫu tương tác (món $i$ đã chọn, món $j$ chưa chọn).
*   **Siêu tham số huấn luyện chuẩn quy:**
    *   Embedding size: $d = 64$.
    *   Số tầng lan truyền đồ thị: $K = 3$.
    *   Tỷ trọng mất mát tương phản: $\lambda = 0.5$.
    *   Biên độ nhiễu: $\epsilon = 0.1$, Nhiệt độ: $\tau = 0.2$.
    *   Optimizer: Adam, Learning rate: $\eta = 0.001$, Batch size: 1024 / 2048.

#### 2.5. Tích hợp RAG cho hội thoại
*   **Hệ thống CSDL Vector (ChromaDB) lưu trữ ngữ cảnh hội thoại:**
    *   Lưu trữ hàng nghìn lượt thoại mẫu về các kịch bản ẩm thực, khẩu vị và đặt bàn.
    *   Sử dụng chỉ mục HNSW (Hierarchical Navigable Small World) để đạt tốc độ quét dưới $15\text{ ms}$.
    *   *Thuật toán MMR (Maximal Marginal Relevance) đa dạng hóa kết quả truy xuất:*
        $$\text{MMR} = \arg\max_{d_i \in \mathcal{D} \setminus \mathcal{S}} \left[ \lambda_{mmr} \text{Sim}(d_i, q_t) - (1 - \lambda_{mmr}) \max_{d_j \in \mathcal{S}} \text{Sim}(d_i, d_j) \right]$$
        Với $\lambda_{mmr} = 0.6$ giúp loại bỏ các đoạn hội thoại bị trùng lặp nội dung.
*   **Kỹ thuật đóng gói Prompt 5 khối có cấu trúc (Prompt Fusion):**
    1.  *Khối 1 — System Persona & Khóa ảo giác:* Khẳng định vai trò chuyên viên nhà hàng; ràng buộc tuyệt đối: *"Chỉ đề xuất các món ăn nằm trong danh sách gợi ý được cấp, cấm tự bịa đặt món mới"*.
    2.  *Khối 2 — Lịch sử đàm thoại gần nhất của khách:* Lưu trữ 3 lượt tương tác gần nhất để hiểu đại từ thay thế (vd: "món đó", "bàn hôm trước").
    3.  *Khối 3 — Ngữ cảnh hội thoại liên quan từ RAG:* Các mẫu đối thoại tương đồng kèm tỷ lệ phần trăm liên quan.
    4.  *Khối 4 — Danh sách món ăn gợi ý Top-$N$ từ GNN+GCL:* Kèm điểm xếp hạng tin cậy `[Score: x.xxx]` và thuộc tính món ăn.
    5.  *Khối 5 — Câu hỏi hiện tại & Nhiệm vụ bắt buộc:* Chỉ đạo LLM sinh lời đáp tự nhiên, giải thích lý do món ăn phù hợp với khẩu vị của khách, và gợi ý bước tiếp theo (đặt bàn/chọn kích cỡ món).
*   **Sinh phản hồi tự nhiên qua LLM:**
    *   Tích hợp Google Gemini Flash API hoặc Local LLM (Llama-3, Qwen-2.5) với cơ chế ngắt mạch dự phòng (Fallback Mechanism) đảm bảo hệ thống không bao giờ bị treo khi gặp sự cố mạng.

#### 2.6. Kiểm thử phương pháp đề xuất

##### 2.6.1. Dữ liệu thực nghiệm
*   **Các bộ dữ liệu đàm thoại chuẩn mực CRS:**
    *   *ReDial (Conversational Movie/Item Dataset):* 10,000+ cuộc hội thoại thực tế giữa con người với con người, chuẩn mực quốc tế để đo lường năng lực đối thoại gợi ý.
    *   *OpenDialKG:* Đồ thị tri thức hội thoại song hành với đàm thoại tự nhiên.
*   **Các bộ dữ liệu ẩm thực & dịch vụ nhà hàng đối chiếu:**
    *   *Yelp Dataset (Nhà hàng & Đánh giá ẩm thực):* Hàng triệu tương tác người dùng - nhà hàng - món ăn, phân bổ khẩu vị và đánh giá sao.
    *   *TripAdvisor Dataset:* Phản hồi dịch vụ ăn uống và trải nghiệm ẩm thực du lịch.
    *   *Taobao Ecommerce / Amazon / MovieLens / Last.fm:* Thử nghiệm mở rộng đa miền để chứng minh độ bền vững của mô hình lai trên nhiều phân phối dữ liệu khác nhau.
*   *Bảng thống kê đặc tả dữ liệu:* Liệt kê số lượng User, Item, Lượt tương tác, Tỷ lệ thưa (Sparsity %), và Tính đặc thù miền của từng tập dữ liệu.

##### 2.6.2. Môi trường và phương pháp thực nghiệm
*   **2.6.2.1. Môi trường thực nghiệm:**
    *   *Phần cứng:* NVIDIA GPU (RTX / T4 / V100), Intel Core i7 / Xeon CPU, 32GB RAM.
    *   *Phần mềm & Thư viện:* Python 3.10+, PyTorch 2.x, PyTorch Geometric, ChromaDB, Transformers, sentence-transformers, Google Generative AI SDK.
*   **2.6.2.2. Phân chia tập dữ liệu và Thiết lập siêu tham số:**
    *   Phân chia dữ liệu theo tỷ lệ chuẩn 70% Train, 10% Validation, 20% Test (hoặc Leave-one-out theo mốc thời gian).
    *   Lưới tìm kiếm siêu tham số (Grid search) cho Learning rate ($10^{-4} \to 10^{-2}$), Nhiệt độ $\tau$ ($0.1 \to 0.5$), Hệ số mất mát $\lambda$ ($0.1 \to 1.0$).
*   **2.6.2.3. Hệ thống độ đo thực nghiệm quy chuẩn:**
    *   *Độ chính xác gợi ý món ăn (Recommendation Accuracy):*
        *   Precision@$K$ ($K = 5, 10, 20$): Tỷ lệ món gợi ý trúng sở thích thực tế.
        *   Recall@$K$: Tỷ lệ món yêu thích được hệ thống tìm thấy trong Top-$K$.
        *   NDCG@$K$ (Normalized Discounted Cumulative Gain): Đo lường chất lượng xếp hạng có tính đến vị trí của món ăn trong danh sách đề xuất.
        *   MRR (Mean Reciprocal Rank): Nghịch đảo vị trí của món ăn phù hợp đầu tiên.
        *   HitRate@$K$, Novelty, Diversity.
    *   *Chất lượng hội thoại tự nhiên (Conversational Quality):*
        *   BLEU-1, BLEU-2, BLEU-3, BLEU-4: Đo độ tương đồng n-gram giữa câu sinh ra và câu hội thoại chuẩn của con người.
        *   ROUGE-1, ROUGE-2, ROUGE-L: Đo độ bao phủ thông tin đàm thoại.
        *   Distinct-1, Distinct-2: Đo lường tính đa dạng từ vựng, chống trả lời lặp từ rập khuôn.
    *   *Đánh giá thực tế bởi con người (Human Evaluation):*
        *   Đo lường trên mẫu 100 cuộc hội thoại ngẫu nhiên bởi 3 chuyên gia thẩm định độc lập theo thang điểm Likert 1–5:
            1.  *Fluency (Độ trôi chảy, tự nhiên).*
            2.  *Informativeness (Đầy đủ thông tin về món ăn/bàn ăn).*
            3.  *Relevance (Độ chính xác và phù hợp của gợi ý).*
            4.  *Safety / Hallucination-free (Không bịa đặt món ngoài thực đơn).*
*   **2.6.2.4. Các phương pháp cơ sở (Baselines) được sử dụng để so sánh:**
    *   *Nhóm 1 — Hệ tư vấn truyền thống:* Most Popular (Pop), ItemKNN, BPR-MF.
    *   *Nhóm 2 — Học sâu đồ thị (GNN):* LightGCN, NGCF.
    *   *Nhóm 3 — Học tương phản đồ thị (GCL):* SGL, SimGCL.
    *   *Nhóm 4 — Hệ thống hội thoại gợi ý chuẩn (CRS Baselines):* ReDial, KGSF.
    *   *Nhóm 5 — Các biến thể thành phần:* Prompt-only LLM (không có GNN), RAG-only (không có GNN).
    *   *Mô hình đề xuất:* **Hybrid GNN + GCL + RAG (PCRS)**.
*   **2.6.2.5. Phân tích kết quả thực nghiệm chuyên sâu:**
    *   *Bảng tổng hợp kết quả định lượng:* Trình bày rõ ràng các chỉ số vượt trội của mô hình đề xuất so với tất cả baselines.
    *   *Phân tích độ phức tạp tính toán:*
        *   Độ phức tạp thời gian huấn luyện: $O(K \cdot |\mathcal{E}| \cdot d)$ đối với LightGCN + SimGCL, tuyến tính theo số lượng cạnh, nhanh hơn nhiều so với việc fine-tune LLM ($O(L \cdot N^2 \cdot d_{llm})$).
        *   Phân rã độ trễ thực tế (Latency Breakdown): Chứng minh pipeline xử lý nội bộ hoàn tất trong $< 25\text{ ms}$, đạt chuẩn tương tác thời gian thực.
    *   *Phân tích lỗi (Error Analysis) & Khả năng giải thích (Explainability):*
        *   Phân tích các ca dự đoán sai (khách hàng mới toanh - Cold-start, yêu cầu quá mơ hồ hoặc xung đột như "muốn ăn lẩu nhưng ghét nước dùng nóng").
        *   Biểu đồ Explainability: Giải thích đường đi suy luận trên đồ thị (User $\to$ Past Order $\to$ Ingredient $\to$ Recommended Food) giúp người dùng tin tưởng vào gợi ý.
    *   *Lý giải khoa học vì sao Hybrid vượt trội:*
        *   GNN lan truyền thông tin qua láng giềng nhiều bậc, bù đắp sự thiếu hụt tương tác trong phiên hội thoại ngắn.
        *   SimGCL tối ưu hóa tính đồng đều (Uniformity) và sự căn chỉnh (Alignment) trong không gian vector biểu diễn, chống lại hiện tượng sụp đổ biểu diễn.
        *   RAG cung cấp ngữ cảnh hội thoại sống động, còn Prompt Engineering tạo thành "vành đai tri thức đóng" triệt tiêu hoàn toàn ảo giác của LLM.
    *   *Biểu đồ trực quan hóa:* Bar charts so sánh Precision/Recall/NDCG giữa các giải pháp và Line charts thể hiện xu hướng hội tụ của hàm loss qua các epoch.

---

## 5. CÁC QUY TẮC BẮT BUỘC VỀ HÌNH THỨC VÀ HỌC THUẬT

Để đảm bảo bản báo cáo mới làm hài lòng hoàn toàn TS. Đỗ Thị Liên và sẵn sàng bảo vệ trước Hội đồng chấm ĐATN, nhóm phải tuân thủ nghiêm ngặt 5 nguyên tắc sau:

1.  **Công thức toán học tự soạn 100%:**
    *   Không chụp ảnh màn hình từ PDF hay web.
    *   Sử dụng công cụ Equation trong Word hoặc mã nguồn LaTeX chuẩn.
    *   Tất cả công thức quan trọng đều phải được đánh số thứ tự nằm bên phải: `(2.1), (2.2), ...` và được trích dẫn phân tích rõ ràng trong đoạn văn bản ngay sau đó.
2.  **Sơ đồ vector nội bộ có thể chỉnh sửa:**
    *   Sơ đồ kiến trúc tổng thể và các sơ đồ chi tiết phải vẽ bằng vector (draw.io / Visio).
    *   Nhóm lưu các file gốc `.drawio` trong thư mục `drawio_diagrams/` và đính kèm link tải/mở trực tiếp để cô có thể click vào xem và sửa nhãn nếu muốn.
3.  **Thuật ngữ học thuật chuẩn xác, nhất quán:**
    *   Thống nhất ký hiệu toán học trong toàn bộ quyển báo cáo (ví dụ: $u$ là người dùng/khách hàng, $i$ là món ăn/mục, $C_t$ là lịch sử hội thoại, $\mathcal{G}$ là đồ thị).
    *   Sử dụng thuật ngữ khoa học song ngữ chuẩn: *Học tương phản đồ thị (Graph Contrastive Learning - GCL)*, *Mạng nơ-ron đồ thị (Graph Neural Network - GNN)*, *Mô hình ngôn ngữ lớn (Large Language Model - LLM)*, *Truy xuất tăng cường sinh (Retrieval-Augmented Generation - RAG)*.
4.  **Bản giao nộp phải ở định dạng chỉnh sửa được:**
    *   Xuất ra file `.docx` (hoặc `.tex`) hoàn chỉnh, chuẩn template đồ án của PTIT.
    *   Không nộp file PDF bị khóa hoặc chỉ gửi link chat AI.
5.  **Phụ lục cài đặt và thực thi thực tế:**
    *   Trình bày chi tiết cách cài đặt thư viện (`requirements.txt`), câu lệnh khởi chạy thử nghiệm (`python src/run_all_experiments.py`), cấu hình CSDL Vector và tích hợp API.
    *   Đưa link kho mã nguồn GitHub chính thức của nhóm vào phần Phụ lục.

---

## 6. KẾ HOẠCH THỰC HIỆN CHI TIẾT 14 NGÀY VÀ PHÂN CÔNG NHIỆM VỤ

Kế hoạch được chia thành 4 giai đoạn (Sprints) rõ ràng, bảo đảm hoàn thành trước hạn 14 ngày của Cô:

```
========================================================================================
                       LỘ TRÌNH THỰC HIỆN DỰ ÁN TRONG 14 NGÀY
========================================================================================

  Giai đoạn 1: Ngày 1 - 3        Giai đoạn 2: Ngày 4 - 8        Giai đoạn 3: Ngày 9 - 11       Giai đoạn 4: Ngày 12 - 14
┌───────────────────────────┐  ┌───────────────────────────┐  ┌───────────────────────────┐  ┌───────────────────────────┐
│ HOÀN THIỆN CHƯƠNG 1       │  │ HOÀN THIỆN CHƯƠNG 2       │  │ THỰC NGHIỆM VÀ PHÂN TÍCH  │  │ TỔNG DUYỆT VÀ ĐÓNG GÓI    │
│ • Bối cảnh nhà hàng       │  │ • Kiến trúc vector drawio │  │ • Bổ sung BLEU/ROUGE      │  │ • Chuyển Word / LaTeX     │
│ • Toán học hóa Input/Out  │  │ • Tiền xử lý & Đồ thị     │  │ • Time & Memory complexity│  │ • Kiểm tra công thức      │
│ • Khảo sát 2 bài báo      │  │ • Công thức GNN+GCL+RAG   │  │ • Phân tích lỗi (Error)   │  │ • Gửi Cô bản edit được    │
└───────────────────────────┘  └───────────────────────────┘  └───────────────────────────┘  └───────────────────────────┘
```

### Chi tiết phân công công việc theo từng ngày:

| Ngày | Nội dung công việc cụ thể | Người phụ trách chính | Sản phẩm đầu ra cần đạt |
| :---: | :--- | :---: | :--- |
| **Ngày 1** | • Rà soát kỹ 2 bài báo PAKDD 2025 và GraphRAG-IRL.<br>• Viết Mục 1.1: Bối cảnh, nhu cầu thực tế F&B, cá nhân hóa & đặt bàn. | **Cường** | Bản thảo mục 1.1 chi tiết, số liệu thực tế. |
| **Ngày 2** | • Viết Mục 1.2: Mô hình hóa toán học Input, Process, Output theo phong cách 2 bài báo.<br>• Định nghĩa không gian $\mathcal{U}, \mathcal{I}, \mathcal{A}, C_t, \mathcal{G}$. | **Bảo** | Mục 1.2 với hệ ký hiệu chuẩn, công thức tự soạn. |
| **Ngày 3** | • Viết Mục 1.3 & 1.4: Khảo sát các thế hệ CRS, nghiên cứu tại VN, phân tích điểm yếu rule-based/keyword; Mục tiêu & phạm vi đề tài. | **Cường** | Hoàn thành toàn bộ **Chương 1** (khoảng 10–12 trang). |
| **Ngày 4** | • Thiết kế và hoàn thiện sơ đồ vector `PCRS_Architecture.drawio` cho 4 khối module.<br>• Viết Mục 2.1: Triết lý kiến trúc lai và quy trình tổng quát. | **Bảo** | File vector `.drawio` hoàn chỉnh và mục 2.1. |
| **Ngày 5** | • Viết Mục 2.2: Tiền xử lý text normalization tiếng Việt, NER ẩm thực, semantic embedding, dữ liệu định lượng tần suất & rating. | **Cường** | Bản thảo mục 2.2 chi tiết quy trình trích xuất. |
| **Ngày 6** | • Viết Mục 2.3 & 2.4: Xây dựng đồ thị quan hệ (Node, Edge, Trọng số), mô hình toán LightGCN, SimGCL noise perturbation, Joint Loss $\mathcal{L}_{total}$. | **Bảo** | Bản thảo mục 2.3 và 2.4 với toàn bộ công thức chuẩn. |
| **Ngày 7** | • Viết Mục 2.5: Tích hợp RAG, ChromaDB, thuật toán MMR, Prompt 5 khối có cấu trúc, tích hợp Gemini Flash / Local LLM. | **Cường** | Bản thảo mục 2.5 kèm prompt template mẫu. |
| **Ngày 8** | • Chạy bổ sung thực nghiệm đo lường các độ đo hội thoại (BLEU-1..4, ROUGE-1/2/L, Distinct-1/2).<br>• Thu thập dữ liệu trên ReDial / OpenDialKG. | **Bảo & Cường** | File kết quả JSON chứa các chỉ số hội thoại mới. |
| **Ngày 9** | • Viết Mục 2.6.1, 2.6.2.1, 2.6.2.2: Đặc tả dữ liệu thực nghiệm, môi trường phần cứng/phần mềm, chia tập dữ liệu & siêu tham số. | **Bảo** | Hoàn thiện đặc tả thực nghiệm chuẩn mực. |
| **Ngày 10** | • Viết Mục 2.6.2.3, 2.6.2.4: Chi tiết hệ thống 11 độ đo + độ đo hội thoại + Human evaluation; Danh sách các baselines đối chứng. | **Cường** | Hoàn thiện bảng định nghĩa độ đo và baselines. |
| **Ngày 11** | • Viết Mục 2.6.2.5: Phân tích kết quả, Độ phức tạp tính toán (Time/Memory), Phân tích lỗi (Error Analysis), Explainability, Biểu đồ bar/line charts. | **Bảo** | Mục 2.6.2.5 hoàn chỉnh với biểu đồ trực quan. |
| **Ngày 12** | • Soạn thảo Phụ lục cài đặt và thực thi thực nghiệm, chuẩn bị link GitHub repo.<br>• Đưa toàn bộ nội dung Chương 1 và Chương 2 vào bản Word `.docx` hoàn chỉnh. | **Cường** | File `.docx` hoàn chỉnh, định dạng chuẩn PTIT. |
| **Ngày 13** | • Rà soát chéo toàn bộ: Kiểm tra từng công thức toán học, soát lỗi chính tả, kiểm tra liên kết hình ảnh, đối soát tính nhất quán số liệu. | **Bảo & Cường** | Bản thảo đã hiệu đính, không còn lỗi hình thức. |
| **Ngày 14** | • Đóng gói thư mục bàn giao: File `.docx` edit được, thư mục ảnh vector gốc `.drawio`, link Google Drive / GitHub.<br>• Gửi email báo cáo tiến độ cho Cô giáo TS. Đỗ Thị Liên. | **Bảo & Cường** | Hoàn thành xuất sắc nhiệm vụ được giao! |

---

## 7. CHECKLIST TỰ ĐÁNH GIÁ VÀ NGHIỆM THU TRƯỚC KHI NỘP BÁO CÁO

Trước khi gửi email nộp báo cáo cho TS. Đỗ Thị Liên, 2 thành viên phải cùng đối soát checklist 10 tiêu chí nghiêm ngặt sau:

- [ ] **1. Cấu trúc đúng khung Cô giao:** Báo cáo được cấu trúc chính xác theo 2 chương và các tiểu mục được chỉ định trong yêu cầu mới nhất.
- [ ] **2. Công thức toán học tự gõ 100%:** Tuyệt đối không có bất kỳ ảnh chụp công thức nào; tất cả công thức đều được gõ bằng LaTeX/Word Equation và có đánh số thứ tự rõ ràng.
- [ ] **3. Ký hiệu toán học nhất quán:** Không có xung đột ký hiệu giữa các phần; định nghĩa biến số rõ ràng ngay sau mỗi phương trình.
- [ ] **4. Hình vẽ vector nội bộ:** Sơ đồ kiến trúc tổng thể được xuất từ file vector (`PCRS_Architecture.drawio`), chữ rõ nét, không mờ vỡ; có lưu trữ file gốc để chỉnh sửa.
- [ ] **5. Thể hiện rõ tính chất F&B Nhà hàng:** Báo cáo không viết chung chung mà làm nổi bật nghiệp vụ ẩm thực, khẩu vị, dịp tiệc và đặt bàn thông minh.
- [ ] **6. Học tập đúng tinh thần 2 bài báo:** Trình bày rõ ràng bài toán Input - Process - Output và lý giải được hiện tượng "Superadditive" khi kết hợp GNN + GCL + RAG.
- [ ] **7. Đầy đủ hệ thống độ đo:** Có cả độ đo chính xác gợi ý (Precision, Recall, NDCG, MRR) lẫn độ đo chất lượng hội thoại (BLEU, ROUGE, Human Evaluation).
- [ ] **8. Phân tích kết quả có chiều sâu:** Có phân tích độ phức tạp thời gian/bộ nhớ, phân tích lỗi (Error Analysis) và biểu đồ trực quan hóa (Bar/Line charts).
- [ ] **9. Phụ lục & Mã nguồn minh bạch:** Có hướng dẫn cài đặt, chạy thực nghiệm chi tiết và link repository GitHub hoạt động tốt.
- [ ] **10. Định dạng file nộp:** File nộp là bản chỉnh sửa được (`.docx` hoặc LaTeX) kèm thư mục hình ảnh gốc chất lượng cao theo đúng lời dặn của Cô.

---

> **Lời kết:** Đây là giai đoạn mang tính quyết định đối với chất lượng của Đồ án tốt nghiệp. Khi nhóm thực hiện nghiêm túc, cẩn trọng và chuẩn hóa học thuật theo bản kế hoạch này, báo cáo không chỉ đáp ứng xuất sắc các yêu cầu khắt khe của TS. Đỗ Thị Liên mà còn tạo tiền đề vững chắc để đạt điểm tối đa khi bảo vệ trước Hội đồng tốt nghiệp!
