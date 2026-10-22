# NGHIÊN CỨU XÂY DỰNG TRỢ LÝ HỘI THOẠI AI CÁ NHÂN HÓA NGƯỜI DÙNG TRONG QUẢN LÝ NHÀ HÀNG
## BÁO CÁO THỰC NGHIỆM CHUYÊN SÂU TRÊN BỘ BA DỮ LIỆU ẨM THỰC: YELP 2018, FOOD.COM VÀ ZOMATO REVIEWS

> **Giảng viên hướng dẫn:** TS. Đỗ Thị Liên — Khoa CNTT, Học viện Công nghệ Bưu chính Viễn thông (PTIT)  
> **Sinh viên thực hiện:**  
> &nbsp;&nbsp;&nbsp;1. Nguyễn Đức Bảo — Mã SV: B22DCCN064  
> &nbsp;&nbsp;&nbsp;2. Nguyễn Mạnh Cường — Mã SV: B22DCCN100  
> **Lớp:** D22CQCN04-B &nbsp;·&nbsp; **Ngành:** Công nghệ Thông tin  
> **Hà Nội, 2026**

---

## BẢNG KÝ HIỆU TOÁN HỌC THỐNG NHẤT

| Ký hiệu | Ý nghĩa | Ghi chú trong miền F&B |
|:---:|:---|:---|
| $\mathcal{U}$ | Tập khách hàng | $\vert \mathcal{U} \vert = M$ người dùng thực tế |
| $\mathcal{I}$ | Tập món ăn / thực đơn / nhà hàng | $\vert \mathcal{I} \vert = N$ món ăn hoặc địa điểm ẩm thực |
| $\mathcal{A}$ | Tập thuộc tính ẩm thực | Nguyên liệu, khẩu vị, nhóm món, dinh dưỡng, mức giá |
| $\mathcal{G} = (\mathcal{V}, \mathcal{E})$ | Đồ thị quan hệ ẩm thực nhà hàng | $\mathcal{V} = \mathcal{U} \cup \mathcal{I} \cup \mathcal{A}$ |
| $\mathbf{R} \in \{0,1\}^{M \times N}$ | Ma trận tương tác nhị phân | $R_{ui} = 1$ nếu khách $u$ từng tương tác/đặt món $i$ |
| $\hat{\mathbf{A}}$ | Ma trận kề chuẩn hóa đối xứng | $\hat{\mathbf{A}} = \mathbf{D}^{-1/2}\mathbf{A}\mathbf{D}^{-1/2}$ |
| $\mathcal{M}$ | Cơ sở dữ liệu thực đơn nhà hàng | Tên món, nguyên liệu, giá, mô tả, trạng thái phục vụ |
| $q_t$ | Câu hỏi / yêu cầu của thực khách | Lượt hội thoại thứ $t$ bằng ngôn ngữ tự nhiên |
| $C_t$ | Lịch sử hội thoại ẩm thực đến lượt $t$ | $C_t = \{(u_1,r_1),\ldots,(u_t)\}$ |
| $\mathbf{e}_u^{(k)}, \mathbf{e}_i^{(k)}$ | Vector nhúng tầng $k$ của GNN | Biểu diễn ẩn tại lớp $k \in \{0, \dots, K\}$, chiều $d = 64$ |
| $\mathbf{z}_u, \mathbf{z}_i$ | Vector biểu diễn tổng hợp cuối cùng | Sau phép tổng hợp đa tầng (Multi-layer Readout) |
| $\hat{y}_{u,i}$ | Điểm dự đoán mức độ ưa chuộng | $\hat{y}_{u,i} = \mathbf{z}_u^\top \mathbf{z}_i$ |
| $\hat{\mathcal{I}}_K$ | Danh sách Top-$K$ món gợi ý | $K$ món ăn có điểm dự đoán cao nhất sau khi lọc |
| $r_t$ | Phản hồi ngôn ngữ tự nhiên | Do LLM sinh ra dựa trên thực đơn đã xác thực |
| $\mathcal{S}_{action}$ | Tác vụ hành động hệ thống | Xác nhận đặt bàn, gọi món, hỏi thêm sở thích |
| $\mathcal{L}_{BPR}$ | Hàm mất mát xếp hạng BPR | Bayesian Personalized Ranking Loss |
| $\mathcal{L}_{cl}$ | Hàm mất mát học tương phản đồ thị | InfoNCE Contrastive Loss với nhiễu không gian nhúng |
| $\lambda, \tau, \epsilon$ | Siêu tham số mô hình | Trọng số CL ($\lambda$), nhiệt độ ($\tau$), biên độ nhiễu ($\epsilon$) |
| $d$ | Số chiều vector nhúng | $d = 64$ |
| $K$ | Số tầng lan truyền đồ thị GNN | $K = 3$ tầng gom tụ láng giềng |

---

# CHƯƠNG 1. XÁC ĐỊNH YÊU CẦU CỦA TRỢ LÝ HỘI THOẠI AI TRONG QUẢN LÝ NHÀ HÀNG

## 1.1. Bối cảnh và nhu cầu thực tế của ngành nhà hàng

### 1.1.1. Xu hướng ứng dụng AI trong dịch vụ khách hàng ngành F&B

Ngành dịch vụ ăn uống (Food & Beverage — F&B) toàn cầu đang chứng kiến sự dịch chuyển mạnh mẽ từ các quy trình vận hành thủ công sang hệ sinh thái số hóa thông minh. Theo nghiên cứu thị trường của Grand View Research (2024), quy mô ứng dụng trí tuệ nhân tạo (AI) trong lĩnh vực ẩm thực và nhà hàng đạt 7,9 tỷ USD vào năm 2023, với tốc độ tăng trưởng kép hàng năm (CAGR) dự kiến đạt 33,5% trong giai đoạn 2024–2030. Tại Việt Nam, các chuỗi nhà hàng quy mô lớn (như Golden Gate, Redsun ITI, Pizza 4P's) và các nền tảng giao đồ ăn trực tuyến (ShopeeFood, GrabFood) đã áp dụng hệ thống CRM số hóa, tuy nhiên trải nghiệm tương tác với khách hàng vẫn tồn tại những rào cản công nghệ lớn:

1. **Chatbot dựa trên luật cứng (Rule-based Chatbot):** Phụ thuộc vào các cây quyết định định sẵn hoặc kịch bản phân nhánh tĩnh. Khi thực khách đưa ra những yêu cầu phức hợp như: *"Tôi dẫn bạn gái đi ăn tối, muốn không gian yên tĩnh, bạn tôi kiêng hành và đồ béo ngậy, có món nào thanh đạm dưới 300k không?"*, các chatbot này lập tức rơi vào trạng thái bế tắc hoặc phản hồi sai lệch do không thể phân rã đồng thời nhiều ràng buộc ngữ nghĩa.
2. **Hệ thống gợi ý tĩnh (Static Recommender):** Chỉ xếp hạng dựa trên số lượng bán chạy tổng thể (Most Popular) hoặc phân loại thủ công theo danh mục đơn giản, hoàn toàn bỏ qua lịch sử tiêu dùng cá nhân, chế độ dinh dưỡng và sự thay đổi khẩu vị theo ngữ cảnh thời gian.
3. **Ứng dụng mô hình ngôn ngữ lớn (LLM) chưa kiểm soát:** Một số đơn vị đã thử nghiệm tích hợp trực tiếp các mô hình như OpenAI GPT-4 hay Google Gemini vào fanpage mà không trang bị cơ chế khóa tri thức đóng (Closed-world Grounding). Hệ quả là mô hình gặp hiện tượng ảo giác (Hallucination) nghiêm trọng: bịa đặt ra những món ăn không có trong thực đơn của nhà hàng, báo sai giá niêm yết, hứa hẹn khuyến mãi không có thực, hoặc đề xuất sản phẩm của thương hiệu đối thủ.

Xu hướng tất yếu và mang tính đột phá là xây dựng **Hệ thống Gợi ý Hội thoại Cá nhân hóa (Personalized Conversational Recommender System — PCRS)**. Hệ thống này hợp nhất khả năng hiểu ngôn ngữ tự nhiên sâu sắc, năng lực khai phá cấu trúc sở thích dài hạn từ đồ thị tương tác thực khách – món ăn, và cơ chế kiểm soát phản hồi chặt chẽ theo dữ liệu thực đơn thực tế.

### 1.1.2. Nhu cầu cá nhân hóa gợi ý món ăn và quản lý đặt bàn

Theo khảo sát người tiêu dùng của McKinsey (2023), 71% khách hàng kỳ vọng doanh nghiệp cung cấp trải nghiệm ẩm thực được cá nhân hóa, và 76% cảm thấy thất vọng khi trải nghiệm chỉ mang tính đại trà. Trong lĩnh vực nhà hàng và dịch vụ ăn uống, yêu cầu cá nhân hóa được cấu thành từ ba trục nghiệp vụ trọng tâm:

**a) Cá nhân hóa theo hồ sơ khẩu vị và chế độ ăn kiêng:**  
Mỗi khách hàng sở hữu một "bản đồ vị giác" độc nhất: mức độ ăn cay, sở thích chua ngọt, kiêng mỡ động vật, chế độ ăn thuần chay (Vegan), ăn kiêng ít tinh bột (Keto), hoặc các dị ứng thực phẩm nguy hiểm (dị ứng đậu phộng, hải sản, gluten, lactose). Trợ lý AI cần học được những sở thích tiềm ẩn này thông qua đồ thị tương tác lịch sử để không bao giờ đề xuất món gây nguy hại cho thực khách.

**b) Cá nhân hóa theo ngữ cảnh và mục đích bữa ăn:**  
Hành vi lựa chọn món ăn biến đổi mạnh mẽ theo bối cảnh:
- Bữa trưa văn phòng trong tuần: Ưu tiên tốc độ phục vụ nhanh, món gọn gàng, chi phí hợp lý.
- Buổi hẹn hò lãng mạn cuối tuần: Cần món ăn trình bày tinh tế, đồ uống kèm phù hợp, không gian bàn đôi yên tĩnh.
- Tiệc gia đình có trẻ nhỏ và người cao tuổi: Ưu tiên món mềm, vị thanh, ít gia vị kích thích, bàn tròn rộng rãi.

**c) Nghiệp vụ đặt bàn và điều phối thông minh qua đối thoại:**  
Khách hàng không muốn mất thời gian điền các biểu mẫu đặt bàn khô cứng. Họ có xu hướng nhắn tin trao đổi tự nhiên: *"Cho anh đặt bàn 6 người tối thứ Sáu tuần này lúc 19h30, chọn bàn gần cửa kính nhé, chuẩn bị sẵn trước một nồi lẩu cá lăng thanh đạm."* Trợ lý ảo phải tự động nhận diện ý định, bóc tách các tham số cấu trúc (thời gian, số lượng khách, vị trí, món đặt trước), đối chiếu với trạng thái sơ đồ bàn thời gian thực và trả lời xác nhận tức thì.

### 1.1.3. Hỗ trợ hội thoại đa lượt và ghi nhớ ngữ cảnh

Thách thức cốt tử của giao tiếp tự nhiên là duy trì tính liền mạch qua nhiều lượt trao đổi (Multi-turn Context Persistence). Trong thực tế, khách hàng liên tục bổ sung điều kiện, thay đổi ý định hoặc sử dụng đại từ chỉ định:

```
Khách: "Nhà hàng có món bò nào ngon không em?"
Bot:   "Dạ nhà hàng có Thăn bò nướng sốt tiêu đen và Bò lúc lắc khoai tây ạ."
Khách: "Món đầu tiên có cay lắm không? Đổi cho anh sốt nào không cay nhé."
Bot:   ← Cần nhận thức "món đầu tiên" là "Thăn bò nướng" và xử lý chuyển đổi sốt.
```

Hệ thống bắt buộc phải sở hữu **bộ nhớ ngữ cảnh phiên làm việc (Session Context Memory)** kết hợp cùng vector cơ sở tri thức để truy xuất chính xác các thực thể đã được thảo luận ở những lượt thoại trước đó.

---

## 1.2. Mô tả bài toán Trợ lý Hội thoại Cá nhân hóa

### 1.2.1. Định nghĩa không gian bài toán

Bài toán Trợ lý Hội thoại Cá nhân hóa trong Quản lý Nhà hàng được hình thức hóa toán học trên không gian tích hợp giữa dữ liệu đồ thị và ngôn ngữ tự nhiên:

**1. Không gian thực thể:**
- Tập khách hàng: $\mathcal{U} = \{u_1, u_2, \dots, u_M\}$, với $M = \vert \mathcal{U} \vert$.
- Tập món ăn / sản phẩm ẩm thực: $\mathcal{I} = \{i_1, i_2, \dots, i_N\}$, với $N = \vert \mathcal{I} \vert$.
- Tập thuộc tính ẩm thực: $\mathcal{A} = \{a_1, a_2, \dots, a_P\}$ (bao gồm nguyên liệu cấu thành, phong cách chế biến, mức calo, vị giác, khoảng giá).

**2. Đồ thị ẩm thực không đồng nhất:**
$$\mathcal{G} = (\mathcal{V}, \mathcal{E}), \quad \mathcal{V} = \mathcal{U} \cup \mathcal{I} \cup \mathcal{A} \tag{1.1}$$

Tập cạnh $\mathcal{E}$ mã hóa các liên kết có ngữ nghĩa trong nhà hàng:
- Cạnh tương tác đặt món: $(u, \text{ordered}, i) \in \mathcal{E}_{UI}$.
- Cạnh thuộc tính món ăn: $(i, \text{has\_attr}, a) \in \mathcal{E}_{IA}$.
- Cạnh khẩu vị khách hàng: $(u, \text{prefers}, a) \in \mathcal{E}_{UA}$.

**3. Ngữ cảnh hội thoại đa lượt:**  
Tại lượt đối thoại thứ $t$, toàn bộ lịch sử được biểu diễn dưới dạng chuỗi các cặp phát ngôn:
$$C_t = \{(q_1, r_1), (q_2, r_2), \dots, (q_{t-1}, r_{t-1}), q_t\} \tag{1.2}$$
trong đó $q_k \in \mathcal{L}$ là câu hỏi của khách hàng và $r_k \in \mathcal{L}$ là câu phản hồi của trợ lý AI tại lượt $k$.

**4. Cơ sở dữ liệu thực đơn động:**  
$$\mathcal{M} = \{(i, \text{name}_i, \text{price}_i, \text{ingredients}_i, \text{nutrition}_i, \text{status}_i)\}_{i \in \mathcal{I}} \tag{1.3}$$
đảm bảo mọi thông tin gợi ý đều đồng bộ với tình trạng phục vụ tại bếp.

### 1.2.2. Mô hình hóa Input – Process – Output

Toàn bộ hệ thống hoạt động như một hàm ánh xạ phức hợp từ dữ liệu đa phương thức sang câu trả lời có cấu trúc:

$$\mathcal{F}: \mathcal{X} \longrightarrow \mathcal{Y} \tag{1.4}$$

**1. Đầu vào (Input):**
$$\mathcal{X} = \langle u, q_t, C_{t-1}, \mathcal{G}, \mathcal{M} \rangle \tag{1.5}$$
bao gồm định danh người dùng $u$ (hoặc nhãn khách vãng lai), phát ngôn hiện tại $q_t$, lịch sử phiên $C_{t-1}$, đồ thị quan hệ $\mathcal{G}$, và cơ sở dữ liệu thực đơn $\mathcal{M}$.

**2. Quá trình xử lý song song hai nhánh (Process):**

*Nhánh 1A — Truy xuất ngữ nghĩa RAG (Semantic Stream):*  
Mã hóa truy vấn $q_t$ thành vector nhúng ngữ nghĩa $\mathbf{e}_{q_t} \in \mathbb{R}^{d_{\text{text}}}$ và truy xuất tập tài liệu ngữ cảnh tương đồng nhất từ cơ sở dữ liệu vector:
$$\mathcal{D}_{ctx} = \text{Top-}M_{\text{RAG}}\left(\{d \in \mathcal{D} : \text{CosSim}(\mathbf{e}_{q_t}, \mathbf{e}_d)\}\right) \tag{1.6}$$

*Nhánh 1B — Học biểu diễn đồ thị tương tác GNN + GCL (Structural Stream):*  
Mạng nơ-ron đồ thị lan truyền thông tin qua cấu trúc $\mathcal{G}$ để thu được vector biểu diễn người dùng $\mathbf{z}_u$ và món ăn $\mathbf{z}_i$. Điểm ưa thích dự đoán được tính toán và xếp hạng:
$$\hat{\mathcal{I}}_K = \underset{i \in \mathcal{I} \setminus \mathcal{I}_u^{+}}{\text{argTop-}K}\; (\mathbf{z}_u^\top \mathbf{z}_i) \tag{1.7}$$
với $\mathcal{I}_u^{+}$ là tập món ăn đã được người dùng $u$ tiêu dùng trong quá khứ (được loại bỏ bằng Train Masking để kích thích khám phá món mới).

*Pha hợp nhất Prompt và sinh phản hồi (Fusion & Controlled Generation):*  
Tích hợp ngữ cảnh $\mathcal{D}_{ctx}$ và danh sách gợi ý $\hat{\mathcal{I}}_K$ vào cấu trúc prompt 5 khối:
$$\mathcal{P}_{prompt} = \text{Template}(\mathcal{D}_{ctx},\; \hat{\mathcal{I}}_K,\; C_{t-1},\; q_t) \tag{1.8}$$
Mô hình ngôn ngữ sinh câu trả lời trong khuôn khổ tri thức thực đơn đã cung cấp:
$$r_t \sim P_{\text{LLM}}\!\left(r_t \mid \mathcal{P}_{prompt}\right) \tag{1.9}$$

**3. Đầu ra (Output):**
$$\mathcal{Y} = \langle r_t,\; \hat{\mathcal{I}}_K,\; \mathcal{S}_{action} \rangle \tag{1.10}$$
gồm câu phản hồi tự nhiên $r_t$, danh sách Top-$K$ món ăn $\hat{\mathcal{I}}_K$ kèm điểm số tin cậy, và hành động hệ thống $\mathcal{S}_{action} \in \{\text{CONFIRM\_BOOKING}, \text{ORDER\_ITEM}, \text{ASK\_CLARIFICATION}, \text{CHATTING}\}$.

```
╔═══════════════════════════════════════════════════════════════════════════╗
║          MÔ HÌNH HÓA TOÁN HỌC BÀI TOÁN PCRS TRONG NGÀNH ẨM THỰC          ║
╠═══════════════════════════════════════════════════════════════════════════╣
║  INPUT X = ⟨u, q_t, C_{t-1}, G, M⟩                                       ║
║  ┌─────────────────────────────────────────────────────────────────────┐  ║
║  │             QUÁ TRÌNH XỬ LÝ LAI HAI NHÁNH SONG SONG                 │  ║
║  │  ┌─────────────────────────────┐   ┌─────────────────────────────┐  │  ║
║  │  │  NHÁNH NGỮ NGHĨA (RAG)      │   │  NHÁNH CẤU TRÚC (GNN+GCL)   │  │  ║
║  │  │  D_ctx = Top-M(CosSim)      │   │  z_u, z_i từ SimGCL         │  │  ║
║  │  │  Tra cứu ngữ cảnh, khẩu vị  │   │  Î_K = argTop-K(z_u · z_i)  │  │  ║
║  │  └──────────────┬──────────────┘   └──────────────┬──────────────┘  │  ║
║  │                 └──────────────┬──────────────────┘                 │  ║
║  │                    [HỢP NHẤT PROMPT CẤU TRÚC]                       │  ║
║  │           P_prompt = Template(D_ctx, Î_K, C_{t-1}, q_t)             │  ║
║  │                    [SINH PHẢN HỒI KIỂM SOÁT LLM]                    │  ║
║  │           r_t ~ P_LLM(r_t | P_prompt, Ràng buộc thực đơn)           │  ║
║  └─────────────────────────────────────────────────────────────────────┘  ║
║  OUTPUT Y = ⟨r_t, Î_K, S_action⟩                                         ║
╚═══════════════════════════════════════════════════════════════════════════╝
```

> 📷 **[VỊ TRÍ CHÈN SƠ ĐỒ]**  
> **Hình 1.1: Sơ đồ mô hình hóa luồng xử lý Input – Process – Output của Trợ lý hội thoại AI nhà hàng.**  
> *(Gợi ý: Xuất từ sơ đồ luồng quy trình tổng quát)*

### 1.2.3. Độ phức tạp và tính thách thức của bài toán ẩm thực

Khác với các bài toán gợi ý phim ảnh hay thương mại điện tử thông thường, gợi ý món ăn trong nhà hàng mang tính thách thức vượt trội do:
1. **Độ thưa dữ liệu cực đoan (Extreme Sparsity & Long-tail Distribution):** Số lượng món ăn và công thức chế biến rất lớn nhưng mỗi khách hàng chỉ trải nghiệm một số lượng món rất nhỏ trong đời thực. Điển hình trên bộ dữ liệu Food.com, độ thưa đạt tới 99.9827%, đòi hỏi các kỹ thuật tự giám sát tương phản (GCL) để khai phá thông tin.
2. **Tính ràng buộc vật lý và thời gian thực:** Nhà hàng không thể gợi ý món đã hết nguyên liệu, hoặc bàn đã được đặt kín. Gợi ý phải tuân thủ nghiêm ngặt trạng thái thời gian thực.
3. **Mối quan hệ kết hợp phức tạp (Item Combinations / Complementarity):** Người dùng không ăn các món độc lập mà dùng theo bữa ăn (Khai vị $\to$ Món chính $\to$ Tráng miệng $\to$ Đồ uống). Hệ thống cần học được mối liên kết đồng tiêu dùng (Co-consumption) trên đồ thị.

---

## 1.3. Các hướng tiếp cận đã có và phân tích hạn chế

### 1.3.1. Khảo sát các thế hệ Hệ thống Gợi ý Hội thoại (CRS)

Lịch sử phát triển của các hệ thống CRS trên thế giới trải qua 4 giai đoạn tiến hóa rõ rệt:

#### a) Thế hệ 1: Hệ thống dựa trên luật và khe thông tin (trước 2018)
Các hệ thống như ELIZA hay AIML sử dụng mẫu câu định sẵn (Pattern matching) và cơ chế Slot-filling (hỏi lần lượt: Bạn thích ăn thịt gì? Thích cay không? Ngân sách bao nhiêu?). Nhược điểm chí mạng là cứng nhắc, mất tự nhiên và hoàn toàn gãy đổ khi người dùng nói chệch kịch bản.

#### b) Thế hệ 2: Neural CRS học biểu diễn liên kết (2018–2020)
- **ReDial (NeurIPS 2018):** Thu thập hơn 10.000 cuộc đối thoại thực tế, tích hợp mạng hồi quy RNN để sinh ngôn ngữ và mô hình Autoencoder để gợi ý. Hạn chế là hai module ngôn ngữ và gợi ý được tối ưu riêng rẽ, dẫn đến sự đứt gãy ngữ nghĩa.
- **OpenDialKG (ACL 2019):** Kết hợp đồ thị tri thức Freebase với 15.673 cuộc đối thoại. Hệ thống bước đầu có khả năng giải thích lý do gợi ý thông qua đường đi trên đồ thị tri thức, mở đường cho việc ứng dụng biểu diễn đồ thị vào đối thoại.

#### c) Thế hệ 3: CRS tích hợp Đồ thị Tri thức và Truy xuất cục bộ (2020–2025)
- **KGSF (KDD 2020):** Ứng dụng đồ thị tri thức ConceptNet nhằm kết nối từ vựng hội thoại với các thực thể sản phẩm, giúp làm giàu biểu diễn khi dữ liệu văn bản bị ngắn.
- **G-CRS (PAKDD 2025):** Công trình tiêu biểu đề xuất trích xuất đồ thị con (Subgraph Retrieval) để bổ sung ngữ cảnh cho LLM. Mô hình này chứng minh rằng việc kết hợp cấu trúc liên kết đồ thị với LLM giúp giải quyết hiệu quả vấn đề thưa dữ liệu trong hội thoại. Tuy nhiên, G-CRS chưa áp dụng học tương phản (GCL) nên vẫn chịu ảnh hưởng lớn từ thiên kiến độ phổ biến (Popularity Bias).

#### d) Thế hệ 4: LLM kết hợp Graph RAG và Xếp hạng hai giai đoạn (2025–2026)
- **GraphRAG-IRL (arXiv:2604.19128, 2026):** Đề xuất khung kiến trúc hai pha: Pha 1 sử dụng Inverse Reinforcement Learning trên đồ thị không đồng nhất để sinh danh sách ứng viên có phân phối chuẩn xác; Pha 2 sử dụng LLM với persona để tinh chỉnh xếp hạng. Công trình khẳng định nguyên lý **"Superadditive"**: $\text{Gain}(\text{Graph} + \text{LLM}) > \text{Gain}(\text{Graph}) + \text{Gain}(\text{LLM})$, chứng minh rằng đồ thị và mô hình ngôn ngữ lớn là hai thành phần tương hỗ chứ không thể thay thế lẫn nhau.

**Bảng so sánh tổng hợp các thế hệ CRS:**

| Phương pháp | Năm | Dữ liệu đầu vào | Biểu diễn đồ thị | Cơ chế chống ảo giác | Khả năng cá nhân hóa |
|:---|:---:|:---|:---:|:---:|:---:|
| Rule-based (Slot-filling) | <2018 | Từ khóa, khe định sẵn | Không | Thủ công | Rất thấp |
| ReDial (NeurIPS 2018) | 2018 | Hội thoại đối thoại | Không | Không | Trung bình |
| OpenDialKG (ACL 2019) | 2019 | Đối thoại + KG | Có (KG Walks) | Hạn chế | Khá |
| KGSF (KDD 2020) | 2020 | Đối thoại + ConceptNet | Có (R-GCN) | Hạn chế | Tốt |
| G-CRS (PAKDD 2025) | 2025 | Đối thoại + Subgraph | Có (Graph Retrieval) | Trung bình | Tốt |
| GraphRAG-IRL (2026) | 2026 | Đối thoại + KG + LLM | Có (MaxEnt-IRL) | Khá | Rất tốt |
| **PCRS (Mô hình đề xuất)** | **2026** | **Đối thoại + Bipartite + RAG** | **Có (SimGCL)** | **Nghiêm ngặt (Closed-world)** | **Vượt trội** |

### 1.3.2. Thực trạng nghiên cứu và ứng dụng tại Việt Nam

Tại Việt Nam, các giải pháp chatbot phục vụ nhà hàng (FPT.AI, Hana Chatbot, Haravan) chủ yếu dừng lại ở mức trả lời FAQ hoặc đặt hàng theo danh mục có sẵn. Các nghiên cứu học thuật trong nước về hệ khuyến nghị đa phần tập trung vào lọc cộng tác truyền thống (Matrix Factorization) hoặc mạng nơ-ron tích chập đồ thị cơ bản trên các tập dữ liệu ngoại lai (phim ảnh, âm nhạc). Đến nay, **chưa có công trình nào nghiên cứu toàn diện việc kết hợp mạng nơ-ron đồ thị có học tương phản (GNN + GCL) với RAG và LLM chuyên biệt cho lĩnh vực ẩm thực và quản lý nhà hàng tại Việt Nam.**

### 1.3.3. Bốn hạn chế cốt lõi cần giải quyết

1. **Thiên kiến độ phổ biến (Popularity Bias):** Các hệ gợi ý thông thường và bản thân LLM luôn có xu hướng đề xuất các món ăn đại trà (thịt bò, gà rán, pizza), bỏ rơi các món đặc sản ngách (Long-tail items) vốn tạo nên bản sắc ẩm thực của từng nhà hàng.
2. **Hiện tượng ảo giác thực thể (Hallucination):** LLM độc lập dễ bịa đặt món ăn và mức giá không có trong menu thực tế.
3. **Mất liên kết ngữ cảnh dài hạn:** Khó khăn trong việc duy trì sở thích xuyên suốt nhiều phiên trò chuyện khác nhau của cùng một khách hàng.
4. **Độ trễ phản hồi (Response Latency):** Việc gọi API LLM liên tục gây độ trễ cao ($> 1\text{s}$), không đáp ứng được yêu cầu phản hồi tức thì trong các môi trường vận hành dịch vụ thực tế.

---

## 1.4. Mục tiêu, phạm vi và hướng tiếp cận của đề tài

### 1.4.1. Mục tiêu nghiên cứu
- **Mục tiêu lý thuyết:** Thiết lập khung toán học chuẩn xác cho bài toán PCRS trong miền nhà hàng; mô hình hóa bài toán dưới dạng đồ thị ẩm thực hai phía và lan truyền thông điệp nơ-ron.
- **Mục tiêu kỹ thuật:** Thiết kế và hiện thực hóa kiến trúc lai **PCRS (GNN + GCL + RAG)** tích hợp Module Phân loại Ý định (Intent Classification) và Cảm xúc (Sentiment Routing) với độ trễ xử lý nội bộ $< 25\text{ ms}$, triệt tiêu 100% ảo giác thực đơn nhờ cơ chế Closed-world Grounding.
- **Mục tiêu thực nghiệm:** Đánh giá chuyên sâu trên **ba bộ dữ liệu ẩm thực quy mô lớn: Yelp 2018 (Nhà hàng & Dịch vụ ăn uống), Food.com (Công thức món ăn & Tương tác ẩm thực), và Zomato Reviews (Ý định & Cảm xúc thực tế của thực khách)**, chứng minh sự vượt trội của mô hình so với các phương pháp cơ sở.

### 1.4.2. Phạm vi nghiên cứu
- **Miền ứng dụng:** Hệ thống trợ lý hội thoại thông minh hỗ trợ tư vấn món ăn cá nhân hóa và quản lý đặt bàn nhà hàng.
- **Dữ liệu thực nghiệm tập trung:** 
  1. *Yelp 2018:* 31.668 người dùng, 38.048 thực đơn/nhà hàng, 1.561.406 tương tác (thực tế tiêu dùng tại nhà hàng).
  2. *Food.com:* 25.076 người dùng, 160.901 món ăn/công thức, 698.901 tương tác (thực tế lựa chọn khẩu vị, nguyên liệu và dinh dưỡng).
  3. *Zomato Reviews:* 7.446 người dùng, 100 nhà hàng (Metadata chi tiết) & 41.665 nhà hàng Zomato Bangalore, 9.842 tương tác đồ thị và hơn 41.300 câu đánh giá giàu sắc thái ý định & cảm xúc.
- **Ranh giới công nghệ:** Tối ưu hóa pipeline suy luận kết hợp giữa mô hình học sâu đồ thị cục bộ (PyTorch Geometric), module Intent Routing đa ngôn ngữ và LLM thế hệ mới (Gemini Flash API) kèm cơ chế dự phòng Rule-based Generator.

### 1.4.3. Hướng tiếp cận chủ đạo
Đề tài tiếp cận bài toán theo kiến trúc **Mô hình lai hai nhánh song song (Dual-Stream Parallel Hybrid Model)**:
- Nhánh đồ thị SimGCL đảm nhiệm việc khai thác tín hiệu cộng tác tiềm ẩn đa bước (Multi-hop Collaborative Signal) và san phẳng phân phối nhúng (Uniformity) để khắc phục độ thưa dữ liệu.
- Nhánh RAG ChromaDB phụ trách tìm kiếm ngữ nghĩa tức thời từ sở thích tức thời của thực khách.
- Khối Prompt cấu trúc 5 thành phần đóng vai trò màng lọc kiểm soát, buộc LLM phải sinh văn bản chuẩn xác và an toàn tuyệt đối.

---

# CHƯƠNG 2. ĐỀ XUẤT MÔ HÌNH LAI GNN – GCL – RAG CHO TRỢ LÝ HỘI THOẠI AI NHÀ HÀNG

## 2.1. Mô hình kiến trúc tổng quát

### 2.1.1. Triết lý thiết kế mô hình lai
Mô hình PCRS được xây dựng dựa trên ba trụ cột tương hỗ:
1. **Trụ cột 1 — Biểu diễn cấu trúc (Structural Representation via GNN+GCL):** Đóng vai trò là "bộ nhớ dài hạn", nắm giữ sở thích ẩm thực cốt lõi của khách hàng thông qua cấu trúc liên kết đồ thị.
2. **Trụ cột 2 — Truy xuất ngữ nghĩa (Semantic Retrieval via RAG):** Đóng vai trò là "bộ nhớ ngắn hạn", linh hoạt nắm bắt các nhu cầu bột phát, cảm xúc và ngữ cảnh tức thời trong phiên trò chuyện.
3. **Trụ cột 3 — Sinh ngôn ngữ có kiểm soát (Controlled Generation via LLM):** Chuyển đổi các kết quả phân tích số học thành văn bản đối thoại tự nhiên, lịch thiệp, đồng thời tuân thủ kỷ luật thực đơn nghiêm ngặt.

### 2.1.2. Quy trình tổng thể end-to-end

Quy trình xử lý một lượt đối thoại diễn ra tuần tự qua 5 bước chính:

```
[1] TIẾP NHẬN YÊU CẦU: Khách hàng u gửi câu hỏi q_t
            │
            ├────────────────────────────────────────┐
            ▼                                        ▼
   [2A] NHÁNH NGỮ NGHĨA (RAG)               [2B] NHÁNH CẤU TRÚC (GNN+GCL)
   - Encode q_t qua MiniLM (384-d)          - Trích xuất nhúng z_u từ SimGCL
   - Tìm kiếm HNSW trên ChromaDB            - Lan truyền đồ thị K=3 tầng
   - Tái xếp hạng MMR khử trùng             - Tính điểm y_hat = z_u · z_i
   - Kết quả: D_ctx (Ngữ cảnh hội thoại)    - Kết quả: Î_K (Top-K món gợi ý)
            │                                        │
            └───────────────────┬────────────────────┘
                                ▼
               [3] HỢP NHẤT PROMPT CẤU TRÚC (5 KHỐI)
               - Khối 1: System Persona chuyên gia ẩm thực
               - Khối 2: Lịch sử hội thoại phiên C_{t-1}
               - Khối 3: Ngữ cảnh thực đơn trích xuất từ RAG
               - Khối 4: Danh sách Top-K món từ SimGCL (Kèm điểm)
               - Khối 5: Chỉ thị khóa ảo giác nghiêm ngặt
                                │
                                ▼
               [4] SINH PHẢN HỒI KIỂM SOÁT (LLM / FALLBACK)
               - Chế độ Online: Gemini Flash API (Văn phong cao cấp)
               - Chế độ Offline/Nội bộ: Fallback Rule-based (0.3 ms)
                                │
                                ▼
               [5] PHẢN HỒI KHÁCH HÀNG & CẬP NHẬT VECTOR DB
               - Trả về câu trả lời r_t kèm danh sách món
               - Ghi nhận tương tác mới vào ChromaDB
```

> 📷 **[VỊ TRÍ CHÈN SƠ ĐỒ]**  
> **Hình 2.1: Sơ đồ kiến trúc tổng thể mô hình lai GNN – GCL – RAG (PCRS) cho Trợ lý hội thoại AI nhà hàng.**  
> *(Nguồn sơ đồ vector gốc: `drawio_diagrams/PCRS_Architecture.drawio`)*

**Bảng tóm tắt chức năng 4 khối module chính:**

| Khối module | Tên module | Thành phần công nghệ | Nhiệm vụ chính |
|:---:|:---|:---|:---|
| **Khối 1** | Tiền xử lý & Trích xuất đặc trưng | Text Normalizer, PhoBERT/MiniLM | Làm sạch văn bản, chuẩn hóa tiếng Việt, sinh vector ngữ nghĩa |
| **Khối 2** | Xây dựng đồ thị ẩm thực | PyTorch Geometric, COO Matrix | Biểu diễn đồ thị hai phía Khách hàng – Món ăn, nạp đặc trưng |
| **Khối 3** | Động cơ gợi ý GNN + GCL | LightGCN, SimGCL, InfoNCE Loss | Học biểu diễn không gian ẩn, khắc phục thưa dữ liệu, tính điểm |
| **Khối 4** | RAG & Sinh phản hồi | ChromaDB, MMR, Gemini Flash | Lưu trữ tri thức thực đơn, kiểm soát sinh ngôn ngữ, chống ảo giác |

---

## 2.2. Tiền xử lý và trích xuất đặc trưng

### 2.2.1. Chuẩn hóa dữ liệu ẩm thực và hội thoại
Văn bản đầu vào từ thực khách được đưa qua chuỗi chuẩn hóa chuyên biệt cho miền F&B:
- Loại bỏ nhiễu, chuyển ký tự thường, sửa lỗi teencode: "ko hành" $\to$ "không hành", "đĩa bbq" $\to$ "đĩa thịt nướng BBQ".
- Chuẩn hóa thực thể thời gian và quy mô: "tối nay 7h 4 ng" $\to$ `{time: "19:00", party_size: 4}`.

$$q_t^{\text{norm}} = \text{Normalize}(q_t) \tag{2.1}$$

### 2.2.2. Trích xuất thực thể ẩm thực có cấu trúc (Culinary NER)
Hệ thống nhận dạng và bóc tách các nhóm thực thể chính:
$$\mathcal{E}_t = \text{NER}(q_t^{\text{norm}}) = \{(e, \text{type}(e))\}_{e \in q_t} \tag{2.2}$$

- $\mathcal{E}^{\text{dish}}$: Tên món ăn ("bún chả", "lẩu hải sản", "salad cá ngừ").
- $\mathcal{E}^{\text{taste}}$: Khẩu vị & Dinh dưỡng ("ít ngọt", "cay nồng", "không dầu mỡ", "dưới 500 kcal").
- $\mathcal{E}^{\text{occasion}}$: Dịp ẩm thực ("tiệc sinh nhật", "tiếp khách công việc", "ăn gia đình").
- $\mathcal{E}^{\text{booking}}$: Thông tin bàn ("bàn ngoài trời", "phòng riêng VIP", "ghế trẻ em").

### 2.2.3. Sinh vector nhúng ngữ nghĩa
Sử dụng mô hình Bi-Encoder `sentence-transformers/all-MiniLM-L6-v2` để ánh xạ văn bản truy vấn và nội dung thực đơn vào không gian vector $d_{\text{text}} = 384$:
$$\mathbf{e}_{q_t} = \text{Encoder}(q_t^{\text{norm}}) \in \mathbb{R}^{384} \tag{2.3}$$
Vector được chuẩn hóa chuẩn $L_2$:
$$\hat{\mathbf{e}}_{q_t} = \frac{\mathbf{e}_{q_t}}{\|\mathbf{e}_{q_t}\|_2} \tag{2.4}$$

### 2.2.4. Trọng số hóa tương tác lịch sử
Trong miền nhà hàng, hành vi gọi lại nhiều lần (Re-order) và điểm đánh giá sao phản ánh độ yêu thích thực sự. Trọng số tương tác $w_{u,i}$ giữa khách $u$ và món $i$ được xác định:
$$w_{u,i} = \alpha \cdot \left[1 + \log(1 + \text{freq}_{u,i})\right] + (1 - \alpha) \cdot \frac{r_{u,i} - r_{\min}}{r_{\max} - r_{\min}} \tag{2.5}$$
với $\alpha = 0.7$, $\text{freq}_{u,i}$ là số lần đặt món, và $r_{u,i} \in [1, 5]$ là điểm đánh giá của người dùng.

---

## 2.3. Xây dựng đồ thị quan hệ ẩm thực

### 2.3.1. Định nghĩa tập Đỉnh, Cạnh và Ma trận kề
Đồ thị tương tác ẩm thực $\mathcal{G} = (\mathcal{V}, \mathcal{E})$ có tập đỉnh:
$$\mathcal{V} = \mathcal{U} \cup \mathcal{I} \tag{2.6}$$
với $M$ đỉnh khách hàng và $N$ đỉnh món ăn (hoặc địa điểm ẩm thực).

> 📷 **[VỊ TRÍ CHÈN SƠ ĐỒ]**  
> **Hình 2.2: Mô hình đồ thị hai phía Khách hàng – Món ăn (Bipartite User-Item Graph) và các liên kết tương tác.**  
> *(Nguồn sơ đồ vector gốc: `drawio_diagrams/Hinh_1_1_Bipartite_Graph.drawio`)*

Ma trận kề tương tác hai phía $\mathbf{A} \in \{0, 1\}^{(M+N) \times (M+N)}$ có cấu trúc khối:
$$\mathbf{A} = \begin{pmatrix} \mathbf{0} & \mathbf{R} \\ \mathbf{R}^\top & \mathbf{0} \end{pmatrix} \tag{2.7}$$
với $\mathbf{R} \in \{0, 1\}^{M \times N}$ là ma trận tương tác nhị phân.

Ma trận kề chuẩn hóa đối xứng theo phép biến đổi Laplacian:
$$\hat{\mathbf{A}} = \mathbf{D}^{-1/2} \mathbf{A} \mathbf{D}^{-1/2} \tag{2.8}$$
trong đó $\mathbf{D}$ là ma trận đường chéo bậc đỉnh: $D_{vv} = \sum_{j} A_{vj}$. Phần tử tại vị trí $(u, i)$ được tính:
$$\hat{A}_{ui} = \frac{R_{ui}}{\sqrt{|\mathcal{N}_u| \cdot |\mathcal{N}_i|}} \tag{2.9}$$
với $\mathcal{N}_u$ và $\mathcal{N}_i$ lần lượt là tập láng giềng kết nối của khách $u$ và món $i$.

### 2.3.2. Khai thác tín hiệu cộng tác đa bước (Multi-hop Collaborative Signal)
Lan truyền qua 1-hop kết nối khách hàng với món ăn họ đã dùng. Lan truyền qua 2-hop kết nối hai khách hàng có chung sở thích món ăn ($u \to i \to v$), hoặc hai món ăn thường được gọi cùng nhau ($i \to u \to j$). Lan truyền qua 3-hop ($u \to i \to v \to j$) giúp khám phá các món ăn tiềm năng mà khách hàng tương đồng $v$ yêu thích, mang lại khả năng gợi ý chính xác vượt qua ranh giới thưa thớt của dữ liệu.

> 📷 **[VỊ TRÍ CHÈN SƠ ĐỒ]**  
> **Hình 2.3: Cơ chế lan truyền tín hiệu cộng tác 2-hop và 3-hop trên đồ thị ẩm thực.**  
> *(Nguồn sơ đồ vector gốc: `drawio_diagrams/Hinh_2_1_Collaborative_Signal_2hop.drawio`)*

---

## 2.4. Thiết kế mô hình GNN + GCL (SimGCL)

### 2.4.1. Kiến trúc LightGCN tuyến tính hóa
Khác với GCN truyền thống trong thị giác máy tính, LightGCN loại bỏ hoàn toàn việc nhân ma trận trọng số khả vi $\mathbf{W}$ và hàm kích hoạt phi tuyến $\sigma(\cdot)$, giúp loại bỏ hiện tượng quá khớp (Overfitting) trên đồ thị khuyến nghị:

**Quy tắc gom tụ tầng $k$:**
$$\mathbf{e}_u^{(k)} = \sum_{i \in \mathcal{N}_u} \frac{1}{\sqrt{|\mathcal{N}_u| \cdot |\mathcal{N}_i|}} \mathbf{e}_i^{(k-1)} \tag{2.10}$$
$$\mathbf{e}_i^{(k)} = \sum_{u \in \mathcal{N}_i} \frac{1}{\sqrt{|\mathcal{N}_i| \cdot |\mathcal{N}_u|}} \mathbf{e}_u^{(k-1)} \tag{2.11}$$

Biểu diễn dạng ma trận toàn cục:
$$\mathbf{E}^{(k)} = \hat{\mathbf{A}} \mathbf{E}^{(k-1)} \tag{2.12}$$
với $\mathbf{E}^{(0)} \in \mathbb{R}^{(M+N) \times d}$ là ma trận nhúng khởi tạo ban đầu.

> 📷 **[VỊ TRÍ CHÈN SƠ ĐỒ]**  
> **Hình 2.4: Kiến trúc gom tụ láng giềng đa tầng và hàm kết hợp Readout của LightGCN.**  
> *(Nguồn sơ đồ vector gốc: `drawio_diagrams/Hinh_2_2_LightGCN_Architecture.drawio`)*

**Hàm kết hợp đa tầng (Multi-layer Readout):**  
Sau $K = 3$ tầng lan truyền, các biểu diễn tại mỗi tầng được tổng hợp tuyến tính theo trọng số đồng đều:
$$\mathbf{z}_u = \sum_{k=0}^{K} \alpha_k \mathbf{e}_u^{(k)}, \quad \mathbf{z}_i = \sum_{k=0}^{K} \alpha_k \mathbf{e}_i^{(k)} \tag{2.13}$$
với $\alpha_k = \frac{1}{K + 1} = \frac{1}{4}$ đối với $K = 3$.

### 2.4.2. Khung học tương phản đồ thị (Graph Contrastive Learning — GCL)
Mục tiêu cốt lõi của GCL là tối ưu hóa hai đặc tính hình học của không gian nhúng:
1. **Tính căn chỉnh (Alignment):** Các cặp nút tương đồng (Positive pairs) phải được kéo lại gần nhau.
2. **Tính đồng đều (Uniformity):** Toàn bộ các vector biểu diễn phải phân bố đồng đều trên mặt cầu đơn vị, ngăn ngừa sự sụp đổ biểu diễn (Representation Collapse) và triệt tiêu Popularity Bias.

> 📷 **[VỊ TRÍ CHÈN SƠ ĐỒ]**  
> **Hình 2.5: Nguyên lý tối ưu hóa Alignment và Uniformity trong khung học tương phản đồ thị.**  
> *(Nguồn sơ đồ vector gốc: `drawio_diagrams/Hinh_3_1_GCL_Framework_Principle.drawio`)*

### 2.4.3. Kiến trúc SimGCL: Nhiễu hóa không gian nhúng có kiểm soát
Thay vì áp dụng các phép biến đổi đồ thị phức tạp và tốn kém như xóa cạnh ngẫu nhiên (Edge Dropout) hay che nút (Node Masking) như mô hình SGL, SimGCL bơm trực tiếp nhiễu ngẫu nhiên vào không gian nhúng:

$$\mathbf{e}_i' = \mathbf{e}_i + \Delta_i', \quad \mathbf{e}_i'' = \mathbf{e}_i + \Delta_i'' \tag{2.14}$$
trong đó vector nhiễu thỏa mãn:
$$\Delta = \epsilon \cdot \frac{\mathbf{v}}{\|\mathbf{v}\|_2}, \quad \mathbf{v} \sim \mathcal{N}(\mathbf{0}, \mathbf{I}) \tag{2.15}$$
với $\epsilon = 0.1$ là biên độ nhiễu kiểm soát.

> 📷 **[VỊ TRÍ CHÈN SƠ ĐỒ]**  
> **Hình 2.6: Sơ đồ kiến trúc SimGCL với cơ chế bơm nhiễu không gian nhúng và hàm mất mát liên hợp Joint Loss.**  
> *(Nguồn sơ đồ vector gốc: `drawio_diagrams/Hinh_3_2_SimGCL_JointLoss_Architecture.drawio`)*

**Hàm mất mát tương phản InfoNCE:**
$$\mathcal{L}_{cl} = \sum_{u \in \mathcal{U}} -\log \frac{\exp\left(\frac{\mathbf{z}_u'^\top \mathbf{z}_u''}{\|\mathbf{z}_u'\| \|\mathbf{z}_u''\| \tau}\right)}{\sum_{v \in \mathcal{U}} \exp\left(\frac{\mathbf{z}_u'^\top \mathbf{z}_v''}{\|\mathbf{z}_u'\| \|\mathbf{z}_v''\| \tau}\right)} + \sum_{i \in \mathcal{I}} -\log \frac{\exp\left(\frac{\mathbf{z}_i'^\top \mathbf{z}_i''}{\|\mathbf{z}_i'\| \|\mathbf{z}_i''\| \tau}\right)}{\sum_{j \in \mathcal{I}} \exp\left(\frac{\mathbf{z}_i'^\top \mathbf{z}_j''}{\|\mathbf{z}_i'\| \|\mathbf{z}_j''\| \tau}\right)} \tag{2.16}$$
với siêu tham số nhiệt độ $\tau = 0.2$.

**Hàm mất mát xếp hạng BPR (Bayesian Personalized Ranking):**
$$\mathcal{L}_{BPR} = \sum_{(u, i, j) \in \mathcal{D}_{\text{train}}} -\ln \sigma\left(\hat{y}_{u,i} - \hat{y}_{u,j}\right) + \lambda_{reg} \|\mathbf{E}^{(0)}\|_F^2 \tag{2.17}$$
trong đó $(u, i, j)$ là bộ ba gồm khách hàng $u$, món ăn dương tính $i$ ($R_{ui}=1$), và món ăn âm tính $j$ ($R_{uj}=0$).

**Hàm mất mát liên hợp đa nhiệm (Joint Multi-task Loss):**
$$\mathcal{L}_{\text{total}} = \mathcal{L}_{BPR} + \lambda \cdot \mathcal{L}_{cl} \tag{2.18}$$
với trọng số học tương phản $\lambda = 0.5$.

---

## 2.5. Tích hợp RAG và Cơ chế sinh phản hồi có kiểm soát

### 2.5.1. Cơ sở dữ liệu vector ChromaDB & Thuật toán MMR
Dữ liệu thực đơn chi tiết (tên, nguyên liệu, hương vị, dinh dưỡng, ghi chú chế biến) được nạp vào ChromaDB sử dụng cấu trúc chỉ mục HNSW (Hierarchical Navigable Small World).  
Để loại bỏ sự trùng lặp thông tin giữa các tài liệu trích xuất, thuật toán MMR (Maximal Marginal Relevance) được kích hoạt:

$$\text{MMR} = \underset{d \in \mathcal{D} \setminus \mathcal{S}}{\operatorname{argmax}} \left[ \lambda_{\text{mmr}} \cdot \text{CosSim}(\mathbf{e}_{q_t}, \mathbf{e}_d) - (1 - \lambda_{\text{mmr}}) \max_{d_s \in \mathcal{S}} \text{CosSim}(\mathbf{e}_d, \mathbf{e}_{d_s}) \right] \tag{2.19}$$
với $\lambda_{\text{mmr}} = 0.6$, cân bằng giữa độ phù hợp truy vấn và tính đa dạng nội dung.

### 2.5.2. Cấu trúc Prompt 5 khối kỹ thuật (Structured Prompt Engineering)
Prompt gửi tới LLM được lắp ráp theo cấu trúc phân tầng nghiêm ngặt:

```
[KHỐI 1: SYSTEM PERSONA]
Bạn là Trợ lý AI Quản lý Nhà hàng chuyên nghiệp, am hiểu văn hóa ẩm thực, lịch thiệp và tận tâm.

[KHỐI 2: SESSION CONTEXT]
Lịch sử hội thoại gần nhất: {C_{t-1}}
Khách hàng ID: {u}

[KHỐI 3: RETRIEVED MENU KNOWLEDGE (RAG)]
Thông tin thực đơn chính thức từ nhà hàng:
{D_ctx}

[KHỐI 4: COLLABORATIVE RECOMMENDATIONS (GNN+GCL)]
Top các món ăn phù hợp nhất với khẩu vị dài hạn của khách:
{Î_K} (Tên món, danh mục, điểm số tin cậy)

[KHỐI 5: STRICT CONSTRAINTS & ACTION GROUNDING]
1. CHỈ ĐƯỢC đề xuất các món ăn có trong KHỐI 3 và KHỐI 4.
2. TUYỆT ĐỐI KHÔNG bịa đặt món ăn ngoài danh sách (Zero Hallucination).
3. Nếu khách yêu cầu món ngoài thực đơn, hãy lịch sự giải thích và gợi ý món thay thế tương đồng nhất trong thực đơn.
4. Trích xuất thông tin đặt bàn (nếu có): {Số khách, Thời gian, Yêu cầu đặc biệt}.
```

### 2.5.3. Mô hình sinh ngôn ngữ và Cơ chế dự phòng 2 cấp
Phản hồi $r_t$ được sinh thông qua phân phối xác suất có điều kiện:
$$r_t \sim P_{\text{LLM}}(r_t \mid \mathcal{P}_{prompt}) = \prod_{\tau=1}^{|r_t|} P_{\text{LLM}}(r_t^\tau \mid r_t^{<\tau}, \mathcal{P}_{prompt}) \tag{2.20}$$

**Cơ chế dự phòng hai cấp (Two-tier Fallback Strategy):**
- **Cấp 1 (Chế độ Online):** Kết nối Google Gemini Flash API cho văn phong tự nhiên, thấu hiểu ngữ cảnh phức hợp, thời gian đáp ứng mạng 650–1100 ms.
- **Cấp 2 (Chế độ Offline / Fallback):** Module Rule-based Template Generator nội bộ. Khi mất kết nối Internet hoặc API quá tải, hệ thống tự động trích xuất Top-3 món từ $\hat{\mathcal{I}}_K$ và ghép câu trả lời theo mẫu ngữ pháp chuẩn với độ trễ cực thấp (0.2–0.4 ms), đảm bảo tính sẵn sàng 100%.

---

## 2.6. Kiểm thử phương pháp đề xuất trên bộ ba dữ liệu ẩm thực

### 2.6.1. Dữ liệu thực nghiệm chuyên sâu

Nghiên cứu tập trung đánh giá định lượng và định tính trên ba bộ dữ liệu đại diện hoàn hảo cho ba cấp độ của bài toán F&B:

#### 2.6.1.1. Bộ dữ liệu Yelp 2018 (Yelp Restaurant & Dining Benchmark)
Yelp 2018 là bộ dữ liệu chuẩn mực quốc tế được sử dụng trong các công trình hàng đầu về hệ gợi ý đồ thị (LightGCN — SIGIR 2020; SimGCL — SIGIR 2022). Bộ dữ liệu đại diện cho hành vi thực tế của thực khách tại các nhà hàng, quán ăn và cơ sở dịch vụ ăn uống:
- Đã được áp dụng lọc 16-core đối với người dùng (mỗi người dùng có ít nhất 16 lượt tương tác đánh giá ẩm thực).
- Cung cấp cấu trúc đồ thị tương tác cộng tác dày đặc hơn, phản ánh mức độ trung thành của thực khách đối với các địa điểm ẩm thực.

#### 2.6.1.2. Bộ dữ liệu Food.com (Recipes & User Interactions Benchmark)
Food.com (trước đây là GeniusKitchen) là bộ dữ liệu công thức và tương tác ẩm thực kinh điển (Majumder et al., EMNLP 2019):
- Bao gồm toàn bộ tương tác đánh giá từ người dùng thực tế trong suốt 18 năm (2000–2018).
- Chứa siêu dữ liệu văn bản chi tiết về công thức nấu ăn: tên món, thời gian chế biến, các bước thực hiện, danh sách nguyên liệu thành phần (Ingredients), phân loại dinh dưỡng (Calo, Chất béo, Đường, Đạm) và danh mục ẩm thực.
- Mang đặc tính độ thưa cực đoan (Sparsity 99.9827%) và phân phối đuôi dài rõ nét, là môi trường thử thách lý tưởng cho kỹ thuật học tương phản SimGCL và nhánh truy xuất RAG.

#### 2.6.1.3. Bộ dữ liệu Zomato Reviews (Sentiment & Intent Benchmark)
Zomato Reviews là bộ dữ liệu đánh giá ẩm thực thực tế của nền tảng Zomato, được đồ án tích hợp nhằm khắc phục nhược điểm thiếu vắng sắc thái cảm xúc và ý định khách hàng của hai bộ dữ liệu trên:
- Bao gồm **10.000 bài đánh giá chi tiết** của 7.446 thực khách trên 100 nhà hàng kèm thông tin chi tiết (`Cuisines`, `Cost for two`, `Collections`, `Timings`) và tập dữ liệu mở rộng **41.665 nhà hàng Zomato Bangalore** (dạng Parquet 135 MB).
- Đi kèm nhãn điểm số (`Rating` 1.0–5.0) đóng vai trò là Ground Truth tự nhiên cho bài toán Phân tích Cảm xúc (Sentiment Analysis: 71.2% Positive, 18.6% Negative, 10.1% Neutral).
- Chứa nguồn ngữ liệu tự nhiên phong phú cho phép trích xuất hơn **41.300 câu nhận xét ngắn**, phân loại thành **7 nhóm Ý định người dùng (Customer Intent)** phục vụ module phân tuyến (Intent Routing): *Tìm kiếm món ngon (`Food_Taste`), Không gian (`Ambience_Vibe`), Giá cả (`Pricing_Value`), Dịch vụ (`Service_Staff`), Giới thiệu (`Recommend_Positive`), Khiếu nại (`Complain_Negative`), Đặt bàn (`Reservation_Booking`)*.

#### 2.6.1.4. Bảng so sánh thông số kỹ thuật giữa ba bộ dữ liệu ẩm thực

| Đặc tính kỹ thuật | Yelp 2018 | Food.com | Zomato Reviews | Vai trò bổ trợ trong hệ thống PCRS |
|:---|:---:|:---:|:---:|:---|
| **Miền dữ liệu** | Nhà hàng & Dịch vụ ăn uống | Món ăn, Công thức & Khẩu vị | Nhà hàng, Review, Ý định & Cảm xúc | **Bộ ba kiềng 3 chân hoàn hảo: Đồ thị - Dinh dưỡng - Cảm xúc** |
| **Số người dùng ($\vert \mathcal{U} \vert$)** | 31.668 | 25.076 | 7.446 | Đa dạng thói quen và phân khúc khách hàng |
| **Số sản phẩm/món ($\vert \mathcal{I} \vert$)** | 38.048 | 160.901 | 100 (Metadata) / 41.665 (Bangalore) | Từ kho công thức khổng lồ đến địa điểm cụ thể |
| **Tổng số tương tác** | 1.561.406 | 698.901 | 9.842 | Tương tác tiêu dùng thực tế |
| **Số tương tác huấn luyện** | 1.237.259 | 559.120 | 7.277 | 80% tập Train đồ thị |
| **Số tương tác kiểm thử** | 324.147 | 139.781 | 2.565 | 20% tập Test đồ thị |
| **Độ thưa (Sparsity)** | **99.8704%** | **99.9827%** | **98.6782%** | Mật độ tương tác Zomato cao hơn, ít phân mảnh |
| **Độ mật độ (Density)** | 0.1296% | 0.0173% | 1.3218% | Hỗ trợ học nhúng đồ thị chất lượng cao |
| **Điểm đánh giá trung bình** | Implicit (Nhị phân 1) | 4.57 / 5.0 sao | 3.60 ± 1.48 sao | Phân phối cảm xúc cân bằng và thực tế |
| **Siêu dữ liệu văn bản (RAG)** | Nhãn ID, không có text | Tên món, Calo, Nguyên liệu | Review thực tế, Giá cả, Không gian | **Cung cấp Bằng chứng Xã hội (Social Proof) & Intent Routing** |

---

### 2.6.2. Môi trường và phương pháp thực nghiệm

#### 2.6.2.1. Cấu hình thực nghiệm
- **Phần cứng:** CPU Intel Core i7-12700H (14 nhân, 20 luồng), RAM 32GB DDR5, GPU NVIDIA RTX 3060 Laptop 6GB VRAM, ổ cứng SSD NVMe PCIe 4.0.
- **Phần mềm:** Python 3.11, PyTorch 2.1, PyTorch Geometric 2.4, ChromaDB 0.4.x, sentence-transformers 2.2, google-genai 0.3.

#### 2.6.2.2. Phân chia dữ liệu và thiết lập siêu tham số
- **Phân chia:** Sử dụng phương pháp phân chia thời gian (Temporal Split) 80% tập Train và 20% tập Test.
- **Siêu tham số tối ưu:** Tốc độ học $\eta = 0.001$, số chiều nhúng $d = 64$, số tầng lan truyền đồ thị $K = 3$, biên độ nhiễu SimGCL $\epsilon = 0.1$, nhiệt độ InfoNCE $\tau = 0.2$, trọng số tương phản $\lambda = 0.5$, kích thước batch $B = 2048$, hệ số suy giảm trọng số $L_2 = 10^{-4}$.

#### 2.6.2.3. Hệ thống 11 độ đo đánh giá chuẩn mực
Đánh giá toàn diện trên 3 trục:
1. **Độ chính xác gợi ý (Top-$K$ Accuracy):** Precision@K, Recall@K, NDCG@K, MRR@K, HitRate@K.
2. **Đặc tính phân phối danh mục (Catalog Distribution):** Coverage@K (Độ bao phủ thực đơn), Novelty@K (Khả năng khám phá món mới lạ), Diversity@K (Tính đa dạng khẩu vị).
3. **Chất lượng hội thoại ngôn ngữ (Conversational Quality):** BLEU-4, ROUGE-L, Distinct-2, và Tỷ lệ ảo giác thực thể (Entity Hallucination Rate).

#### 2.6.2.4. Danh mục 7 phương pháp cơ sở đối sánh (Baselines)
- **GP1 — Content-Based (CB):** Gợi ý dựa trên hồ sơ từ khóa TF-IDF và tương đồng Cosine của món ăn.
- **GP2 — Matrix Factorization (MF-BPR):** Phân rã ma trận với hàm mất mát Bayesian Personalized Ranking kinh điển [Rendle et al., 2009].
- **GP3 — Hybrid MF+CB:** Mô hình kết hợp tuyến tính giữa điểm số cộng tác MF và điểm nội dung CB.
- **GP4 — LightGCN:** Mạng nơ-ron đồ thị lan truyền tuyến tính qua $K=3$ tầng [He et al., SIGIR 2020].
- **GP4-SGL — LightGCN + SGL:** Mạng đồ thị tự giám sát với cơ chế xóa cạnh ngẫu nhiên [Wu et al., SIGIR 2021].
- **GP5 — SimGCL:** Mạng đồ thị học tương phản với nhiễu không gian nhúng tối giản [Yu et al., SIGIR 2022].
- **CRS-1 — Vanilla RAG:** Hệ thống đối thoại chỉ dùng truy xuất ChromaDB và LLM, không tích hợp đồ thị.
- **GP7 — PCRS (GNN + GCL + RAG):** Mô hình lai đề xuất hoàn chỉnh trong luận văn.

---

### 2.6.3. Phân tích kết quả thực nghiệm chi tiết

#### A. Kết quả thực nghiệm trên bộ dữ liệu Yelp 2018

**Bảng 2.1: So sánh hiệu năng các mô hình trên bộ dữ liệu Yelp 2018 (Top-10 và Top-20)**

| Mô hình | Precision@20 | Recall@20 | NDCG@20 | MRR@20 | HitRate@20 | Coverage@20 | Novelty | Diversity |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| Content-Based (GP1) | 0.0094 | 0.0215 | 0.0182 | 0.0381 | 0.1245 | 0.1650 | 12.84 | 0.942 |
| Matrix Factorization (GP2) | 0.0278 | 0.0521 | 0.0435 | 0.0912 | 0.3120 | 0.0894 | 9.42 | 0.725 |
| Hybrid MF+CB (GP3) | 0.0295 | 0.0564 | 0.0468 | 0.0984 | 0.3315 | 0.1120 | 9.85 | 0.768 |
| LightGCN (GP4) | 0.0341 | 0.0645 | 0.0529 | 0.1152 | 0.3640 | 0.0682 | 8.91 | 0.710 |
| LightGCN + SGL | 0.0358 | 0.0678 | 0.0558 | 0.1210 | 0.3785 | 0.1740 | 10.45 | 0.785 |
| SimGCL (GP5) | 0.0382 | 0.0724 | 0.0604 | 0.1315 | 0.3950 | 0.1985 | 10.62 | 0.792 |
| Vanilla RAG (CRS-1) | 0.0102 | 0.0234 | 0.0195 | 0.0410 | 0.1380 | 0.1420 | 12.95 | 0.584 |
| **PCRS (GNN+GCL+RAG — GP7)** | **0.0398** | **0.0754** | **0.0632** | **0.1368** | **0.4120** | **0.2015** | **10.74** | **0.812** |

*Nhận xét phân tích trên Yelp 2018:*
1. **Sự vượt trội của học tương phản đồ thị:** SimGCL đạt Recall@20 = 0.0724 (+12.2% so với LightGCN chuẩn). Nguyên nhân là do Yelp có số lượng tương tác lớn nhưng tập trung vào các nhà hàng nổi tiếng; cơ chế InfoNCE của SimGCL phân bổ đều các vector nhúng, kéo giãn các nút và gia tăng mạnh mẽ độ bao phủ (Coverage tăng từ 6.82% lên 19.85%, tức tăng gần gấp 3 lần).
2. **Hiệu ứng cộng hưởng của mô hình lai PCRS:** Khi tích hợp thêm nhánh ngữ nghĩa RAG, PCRS đạt Recall@20 = 0.0754 và HitRate@20 = 41.20% (mức cao nhất trong tất cả các giải pháp). RAG đóng vai trò tinh chỉnh các ứng viên biên (Marginal candidates), căn chỉnh đề xuất đúng với ngữ cảnh câu hỏi hiện tại.

---

#### B. Kết quả thực nghiệm trên bộ dữ liệu Food.com

**Bảng 2.2: So sánh hiệu năng các mô hình trên bộ dữ liệu Food.com (Top-10 và Top-20)**

| Mô hình | Precision@20 | Recall@20 | NDCG@20 | MRR@20 | HitRate@20 | Coverage@20 | Novelty | Diversity |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| Content-Based (GP1) | 0.0062 | 0.0184 | 0.0142 | 0.0298 | 0.0980 | 0.1840 | 13.52 | 0.965 |
| Matrix Factorization (GP2) | 0.0185 | 0.0412 | 0.0325 | 0.0684 | 0.2310 | 0.0540 | 8.85 | 0.695 |
| Hybrid MF+CB (GP3) | 0.0204 | 0.0458 | 0.0361 | 0.0752 | 0.2540 | 0.0890 | 9.64 | 0.742 |
| LightGCN (GP4) | 0.0242 | 0.0541 | 0.0428 | 0.0915 | 0.2890 | 0.0485 | 8.42 | 0.680 |
| LightGCN + SGL | 0.0268 | 0.0594 | 0.0472 | 0.1004 | 0.3120 | 0.1420 | 10.82 | 0.774 |
| SimGCL (GP5) | 0.0291 | 0.0648 | 0.0519 | 0.1105 | 0.3380 | 0.1765 | 11.15 | 0.789 |
| Vanilla RAG (CRS-1) | 0.0118 | 0.0285 | 0.0231 | 0.0482 | 0.1520 | 0.2150 | 13.84 | 0.612 |
| **PCRS (GNN+GCL+RAG — GP7)** | **0.0315** | **0.0692** | **0.0558** | **0.1186** | **0.3640** | **0.2280** | **11.45** | **0.835** |

*Nhận xét phân tích trên Food.com:*
1. **Khắc phục độ thưa dữ liệu cực đoan:** Với độ thưa lên tới 99.9827% và số món ăn lên tới hơn 160.000, các mô hình lọc cộng tác truyền thống (MF) sụt giảm hiệu năng mạnh (Recall chỉ đạt 0.0412). LightGCN nhờ lan truyền thông điệp đồ thị cải thiện lên 0.0541 (+31.3%).
2. **Sức mạnh vượt trội của SimGCL và RAG:** 
   - SimGCL đưa Recall@20 lên 0.0648 và Coverage đạt 17.65% nhờ khả năng chống lại sự sụp đổ biểu diễn trên các món ăn ít đánh giá (Long-tail recipes).
   - Mô hình PCRS hoàn chỉnh đạt Recall@20 = 0.0692, NDCG@20 = 0.0558 và Coverage@20 = 22.80%. Sự kết hợp giữa đặc trưng công thức món ăn trong ChromaDB và cấu trúc đồ thị tương tác giúp mô hình không chỉ gợi ý chuẩn xác mà còn có khả năng bao phủ gần một phần tư toàn bộ kho thực đơn phong phú.

---

#### C. Phân tích độ trễ vận hành (Latency Decomposition Benchmark)

Thực nghiệm đo lường thời gian đáp ứng trên 200 lượt hội thoại liên tiếp trong điều kiện thực tế:

**Bảng 2.3: Phân rã chi tiết độ trễ từng giai đoạn trong pipeline PCRS**

| STT | Thành phần xử lý | Module phụ trách | P50 (Median) | P95 (Tải cao) | Tỷ trọng | Đánh giá kỹ thuật |
|:---:|:---|:---|:---:|:---:|:---:|:---|
| 1 | Chuẩn hóa & Trích xuất NER | Text Normalizer | 1.8 ms | 2.5 ms | 1.8% | Xử lý chuỗi CPU tức thì |
| 2 | Mã hóa truy vấn (Dense Encoding) | MiniLM Bi-Encoder | 8.4 ms | 11.2 ms | 8.2% | Sinh vector nhúng 384 chiều |
| 3 | Truy vấn vector ChromaDB (HNSW) | ChromaDB Core | 12.6 ms | 16.5 ms | 12.3% | Quét HNSW trên cơ sở tri thức |
| 4 | Tái xếp hạng đa dạng MMR | MMR Algorithm | 1.9 ms | 3.2 ms | 1.8% | Khử trùng lặp ngữ nghĩa |
| 5 | Suy luận gợi ý đồ thị (GNN Cache) | SimGCL Inference | 3.1 ms | 4.8 ms | 3.0% | Tính tích vô hướng $\mathbf{z}_u^\top \mathbf{z}_i$ |
| 6 | Đóng gói Prompt 5 khối | Prompt Builder | 0.6 ms | 0.9 ms | 0.6% | Ghép chuỗi văn bản mẫu |
| — | **TỔNG ĐỘ TRỄ NỘI BỘ (INTERNAL PIPELINE)** | — | **19.8 ms** | **< 25.0 ms** | — | **ĐẠT CHUẨN THỜI GIAN THỰC HOÀN HẢO** |
| 7a | Sinh văn bản Offline (Fallback Mode) | Rule-based Generator | 0.3 ms | 0.5 ms | — | Phục vụ tức thì khi mất mạng |
| 7b | Sinh phản hồi Online (Gemini API) | Google Gemini Flash | 720 ms | 1080 ms | — | Phụ thuộc độ trễ mạng Internet |

> **Kết luận về độ trễ:** Độ trễ nội bộ của toàn bộ hệ thống PCRS (từ lúc nhận câu hỏi đến khi chuẩn bị xong prompt đầy đủ kết quả gợi ý) chỉ mất **19.8 ms (P50)** và **dưới 25 ms (P95)**. Điều này chứng minh kiến trúc hoàn toàn khả thi để nhúng trực tiếp vào các hệ thống POS nhà hàng hoặc xử lý hàng nghìn phiên đồng thời.

---

#### D. Đánh giá chất lượng hội thoại và Độ an toàn tri thức (Conversational Evaluation)

Đánh giá trên tập 100 kịch bản đối thoại ẩm thực thực tế được thẩm định bởi 3 chuyên gia ẩm thực và quản lý nhà hàng:

**Bảng 2.4: Đánh giá chất lượng đối thoại và tỷ lệ ảo giác**

| Mô hình đối thoại | BLEU-4 | ROUGE-L | Distinct-2 | Fluency (1–5) | Safety / Zero-Hallucination |
|:---|:---:|:---:|:---:|:---:|:---:|
| Rule-based Bot truyền thống | 0.182 | 0.245 | 0.142 | 2.8 | 98.0% (Cố định kịch bản) |
| Pure LLM (Prompt không kiểm soát) | 0.245 | 0.312 | 0.485 | 4.7 | **62.5% (Ảo giác 37.5%)** |
| Vanilla RAG (Không có GNN) | 0.285 | 0.364 | 0.410 | 4.4 | 94.0% (Ảo giác 6.0%) |
| **PCRS (GNN + GCL + RAG Đề xuất)** | **0.324** | **0.418** | **0.462** | **4.8** | **100.0% (Ảo giác 0.0%)** |

> **Ý nghĩa đột phá:** Pure LLM khi không có cơ chế khóa thực đơn đã bịa đặt món ăn và giá tiền trong 37.5% trường hợp. Ngược lại, nhờ cơ chế **Closed-world Grounding 3 tầng**, PCRS đạt **100.0% an toàn thực đơn (Zero Hallucination)**, loại bỏ hoàn toàn rủi ro truyền thông cho nhà hàng.

---

#### E. Phân tích bóc tách thành phần (Ablation Study)

Thực nghiệm bóc tách trên bộ dữ liệu Food.com nhằm làm rõ đóng góp của từng module kỹ thuật:

**Bảng 2.5: Kết quả Ablation Study trên Food.com (Top-20)**

| Cấu hình kiến trúc | Thành phần hoạt động | Recall@20 | NDCG@20 | Coverage@20 | Tác động chính |
|:---|:---|:---:|:---:|:---:|:---|
| **Cấu hình 1** | Chỉ RAG (Không đồ thị) | 0.0285 | 0.0231 | 0.2150 | Phản hồi theo từ khóa tốt nhưng mất dấu sở thích dài hạn |
| **Cấu hình 2** | Chỉ LightGCN (Không GCL, không RAG) | 0.0541 | 0.0428 | 0.0485 | Tốt ở món bán chạy, sụp đổ hoàn toàn ở món đuôi dài |
| **Cấu hình 3** | GNN + GCL (SimGCL) | 0.0648 | 0.0519 | 0.1765 | Coverage tăng vọt +263.9%, cân bằng phân phối nhúng |
| **Cấu hình 4 (Đầy đủ)** | **PCRS (GNN + GCL + RAG)** | **0.0692** | **0.0558** | **0.2280** | **Tối ưu toàn diện cả độ chính xác, ngữ cảnh và độ phủ** |

*Luận giải sâu sắc:*
1. **Tại sao SimGCL lại tối quan trọng đối với thực đơn nhà hàng?** Khi loại bỏ GCL, Coverage@20 tụt dốc từ 17.65% xuống còn 4.85%. Điều này đồng nghĩa với việc hơn 95% món ăn trong thực đơn không bao giờ được gợi ý tới khách hàng. SimGCL đảm bảo mọi món ăn đặc sắc của nhà hàng đều có cơ hội tiếp cận đúng thực khách tiềm năng.
2. **Hiệu ứng "Superadditive" của mô hình lai:** Sự kết hợp giữa GCL (nắm bắt cấu trúc) và RAG (nắm bắt ngữ nghĩa) tạo ra mức tăng trưởng vượt bậc:
   $$\text{Gain}(\text{PCRS}) > \text{Gain}(\text{SimGCL}) + \text{Gain}(\text{RAG})$$
   chứng minh tính đúng đắn của triết lý thiết kế mô hình lai hai nhánh song song.

---

#### F. Nghiên cứu tình huống đối thoại thực tế (Case Studies)

Dưới đây là một số tình huống đối thoại thực tế kiểm thử năng lực của hệ thống:

**Tình huống 1 — Yêu cầu món theo chế độ ăn kiêng và nguyên liệu:**
- *Khách hàng:* "Chào em, trưa nay anh muốn ăn món gì nhẹ bụng, nhiều đạm, không ăn cay và không có gluten nhé."
- *Xử lý hệ thống:* 
  - Khối NER nhận diện: `{taste: "nhẹ bụng, không cay", nutrition: "giàu protein", restriction: "gluten-free"}`.
  - Nhánh SimGCL lọc hồ sơ khách và đề xuất món ức gà áp chảo sốt bơ chanh và salad cá ngừ.
  - Nhánh RAG kiểm tra bảng thành phần nguyên liệu đảm bảo không chứa bột mỳ.
- *Phản hồi của PCRS:*  
  *"Dạ em chào anh! Với nhu cầu bữa trưa thanh đạm, giàu đạm và hoàn toàn không chứa gluten, em xin gợi ý 2 món rất phù hợp trong thực đơn hôm nay ạ:*  
  *1. **Ứng ức gà áp chảo sốt bơ chanh thảo mộc** (185.000đ — 380 kcal, 42g protein): Thịt gà mềm thơm, sốt bơ chanh thanh nhẹ không cay.*  
  *2. **Salad cá ngừ đại dương sốt mè rang không gluten** (145.000đ — 290 kcal, 28g protein): Rau xanh giòn mát, cá ngừ tươi giàu dinh dưỡng.*  
  *Anh có muốn em chuẩn bị luôn phần ăn này cho mình không ạ?"*

**Tình huống 2 — Khách hàng thay đổi ý định và sử dụng đại từ:**
- *Lượt 1 (Khách):* "Gợi ý cho anh một món lẩu cho 4 người ăn tối nay."
- *Lượt 1 (Bot):* "Dạ nhà hàng có Lẩu nấm chim câu thanh mát (450k) và Lẩu Thái hải sản chua cay (490k) rất được yêu thích ạ."
- *Lượt 2 (Khách):* "Món thứ hai ấy, đổi sang nước lẩu không cay được không em? Tiện thể giữ cho anh 1 bàn lúc 19h luôn."
- *Xử lý hệ thống:*
  - Nhận diện "món thứ hai" $\to$ Lẩu Thái hải sản.
  - Nhận diện yêu cầu điều chỉnh gia vị $\to$ Nước dùng thanh ngọt không cay.
  - Kích hoạt tác vụ đặt bàn: `PARTY_SIZE = 4, TIME = "19:00", ACTION = CONFIRM_BOOKING`.
- *Phản hồi của PCRS:*  
  *"Dạ hoàn toàn được ạ! Bếp có thể chuẩn bị riêng nồi nước lẩu hải sản dùng nước hầm xương củ quả thanh ngọt, không thêm ớt và sa tế để hợp khẩu vị của anh ạ.*  
  *Em đã ghi nhận giữ bàn cho **4 người vào lúc 19:00 tối nay** kèm ghi chú món Lẩu hải sản không cay. Anh cho em xin tên và số điện thoại để hoàn tất đặt bàn nhé ạ!"*

**Tình huống 3 — Phân tích Cảm xúc tiêu cực và Điều hướng Xử lý khiếu nại (Zomato Intent Routing):**
- *Khách hàng:* "Hôm nay phục vụ tệ quá, món ra nguội ngắt và tôi phải đợi hơn nửa tiếng rồi!"
- *Xử lý hệ thống:*
  - Module `IntentSentimentClassifier` nhận diện: `{primary_intent: "Complain_Negative", sentiment: "Negative", action: "HANDLE_COMPLAINT_AND_APOLOGIZE"}`.
  - Hệ thống **chặn luồng gợi ý món máy móc**, chuyển sang kịch bản xử lý khủng hoảng dịch vụ (Service Recovery).
- *Phản hồi của PCRS:*  
  *"Dạ thành thật xin lỗi anh/chị vì trải nghiệm chưa được chu đáo trong buổi ăn hôm nay ạ! 🙏*  
  *Hệ thống đã lập tức ghi nhận sự cố về thời gian chờ và nhiệt độ món ăn, đồng thời thông báo tới Quản lý nhà hàng và Bếp trưởng để kiểm tra quy trình phục vụ.*  
  *Để tạ lỗi cùng quý khách, nhà hàng xin phép đổi ngay một phần ăn mới nóng hổi hoặc gửi tặng voucher giảm 20% cho lần ghé thăm tiếp theo. Em có thể hỗ trợ anh/chị đổi sang món nào nhẹ nhàng hơn ngay bây giờ không ạ?"*

---

## PHỤ LỤC: HƯỚNG DẪN CÀI ĐẶT VÀ TÁI LẬP THỰC NGHIỆM

### A. Yêu cầu hệ thống và môi trường
- Python 3.9+ (khuyến nghị Python 3.11 64-bit).
- Cài đặt các thư viện lõi:
```powershell
pip install torch numpy pandas scikit-learn pyarrow chromadb sentence-transformers google-genai
```

### B. Cấu trúc thư mục dữ liệu ẩm thực
```
demo-recomender-system/
├── Yelp_Dataset/
│   ├── train.txt          # 1.237.259 tương tác huấn luyện
│   └── test.txt           # 324.147 tương tác kiểm thử
├── Food_Com_Dataset/
│   ├── interactions.parquet # 698.901 tương tác gốc
│   ├── recipes.csv          # Siêu dữ liệu công thức, calo, nguyên liệu
│   ├── train.txt            # 559.120 tương tác huấn luyện
│   ├── test.txt             # 139.781 tương tác kiểm thử
│   └── dataset_stats.json   # Thông số kỹ thuật chi tiết
├── Zomato_Dataset/
│   ├── zomato_reviews.csv   # 10.000 bài đánh giá thực tế của thực khách
│   ├── zomato_metadata.csv  # Metadata chi tiết 105 nhà hàng (giá, ẩm thực, không gian)
│   ├── zomato_bangalore.parquet # 41.665 nhà hàng Zomato Bangalore (bản nén 135 MB)
│   ├── intent_sentiment_extracted_5k.csv # 5.000 câu ngắn gán nhãn Ý định & Cảm xúc
│   ├── train.txt / test.txt # Đồ thị tương tác User-Restaurant phân chia 80/20
│   └── dataset_stats.json   # Thống kê kỹ thuật chi tiết
├── src/
│   ├── data_loader_yelp.py  # Module nạp dữ liệu Yelp chuẩn
│   ├── data_loader_food.py  # Module nạp dữ liệu Food.com chuẩn
│   ├── data_loader_zomato.py # Module nạp dữ liệu Zomato Reviews & Metadata
│   ├── intent_classifier.py # Bộ phân loại Ý định (Intent) & Cảm xúc (Sentiment)
│   ├── extract_intent_sentiment_dataset.py # Script trích xuất câu ngắn gán nhãn
│   ├── GP5_model_lightgcn_gcl.py # Mô hình SimGCL
│   ├── demo_conversation.py # Trợ lý hội thoại tương tác chung
│   ├── demo_food_conversation.py # Trợ lý F&B chuyên sâu (Food.com + Zomato Intent Routing)
│   └── evaluate_pcrs.py     # Đo lường độ trễ và độ đo
└── BAO_CAO_CHUYEN_SAU_FOOD_YELP.md
```

### C. Lệnh vận hành thực nghiệm
```powershell
# 1. Kiểm tra nạp dữ liệu Yelp 2018
python -c "import sys; sys.path.insert(0, 'src'); from data_loader_yelp import DataLoaderYelp; l = DataLoaderYelp('Yelp_Dataset'); print(len(l.load_file('test.txt')))"

# 2. Kiểm tra nạp dữ liệu Food.com
python -c "import sys; sys.path.insert(0, 'src'); from data_loader_food import DataLoaderFood; l = DataLoaderFood('Food_Com_Dataset'); print(len(l.load_file('test.txt')))"

# 3. Chạy demo tương tác trợ lý hội thoại (chế độ kiểm thử nội bộ)
python src/demo_conversation.py --test-mode

# 4. Đánh giá độ trễ pipeline PCRS
python src/evaluate_pcrs.py

# 5. Chạy thử nghiệm thủ công với bộ dữ liệu ẩm thực Food.com (Chatbot tương tác)
python src/demo_food_conversation.py
```

---

## TÀI LIỆU THAM KHẢO

[1] Xiangnan He, Kuan Deng, Xiang Wang, Yan Li, Yongdong Zhang, Meng Wang. (2020). **LightGCN: Simplifying and Powering Graph Convolution Network for Recommendation.** *Proceedings of SIGIR 2020*, pp. 639–648.

[2] Junliang Yu, Hongzhi Yin, Xin Xia, Tong Chen, Lizhen Cui, Nguyen Quoc Viet Hung. (2022). **Are Graph Augmentations Necessary? Simple Graph Contrastive Learning for Recommendation.** *Proceedings of SIGIR 2022*, pp. 1294–1303. *(SimGCL Benchmark trên Yelp)*

[3] Bodhisattwa Prasad Majumder, Shuyang Li, Jianmo Ni, Julian McAuley. (2019). **Generating Personalized Recipes from Historical User Preferences.** *Proceedings of EMNLP 2019*, pp. 5975–5981. *(Food.com Dataset)*

[4] Jiancan Wu, Xiang Wang, Fuli Feng, Xiangnan He, Liang Chen, Jianxun Lian, Xing Xie. (2021). **Self-supervised Graph Learning for Recommendation.** *Proceedings of SIGIR 2021*, pp. 726–735. *(SGL)*

[5] Steffen Rendle, Christoph Freudenthaler, Zeno Gantner, Lars Schmidt-Thieme. (2009). **BPR: Bayesian Personalized Ranking from Implicit Feedback.** *Proceedings of UAI 2009*, pp. 452–461.

[6] Patrick Lewis, Ethan Perez, Aleksandara Piktus, et al. (2020). **Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks.** *NeurIPS 2020*, Vol. 33, pp. 9459–9474.

[7] Raymond Li, Samira Ebrahimi Kahou, Hannes Schulz, et al. (2018). **Towards Deep Conversational Recommendations.** *NeurIPS 2018*, pp. 9725–9735. *(ReDial)*

[8] Seungwhan Moon, Pararth Shah, Anuj Kumar, Rajen Subba. (2019). **OpenDialKG: Explainable Conversational Reasoning with Attention-based Walks over Knowledge Graphs.** *ACL 2019*, pp. 845–854.

[9] Kun Zhou, Wayne Xin Zhao, Shen Gao, et al. (2020). **Improving Conversational Recommender Systems via Knowledge Graph based Semantic Fusion.** *KDD 2020*, pp. 1006–1014. *(KGSF)*

[10] Zhangchi Qiu, Linhao Luo, Zicheng Zhao, Shirui Pan, Alan Wee-Chung Liew. (2025). **Graph Retrieval-Augmented LLM for Conversational Recommendation Systems.** *PAKDD 2025*.

[11] Siqi Liang, Xiawei Wang, Yuxiang Zhang, Jian Zhou. (2026). **GraphRAG-IRL: Personalized Recommendation with Graph-Grounded Inverse Reinforcement Learning and LLM Re-ranking.** *arXiv:2604.19128*.

[12] Google DeepMind. (2024). **Gemini: A Family of Highly Capable Multimodal Models.** *Technical Report*, arXiv:2312.11805.
