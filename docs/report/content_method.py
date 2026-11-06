"""Nội dung Chương 1 và Chương 2 (đến 2.6.2.4). Ví dụ số được tính bằng chính các hàm trong pcrs/."""
from __future__ import annotations

import math

import torch

from pcrs.models import info_nce, normalized_adjacency, weighted_adjacency
from pcrs.train import rec_loss

NOTATION = [
    ["$U, I, A$", "Tập người dùng, tập Item (món ăn), tập thuộc tính (nguyên liệu, thẻ); $|U| = M$, $|I| = N$, $|A| = K$"],
    ["$R \\in \\{0,1\\}^{M \\times N}$", "Ma trận tương tác; $R_{ui} = 1$ khi người dùng $u$ đã đánh giá tốt Item $i$"],
    ["$G = (V, E, W)$", "Đồ thị với tập đỉnh $V = U \\cup I \\cup A$, tập cạnh $E$ và trọng số cạnh $W$"],
    ["$A_{adj}, D, \\hat{A}$", "Ma trận kề có trọng số, ma trận bậc, ma trận kề chuẩn hóa đối xứng"],
    ["$E^{(l)}$", "Biểu diễn của mọi đỉnh tại tầng $l$, kích thước $(M+N+K) \\times d$; $E^{(0)}$ là tham số học"],
    ["$z_{u}, z_{i}$", "Biểu diễn cuối của người dùng $u$ và Item $i$"],
    ["$s(u,i)$", "Điểm phù hợp của Item $i$ với người dùng $u$"],
    ["$L, d, B$", "Số tầng lan truyền, số chiều biểu diễn, kích thước batch"],
    ["$\\Delta, \\varepsilon$", "Vector nhiễu và độ lớn nhiễu của SimGCL"],
    ["$\\tau, \\lambda, \\beta$", "Nhiệt độ InfoNCE, trọng số tương phản, hệ số điều chuẩn"],
    ["$M_{n}$", "Số mẫu âm cho mỗi cặp dương trong $L_{CE}$"],
    ["$q_{t}, r_{t}$", "Câu hỏi của khách và phản hồi của hệ thống ở lượt $t$"],
    ["$H_{t}$", "Lịch sử hội thoại đến hết lượt $t$"],
    ["$\\mathcal{D}, C_{t}$", "Kho các đoạn hội thoại đã có; các đoạn được truy xuất cho lượt $t$"],
    ["$E_{t}$", "Tập thực thể (món, nguyên liệu, khẩu vị, dịp, thời gian) trích từ $q_{t}$"],
    ["$I_{t}, L_{t}$", "Danh sách Top-N từ GNN+GCL; danh sách Item nhắc trong phản hồi"],
    ["$v_{q}, v_{d}$", "Vector ngữ nghĩa của truy vấn và của đoạn hội thoại"],
    ["$K$ trong @K", "Độ dài danh sách khi đánh giá (Precision@K, Recall@K...)"],
]


def v(t, nd=3):
    return "(" + "; ".join(f"{float(x):.{nd}f}".replace(".", ",") for x in t) + ")"


def dot(x):
    return f"{x:,}".replace(",", ".")


def n(x, nd=3):
    return f"{float(x):.{nd}f}".replace(".", ",")


def chapter1(r, fig_dir) -> None:
    r.h("CHƯƠNG 1. XÁC ĐỊNH YÊU CẦU CỦA TRỢ LÝ HỘI THOẠI AI TRONG QUẢN LÝ NHÀ HÀNG", 1)
    r.h("1.1. Bối cảnh và nhu cầu thực tế của ngành nhà hàng")
    r.p("Khách đến nhà hàng hiếm khi hỏi một câu đơn giản. Họ có thể hỏi món cho bữa tối, nói thêm là không ăn cay, rồi đổi ý ở lượt sau, hoặc hỏi còn bàn cho bốn người không. Nhân viên giỏi xử lý được vì họ nhớ khách đã nói gì và biết khách quen hay gọi món nào. Đề tài muốn đưa hai khả năng đó vào một trợ lý hội thoại.")
    r.p("Việc dùng AI trong dịch vụ khách hàng của nhà hàng đang tăng. Các số liệu công khai chủ yếu do doanh nghiệp công nghệ khảo sát nên cần đọc thận trọng. Khảo sát của PAR Technology năm 2026 trên 1.000 người tiêu dùng Mỹ cho thấy tỷ lệ tin tưởng AI đề xuất ưu đãi cá nhân hóa theo lịch sử ăn uống tăng từ 33% lên trung bình 45% sau một năm [14]. Khảo sát của HungerRush năm 2025 ghi nhận 52% thực khách đã dùng công cụ AI như chatbot hay gợi ý thông minh khi gọi món, và 87% vẫn muốn gặp nhân viên khi cần [15]. Hai khảo sát này chỉ phản ánh thị trường Mỹ, chưa phải kết quả ở Việt Nam.")
    r.p("Từ đó, trợ lý cần đáp ứng ba nhu cầu. Một là cá nhân hóa gợi ý món: mỗi khách nhận một danh sách riêng, dựa trên lịch sử của chính họ và của những khách có khẩu vị giống họ. Hai là hỗ trợ hội thoại nhiều lượt: hiểu câu hỏi trong ngữ cảnh, chẳng hạn \"món đó có cay không\" thì phải biết \"món đó\" là món nào. Ba là hỗ trợ đặt bàn: nhận yêu cầu bằng ngôn ngữ tự nhiên rồi chuyển cho hệ thống quản lý. Nhu cầu thứ ba thuộc giai đoạn tích hợp phần mềm, không nằm trong thực nghiệm của báo cáo này.")

    r.h("1.2. Mô tả bài toán trợ lý hội thoại cá nhân hóa")
    r.p("Bài toán được phát biểu với thuật ngữ chung là Item. Trong nhà hàng, Item là món ăn trong thực đơn; trong các bộ dữ liệu hội thoại công khai, Item có thể là phim. Cách phát biểu học theo hai bài G-CRS [1] và GraphRAG-IRL [2]: định nghĩa hình thức dữ liệu vào và ra trước, rồi mới nói đến phương pháp. Hình 1.1 tóm tắt đầu vào, xử lý và đầu ra.", keep=True)
    r.fig(fig_dir / "hinh_1_1_ipo.png", "Đầu vào, quá trình xử lý và đầu ra của bài toán")
    r.p("Đầu vào. Ở lượt $t$ của một cuộc hội thoại, hệ thống nhận người dùng $u$, câu hỏi mới nhất $q_{t}$, lịch sử $H_{t-1} = [q_{1}, r_{1}, \\dots, q_{t-1}, r_{t-1}]$, dữ liệu thực đơn $\\mathcal{M}$ gồm danh sách Item và thuộc tính của chúng, và kho các đoạn hội thoại đã có $\\mathcal{D}$. Ngoài ra còn có đồ thị $G$ dựng từ lịch sử đặt món. Gộp lại:", keep=True)
    r.eq("x_{t} = (u, q_{t}, H_{t-1}, \\mathcal{M}, G, \\mathcal{D})")
    r.p("Xử lý. Có ba bước nối tiếp nhau. Bước thứ nhất là truy xuất ngữ cảnh, tìm các đoạn trong $\\mathcal{D}$ giống với cuộc hội thoại hiện tại. Bước thứ hai là gợi ý, chấm điểm mọi Item mà $u$ chưa dùng rồi lấy $N_{top}$ Item cao nhất. Bước thứ ba là sinh phản hồi, ghép kết quả của hai bước trên thành một prompt và đưa cho mô hình ngôn ngữ lớn (LLM):", keep=True)
    r.eq("C_{t} = \\text{Retrieve}(q_{t}, H_{t-1}; \\mathcal{D})")
    r.eq("I_{t} = \\text{Top-N}\\{ s(u, i) : i \\in I \\setminus I_{u}^{+} \\}")
    r.eq("(r_{t}, L_{t}) = \\text{LLM}(P_{t}),    P_{t} = \\text{Prompt}(H_{t-1}, C_{t}, I_{t}, q_{t})")
    r.p("trong đó $I_{u}^{+}$ là các Item $u$ đã dùng. Hai công thức đầu cho thấy hai nhánh độc lập với nhau, chúng chỉ gặp nhau ở prompt $P_{t}$.")
    r.p("Đầu ra. Hệ thống trả $y_{t} = (r_{t}, L_{t})$, gồm câu trả lời tự nhiên $r_{t}$ và danh sách Item $L_{t}$ được nhắc đến trong câu trả lời. Điểm khác với G-CRS là bài này cần hàm điểm $s(u, i)$ cá nhân hóa theo người dùng, nên học từ lịch sử tương tác thay vì chỉ dựa vào các thực thể vừa được nhắc trong hội thoại.")
    r.p("Việc cần học là hàm điểm $s(u, i)$ sao cho Item mà người dùng thực sự thích được xếp cao hơn Item còn lại, và phản hồi $r_{t}$ gần với câu trả lời của người tư vấn thật. Bảng 1.1 liệt kê các ký hiệu dùng xuyên suốt báo cáo.", keep=True)
    r.table(["Ký hiệu", "Ý nghĩa"], NOTATION, "Bảng ký hiệu", widths=[4.2, 11.8])

    r.h("1.3. Các hướng tiếp cận đã có")
    r.p("Trên thế giới, hệ gợi ý hội thoại (Conversational Recommender System, CRS) phát triển qua nhiều bước. ReDial [3] công bố hơn 10.000 hội thoại gợi ý phim và một mô hình gồm mô-đun ngôn ngữ cùng mô-đun gợi ý. OpenDialKG [4] gắn mỗi lượt hội thoại với một đường đi trên đồ thị tri thức, từ đó chọn thực thể kế tiếp bằng cách đi trên đồ thị. KBRD [5] và KGSF [6] dùng đồ thị tri thức để hiểu thực thể và từ vựng trong hội thoại, nhờ vậy gợi ý tốt hơn.")
    r.p("Hai hướng gần đây dùng LLM kết hợp đồ thị. G-CRS [1] không huấn luyện thêm LLM. Hệ thống dựng đồ thị hội thoại-thực thể, dùng Personalized PageRank để tìm đồng thời các hội thoại tương tự và các Item ứng viên, rồi để LLM xếp hạng lại; thực nghiệm trên ReDial và INSPIRED với HR@K và MRR@K. GraphRAG-IRL [2] xây đồ thị tri thức không đồng nhất, học hàm thưởng bằng học tăng cường ngược với hàm mất mát softmax trên tập ứng viên, rồi dùng LLM xếp hạng lại; thực nghiệm trên MovieLens và KuaiRand.")
    r.p("Ở Việt Nam, nhóm tìm được hai công trình học thuật về gợi ý món ăn. Nguyễn Thái Nghe và cộng sự [21] kết hợp lọc cộng tác với luật kết hợp để gợi ý món cho nhà hàng, thực nghiệm trên dữ liệu thu từ một nhà hàng thật. Tran và cộng sự [22] công bố một bộ dữ liệu gợi ý món ăn tiếng Việt và đánh giá thực nghiệm trên đó (PACLIC 2024). Cả hai đều là gợi ý, không có giao diện hội thoại. Ở mức khóa luận, có các đề tài về website nhà hàng tích hợp gợi ý món và chatbot, như tại Trường Đại học Công nghệ Thông tin và Truyền thông Việt - Hàn [16]. Nhóm không tìm thấy công bố nào kết hợp GNN, học tương phản và RAG cho nhà hàng, nhưng việc tìm kiếm chưa đủ rộng để khẳng định là chưa có.")
    r.p("Các hướng đã có còn bốn hạn chế. Chatbot theo luật hay từ khóa chỉ đúng khi câu hỏi nằm trong kịch bản và không hiểu ngữ cảnh nhiều lượt. LLM dùng riêng không biết lịch sử của khách và có thể nhắc đến món không có trong thực đơn. RAG thuần chỉ tìm theo độ giống nội dung nên không cá nhân hóa theo hành vi. Lọc cộng tác và GNN không có giao diện ngôn ngữ tự nhiên, và kém hiệu quả với Item ít tương tác.")

    r.h("1.4. Mục tiêu, phạm vi và hướng tiếp cận của đề tài")
    r.p("Mục tiêu là xây dựng mô hình lai GNN+GCL+RAG cho trợ lý hội thoại nhà hàng, gồm một nhánh học biểu diễn từ đồ thị tương tác và một nhánh truy xuất ngữ cảnh hội thoại, rồi kiểm chứng bằng số liệu chạy thật.")
    r.p("Phạm vi gồm gợi ý món ăn và tư vấn bằng hội thoại. Hỗ trợ đặt bàn sẽ được tích hợp ở giai đoạn sau, cùng phần mềm quản lý nhà hàng. Báo cáo này chỉ trình bày phần AI và dùng hai bộ dữ liệu công khai, mỗi bộ cho một thành phần: Food.com cho gợi ý món ăn (Item là công thức, có đánh giá thật nhưng không có hội thoại) và ReDial cho hội thoại (Item là phim, tiếng Anh, không phải dữ liệu nhà hàng). Hai bộ không thể ghép thành một thí nghiệm duy nhất vì không có bộ công khai nào vừa có hội thoại nhà hàng vừa có lịch sử đặt món. Đây là hạn chế của phần thực nghiệm.")
    r.p("Hướng tiếp cận như sau. GNN (LightGCN) lan truyền thông tin trên đồ thị để khai thác tín hiệu cộng tác. Học tương phản (SimGCL) thêm một mục tiêu để biểu diễn phân bố đều hơn. Đồ thị được làm giàu bằng nút nguyên liệu, nút thẻ và cạnh tương đồng giữa các món. RAG cung cấp ngữ cảnh hội thoại liên quan, và một prompt có cấu trúc gộp mọi thứ cho LLM sinh phản hồi.")


def lightgcn_example():
    u = torch.tensor([0, 0, 1, 1])
    i = torch.tensor([0, 1, 1, 2])
    a = normalized_adjacency(u, i, 2, 3)
    e0 = torch.tensor([[0.5, 0.1], [0.2, 0.4], [0.3, 0.2], [0.4, 0.3], [0.1, 0.5]])
    e1 = a @ e0
    e2 = a @ e1
    z = (e0 + e1 + e2) / 3
    return e0, e1, e2, z


def attr_example():
    """u1 - i1 (trọng số 1), i1 - a1 (idf của thành phần hiếm). Trả về trọng số chuẩn hóa."""
    idf = math.log(10 / 2)
    rows = torch.tensor([0, 1, 1, 2])
    cols = torch.tensor([1, 0, 2, 1])
    w = torch.tensor([1.0, 1.0, idf, idf])
    a = weighted_adjacency(3, rows, cols, w).to_dense()
    return idf, a


def chapter2_method(r, fig_dir, ds_food, ds_redial, cfg, ents, gstats) -> None:
    r.h("CHƯƠNG 2. ĐỀ XUẤT MÔ HÌNH LAI GNN – GCL – RAG CHO TRỢ LÝ HỘI THOẠI AI NHÀ HÀNG", 1)
    r.h("2.1. Mô hình kiến trúc tổng quát")
    r.p("Mô hình lai kết hợp hai loại tri thức. Biểu diễn quan hệ (GNN+GCL) cho biết khách này có thể thích Item nào dựa trên hành vi. Ngữ cảnh hội thoại (RAG) cho biết lúc này khách đang hỏi gì và người tư vấn thường trả lời ra sao. Mục tiêu là gợi ý chính xác hơn và trả lời tự nhiên hơn. Hình 2.1 là kiến trúc tổng quát.", keep=True)
    r.fig(fig_dir / "hinh_2_1_kien_truc.png", "Kiến trúc tổng quát của mô hình lai GNN+GCL+RAG")
    r.p("Quy trình có bốn khối. Khối tiền xử lý (mục 2.2) chuẩn hóa dữ liệu hội thoại, trích thực thể và tạo embedding. Khối xây đồ thị (mục 2.3) dựng đồ thị khách hàng – món ăn – thuộc tính. Khối huấn luyện (mục 2.4) học biểu diễn bằng GNN kết hợp học tương phản. Khối RAG (mục 2.5) truy xuất ngữ cảnh, ghép prompt và sinh phản hồi. Ba khối đầu chạy ngoại tuyến một lần hoặc định kỳ. Khối cuối chạy ở mỗi lượt hội thoại. Hai nhánh gợi ý và truy xuất không dùng chung tham số, chúng chỉ gặp nhau ở prompt.")

    r.h("2.2. Tiền xử lý và trích xuất đặc trưng")
    r.p("Đầu vào của khối này là các bộ tương tác $(u, i, r)$ với $r$ là điểm đánh giá, dữ liệu mô tả Item và các tin nhắn hội thoại thô. Đầu ra là tập huấn luyện/kiểm định/kiểm thử, các thực thể trích được và vector ngữ nghĩa của văn bản. Hình 2.2 thể hiện hai luồng xử lý.", keep=True)
    r.fig(fig_dir / "hinh_2_2_tien_xu_ly.png", "Hai luồng tiền xử lý dữ liệu")
    r.p("Về dữ liệu định lượng, đánh giá từ 4 sao trở lên được coi là tương tác dương, các cạnh còn lại bị bỏ:", keep=True)
    r.eq("R_{ui} = 1  \\text{ nếu }  r_{ui} \\geq 4,   \\text{ ngược lại }  R_{ui} = 0")
    r.p(f"Sau đó lọc k-core: lặp lại việc bỏ người dùng và Item có ít hơn $k$ tương tác cho đến khi không còn gì để bỏ. Với $k$ = {ds_food['k_core']}, quá trình lặp {ds_food['kcore_rounds']} vòng. Bước này làm đồ thị bớt thưa nhưng cũng bỏ các Item hiếm, nên kết quả không đại diện cho toàn bộ danh mục gốc. Về tần suất đặt món, bộ Food.com mỗi cặp (người dùng, món) chỉ xuất hiện một lần nên cạnh này không có trọng số tần suất. Tần suất chỉ được dùng ở cạnh món – thuộc tính, sẽ nói ở mục 2.3.")
    r.p("Với hội thoại, văn bản được chuẩn hóa theo thứ tự: đổi về Unicode NFKC, chuyển chữ thường, bỏ thẻ HTML và đường dẫn, bỏ ký tự lạ, gộp khoảng trắng. Trong ReDial, tên phim viết dạng mã như @111776; mã được thay bằng tên thật và các tin liên tiếp của cùng một người gộp thành một lượt. Hội thoại sau đó được cắt thành các đoạn trượt 4 lượt, bước trượt 2, để một đoạn không tách câu hỏi khỏi câu trả lời.")
    sh = ents["share_of_reviews_with_entity_pct"]
    r.p(f"Trích xuất thực thể dùng từ điển và biểu thức chính quy, không cần huấn luyện. Thực thể món ăn và nguyên liệu khớp với tên công thức và các nút nguyên liệu của đồ thị. Khẩu vị (cay, ngọt, chua, mặn, béo, giòn, nhẹ, khói) và dịp ăn (Giáng sinh, tiệc, bữa sáng, bữa tối, dã ngoại, hẹn hò, ...) dùng bảng từ khóa viết tay. Thời gian lấy bằng biểu thức chính quy như \"30 minutes\", đổi ra phút. Hàm trích có dạng $\\phi(q) = (E^{{dish}}, E^{{taste}}, E^{{occ}}, E^{{time}})$. Nhóm chạy thử trên {dot(ents['n_reviews'])} nhận xét ngẫu nhiên của Food.com: {n(sh['ingredient'],1)}% có nguyên liệu, {n(sh['taste'],1)}% có khẩu vị, {n(sh['occasion'],1)}% có dịp ăn, {n(sh['time_minutes'],1)}% có thời gian và {n(sh['dish'],1)}% có tên món. Không có nhãn thật nên nhóm chỉ báo cáo độ phủ, không báo cáo độ chính xác. Cách khớp từ điển đôi khi sai, ví dụ \"dinner roll\" (bánh mì) bị gán dịp \"dinner\". Trên ReDial thực thể là phim và chỉ lấy từ các mã @id.")
    r.p("Văn bản được chuyển thành vector bằng SBERT (all-MiniLM-L6-v2) [7] rồi chuẩn hóa độ dài về 1:", keep=True)
    r.eq("v_{d} = \\frac{\\text{SBERT}(d)}{\\lVert \\text{SBERT}(d) \\rVert_{2}} \\in R^{384}")
    r.p("Khi đó tích vô hướng của hai vector đã chuẩn hóa chính là cosine. Ví dụ, vector (3; 4) có độ dài 5, sau chuẩn hóa thành (0,6; 0,8), và cosine của nó với (1; 0) là 0,6. Với món ăn, văn bản đưa vào SBERT là \"tên món. ingredients: danh sách nguyên liệu\".")

    r.h("2.3. Xây dựng đồ thị quan hệ")
    r.p("Đầu vào là các cạnh train, thuộc tính Item và embedding văn bản của Item. Đầu ra là ma trận kề chuẩn hóa $\\hat{A}$ lưu thưa trên GPU. Hình 2.3 minh họa một đồ thị nhỏ, dùng làm ví dụ số cho các mục sau, còn Hình 2.4 là một vùng thật của đồ thị Food.com.", keep=True)
    r.fig(fig_dir / "hinh_2_3_do_thi.png", "Đồ thị và ma trận kề chuẩn hóa")
    r.p("Đồ thị có ba loại đỉnh: người dùng, món ăn và thuộc tính của món (nguyên liệu, thẻ như loại món hay dịp ăn). Có ba loại cạnh. Cạnh đặt món/ưa thích nối người dùng $u$ với Item $i$ khi $R_{ui} = 1$ trong tập train, trọng số 1. Cạnh chứa thuộc tính nối Item $i$ với thuộc tính $a$. Cạnh tương đồng khẩu vị nối Item $i$ với 10 Item có embedding văn bản gần nhất. Trọng số của hai loại cạnh sau là:", keep=True)
    r.eq("w_{ia} = \\ln \\frac{N}{df(a)},    w_{ij} = \\cos(v_{i}, v_{j})")
    r.p("Công thức thứ nhất là trọng số theo tần suất (idf): thuộc tính xuất hiện ở $df(a)$ trong $N$ món, càng hiếm thì càng quan trọng. Công thức thứ hai là cosine giữa embedding văn bản của hai món theo (2.2). Thuộc tính xuất hiện ở hơn 30% số món hoặc ở ít hơn 5 món bị bỏ, vì quá phổ biến thì không phân biệt được món, quá hiếm thì không truyền được tín hiệu cho món nào khác.")
    idf, ad = attr_example()
    r.p(f"Ví dụ số. Giả sử có 10 món, nguyên liệu \"saffron\" có trong 2 món nên idf = ln(10/2) = {n(idf)}. Đồ thị gồm $u_{{1}}$, $i_{{1}}$, $a_{{1}}$ với cạnh $u_{{1}}$–$i_{{1}}$ trọng số 1 và $i_{{1}}$–$a_{{1}}$ trọng số {n(idf)}. Bậc có trọng số: $d(u_{{1}})$ = 1, $d(i_{{1}})$ = 1 + {n(idf)} = {n(1+idf)}, $d(a_{{1}})$ = {n(idf)}. Ma trận chuẩn hóa là $\\hat{{A}}_{{ij}} = w_{{ij}} / \\sqrt{{d(i) d(j)}}$, cho $\\hat{{A}}(u_{{1}}, i_{{1}})$ = 1/√{n(1+idf)} = {n(ad[0,1])} và $\\hat{{A}}(i_{{1}}, a_{{1}})$ = {n(idf)}/√({n(1+idf)}·{n(idf)}) = {n(ad[1,2])}. Hai vector (0,6; 0,8) và (0,8; 0,6) có cosine 0,96, tức hai món rất giống nhau về văn bản.")
    r.fig(fig_dir.parent.parent / "results" / "figures" / "graph_neighbourhood.png", "Một vùng của đồ thị Food.com: một người dùng, bốn món và nguyên liệu (vẽ bằng NetworkX)", 15)
    r.p("Ma trận kề có trọng số của toàn đồ thị, với thứ tự đỉnh là người dùng, món, thuộc tính, là:", keep=True)
    r.eq("A_{adj} = [ 0, R, 0 ; R^{T}, W_{II}, W_{IA} ; 0, W_{IA}^{T}, 0 ],    \\hat{A} = D^{-1/2} A_{adj} D^{-1/2}")
    r.p("trong đó $W_{II}$ và $W_{IA}$ là ma trận trọng số cạnh tương đồng và cạnh chứa thuộc tính, $D$ là ma trận đường chéo của bậc có trọng số. Việc chia cho căn bậc hai hai đầu cạnh giúp đỉnh có nhiều cạnh không lấn át khi truyền tin.")
    k = gstats["node_kinds"]
    e = gstats["edge_kinds"]
    r.p(f"Với Food.com sau lọc và chia dữ liệu, đồ thị train có {dot(gstats['nodes'])} đỉnh ({dot(k['user'])} người dùng, {dot(k['item'])} món, {dot(k['ingredient'])} nguyên liệu, {dot(k['tag'])} thẻ) và {dot(gstats['edges'])} cạnh ({dot(e['order'])} cạnh đặt món, {dot(e['has'])} cạnh chứa thuộc tính, {dot(e['similar'])} cạnh tương đồng), gồm {gstats['connected_components']} thành phần liên thông. Số liệu do NetworkX thống kê (results/graph_stats_foodcom_k10.json).")
    r.p("Về biểu diễn, NetworkX được dùng để dựng, kiểm tra và vẽ đồ thị (pcrs/graph_nx.py). Khi huấn luyện, $\\hat{A}$ được lưu dạng thưa CSR trên GPU thay vì DGL hay NetworkX, vì chỉ cần phép nhân ma trận thưa với ma trận đặc và ma trận chỉ tính một lần. Nhóm đo thấy CSR nhanh hơn COO gần 2 lần ở phép nhân này (tests/bench_sparse.py).")

    r.h("2.4. Thiết kế mô hình GNN+GCL")
    r.h("2.4.1. Lan truyền trên đồ thị: LightGCN", 3)
    r.p("Đầu vào là $E^{(0)}$ và $\\hat{A}$. Mô hình lan truyền qua $L$ tầng rồi gộp, đầu ra là biểu diễn cuối $z$ và điểm $s(u, i)$. Hình 2.5 cho thấy vì sao cần nhiều tầng, Hình 2.6 là kiến trúc xếp chồng.", keep=True)
    r.fig(fig_dir / "hinh_2_4_tin_hieu.png", "Tín hiệu cộng tác đi qua nhiều bước", 15)
    r.p("Sau 3 tầng, thông tin của $i_{2}$ tới được $u_{1}$ dù hai đỉnh không nối trực tiếp. Đây là ý nghĩa của lọc cộng tác: hai người có chung món thì món còn lại của người này là gợi ý tốt cho người kia. Khi đồ thị có nút thuộc tính, hai món chung nguyên liệu cũng trao đổi thông tin qua nút đó, kể cả khi chưa ai ăn cả hai món.", keep=True)
    r.fig(fig_dir / "hinh_2_5_lightgcn.png", "LightGCN nhiều tầng xếp chồng")
    r.p("LightGCN [8] bỏ ma trận trọng số và hàm kích hoạt của GCN vì đỉnh không có đặc trưng đầu vào để biến đổi. Mỗi tầng chỉ còn là tổng có trọng số các láng giềng, viết dạng ma trận và dạng từng đỉnh:", keep=True)
    r.eq("E^{(l)} = \\hat{A} E^{(l-1)},    e_{u}^{(l)} = \\sum_{v \\in N(u)} \\hat{A}_{uv} e_{v}^{(l-1)}")
    r.p("Biểu diễn cuối (readout) là trung bình các tầng, điểm dự đoán là tích vô hướng của biểu diễn người dùng và Item:", keep=True)
    r.eq("Z = \\frac{1}{L+1} \\sum_{l=0}^{L} E^{(l)},    s(u, i) = z_{u}^{T} z_{i}")
    r.p("Khung đề xuất của cô có thêm lớp kết nối đầy đủ (fully connected). Mô hình này không dùng, vì tích vô hướng đã đủ để xếp hạng và LightGCN báo cáo rằng thêm tham số dễ gây quá khớp [8]. Nhóm không thử lớp này nên không có số liệu để so sánh.")
    e0, e1, e2, z = lightgcn_example()
    score_new = z[0] @ z[4]
    r.p(f"Ví dụ số ($d$ = 2, $L$ = 2, đồ thị Hình 2.3 với hai người dùng và ba món). Cho $e_{{u1}}^{{(0)}}$ = {v(e0[0],1)}, $e_{{u2}}^{{(0)}}$ = {v(e0[1],1)}, $e_{{i1}}^{{(0)}}$ = {v(e0[2],1)}, $e_{{i2}}^{{(0)}}$ = {v(e0[3],1)}, $e_{{i3}}^{{(0)}}$ = {v(e0[4],1)}. Tầng 1: $e_{{u1}}^{{(1)}}$ = 0,707·$e_{{i1}}^{{(0)}}$ + 0,5·$e_{{i2}}^{{(0)}}$ = {v(e1[0])}; $e_{{u2}}^{{(1)}}$ = {v(e1[1])}; $e_{{i3}}^{{(1)}}$ = 0,707·$e_{{u2}}^{{(0)}}$ = {v(e1[4])}. Tầng 2: $e_{{u1}}^{{(2)}}$ = {v(e2[0])}; $e_{{i3}}^{{(2)}}$ = 0,707·$e_{{u2}}^{{(1)}}$ = {v(e2[4])}. Readout: $z_{{u1}}$ = {v(z[0])}, $z_{{i3}}$ = {v(z[4])}, nên $s(u_{{1}}, i_{{3}})$ = {n(score_new)}. Người dùng $u_{{1}}$ chưa có cạnh với $i_{{3}}$, nhưng ở tầng 2 biểu diễn của $i_{{3}}$ đã chứa thông tin từ $u_{{2}}$, người có chung món $i_{{2}}$ với $u_{{1}}$.")

    r.h("2.4.2. Học tương phản: SimGCL", 3)
    r.p("Mất mát xếp hạng chỉ dùng các cặp có tương tác, nên Item ít tương tác nhận ít cập nhật. Học tương phản trên đồ thị thêm một mục tiêu: hai phiên bản của cùng một đỉnh phải gần nhau, còn các đỉnh khác nhau thì xa nhau. Mục tiêu này làm biểu diễn trải đều hơn trên mặt cầu đơn vị [9]. Đầu vào là $E^{(0)}$, $\\hat{A}$, một batch, $\\varepsilon$, $\\tau$, $\\lambda$. Hai góc nhìn được tạo bằng nhiễu ở từng tầng, đầu ra là $L_{CL}$. Hình 2.7 thể hiện luồng này.", keep=True)
    r.fig(fig_dir / "hinh_2_6_simgcl.png", "SimGCL: hai góc nhìn tạo bằng nhiễu và hàm mất mát")
    r.p("SGL [10] tạo góc nhìn bằng cách xóa cạnh ngẫu nhiên nên phải dựng và chuẩn hóa lại đồ thị ở mỗi epoch. SimGCL [9] nhận xét rằng cấu trúc đồ thị không phải yếu tố quyết định nên thêm nhiễu thẳng vào biểu diễn ở mỗi tầng:", keep=True)
    r.eq("E'^{(l)} = \\hat{A} E'^{(l-1)} + \\Delta'^{(l)},    l = 1, \\dots, L")
    r.p("Với mỗi đỉnh có biểu diễn $e$ ở tầng đó, nhiễu là ($\\odot$ là nhân từng phần tử):", keep=True)
    r.eq("\\Delta = \\varepsilon \\cdot \\frac{\\rho}{\\lVert \\rho \\rVert_{2}} \\odot \\text{sign}(e),    \\rho \\sim U(0, 1)^{d}")
    r.p("Công thức đảm bảo hai điều: $\\lVert \\Delta \\rVert_{2} = \\varepsilon$ nên độ lớn nhiễu được kiểm soát, và $\\Delta$ cùng dấu với $e$ ở từng chiều nên biểu diễn chỉ lệch một góc nhỏ, không đổi góc phần tư. Hai góc nhìn dùng nhiễu rút độc lập. Khác với LightGCN, SimGCL bỏ tầng 0 khi gộp, tức $Z' = \\frac{1}{L} \\sum_{l=1}^{L} E'^{(l)}$, và nhánh gợi ý cũng lấy trung bình các tầng 1 đến $L$.")
    e = (0.6, -0.8)
    rho = (0.3, 0.7)
    nr = math.hypot(*rho)
    d = (0.1 * rho[0] / nr, -0.1 * rho[1] / nr)
    r.p(f"Ví dụ số ($d$ = 2, $\\varepsilon$ = 0,1). Cho $e$ = (0,6; -0,8) và $\\rho$ = (0,3; 0,7). Khi đó $\\lVert \\rho \\rVert_{{2}}$ = {n(nr)}, $\\rho / \\lVert \\rho \\rVert_{{2}}$ = {v((rho[0]/nr, rho[1]/nr))}, $\\text{{sign}}(e)$ = (1; -1), $\\Delta$ = {v(d)}, $e'$ = {v((e[0]+d[0], e[1]+d[1]))}. Kiểm tra: $\\lVert \\Delta \\rVert_{{2}}$ = 0,100 và $\\Delta$ cùng dấu với $e$ ở cả hai chiều.")
    r.p("InfoNCE được tính theo batch. Với mỗi đỉnh $v$ trong batch, cặp dương là hai góc nhìn của chính nó, cặp âm là góc nhìn của các đỉnh khác trong batch. Cách này tốn $O(B^{2}d)$ thay vì $O((M+N+K)^{2}d)$ nếu tính trên toàn đồ thị:", keep=True)
    r.eq("L_{CL}^{U} = \\frac{1}{|B_{U}|} \\sum_{v \\in B_{U}} -\\log \\frac{\\exp(\\text{sim}(z'_{v}, z''_{v}) / \\tau)}{\\sum_{w \\in B_{U}} \\exp(\\text{sim}(z'_{v}, z''_{w}) / \\tau)}")
    r.p("với $B_{U}$ là các người dùng khác nhau trong batch và sim là cosine. Với Item tính tương tự, $L_{CL} = L_{CL}^{U} + L_{CL}^{I}$. Nút thuộc tính không đưa vào InfoNCE, chúng chỉ tham gia lan truyền.")
    tau = 0.2
    a1, a2 = math.exp(0.95 / tau), math.exp(0.30 / tau)
    loss_good = -math.log(a1 / (a1 + a2))
    zc = torch.ones(2, 2)
    r.p(f"Ví dụ số ($\\tau$ = 0,2, batch có 2 đỉnh). Giả sử sim của cặp dương là 0,95 và của cặp âm là 0,30. Khi đó exp(0,95/0,2) = {n(a1,2)}, exp(0,30/0,2) = {n(a2,2)}, mất mát của đỉnh này là -ln({n(a1,2)}/({n(a1,2)} + {n(a2,2)})) = {n(loss_good,4)}. Nếu biểu diễn sụp đổ, mọi đỉnh trùng nhau, sim đều bằng nhau và mất mát là ln 2 = {n(float(info_nce(zc, zc, tau)),4)}. Mất mát lớn hơn sẽ đẩy các đỉnh ra xa nhau.")

    r.h("2.4.3. Hàm mất mát và thông số huấn luyện", 3)
    r.p("Nhiệm vụ học là xếp hạng món ăn. Với cặp dương $(u, i)$ và $M_{n}$ món $j$ lấy mẫu trong các món $u$ chưa dùng, cross-entropy coi việc tìm đúng $i$ là bài toán phân loại $M_{n}+1$ lớp:", keep=True)
    eq_ce = r.eq("L_{CE} = -\\log \\frac{\\exp(s(u, i))}{\\exp(s(u, i)) + \\sum_{j} \\exp(s(u, j))}")
    r.p(f"Khi $M_{{n}}$ = 1, biến đổi đại số cho thấy {eq_ce} đúng bằng mất mát BPR [11]:", keep=True)
    r.eq("-\\log \\frac{e^{a}}{e^{a} + e^{b}} = -\\log \\frac{1}{1 + e^{-(a-b)}} = -\\log \\sigma(a - b)")
    r.p("Vì vậy BPR dùng trong bài báo gốc của LightGCN, SGL, SimGCL là trường hợp riêng của cross-entropy. Hàm mất mát softmax trên tập ứng viên của GraphRAG-IRL [2] cũng có dạng này. Báo cáo chạy các mô hình cơ sở với $M_{n}$ = 1 cho đúng bài báo gốc, còn mô hình đề xuất dùng $M_{n}$ > 1, đúng hướng \"contrastive loss + cross-entropy\" của đề tài.")
    pos, n1, n2 = torch.tensor([3.5]), torch.tensor([[1.2]]), torch.tensor([[1.2, 3.0]])
    r.p(f"Ví dụ số. Cho $s(u, i)$ = 3,5. Với một mẫu âm điểm 1,2: $L_{{CE}}$ = -log σ(2,3) = {n(float(rec_loss(pos, n1)),4)}. Nếu thêm mẫu âm điểm 3,0 (gần điểm dương): $L_{{CE}}$ = {n(float(rec_loss(pos, n2)),4)}. Mẫu âm khó làm mất mát tăng mạnh, nên nhiều mẫu âm cho tín hiệu cập nhật tốt hơn nhưng tốn thêm tính toán.")
    r.p("Tham số học duy nhất là $E^{(0)}$ nên điều chuẩn chỉ tính trên các hàng của $E^{(0)}$ có trong batch. Mất mát tổng là:", keep=True)
    r.eq("L = L_{CE} + \\lambda L_{CL} + \\beta L_{reg},    L_{reg} = \\frac{1}{2B} \\lVert E^{(0)}_{batch} \\rVert_{F}^{2}")
    r.p("Hình 2.8 mô tả một vòng huấn luyện. Ma trận $\\hat{A}$ và dữ liệu tương tác nằm sẵn trên GPU, mẫu âm được lấy bằng tensor nên không có vòng lặp Python theo từng mẫu. Bảng 2.1 là thông số huấn luyện của mô hình đề xuất.", keep=True)
    r.fig(fig_dir / "hinh_2_7_huan_luyen.png", "Một vòng huấn luyện theo batch trên GPU")
    f = lambda x: str(x).replace(".", ",")
    rows = [
        ["Số chiều", "$d$", cfg["dim"], "Theo các bài báo gốc"],
        ["Số tầng", "$L$", cfg["n_layers"], "Theo các bài báo gốc"],
        ["Kích thước batch", "$B$", cfg["batch_size"], "Theo các bài báo gốc"],
        ["Tốc độ học, thuật toán", "$\\eta$", "0,001; Adam", "Theo các bài báo gốc"],
        ["Hệ số điều chuẩn", "$\\beta$", f(cfg["reg"]), "Dò trên tập val"],
        ["Trọng số tương phản", "$\\lambda$", f(cfg["cl_weight"]), "Dò trên tập val"],
        ["Độ lớn nhiễu", "$\\varepsilon$", f(cfg["eps"]), "Theo bài báo gốc"],
        ["Nhiệt độ", "$\\tau$", f(cfg["tau"]), "Theo bài báo gốc"],
        ["Số mẫu âm", "$M_{n}$", cfg["negatives"], "Giá trị cố định"],
        ["Loại cạnh dùng", "", str(cfg.get("graph", "")), "Dò trên tập val"],
        ["Hệ số cạnh thuộc tính", "", f(cfg.get("attr_w", "")), "Dò trên tập val"],
        ["Dừng sớm", "", f"{cfg['patience']} lần đánh giá, mỗi {cfg['eval_every']} epoch", "Theo Recall@20 trên val"],
    ]
    r.table(["Tham số", "Ký hiệu", "Giá trị của GNN+GCL (đồ thị thuộc tính)", "Cách chọn"], rows, "Thông số huấn luyện của mô hình đề xuất", widths=[4.6, 1.6, 4.8, 5])

    r.h("2.5. Tích hợp RAG cho hội thoại")
    r.p("Đầu vào là $q_{t}$, $H_{t-1}$, kho $\\mathcal{D}$ và biểu diễn Item. Xử lý gồm truy xuất, đa dạng hóa, gợi ý, ghép prompt và sinh phản hồi. Đầu ra là $(r_{t}, L_{t})$. Hình 2.9 là toàn bộ luồng.", keep=True)
    r.fig(fig_dir / "hinh_2_8_rag.png", "Luồng RAG và sinh phản hồi")
    r.p("Truy vấn gồm 3 lượt gần nhất để giữ ngữ cảnh cho các câu như \"phim đó thì sao\". Truy vấn được mã hóa thành $v_{q}$ rồi tìm trong ChromaDB (chỉ mục HNSW [12]) $m$ = 20 đoạn có cosine cao nhất, trên các vector đã chuẩn hóa theo (2.2). Vector DB này là cơ sở dữ liệu lưu các đoạn hội thoại cùng vector của chúng.")
    r.p("Nếu chỉ lấy theo cosine thì các đoạn đầu thường gần giống nhau. MMR [13] chọn lần lượt đoạn cân bằng giữa độ liên quan và độ khác so với các đoạn đã chọn $S$:", keep=True)
    r.eq("d^{*} = \\arg\\max_{d \\notin S} [ \\lambda_{m} \\text{sim}(v_{q}, v_{d}) - (1 - \\lambda_{m}) \\max_{d' \\in S} \\text{sim}(v_{d}, v_{d'}) ]")
    r.p(f"Ví dụ số ($\\lambda_{{m}}$ = 0,7). Đã chọn $d_{{1}}$. Ứng viên $d_{{2}}$ có độ liên quan 0,90 nhưng giống $d_{{1}}$ tới 0,95, điểm là {n(0.7*0.9-0.3*0.95)}. Ứng viên $d_{{3}}$ có độ liên quan 0,70 và giống $d_{{1}}$ 0,30, điểm là {n(0.7*0.7-0.3*0.3)}. MMR chọn $d_{{3}}$ dù độ liên quan thấp hơn.")
    r.p("Khi khách là người mới, như người dùng của tập test trong ReDial không có trong dữ liệu train, thì chưa có $z_{u}$. Biểu diễn khi đó suy ra từ các Item đã nhắc trong ngữ cảnh $I_{ctx}$, rồi chấm điểm như thường và loại các Item đã nhắc:", keep=True)
    r.eq("q_{u} = \\frac{1}{|I_{ctx}|} \\sum_{i \\in I_{ctx}} z_{i},    s(i) = q_{u}^{T} z_{i}")
    r.p("Khi chưa nhắc Item nào thì không có tín hiệu cá nhân và hệ thống dùng độ phổ biến. Việc suy từ thực thể đã nhắc gần với cách G-CRS [1] dùng thực thể làm điểm xuất phát, nhưng ở đây là trung bình embedding đã học thay vì PageRank.")
    r.p("Prompt gồm năm khối, ứng với yêu cầu của đề tài (hội thoại liên quan, Top-N món gợi ý, tóm tắt truy vấn) cộng với chỉ thị và hội thoại đang diễn ra:", keep=True)
    r.table(["Khối", "Nội dung", "Nguồn"], [
        ["1", "Chỉ thị vai trò và định dạng trả lời (REPLY, MOVIES)", "Cố định"],
        ["2", "Hội thoại hiện tại, tối đa 8 lượt gần nhất", "$H_{t-1}$"],
        ["3", "3 đoạn hội thoại liên quan nhất", "$C_{t}$, RAG + MMR"],
        ["4", "Danh sách 10 Item cá nhân hóa", "$I_{t}$, GNN+GCL"],
        ["5", "Câu hỏi mới nhất của người dùng", "$q_{t}$"],
    ], "Cấu trúc prompt", widths=[1.5, 10, 4.5])
    r.p("LLM (Gemini) trả về câu trả lời và danh sách Item, được tách để đo riêng. Prompt có yêu cầu ưu tiên Item trong danh sách, nhưng hệ thống không có bước kiểm tra sau khi sinh, nên LLM vẫn có thể nhắc Item ngoài danh sách. Tỷ lệ này được đo ở mục 2.6.2.5.")

    r.h("2.6. Kiểm thử phương pháp đề xuất")
    r.h("2.6.1. Dữ liệu thực nghiệm", 3)
    r.p("Có nhiều bộ dữ liệu công khai cho bài toán hội thoại gợi ý. Bảng 2.2 liệt kê các bộ có liên quan. Thực nghiệm của báo cáo dùng ReDial cho hội thoại và Food.com cho gợi ý món ăn. OpenDialKG và INSPIRED chỉ nêu để so sánh, nhóm chưa chạy trên chúng.", keep=True)
    r.table(["Bộ dữ liệu", "Nội dung", "Quy mô", "Đặc thù", "Dùng ở đây"], [
        ["ReDial [3]", "Hội thoại gợi ý phim, tiếng Anh, thu trên Amazon Mechanical Turk", "11.348 hội thoại (10.006 train, 1.342 test)", "Mỗi lượt gợi ý có nhãn Item đã xem, thích hay không", "Có"],
        ["OpenDialKG [4]", "Hội thoại về phim, sách, thể thao, nhạc, gắn đường đi trên đồ thị tri thức", "khoảng 15.000 hội thoại, 91.000 lượt; đồ thị 100.813 thực thể, 1.190.658 bộ ba", "Mỗi lượt gắn đường đi trên đồ thị; giấy phép CC-BY-NC", "Không"],
        ["INSPIRED (theo [1])", "Hội thoại gợi ý phim có chiến lược xã hội", "999 hội thoại", "Quy mô nhỏ", "Không"],
        ["Food.com [17]", "Đánh giá công thức nấu ăn, 2000 đến 2018, không có hội thoại", f"{dot(ds_food['raw']['users'])} người dùng, {dot(ds_food['raw']['items'])} công thức, {dot(ds_food['raw']['interactions'])} đánh giá", "Có nguyên liệu, thẻ, dinh dưỡng của từng món", "Có"],
    ], "Các bộ dữ liệu công khai liên quan", widths=[2.4, 4.2, 3.8, 4, 1.6], size=9)
    r.p("Food.com lấy từ Kaggle (shuyangli94/food-com-recipes-and-user-interactions), gồm hai file RAW_interactions.csv và RAW_recipes.csv, do nhóm Majumder và cộng sự công bố cùng bài báo EMNLP 2019 [17]. ReDial lấy từ file redial_dataset.zip trên trang chính thức redialdata.github.io/website, giấy phép CC BY 4.0. Cả hai bộ được tải từ nguồn gốc, không dùng bản chép lại của bên thứ ba. Các bản chép lại mà nhóm thử trước đó thiếu cột mã công thức hoặc bị cắt ngắn nên không dùng được.")
    t = ds_redial["test"]
    w = ds_redial["train"]
    fmt = dot
    r.table(["Thuộc tính", "Food.com sau lọc", "Thuộc tính", "ReDial train", "ReDial test"], [
        ["Người dùng", fmt(ds_food["n_users"]), "Hội thoại", fmt(w["conversations"]), fmt(t["conversations"])],
        ["Item (món)", fmt(ds_food["n_items"]), "Người tìm phim", fmt(w["seekers"]), fmt(t["seekers"])],
        ["Tương tác", fmt(ds_food["n_interactions"]), "Tin nhắn", fmt(w["messages"]), fmt(t["messages"])],
        ["Độ thưa", n(ds_food["sparsity_percent"], 2) + "%", "Phim", fmt(w["movies"]), fmt(t["movies"])],
        ["Bậc TB người dùng", n(ds_food["avg_user_degree"], 1), "Lượt gợi ý", fmt(w["recommendation_turns"]), fmt(t["recommendation_turns"])],
        ["Bậc TB Item", n(ds_food["avg_item_degree"], 1), "Item đúng/lượt", n(w["avg_gold_per_turn"], 2), n(t["avg_gold_per_turn"], 2)],
    ], "Thống kê hai bộ dữ liệu dùng trong thực nghiệm (đếm từ dữ liệu thật, results/dataset_*.json)", widths=[2.9, 3, 3, 3.4, 3.4])
    r.p(f"Food.com gốc có {dot(ds_food['raw']['interactions'])} đánh giá. Sau khi chỉ giữ đánh giá từ 4 sao còn {dot(ds_food['after_rating_filter']['interactions'])}, và sau lọc k-core còn {dot(ds_food['n_interactions'])} đánh giá của {dot(ds_food['n_users'])} người dùng. Cả {dot(ds_food['items_found_in_recipes'])} món sau lọc đều có nguyên liệu và thẻ trong RAW_recipes.csv. Bộ này là công thức nấu ăn, người dùng đánh giá sau khi nấu, nên không hoàn toàn giống hành vi gọi món ở nhà hàng.")
    r.p(f"Đặc thù cần lưu ý trên ReDial: {t['seekers_also_in_train']} người tìm phim ở test xuất hiện trong train nên biểu diễn phải suy từ ngữ cảnh (công thức ở mục 2.5). Có {n(t['gold_also_in_train_pct'],1)}% Item đúng của test nằm trong danh mục phim của train, nên Recall không thể vượt mức này. Có {fmt(t['turns_without_context_movie'])} trong {fmt(t['recommendation_turns'])} lượt gợi ý chưa nhắc phim nào trước đó, nên ở các lượt này mọi mô hình gợi ý đều không có tín hiệu cá nhân.")

    r.h("2.6.2. Môi trường và phương pháp thực nghiệm", 3)
    r.h("2.6.2.1. Môi trường thực nghiệm", 4)
    r.table(["Thành phần", "Cấu hình"], [
        ["Phần cứng", "GPU NVIDIA GeForce RTX 3050 Laptop, 4 GB VRAM"],
        ["Hệ điều hành, Python", "Windows 11, Python 3.11.4"],
        ["Học sâu", "PyTorch 2.5.1 + CUDA 12.1, ma trận thưa CSR"],
        ["Đồ thị", "NetworkX 3.6.1 (dựng, thống kê, vẽ)"],
        ["RAG", "sentence-transformers 5.1.2 (all-MiniLM-L6-v2), ChromaDB 1.5.9"],
        ["LLM", "Google Gemini qua google-genai (tên model lưu trong results/redial/generate_meta.json)"],
        ["Độ đo hội thoại", "sacrebleu 2.6.0, rouge-score"],
    ], "Môi trường thực nghiệm", widths=[4.5, 11.5])

    r.h("2.6.2.2. Chia dữ liệu và thiết lập siêu tham số", 4)
    r.p("Hình 2.10 thể hiện cách chia dữ liệu và đánh giá trên hai bộ.", keep=True)
    r.fig(fig_dir / "hinh_2_9_danh_gia.png", "Luồng chia dữ liệu và đánh giá")
    r.p(f"Với Food.com, tương tác của từng người dùng được chia ngẫu nhiên 80% train, 10% val, 10% test, seed cố định {ds_food['split_seed']}, cho {fmt(ds_food['n_train'])} / {fmt(ds_food['n_val'])} / {fmt(ds_food['n_test'])} tương tác. Chia theo từng người dùng để ai cũng có dữ liệu ở cả ba tập. Đây không phải chia theo thời gian, nên kết quả chưa phản ánh việc dự đoán tương lai. Mỗi mô hình chạy nhiều seed khởi tạo trên cùng một phép chia và báo cáo trung bình ± độ lệch chuẩn. Siêu tham số được dò trên val với seed 0 cho mọi mô hình bằng cùng tiêu chí (Recall@20), trên các lưới ghi trong results/tuning_foodcom_k10.json. Tập test chỉ dùng một lần ở cuối.")
    r.p("Khi đánh giá, mỗi người dùng được xếp hạng trên toàn bộ Item chứ không lấy mẫu ứng viên, sau khi loại Item đã thấy (loại train khi đánh giá val, loại train và val khi đánh giá test). Cách này khó hơn giao thức 100 ứng viên của GraphRAG-IRL [2], nên số liệu của hai bên không đặt cạnh nhau được.")
    r.p("Với ReDial, đồ thị hội thoại – phim dựng từ train_data.jsonl, cạnh là phim được nhắc và không bị người dùng chê. Mỗi lượt gợi ý trong test là một mẫu: đầu vào là ngữ cảnh trước đó, đáp án là câu trả lời thật và các phim mới được gợi ý ở lượt đó. Xếp hạng gợi ý đo trên mọi lượt của test, còn sinh phản hồi bằng Gemini lấy ngẫu nhiên 200 lượt dự định (thực tế đánh giá chung được 97 lượt do hết hạn mức API, xem mục 2.6.2.5), mỗi hội thoại tối đa một lượt, seed 2026.")

    r.h("2.6.2.3. Độ đo thực nghiệm", 4)
    r.p("Về độ chính xác gợi ý, gọi $T_{u}$ là tập Item đúng của $u$ trong test và $L_{u}^{K}$ là danh sách Top-K. Các độ đo lấy trung bình trên người dùng:", keep=True)
    r.eq("\\text{Precision@K} = \\frac{|L_{u}^{K} \\cap T_{u}|}{K},    \\text{Recall@K} = \\frac{|L_{u}^{K} \\cap T_{u}|}{|T_{u}|}")
    r.eq("\\text{NDCG@K} = \\frac{\\text{DCG@K}}{\\text{IDCG@K}},    \\text{DCG@K} = \\sum_{k=1}^{K} \\frac{\\text{hit}(k)}{\\log_{2}(k+1)}")
    r.eq("\\text{MRR@K} = \\frac{1}{\\text{rank}_{u}},    \\text{HitRate@K} = 1 \\text{ nếu có ít nhất một Item đúng trong Top-K}")
    r.p("IDCG@K là DCG khi xếp $\\min(|T_{u}|, K)$ Item đúng lên đầu. $\\text{rank}_{u}$ là hạng của Item đúng đầu tiên, và MRR@K = 0 nếu không có trong Top-K.")
    dcg = 1 / math.log2(3) + 1 / math.log2(5)
    idcg = 1 + 1 / math.log2(3)
    r.p(f"Ví dụ số. Giả sử $|T_{{u}}|$ = 2 và Top-5 đúng ở hạng 2 và 4. Khi đó Precision@5 = 2/5 = 0,4; Recall@5 = 2/2 = 1; MRR@5 = 1/2 = 0,5; DCG@5 = 1/log₂3 + 1/log₂5 = {n(dcg,4)}; IDCG@5 = 1 + 1/log₂3 = {n(idcg,4)}; NDCG@5 = {n(dcg/idcg,4)}.")
    r.p("Ngoài độ chính xác, ba độ đo sau cho biết hệ thống có chỉ gợi ý vài Item phổ biến hay không:", keep=True)
    r.eq("\\text{Coverage@K} = \\frac{|\\cup_{u} L_{u}^{K}|}{N},    \\text{Novelty@K} = \\frac{1}{K} \\sum_{i \\in L_{u}^{K}} -\\log_{2} \\frac{d(i)}{M}")
    r.eq("\\text{Diversity@K} = 1 - \\frac{1}{K(K-1)} \\sum_{i \\neq j \\in L_{u}^{K}} \\cos(f_{i}, f_{j})")
    r.p("trong đó $d(i)$ là số người dùng có $i$ trong train, $f_{i}$ là biểu diễn cố định 64 chiều của Item lấy từ SVD ma trận train và dùng chung cho mọi mô hình để so sánh công bằng. Ví dụ, Item có $d(i)$ = 50 trên $M$ = 5.000 người dùng có độ mới -log₂(0,01) ≈ 6,64 bit. Mức cải thiện tính theo:", keep=True)
    r.eq("\\text{Improvement} = 100\\% \\times \\frac{\\text{Đề xuất} - \\text{Cơ sở}}{\\text{Cơ sở}}")
    r.p("Về chất lượng hội thoại, câu sinh $h$ được so với câu thật $g$ của người tư vấn:", keep=True)
    r.eq("\\text{BLEU-4} = \\text{BP} \\cdot \\exp(\\frac{1}{4} \\sum_{n=1}^{4} \\log p_{n}),    \\text{BP} = \\min(1, e^{1 - |g|/|h|})")
    r.eq("\\text{ROUGE-L} = \\frac{2 P R}{P + R},    P = \\frac{\\text{LCS}(g, h)}{|h|},    R = \\frac{\\text{LCS}(g, h)}{|g|}")
    r.eq("\\text{Distinct-n} = \\frac{\\text{số n-gram khác nhau}}{\\text{tổng số n-gram}}")
    r.p("trong đó $p_{n}$ là tỷ lệ n-gram của $h$ có trong $g$ và LCS là độ dài chuỗi con chung dài nhất. Ví dụ ROUGE-L: $g$ = \"you should watch it\", $h$ = \"you must watch it\", LCS = 3 từ, $P$ = $R$ = 3/4 nên ROUGE-L = 0,75. Ví dụ Distinct-1: câu \"good good movie\" có 2 từ khác nhau trên 3 từ, được 0,667. BLEU và ROUGE so khớp từ với một câu tham chiếu duy nhất, trong khi một lượt thoại có nhiều cách trả lời đúng, nên hai độ đo này thường thấp và chỉ dùng để so sánh giữa các hệ thống. Vì vậy báo cáo đo thêm Recall@K của phim và tỷ lệ tên phim có trong danh mục.")
    r.p("Về đánh giá bởi con người (human evaluation), nhóm chưa thực hiện khảo sát với người chấm thật nên báo cáo không có số liệu ở mục này. Bảng điểm có trong bản báo cáo trước không có dữ liệu gốc nên đã bỏ. Phiếu chấm và bảng tổng hợp đã chuẩn bị sẵn trong docs/human_eval/ để dùng khi có người chấm.")

    r.h("2.6.2.4. Các phương pháp cơ sở để so sánh", 4)
    r.table(["Phương pháp", "Nhóm", "Ý tưởng", "Mục đích so sánh"], [
        ["Popularity", "Không cá nhân hóa", "Xếp theo số tương tác của Item", "Mức sàn"],
        ["BPR-MF [11]", "Phân rã ma trận", "$s(u, i)$ là tích vô hướng, không lan truyền, $M_{n}$ = 1", "Tác dụng của đồ thị"],
        ["LightGCN [8]", "GNN", "Mục 2.4.1, $M_{n}$ = 1", "GNN không có học tương phản"],
        ["SGL [10]", "GNN+GCL", "Góc nhìn bằng xóa cạnh, $M_{n}$ = 1", "Cách tạo góc nhìn khác"],
        ["SimGCL [9]", "GNN+GCL", "Mục 2.4.2, $M_{n}$ = 1", "Đúng bài báo gốc"],
        ["GNN+GCL (đồ thị U–I)", "Biến thể", "SimGCL với $L_{CE}$ nhiều mẫu âm, đồ thị chỉ người dùng – Item", "Tác dụng của cross-entropy"],
        ["GNN+GCL (đồ thị thuộc tính)", "Đề xuất (khối xếp hạng của GNN+GCL+RAG)", "Như trên, đồ thị có thêm nút nguyên liệu và thẻ; cấu hình chọn trên validation không dùng cạnh Item–Item", "Tác dụng của đồ thị thuộc tính"],
    ], "Các phương pháp gợi ý trên Food.com", widths=[3.2, 2.8, 6, 4])
    r.p("Trên ReDial, ba hệ thống hội thoại dùng cùng một model Gemini và chỉ khác prompt: Vanilla LLM (khối 1, 2, 5), Vanilla RAG (khối 1, 2, 3, 5) và GNN+GCL+RAG (đủ 5 khối). Vanilla LLM cho biết LLM không có tri thức ngoài làm được gì, Vanilla RAG đo tác dụng của ngữ cảnh truy xuất, còn hệ thống đầy đủ đo thêm tác dụng của Top-N từ đồ thị.")
