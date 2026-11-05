"""Nội dung Chương 1 và Chương 2 (đến 2.6.2.4). Ví dụ số được tính bằng chính các hàm trong pcrs/."""
from __future__ import annotations

import math

import torch

from pcrs.models import info_nce, normalized_adjacency
from pcrs.train import rec_loss

NOTATION = [
    ["$U, I$", "Tập user và tập Item; $|U| = M$, $|I| = N$"],
    ["$R ∈ \\{0,1\\}^{M×N}$", "Ma trận tương tác; $R_{ui} = 1$ khi user $u$ đã tương tác dương với Item $i$"],
    ["$G = (U ∪ I, E)$", "Đồ thị hai phía user-Item; $E$ là tập cạnh, $|E|$ là số cạnh"],
    ["$A, D, \\hat{A}$", "Ma trận kề, ma trận bậc, ma trận kề chuẩn hóa đối xứng"],
    ["$E^{(l)}$", "Ma trận biểu diễn tại tầng $l$, kích thước $(M+N)×d$; $E^{(0)}$ là tham số học"],
    ["$e_{v}^{(l)}$", "Biểu diễn của đỉnh $v$ tại tầng $l$ (một hàng của $E^{(l)}$)"],
    ["$z_{u}, z_{i}$", "Biểu diễn cuối của user $u$ và Item $i$; $Z$ là ma trận gộp"],
    ["$s(u,i)$", "Điểm phù hợp của Item $i$ với user $u$"],
    ["$L, d, B$", "Số tầng lan truyền, số chiều biểu diễn, kích thước batch"],
    ["$Δ, ε$", "Vector nhiễu và độ lớn nhiễu của SimGCL"],
    ["$τ, λ, β$", "Nhiệt độ InfoNCE, trọng số tương phản, hệ số điều chuẩn"],
    ["$M_{n}$", "Số mẫu âm cho mỗi cặp dương trong $L_{CE}$"],
    ["$q_{t}, r_{t}$", "Câu hỏi của người dùng và phản hồi của hệ thống tại lượt $t$"],
    ["$H_{t}$", "Lịch sử hội thoại đến hết lượt $t$"],
    ["$D, C_{t}$", "Kho đoạn hội thoại đã có; các đoạn được truy xuất cho lượt $t$"],
    ["$I_{t}, L_{t}$", "Danh sách Top-N từ GNN+GCL; danh sách Item trong phản hồi cuối"],
    ["$v_{q}, v_{d}$", "Vector ngữ nghĩa của truy vấn và của đoạn hội thoại"],
    ["$K$", "Độ dài danh sách khi đánh giá (Precision@K, Recall@K...)"],
]


def chapter1(r, fig_dir) -> None:
    r.h("CHƯƠNG 1. XÁC ĐỊNH YÊU CẦU CỦA TRỢ LÝ HỘI THOẠI AI TRONG QUẢN LÝ NHÀ HÀNG", 1)
    r.h("1.1. Bối cảnh và nhu cầu thực tế của ngành nhà hàng")
    r.p("Trong dịch vụ nhà hàng, câu hỏi của khách thường không đơn giản như một từ khóa. Một khách có thể hỏi món cho bữa tối, nói thêm không ăn cay, rồi đổi ý ở lượt sau. Khách cũng có thể hỏi còn bàn cho bốn người không. Nhân viên giỏi xử lý được vì họ nhớ khách đã nói gì và biết khách quen hay gọi món nào. Đề tài muốn đưa hai khả năng này vào một trợ lý hội thoại.")
    r.p("Xu hướng dùng AI trong dịch vụ khách hàng ngành nhà hàng đã rõ, dù các số liệu công khai chủ yếu do doanh nghiệp công nghệ khảo sát nên cần đọc thận trọng. Khảo sát của PAR Technology năm 2026 trên 1.000 người tiêu dùng Mỹ cho thấy tỷ lệ tin tưởng AI đề xuất ưu đãi cá nhân hóa theo lịch sử ăn uống đã tăng từ 33% lên trung bình 45% sau một năm [14]. Khảo sát của HungerRush năm 2025 ghi nhận 52% thực khách đã dùng công cụ AI như chatbot hoặc gợi ý thông minh khi gọi món, và 87% vẫn muốn gặp được nhân viên khi cần [15]. Các số này chỉ nói lên nhu cầu ở thị trường Mỹ, chưa phải kết quả tại Việt Nam.")
    r.p("Từ đó, trợ lý cần đáp ứng ba nhu cầu:")
    r.b(["**Cá nhân hóa gợi ý món ăn:** mỗi khách nhận danh sách khác nhau, dựa trên lịch sử của chính họ và của những khách có sở thích giống họ.",
         "**Hỗ trợ hội thoại nhiều lượt:** hiểu câu hỏi trong ngữ cảnh, ví dụ \"món đó có cay không\" thì phải biết \"món đó\" là món nào.",
         "**Hỗ trợ quản lý đặt bàn:** nhận yêu cầu đặt bàn bằng ngôn ngữ tự nhiên rồi chuyển cho hệ thống nghiệp vụ. Phần này thuộc giai đoạn tích hợp hệ thống, không nằm trong thực nghiệm của báo cáo này."])

    r.h("1.2. Mô tả bài toán trợ lý hội thoại cá nhân hóa")
    r.p("Bài toán được phát biểu tổng quát với thuật ngữ **Item**. Item có thể là món ăn, bộ phim hay bài hát. Nhờ vậy phương pháp không phụ thuộc vào một loại dữ liệu. Cách phát biểu tham khảo G-CRS [1] và GraphRAG-IRL [2], nhưng điều chỉnh theo hướng của đề tài. Hình 1.1 tóm tắt đầu vào, quá trình xử lý và đầu ra.", keep=True)
    r.fig(fig_dir / "hinh_1_1_ipo.png", "Đầu vào, quá trình xử lý và đầu ra của bài toán")
    r.p("**Đầu vào.** Tại lượt $t$, hệ thống nhận:", keep=True)
    r.eq("x_{t} = (u, q_{t}, H_{t-1}, G, D)")
    r.p("trong đó $u$ là người dùng, $q_{t}$ là câu hỏi mới nhất, $H_{t-1} = [q_{1}, r_{1}, ..., q_{t-1}, r_{t-1}]$ là lịch sử hội thoại, $G$ là đồ thị tương tác user-Item và $D$ là kho các đoạn hội thoại đã có.")
    r.p("**Quá trình xử lý.** Hai nhánh chạy song song. Nhánh ngữ cảnh tìm các đoạn hội thoại liên quan. Nhánh gợi ý chấm điểm mọi Item chưa thấy và lấy $N_{top}$ Item cao nhất:", keep=True)
    r.eq("C_{t} = \\text{Retrieve}(q_{t}, H_{t-1}; D)")
    r.eq("I_{t} = \\text{Top-N}\\{ s(u, i) : i ∈ I, i ∉ I_{u}^{+} \\}")
    r.p("với $I_{u}^{+}$ là các Item $u$ đã tương tác. Cuối cùng prompt $P_{t}$ gộp hai kết quả và LLM sinh phản hồi:", keep=True)
    r.eq("P_{t} = \\text{Prompt}(H_{t-1}, C_{t}, I_{t}, q_{t}),    (r_{t}, L_{t}) = \\text{LLM}(P_{t})")
    r.p("**Đầu ra.** $y_{t} = (r_{t}, L_{t})$, gồm câu trả lời tự nhiên $r_{t}$ và danh sách Item $L_{t}$ được nhắc đến trong câu trả lời.")
    r.p("Trong phương pháp này, ta cần học hàm điểm $s(u, i)$ để Item người dùng thực sự thích được xếp trên Item còn lại, đồng thời tạo $r_{t}$ gần với câu trả lời của người tư vấn thật.")
    r.p("Bảng 1.1 là ký hiệu dùng thống nhất trong toàn báo cáo.", keep=True)
    r.table(["Ký hiệu", "Ý nghĩa"], NOTATION, "Bảng ký hiệu", widths=[4.2, 11.8])

    r.h("1.3. Các hướng tiếp cận đã có")
    r.p("**Trên thế giới.** Hệ gợi ý hội thoại (Conversational Recommender System, CRS) đã phát triển qua nhiều bước:")
    r.b(["**ReDial** [3]: công bố bộ dữ liệu hơn 10.000 hội thoại gợi ý phim. Mô hình gồm một mô-đun ngôn ngữ và một mô-đun gợi ý.",
         "**OpenDialKG** [4]: đưa đồ thị tri thức vào hội thoại, chọn thực thể tiếp theo bằng cách đi trên đồ thị.",
         "**KBRD, KGSF** [5, 6]: dùng đồ thị tri thức để hiểu các thực thể và từ vựng trong hội thoại, từ đó gợi ý tốt hơn.",
         "**G-CRS** [1]: không huấn luyện thêm LLM. Hệ thống dựng đồ thị hội thoại-thực thể, tìm đồng thời hội thoại tương tự và Item ứng viên, rồi để LLM xếp hạng lại. Thực nghiệm trên ReDial và INSPIRED, đo bằng HR@K và MRR@K.",
         "**GraphRAG-IRL** [2]: xây đồ thị tri thức không đồng nhất, học hàm thưởng bằng học tăng cường ngược rồi dùng LLM xếp hạng lại. Hàm mất mát là softmax trên tập ứng viên. Thực nghiệm trên MovieLens và KuaiRand."])
    r.p("**Tại Việt Nam.** Các tìm kiếm của nhóm (tháng 11/2026) cho thấy các giải pháp chatbot RAG tư vấn thực đơn đã được doanh nghiệp giới thiệu, nhưng các con số hiệu quả đều do bên bán công bố. Ở mức học thuật, nhóm tìm được một số khóa luận về website nhà hàng có gợi ý món ăn và chatbot, như các khóa luận tại Trường Đại học Công nghệ Thông tin và Truyền thông Việt - Hàn [16]. Nhóm chưa tìm thấy bài báo nào kết hợp GNN, học tương phản và RAG cho nhà hàng, nhưng tìm kiếm này chưa đủ để khẳng định là không có.")
    r.p("**Hạn chế của các phương pháp đã có:**", keep=True)
    r.b(["Chatbot theo luật hoặc từ khóa chỉ đúng khi câu hỏi nằm trong kịch bản, không hiểu được ngữ cảnh nhiều lượt.",
         "LLM dùng riêng không biết lịch sử của người dùng và có thể nhắc đến Item không có trong danh mục.",
         "RAG thuần tìm theo độ giống nội dung nên không cá nhân hóa theo hành vi.",
         "Lọc cộng tác và GNN không có giao diện ngôn ngữ tự nhiên, và kém hiệu quả với Item ít tương tác."])

    r.h("1.4. Mục tiêu, phạm vi và hướng tiếp cận của đề tài")
    r.p("**Mục tiêu:** xây dựng mô hình lai GNN+GCL+RAG cho trợ lý hội thoại nhà hàng, gồm nhánh học biểu diễn từ đồ thị tương tác và nhánh truy xuất ngữ cảnh hội thoại, rồi kiểm chứng bằng số liệu thực nghiệm chạy thật.")
    r.p("**Phạm vi:** gợi ý món ăn, hội thoại tư vấn; hỗ trợ đặt bàn sẽ được tích hợp ở giai đoạn sau cùng phần mềm quản lý nhà hàng. Báo cáo này chỉ trình bày phần AI, chia thành hai thực nghiệm:")
    r.b(["**Gợi ý** trên Food.com: Item là công thức món ăn, có tương tác đánh giá thật nhưng không có hội thoại.",
         "**Hội thoại** trên ReDial: Item là **phim**, hội thoại tiếng Anh. Bộ này không phải dữ liệu nhà hàng. Nó được dùng vì là chuẩn công khai cho hội thoại gợi ý, và phương pháp được phát biểu với Item tổng quát."])
    r.p("**Hướng tiếp cận:** GNN (LightGCN) lan truyền thông tin trên đồ thị để khai thác tín hiệu cộng tác. GCL (SimGCL) thêm một mục tiêu học để biểu diễn phân bố đều hơn. RAG cung cấp ngữ cảnh hội thoại liên quan. Prompt có cấu trúc gộp các kết quả và LLM sinh phản hồi.")


def lightgcn_example():
    u = torch.tensor([0, 0, 1, 1])
    i = torch.tensor([0, 1, 1, 2])
    a = normalized_adjacency(u, i, 2, 3)
    e0 = torch.tensor([[0.5, 0.1], [0.2, 0.4], [0.3, 0.2], [0.4, 0.3], [0.1, 0.5]])
    e1 = a @ e0
    e2 = a @ e1
    z = (e0 + e1 + e2) / 3
    return e0, e1, e2, z


def v(t, nd=3):
    return "(" + "; ".join(f"{float(x):.{nd}f}".replace(".", ",") for x in t) + ")"


def dot(x):
    return f"{x:,}".replace(",", ".")


def n(x, nd=3):
    return f"{float(x):.{nd}f}".replace(".", ",")


def chapter2_method(r, fig_dir, ds_food, ds_redial, cfg) -> None:
    r.h("CHƯƠNG 2. ĐỀ XUẤT MÔ HÌNH LAI GNN – GCL – RAG CHO TRỢ LÝ HỘI THOẠI AI NHÀ HÀNG", 1)
    r.h("2.1. Mô hình kiến trúc tổng quát")
    r.p("Mô hình lai kết hợp hai loại tri thức. Biểu diễn quan hệ (GNN+GCL) cho biết người dùng này có thể thích Item nào, dựa trên hành vi. Ngữ cảnh hội thoại (RAG) cho biết lúc này họ đang hỏi gì và người tư vấn thường trả lời ra sao. Mục tiêu là vừa gợi ý chính xác hơn, vừa trả lời tự nhiên. Hình 2.1 là kiến trúc tổng quát.", keep=True)
    r.fig(fig_dir / "hinh_2_1_kien_truc.png", "Kiến trúc tổng quát của mô hình lai GNN+GCL+RAG")
    r.p("Quy trình gồm hai pha. **Pha ngoại tuyến** chỉ chạy một lần hoặc định kỳ: tiền xử lý dữ liệu (mục 2.2), xây đồ thị (mục 2.3), huấn luyện GNN+GCL để có biểu diễn (mục 2.4), và mã hóa kho hội thoại vào cơ sở dữ liệu vector (mục 2.5). **Pha trực tuyến** chạy ở mỗi lượt: nhánh RAG truy xuất ngữ cảnh $C_{t}$, nhánh gợi ý lấy Top-N $I_{t}$, prompt gộp hai kết quả, LLM sinh phản hồi. Hai nhánh không dùng chung tham số; chúng chỉ gặp nhau ở prompt.")

    r.h("2.2. Tiền xử lý và trích xuất đặc trưng")
    r.p("**Input:** bộ tương tác $(u, i, r)$ với $r$ là điểm đánh giá, và các tin nhắn hội thoại thô. **Output:** đồ thị train cùng tập val/test, và các đoạn hội thoại kèm vector ngữ nghĩa. Hình 2.2 thể hiện hai luồng xử lý.", keep=True)
    r.fig(fig_dir / "hinh_2_2_tien_xu_ly.png", "Hai luồng tiền xử lý dữ liệu")
    r.p("**Tích hợp dữ liệu định lượng.** Đánh giá từ 4 sao được coi là tương tác dương, các cạnh còn lại bị bỏ:", keep=True)
    r.eq("R_{ui} = 1  \\text{ nếu }  r_{ui} ≥ 4,   \\text{ngược lại }  R_{ui} = 0")
    r.p("Về tần suất, dữ liệu Food.com không có cặp (user, Item) trùng lặp nên mỗi cặp chỉ xuất hiện một lần. Do đó cạnh là nhị phân, không cần trọng số tần suất.")
    r.p(f"**Lọc k-core.** Lặp lại việc bỏ user và Item có ít hơn $k$ cạnh cho đến khi không còn gì để bỏ. Sau khi bỏ một Item, bậc của các user nối với nó giảm, nên phải lặp. Với $k$ = {ds_food['k_core']}, quá trình lặp {ds_food['kcore_rounds']} vòng. Bước này giảm độ thưa, đổi lại mất bớt Item hiếm; kết quả vì vậy không đại diện cho toàn bộ danh mục gốc.")
    r.p("**Chuẩn hóa hội thoại.** Tin nhắn ReDial viết tên phim dạng mã, ví dụ @111776. Mã được thay bằng tên thật, và các tin liên tiếp của cùng một người được gộp thành một lượt. Tiếp theo, hội thoại được cắt thành các đoạn trượt 4 lượt, bước trượt 2, để một đoạn không tách rời câu hỏi và câu trả lời.")
    r.p("**Trích xuất thực thể.** Trong phạm vi demo, thực thể duy nhất được trích là Item, lấy trực tiếp từ các mã @id, sau đó chuẩn hóa tên (bỏ năm và dấu câu) để gộp các mã trùng nhau, như \"American Pie (1999)\" và \"American Pie\". Việc trích khẩu vị, dịp ăn uống và thời gian từ câu hỏi tiếng Việt chưa được cài đặt và chưa đánh giá.")
    r.p("**Sinh embedding ngữ nghĩa.** Mỗi đoạn $d$ được mã hóa bằng mô hình SBERT all-MiniLM-L6-v2 [7], rồi chuẩn hóa độ dài về 1:", keep=True)
    r.eq("v_{d} = \\frac{\\text{SBERT}(d)}{‖\\text{SBERT}(d)‖_{2}} ∈ R^{384}")
    r.p("Khi đó tích vô hướng hai vector chính là cosine. __Ví dụ:__ vector (3; 4) có độ dài 5, sau chuẩn hóa thành (0,6; 0,8), và cosine với (1; 0) là 0,6.")

    r.h("2.3. Xây dựng đồ thị quan hệ")
    r.p("**Input:** các cạnh train. **Output:** ma trận $\\hat{A}$ lưu thưa trên GPU. Hình 2.3 minh họa đồ thị nhỏ gồm 2 user và 3 Item, sẽ dùng làm ví dụ số cho các mục sau.", keep=True)
    r.fig(fig_dir / "hinh_2_3_do_thi.png", "Đồ thị hai phía và ma trận kề chuẩn hóa")
    r.p("**Đỉnh và cạnh.** Đồ thị có hai loại đỉnh, user và Item. Cạnh nối $u$ với $i$ khi $R_{ui} = 1$ trong tập train. Không có cạnh giữa hai user hoặc giữa hai Item, nên ma trận kề có dạng khối:", keep=True)
    r.eq("A = [ 0, R ; R^{T}, 0 ] ∈ R^{(M+N)×(M+N)}")
    r.p("**Trọng số cạnh.** Trọng số được chuẩn hóa theo bậc hai đầu cạnh, để đỉnh có nhiều cạnh không lấn át khi truyền tin:", keep=True)
    r.eq("\\hat{A} = D^{-1/2} A D^{-1/2},    \\hat{A}_{ui} = \\frac{1}{\\sqrt{d(u) d(i)}}")
    r.p("với $d(v)$ là số cạnh của đỉnh $v$. __Ví dụ:__ trong Hình 2.3, $d(u_{1}) = 2$, $d(i_{1}) = 1$, $d(i_{2}) = 2$. Do đó $\\hat{A}(u_{1}, i_{1}) = 1/\\sqrt{2} ≈ 0,707$ và $\\hat{A}(u_{1}, i_{2}) = 1/\\sqrt{4} = 0,5$. Item $i_{2}$ được hai user chọn nên mỗi cạnh của nó có trọng số nhỏ hơn.")
    r.p(f"**Vì sao chưa có nút thuộc tính.** Khung đề xuất có nút thuộc tính Item và cạnh theo độ tương đồng. Báo cáo này chỉ dùng đồ thị user-Item vì file recipes.csv hiện có bị lỗi: chỉ có {dot(ds_food['recipes_csv_unique_ids'])} mã công thức khác nhau trong {dot(ds_food['recipes_csv_rows'])} dòng, và chỉ {ds_food['items_found_in_recipes_csv']} trong {dot(ds_food['n_items'])} Item sau lọc có thông tin. Thêm thuộc tính là hướng phát triển khi có dữ liệu đầy đủ.")
    r.p("**Biểu diễn đồ thị.** Với đồ thị lớn, ma trận đặc không dùng được, nên $\\hat{A}$ lưu dạng thưa CSR bằng PyTorch thay vì dùng DGL hay NetworkX. Ma trận chỉ tính một lần trước khi huấn luyện. Nhóm đã đo: trên dữ liệu này, CSR nhanh hơn COO gần 2 lần khi nhân với ma trận đặc (tests/bench_sparse.py).")

    r.h("2.4. Thiết kế mô hình GNN+GCL")
    r.h("2.4.1. Lan truyền trên đồ thị: LightGCN", 3)
    r.p("**Input:** $E^{(0)}$ và $\\hat{A}$. **Process:** lan truyền qua $L$ tầng rồi gộp. **Output:** $Z$ và điểm $s(u, i)$. Hình 2.4 cho thấy vì sao cần nhiều tầng, còn Hình 2.5 là kiến trúc xếp chồng.", keep=True)
    r.fig(fig_dir / "hinh_2_4_tin_hieu.png", "Tín hiệu cộng tác đi qua nhiều bước", 15)
    r.p("Sau 3 tầng, thông tin của $i_{2}$ tới được $u_{1}$ dù hai đỉnh không nối trực tiếp. Đây là ý nghĩa của lọc cộng tác: user có chung Item thì Item còn lại của người này là gợi ý tốt cho người kia.", keep=True)
    r.fig(fig_dir / "hinh_2_5_lightgcn.png", "LightGCN nhiều tầng xếp chồng")
    r.p("LightGCN [8] bỏ ma trận trọng số và hàm kích hoạt của GCN, vì đỉnh user và Item không có đặc trưng đầu vào để biến đổi. Mỗi tầng chỉ còn phép lấy tổng có trọng số các láng giềng, dạng ma trận và dạng từng đỉnh là:", keep=True)
    r.eq("E^{(l)} = \\hat{A} E^{(l-1)},    e_{u}^{(l)} = \\sum_{i∈N(u)} \\frac{1}{\\sqrt{d(u) d(i)}} e_{i}^{(l-1)}")
    r.p("**Readout.** Biểu diễn cuối là trung bình các tầng, dự đoán bằng tích vô hướng:", keep=True)
    r.eq("Z = \\frac{1}{L+1} \\sum_{l=0}^{L} E^{(l)},    s(u, i) = z_{u}^{T} z_{i}")
    r.p("Khung đề xuất có lớp kết nối đầy đủ, nhưng LightGCN không dùng: tích vô hướng đã đủ để xếp hạng và thêm tham số dễ gây quá khớp [8].")
    e0, e1, e2, z = lightgcn_example()
    score_new, score_old = z[0] @ z[4], z[0] @ z[3]
    r.p(f"__Ví dụ số__ ($d$ = 2, $L$ = 2, đồ thị Hình 2.3). Cho $e_{{u1}}^{{(0)}}$ = {v(e0[0],1)}, $e_{{u2}}^{{(0)}}$ = {v(e0[1],1)}, $e_{{i1}}^{{(0)}}$ = {v(e0[2],1)}, $e_{{i2}}^{{(0)}}$ = {v(e0[3],1)}, $e_{{i3}}^{{(0)}}$ = {v(e0[4],1)}.")
    r.b([f"Tầng 1: $e_{{u1}}^{{(1)}}$ = 0,707·$e_{{i1}}^{{(0)}}$ + 0,5·$e_{{i2}}^{{(0)}}$ = {v(e1[0])}; $e_{{u2}}^{{(1)}}$ = 0,5·$e_{{i2}}^{{(0)}}$ + 0,707·$e_{{i3}}^{{(0)}}$ = {v(e1[1])}; $e_{{i3}}^{{(1)}}$ = 0,707·$e_{{u2}}^{{(0)}}$ = {v(e1[4])}.",
         f"Tầng 2: $e_{{u1}}^{{(2)}}$ = {v(e2[0])}; $e_{{i3}}^{{(2)}}$ = 0,707·$e_{{u2}}^{{(1)}}$ = {v(e2[4])}.",
         f"Readout: $z_{{u1}}$ = {v(z[0])}; $z_{{i3}}$ = {v(z[4])}; do đó $s(u_{{1}}, i_{{3}})$ = {n(score_new)}."])
    r.p("Trong ví dụ này $u_{1}$ chưa có cạnh với $i_{3}$, nhưng ở tầng 2 biểu diễn của $i_{3}$ đã chứa thông tin từ $u_{2}$, người có chung Item $i_{2}$ với $u_{1}$.")

    r.h("2.4.2. Học tương phản: SimGCL", 3)
    r.p("**Vì sao cần.** Mất mát xếp hạng chỉ dùng các cặp có tương tác, nên Item ít tương tác nhận ít cập nhật. Học tương phản trên đồ thị (GCL) thêm một mục tiêu: hai phiên bản của cùng một đỉnh thì gần nhau, các đỉnh khác nhau thì xa nhau. Mục tiêu này làm biểu diễn trải đều hơn trên mặt cầu đơn vị [9].")
    r.p("**Input:** $E^{(0)}$, $\\hat{A}$, batch, $ε$, $τ$, $λ$. **Process:** tạo 2 góc nhìn bằng nhiễu ở từng tầng và tính InfoNCE. **Output:** $L_{CL}$. Hình 2.6 thể hiện toàn bộ luồng.", keep=True)
    r.fig(fig_dir / "hinh_2_6_simgcl.png", "SimGCL: hai góc nhìn tạo bằng nhiễu và hàm mất mát")
    r.p("SGL [10] tạo góc nhìn bằng cách xóa cạnh ngẫu nhiên nên phải dựng và chuẩn hóa đồ thị mới ở mỗi epoch. SimGCL [9] nhận xét rằng bản thân cấu trúc đồ thị không phải là yếu tố quyết định, nên thêm nhiễu trực tiếp vào biểu diễn ở mỗi tầng:", keep=True)
    r.eq("E'^{(l)} = \\hat{A} E'^{(l-1)} + Δ'^{(l)},    l = 1, ..., L")
    r.p("Với mỗi đỉnh có biểu diễn $e$ ở tầng đó, nhiễu được tính như sau, trong đó $⊙$ là nhân theo từng phần tử:", keep=True)
    r.eq("Δ = ε · \\frac{ρ}{‖ρ‖_{2}} ⊙ \\text{sign}(e),    ρ ~ U(0, 1)^{d}")
    r.p("Công thức đảm bảo hai tính chất: $‖Δ‖_{2} = ε$ nên độ lớn nhiễu được kiểm soát, và $Δ$ cùng dấu với $e$ ở từng chiều nên biểu diễn chỉ lệch một góc nhỏ, không đổi góc phần tư. Hai góc nhìn dùng nhiễu rút độc lập. Khác với LightGCN, SimGCL bỏ tầng 0 khi gộp, nên $Z' = \\frac{1}{L} \\sum_{l=1}^{L} E'^{(l)}$ và nhánh gợi ý cũng lấy trung bình các tầng 1 đến $L$.")
    e = (0.6, -0.8)
    rho = (0.3, 0.7)
    nr = math.hypot(*rho)
    d = (0.1 * rho[0] / nr, -0.1 * rho[1] / nr)
    r.p(f"__Ví dụ số__ ($d$ = 2, $ε$ = 0,1). Cho $e$ = (0,6; -0,8) và $ρ$ = (0,3; 0,7). Khi đó $‖ρ‖_{{2}}$ = {n(nr)}; $ρ/‖ρ‖_{{2}}$ = {v((rho[0]/nr, rho[1]/nr))}; $\\text{{sign}}(e)$ = (1; -1); $Δ$ = {v(d)}; $e'$ = {v((e[0]+d[0], e[1]+d[1]))}. Kiểm tra: $‖Δ‖_{{2}}$ = 0,100 và $Δ$ cùng dấu với $e$ ở cả hai chiều.")
    r.p("**InfoNCE theo batch.** Với mỗi đỉnh $v$ trong batch, cặp dương là hai góc nhìn của chính nó, cặp âm là góc nhìn của các đỉnh khác trong batch. Cách này tốn $O(B^{2}d)$ thay vì $O((M+N)^{2}d)$ nếu tính trên toàn đồ thị:", keep=True)
    r.eq("L_{CL}^{U} = \\frac{1}{|B_{U}|} \\sum_{v∈B_{U}} -\\text{log} \\frac{\\text{exp}(\\text{sim}(z'_{v}, z''_{v}) / τ)}{\\sum_{w∈B_{U}} \\text{exp}(\\text{sim}(z'_{v}, z''_{w}) / τ)}")
    r.p("với $B_{U}$ là các user khác nhau trong batch và $\\text{sim}$ là cosine. Tính tương tự cho Item, $L_{CL} = L_{CL}^{U} + L_{CL}^{I}$.")
    tau = 0.2
    a1, a2 = math.exp(0.95 / tau), math.exp(0.30 / tau)
    loss_good = -math.log(a1 / (a1 + a2))
    zc = torch.ones(2, 2)
    r.p(f"__Ví dụ số__ ($τ$ = 0,2, batch có 2 đỉnh). Giả sử sim của cặp dương là 0,95 và cặp âm là 0,30. Khi đó exp(0,95/0,2) = {n(a1,2)}; exp(0,30/0,2) = {n(a2,2)}; mất mát của đỉnh này là -ln({n(a1,2)} / ({n(a1,2)} + {n(a2,2)})) = {n(loss_good,4)}. Nếu biểu diễn sụp đổ, mọi đỉnh trùng nhau, sim đều bằng nhau và mất mát là ln 2 = {n(float(info_nce(zc, zc, tau)),4)}. Mất mát lớn hơn sẽ đẩy các đỉnh ra xa nhau.")

    r.h("2.4.3. Hàm mất mát", 3)
    r.p("**Mất mát gợi ý.** Với cặp dương $(u, i)$ và $M_{n}$ Item $j$ lấy mẫu từ các Item $u$ chưa tương tác, cross-entropy coi việc tìm đúng $i$ là bài toán phân loại $M_{n}+1$ lớp:", keep=True)
    eq_ce = r.eq("L_{CE} = -\\text{log} \\frac{\\text{exp}(s(u, i))}{\\text{exp}(s(u, i)) + \\sum_{j} \\text{exp}(s(u, j))}")
    r.p(f"Khi $M_{{n}}$ = 1, biến đổi đại số cho thấy {eq_ce} đúng bằng mất mát BPR [11]:", keep=True)
    r.eq("-\\text{log} \\frac{e^{a}}{e^{a} + e^{b}} = -\\text{log} \\frac{1}{1 + e^{-(a-b)}} = -\\text{log} σ(a - b)")
    r.p("Vì vậy BPR dùng trong các bài báo gốc của LightGCN, SGL, SimGCL là trường hợp riêng của cross-entropy. Báo cáo chạy các mô hình cơ sở với $M_{n}$ = 1 để đúng bài báo gốc, và mô hình đề xuất GNN+GCL (CE) với $M_{n}$ > 1 theo định hướng contrastive loss + cross-entropy.")
    pos, n1, n2 = torch.tensor([3.5]), torch.tensor([[1.2]]), torch.tensor([[1.2, 3.0]])
    r.p(f"__Ví dụ số.__ Cho $s(u, i)$ = 3,5. Với một mẫu âm có điểm 1,2: $L_{{CE}}$ = -log σ(2,3) = {n(float(rec_loss(pos, n1)),4)}. Nếu thêm mẫu âm có điểm 3,0 (gần với điểm dương): $L_{{CE}}$ = {n(float(rec_loss(pos, n2)),4)}. Mẫu âm khó làm mất mát tăng mạnh, nên nhiều mẫu âm cho tín hiệu cập nhật tốt hơn nhưng tốn thêm tính toán.")
    r.p("**Mất mát tổng.** Tham số học duy nhất là $E^{(0)}$, nên điều chuẩn chỉ tính trên các hàng của $E^{(0)}$ có trong batch:", keep=True)
    r.eq("L = L_{CE} + λ L_{CL} + β L_{reg},    L_{reg} = \\frac{1}{2B} ‖E^{(0)}_{batch}‖_{F}^{2}")
    r.p("Hình 2.7 mô tả một vòng huấn luyện. Ma trận $\\hat{A}$ và tương tác nằm sẵn trên GPU, lấy mẫu âm bằng tensor, nên không có vòng lặp Python theo từng mẫu.", keep=True)
    r.fig(fig_dir / "hinh_2_7_huan_luyen.png", "Một vòng huấn luyện theo batch trên GPU")
    rows = [
        ["Số chiều", "$d$", cfg["dim"], "Theo các bài báo gốc"],
        ["Số tầng", "$L$", cfg["n_layers"], "Theo các bài báo gốc"],
        ["Kích thước batch", "$B$", cfg["batch_size"], "Theo các bài báo gốc"],
        ["Tốc độ học, thuật toán", "$η$", "0,001; Adam", "Theo các bài báo gốc"],
        ["Hệ số điều chuẩn", "$β$", str(cfg["reg"]).replace(".", ","), "Giữ theo bài báo gốc"],
        ["Trọng số tương phản", "$λ$", str(cfg["cl_weight"]).replace(".", ","), "Dò trên tập val"],
        ["Độ lớn nhiễu", "$ε$", str(cfg["eps"]).replace(".", ","), "Dò trên tập val"],
        ["Nhiệt độ", "$τ$", str(cfg["tau"]).replace(".", ","), "Theo bài báo gốc"],
        ["Số mẫu âm", "$M_{n}$", cfg["negatives"], "Dò trên tập val"],
        ["Dừng sớm", "", f"{cfg['patience']} lần đánh giá, mỗi {cfg['eval_every']} epoch", "Theo Recall@20 trên val"],
    ]
    r.table(["Tham số", "Ký hiệu", "Giá trị của GNN+GCL (CE)", "Cách chọn"], rows, "Siêu tham số của mô hình đề xuất", widths=[4.6, 1.6, 4.8, 5])

    r.h("2.5. Tích hợp RAG cho hội thoại")
    r.p("**Input:** $q_{t}$, $H_{t-1}$, kho $D$, biểu diễn Item. **Process:** truy xuất, đa dạng hóa, gợi ý, ghép prompt, sinh phản hồi. **Output:** $(r_{t}, L_{t})$. Hình 2.8 là toàn bộ luồng.", keep=True)
    r.fig(fig_dir / "hinh_2_8_rag.png", "Luồng RAG và sinh phản hồi")
    r.p("**Truy xuất.** Truy vấn gồm 3 lượt gần nhất để giữ ngữ cảnh của các câu như \"phim đó thì sao\". Truy vấn được mã hóa thành $v_{q}$ rồi tìm trong ChromaDB (chỉ mục HNSW [12]) $m$ = 20 đoạn có cosine cao nhất, các vector đã chuẩn hóa độ dài theo (2.2).")
    r.p("**Đa dạng hóa MMR.** Nếu chỉ lấy theo cosine, các đoạn đầu thường gần giống nhau. MMR [13] chọn lần lượt đoạn cân bằng giữa độ liên quan và độ khác so với các đoạn đã chọn $S$:", keep=True)
    r.eq("d^{*} = \\text{arg max}_{d∉S} [ λ_{m} \\text{sim}(v_{q}, v_{d}) - (1 - λ_{m}) \\text{max}_{d'∈S} \\text{sim}(v_{d}, v_{d'}) ]")
    r.p(f"__Ví dụ số__ ($λ_{{m}}$ = 0,7). Đã chọn $d_{{1}}$. Ứng viên $d_{{2}}$ có độ liên quan 0,90 nhưng giống $d_{{1}}$ tới 0,95, được {n(0.7*0.9-0.3*0.95)}. Ứng viên $d_{{3}}$ có độ liên quan 0,70 và giống $d_{{1}}$ 0,30, được {n(0.7*0.7-0.3*0.3)}. MMR chọn $d_{{3}}$ dù độ liên quan thấp hơn.")
    r.p("**Gợi ý khi người dùng là người mới.** Trên ReDial, người dùng ở tập test không có trong dữ liệu train, nên không có sẵn $z_{u}$. Biểu diễn được suy ra từ các Item đã nhắc trong ngữ cảnh $I_{ctx}$, sau đó chấm điểm như thường và loại các Item đã nhắc:", keep=True)
    r.eq("q_{u} = \\frac{1}{|I_{ctx}|} \\sum_{i∈I_{ctx}} z_{i},    s(i) = q_{u}^{T} z_{i}")
    r.p("Khi chưa nhắc Item nào thì không có tín hiệu cá nhân, hệ thống dùng độ phổ biến. Cách suy từ thực thể đã nhắc gần với việc dùng thực thể làm điểm xuất phát trong G-CRS [1].")
    r.p("**Prompt có cấu trúc.** Theo định hướng, prompt phải có hội thoại liên quan, Top-N Item và câu hỏi hiện tại; nhóm thêm chỉ thị và hội thoại đang diễn ra thành 5 khối:", keep=True)
    r.table(["Khối", "Nội dung", "Nguồn"], [
        ["1", "Chỉ thị vai trò và định dạng trả lời (REPLY, MOVIES)", "Cố định"],
        ["2", "Hội thoại hiện tại, tối đa 8 lượt gần nhất", "$H_{t-1}$"],
        ["3", "3 đoạn hội thoại liên quan nhất", "$C_{t}$, RAG + MMR"],
        ["4", "Danh sách 10 Item cá nhân hóa", "$I_{t}$, GNN+GCL"],
        ["5", "Câu hỏi mới nhất của người dùng", "$q_{t}$"],
    ], "Cấu trúc prompt", widths=[1.5, 10, 4.5])
    r.p("**Sinh phản hồi.** LLM (Gemini) trả về câu trả lời và danh sách Item, được tách để đo riêng. Prompt có yêu cầu ưu tiên Item trong danh sách, nhưng hệ thống **không** có bước kiểm tra sau sinh, nên LLM vẫn có thể nhắc đến Item ngoài danh sách. Tỷ lệ này được đo ở mục 2.6.2.5.")

    r.h("2.6. Kiểm thử phương pháp đề xuất")
    r.h("2.6.1. Dữ liệu thực nghiệm", 3)
    r.p("Thực nghiệm dùng hai bộ dữ liệu công khai, mỗi bộ cho một thành phần, vì không có bộ công khai nào vừa có hội thoại nhà hàng vừa có lịch sử tương tác đủ lớn.")
    r.p(f"**Food.com** [17] gồm các đánh giá công thức nấu ăn từ năm 2000 đến 2018. Item là công thức. Bộ này dùng cho thành phần gợi ý. Dữ liệu gốc có {dot(ds_food['raw']['users'])} user, {dot(ds_food['raw']['items'])} Item, {dot(ds_food['raw']['interactions'])} tương tác. Bộ này không có hội thoại, và recipes.csv trong kho dữ liệu bị lỗi như đã nêu ở mục 2.3 nên phần nội dung Item chưa được khai thác.")
    t = ds_redial["test"]
    w = ds_redial["valid"]
    r.p(f"**ReDial** [3] gồm hội thoại tiếng Anh giữa người tìm phim (Seeker) và người tư vấn (Recommender), thu thập trên Amazon Mechanical Turk. Item là **phim**, đây không phải dữ liệu nhà hàng và được dùng cho thành phần hội thoại. Bản công bố có hơn 10.000 hội thoại, nhưng kho dữ liệu của nhóm chỉ có hai file: valid.jsonl và test.jsonl, **không có file train**. Vì vậy valid.jsonl được dùng làm kho tri thức và đồ thị, test.jsonl chỉ dùng để đánh giá. Hai file không chung hội thoại nào.")
    fmt = lambda x: f"{x:,}".replace(",", ".")
    r.table(["Thuộc tính", "Food.com sau lọc", "Thuộc tính", "ReDial valid", "ReDial test"], [
        ["User", fmt(ds_food["n_users"]), "Hội thoại", fmt(w["conversations"]), fmt(t["conversations"])],
        ["Item", fmt(ds_food["n_items"]), "Seeker", fmt(w["seekers"]), fmt(t["seekers"])],
        ["Tương tác", fmt(ds_food["n_interactions"]), "Tin nhắn", fmt(w["messages"]), fmt(t["messages"])],
        ["Độ thưa", n(ds_food["sparsity_percent"], 2) + "%", "Phim", fmt(w["movies"]), fmt(t["movies"])],
        ["Bậc TB user", n(ds_food["avg_user_degree"], 1), "Lượt gợi ý", fmt(w["recommendation_turns"]), fmt(t["recommendation_turns"])],
        ["Bậc TB Item", n(ds_food["avg_item_degree"], 1), "Item đúng/lượt", n(w["avg_gold_per_turn"], 2), n(t["avg_gold_per_turn"], 2)],
    ], "Thống kê dữ liệu (đếm từ dữ liệu thật, results/dataset_*.json)", widths=[2.8, 3, 3, 3.4, 3.4])
    r.p(f"**Đặc thù cần lưu ý trên ReDial test:** {t['seekers_also_in_valid']} Seeker của test xuất hiện ở valid nên phải suy biểu diễn từ ngữ cảnh (công thức fold-in ở mục 2.5). Có {n(t['gold_also_in_valid_pct'],1)}% Item đúng nằm trong danh mục phim của valid, do đó Recall không thể vượt mức này. Có {fmt(t['turns_without_context_movie'])} trong {fmt(t['recommendation_turns'])} lượt gợi ý chưa nhắc phim nào trước đó, nên ở các lượt này mọi mô hình gợi ý đều không có tín hiệu cá nhân.")

    r.h("2.6.2. Môi trường và phương pháp thực nghiệm", 3)
    r.h("2.6.2.1. Môi trường thực nghiệm", 4)
    r.table(["Thành phần", "Cấu hình"], [
        ["Phần cứng", "GPU NVIDIA GeForce RTX 3050 Laptop, 4 GB VRAM"],
        ["Hệ điều hành, Python", "Windows 11, Python 3.11.4"],
        ["Học sâu", "PyTorch 2.5.1 + CUDA 12.1, ma trận thưa CSR"],
        ["RAG", "sentence-transformers 5.1.2 (all-MiniLM-L6-v2), ChromaDB 1.5.9"],
        ["LLM", "Google Gemini qua google-genai (tên model lưu trong results/redial/generate_meta.json)"],
        ["Độ đo hội thoại", "sacrebleu 2.6.0, rouge-score"],
    ], "Môi trường thực nghiệm", widths=[4.5, 11.5])

    r.h("2.6.2.2. Chia dữ liệu và thiết lập siêu tham số", 4)
    r.p("Hình 2.9 thể hiện cách chia dữ liệu và đánh giá trên cả hai bộ.", keep=True)
    r.fig(fig_dir / "hinh_2_9_danh_gia.png", "Luồng chia dữ liệu và đánh giá")
    r.p(f"**Food.com:** với từng user, tương tác được chia ngẫu nhiên 80% train, 10% val, 10% test, với seed cố định {ds_food['split_seed']}; kết quả có {fmt(ds_food['n_train'])} / {fmt(ds_food['n_val'])} / {fmt(ds_food['n_test'])} tương tác. Chia theo từng user để ai cũng có dữ liệu ở cả ba tập. Cách này không phải chia theo thời gian, nên kết quả chưa phản ánh việc dự đoán tương lai. Mỗi mô hình chạy nhiều seed khởi tạo trên cùng một phép chia, báo cáo trung bình ± độ lệch chuẩn. Tham số được dò trên val với seed 0, gồm $β$ của BPR-MF và LightGCN, $λ$ của SGL, $λ$ và $ε$ của SimGCL, $λ$, $ε$ và $M_{{n}}$ của GNN+GCL (CE); tập test chỉ dùng một lần ở cuối. Giá trị đã chọn nằm trong results/tuning_foodcom_k10.json.")
    r.p("**Đánh giá xếp hạng:** mỗi user được xếp hạng trên **toàn bộ Item** chứ không lấy mẫu ứng viên, sau khi loại Item đã thấy (khi đánh giá val thì loại train, khi đánh giá test thì loại train và val).")
    r.p("**ReDial:** đồ thị hội thoại-phim dựng từ valid.jsonl, cạnh là phim được nhắc và không bị người dùng chê. Mỗi lượt gợi ý trong test là một mẫu: đầu vào là ngữ cảnh trước đó, đáp án là câu trả lời thật và các phim mới được gợi ý ở lượt đó. Xếp hạng gợi ý đo trên tất cả các lượt, còn sinh phản hồi bằng Gemini lấy ngẫu nhiên 100 lượt, mỗi hội thoại tối đa 1 lượt, seed 2026.")

    r.h("2.6.2.3. Độ đo thực nghiệm", 4)
    r.p("**a) Độ chính xác gợi ý.** Với user $u$, gọi $T_{u}$ là tập Item đúng trong test, $L_{u}^{K}$ là danh sách Top-K, $M_{e}$ là số user được đánh giá, các độ đo lấy trung bình trên user:", keep=True)
    r.eq("\\text{Precision@K} = \\frac{|L_{u}^{K} ∩ T_{u}|}{K},    \\text{Recall@K} = \\frac{|L_{u}^{K} ∩ T_{u}|}{|T_{u}|}")
    r.eq("\\text{NDCG@K} = \\frac{\\text{DCG@K}}{\\text{IDCG@K}},    \\text{DCG@K} = \\sum_{k=1}^{K} \\frac{\\text{hit}(k)}{\\text{log}_{2}(k+1)}")
    r.eq("\\text{MRR@K} = \\frac{1}{\\text{rank}_{u}},    \\text{HitRate@K} = 1 \\text{ nếu có ít nhất một Item đúng trong Top-K}")
    r.p("$\\text{IDCG@K}$ là DCG khi xếp $min(|T_{u}|, K)$ Item đúng lên đầu; $\\text{rank}_{u}$ là hạng của Item đúng đầu tiên, MRR@K = 0 nếu không có trong Top-K. Recall chia cho $|T_{u}|$.")
    dcg = 1 / math.log2(3) + 1 / math.log2(5)
    idcg = 1 + 1 / math.log2(3)
    r.p(f"__Ví dụ số.__ Giả sử $|T_{{u}}|$ = 2 và Top-5 đúng ở hạng 2 và 4. Khi đó Precision@5 = 2/5 = 0,4; Recall@5 = 2/2 = 1; MRR@5 = 1/2 = 0,5; DCG@5 = 1/log₂3 + 1/log₂5 = {n(dcg,4)}; IDCG@5 = 1 + 1/log₂3 = {n(idcg,4)}; NDCG@5 = {n(dcg/idcg,4)}.")
    r.p("**b) Ngoài độ chính xác.** Các độ đo này cho biết hệ thống có chỉ gợi ý vài Item phổ biến hay không:", keep=True)
    r.eq("\\text{Coverage@K} = \\frac{|∪_{u} L_{u}^{K}|}{N},    \\text{Novelty@K} = \\frac{1}{K} \\sum_{i∈L_{u}^{K}} -\\text{log}_{2} \\frac{d(i)}{M}")
    r.eq("\\text{Diversity@K} = 1 - \\frac{1}{K(K-1)} \\sum_{i≠j∈L_{u}^{K}} \\text{cos}(f_{i}, f_{j})")
    r.p("trong đó $d(i)$ là số user có $i$ trong train. $f_{i}$ là biểu diễn cố định 64 chiều của Item, lấy từ SVD ma trận train, dùng chung cho mọi mô hình để so sánh công bằng. Không dùng thuộc tính nội dung vì recipes.csv bị lỗi. __Ví dụ:__ Item có $d(i)$ = 50 trên $M$ = 5.000 user có độ mới -log₂(0,01) ≈ 6,64 bit.")
    r.p("**c) Mức cải thiện:**", keep=True)
    r.eq("\\text{Improvement} = 100\\% × \\frac{\\text{Đề xuất} - \\text{Cơ sở}}{\\text{Cơ sở}}")
    r.p("**d) Chất lượng hội thoại.** So câu sinh $h$ với câu thật $g$ của Recommender:", keep=True)
    r.eq("\\text{BLEU-4} = \\text{BP} · \\text{exp}(\\frac{1}{4} \\sum_{n=1}^{4} \\text{log} p_{n}),    \\text{BP} = min(1, e^{1 - |g|/|h|})")
    r.eq("\\text{ROUGE-L} = \\frac{2 P R}{P + R},    P = \\frac{\\text{LCS}(g, h)}{|h|},    R = \\frac{\\text{LCS}(g, h)}{|g|}")
    r.eq("\\text{Distinct-n} = \\frac{\\text{số n-gram khác nhau}}{\\text{tổng số n-gram}}")
    r.p("trong đó $p_{n}$ là tỷ lệ n-gram của $h$ có trong $g$, LCS là độ dài chuỗi con chung dài nhất. __Ví dụ ROUGE-L:__ $g$ = \"you should watch it\", $h$ = \"you must watch it\"; LCS = 3 từ; $P$ = $R$ = 3/4 nên ROUGE-L = 0,75. __Ví dụ Distinct-1:__ câu \"good good movie\" có 2 từ khác nhau trên 3 từ, được 0,667.")
    r.p("BLEU và ROUGE so khớp từ với **một** câu tham chiếu, trong khi cùng một lượt thoại có nhiều cách trả lời đúng, nên hai độ đo này thường có giá trị thấp và chỉ nên dùng để so sánh giữa các hệ thống. Vì vậy báo cáo đo thêm **Recall@K của phim** và **tỷ lệ tên phim có trong danh mục**.")
    r.p("**e) Đánh giá bởi con người.** Khung đánh giá có mục này, nhưng nhóm **chưa thực hiện** khảo sát với người chấm thật nên báo cáo không đưa số liệu. Bảng điểm trong bản trước không có dữ liệu gốc nên đã được bỏ.")

    r.h("2.6.2.4. Các phương pháp cơ sở để so sánh", 4)
    r.table(["Phương pháp", "Nhóm", "Ý tưởng", "Mục đích so sánh"], [
        ["Popularity", "Không cá nhân hóa", "Xếp theo số tương tác của Item", "Mức sàn"],
        ["BPR-MF [11]", "Phân rã ma trận", "$s(u, i)$ tích vô hướng, không lan truyền, $M_{n}$ = 1", "Tác dụng của đồ thị"],
        ["LightGCN [8]", "GNN", "Mục 2.4.1, $M_{n}$ = 1", "GNN không có GCL"],
        ["SGL [10]", "GNN+GCL", "Góc nhìn bằng xóa cạnh, $M_{n}$ = 1", "Cách tăng cường khác"],
        ["SimGCL [9]", "GNN+GCL", "Mục 2.4.2, $M_{n}$ = 1", "Đúng bài báo gốc"],
        ["GNN+GCL (CE)", "Đề xuất", "SimGCL với $L_{CE}$, $M_{n}$ > 1", "Mô hình đề xuất"],
    ], "Các phương pháp gợi ý trên Food.com", widths=[3, 2.8, 6, 4.2])
    r.table(["Hệ thống", "Prompt", "Mục đích so sánh"], [
        ["Vanilla LLM", "Khối 1, 2, 5", "LLM không có tri thức ngoài"],
        ["Vanilla RAG", "Khối 1, 2, 3, 5", "Tác dụng của ngữ cảnh truy xuất"],
        ["GNN+GCL+RAG", "Đủ 5 khối", "Tác dụng của Top-N từ đồ thị"],
    ], "Các hệ thống hội thoại trên ReDial, cùng một model Gemini", widths=[4, 4, 8])
