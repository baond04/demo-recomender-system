# Giải thích ngắn để bảo vệ với cô

Đọc kèm báo cáo. Mỗi mục trả lời một câu hỏi cô có thể hỏi. Con số thật nằm trong `results/*.json`.

## 1. Từ đầu đến cuối hệ thống làm gì?

Khi khách hỏi, hệ thống làm hai việc song song:

1. Tìm vài đoạn hội thoại cũ giống câu hỏi này (RAG).
2. Chấm điểm mọi Item cho khách này và lấy Top-N (GNN+GCL).

Hai kết quả được ghép vào một prompt, rồi LLM viết câu trả lời. Đây đúng là 3 bước cô nêu trong mail 21/8.

## 2. PCRS là gì?

Viết tắt của Personalized Conversational Recommender System do nhóm tự đặt. Cô không yêu cầu tên này, nên báo cáo gọi là "mô hình lai GNN+GCL+RAG" như cô viết. `pcrs/` chỉ là tên thư mục code.

## 3. LightGCN

- **Ý tưởng:** biểu diễn của một đỉnh được tính từ biểu diễn của các láng giềng. Sau L tầng, đỉnh nhận được thông tin từ các đỉnh cách nó L bước.
- **Vì sao gợi ý được Item chưa tương tác:** u1 và u2 cùng thích i1, u2 còn thích i2. Sau 3 tầng, thông tin i2 → u2 → i1 → u1 tới được u1, nên điểm s(u1, i2) tăng.
- **Vì sao gọi là Light:** bỏ ma trận trọng số và hàm kích hoạt của GCN, vì đỉnh chỉ có ID, không có đặc trưng đầu vào để biến đổi.
- **Vì sao chuẩn hóa D^(-1/2) A D^(-1/2):** để đỉnh nhiều cạnh không lấn át. Cạnh tới Item phổ biến có trọng số nhỏ hơn.
- **Tham số học duy nhất:** E⁰. Các tầng sau chỉ là phép nhân với ma trận cố định.

## 4. SimGCL, và hình cũ sai ở đâu

- **Mục đích của học tương phản:** thêm một mục tiêu ngoài xếp hạng: hai phiên bản của cùng một đỉnh thì gần nhau, các đỉnh khác nhau thì xa nhau. Biểu diễn nhờ đó trải đều hơn.
- **SGL khác SimGCL:** SGL xóa cạnh rồi dựng lại đồ thị mỗi epoch, còn SimGCL thêm nhiễu vào biểu diễn nên không đổi đồ thị.
- **Công thức đúng:** Δ = ε · (ρ/‖ρ‖₂) ⊙ sign(e), với ρ ~ U(0,1)^d.
- **Vì sao có sign(e):** để nhiễu cùng dấu với e ở từng chiều. Biểu diễn chỉ lệch một góc nhỏ, không sang góc phần tư khác.
- **Vì sao chuẩn hóa ρ:** để độ dài nhiễu đúng bằng ε.
- **Nhiễu thêm ở đâu:** ở mỗi tầng, không chỉ ở cuối. Hai góc nhìn rút nhiễu độc lập.
- **Khác LightGCN:** SimGCL bỏ tầng 0 khi gộp.

Bản cũ có hai lỗi:

- Hình 2.6 vẽ z' = z + ε·sign(Δz). Nhiễu này không phụ thuộc dấu của z, và có độ dài ε√d chứ không phải ε.
- Công thức (2.21) dùng δ ~ U(-1,1)^d và không có sign(e), nên nhiễu có thể ngược dấu với e.

## 5. InfoNCE

Trong một batch, với mỗi đỉnh v: cặp dương là (z'_v, z''_v), cặp âm là (z'_v, z''_w) với w khác v. Thực chất đây là cross-entropy, trong đó nhãn đúng là chính đỉnh đó, nằm trên đường chéo ma trận sim. Code chỉ cần 2 dòng: nhân ma trận rồi `F.cross_entropy`.

- **Vì sao theo batch:** tính trên toàn đồ thị tốn N×N, GPU 4 GB không chịu nổi và cũng không cần thiết.
- **Vai trò của τ:** τ nhỏ làm mất mát tập trung vào các cặp âm khó (sim cao).

## 6. Cross-entropy và BPR có gì khác?

Cô yêu cầu contrastive + cross-entropy. Hai bài báo cô gửi không dùng đúng tổ hợp này: G-CRS không huấn luyện gì (training-free), còn GraphRAG-IRL dùng softmax trên tập ứng viên.

Điểm quan trọng: BPR chính là cross-entropy với 1 mẫu âm.

-log(e^a / (e^a + e^b)) = -log(1 / (1 + e^-(a-b))) = -log σ(a - b)

Do đó các mô hình cơ sở dùng M = 1, đúng bài báo gốc. Mô hình đề xuất dùng M > 1. `tests/test_core.py` có kiểm tra đẳng thức này.

## 7. RAG

- **Vì sao mã hóa thành vector:** để tìm theo nghĩa, không theo từ khóa.
- **Vì sao chuẩn hóa độ dài:** khi đó tích vô hướng chính là cosine.
- **Vì sao dùng MMR:** các đoạn gần câu hỏi nhất thường giống nhau. MMR trừ điểm đoạn giống các đoạn đã chọn, nên ngữ cảnh đa dạng hơn.
- **HNSW:** chỉ mục gần đúng của ChromaDB, không phải so với mọi vector.

## 8. Vì sao hai bộ dữ liệu, và ReDial là phim?

- **Food.com** có tương tác nhưng không có hội thoại. **ReDial** có hội thoại nhưng về **phim**, tiếng Anh. Không có bộ công khai nào có cả hai cho nhà hàng.
- Phương pháp viết với Item tổng quát, nên áp dụng được cho cả hai.
- **Hai đồ thị riêng:** mô hình học trên Food.com không thể gợi ý phim, vì Item khác nhau. Trên ReDial, nhóm huấn luyện một đồ thị riêng hội thoại-phim từ `valid.jsonl`.
- **Fold-in:** người dùng ở test không có trong valid, nên không có sẵn z_u. Hệ thống suy ra bằng cách lấy trung bình biểu diễn các phim đã nhắc.
- Bộ dữ liệu của nhóm không có file train, chỉ có valid (2.002 hội thoại) và test (1.342 hội thoại).

## 9. Vì sao BLEU, ROUGE thấp?

Hai độ đo này so khớp từ với **một** câu tham chiếu. Câu trả lời khác từ nhưng hợp lý vẫn bị điểm thấp, đặc biệt khi gợi ý phim khác với người thật. Vì vậy chỉ nên so sánh giữa các hệ thống, và cần xem thêm Recall@K.

## 10. Những gì KHÔNG có trong hệ thống hiện tại

Nói thẳng nếu cô hỏi:

- Không có nút thuộc tính Item trong đồ thị, vì `recipes.csv` bị lỗi.
- Không có phân loại ý định, cảm xúc, hay trích khẩu vị và dịp ăn uống.
- Không có bước kiểm tra sau khi LLM sinh câu trả lời, nên LLM vẫn có thể nhắc Item ngoài danh sách. Báo cáo đo tỷ lệ này.
- Không có đánh giá của con người. Bảng trong bản cũ không có dữ liệu gốc nên đã bỏ.
- Chưa có tiếng Việt và menu nhà hàng thật. Thực nghiệm hội thoại là tiếng Anh về phim.
- Đặt bàn chưa được cài đặt.

## 11. Thay đổi so với bản báo cáo cũ

| Bản cũ | Bản mới |
|---|---|
| Có Zomato trong mô tả ReDial (cost for two, online_order) | Bỏ. ReDial mô tả đúng là phim |
| Temporal split 80/20 | Chia theo từng user 80/10/10, có validation |
| Recall@20 của PCRS là 0,0382 ở Bảng 2.1 nhưng 0,0002 ở Bảng 2.4 | Bỏ. Số mới lấy từ JSON |
| Human evaluation, tỷ lệ Intent, 10 ca đối thoại, bảng độ trễ | Bỏ vì không có code hay dữ liệu chứng minh |
| "Triệt tiêu hoàn toàn ảo giác", "vượt trội" | Bỏ. Chỉ nói điều đo được |
| LightGCN 2 tầng ở hình, 3 tầng ở bảng; đồ thị 3 phía | Thống nhất L = 3, đồ thị hai phía |
| Tài liệu [2] ghi sai tên tác giả | Đã sửa theo arXiv: Yudi Zhang, Jiaying Zhou |
| Số liệu thị trường Grand View, McKinsey không có nguồn kiểm tra | Thay bằng khảo sát có nguồn, ghi rõ giới hạn |
