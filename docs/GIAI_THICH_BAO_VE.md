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

- **Food.com** (Kaggle, Majumder và cộng sự, EMNLP 2019) có tương tác và thuộc tính món (nguyên liệu, thẻ) nhưng không có hội thoại. **ReDial** (bản chính thức, CC BY 4.0) có hội thoại nhưng về **phim**, tiếng Anh. Không có bộ công khai nào có cả hai cho nhà hàng.
- Phương pháp viết với Item tổng quát, nên áp dụng được cho cả hai.
- **Hai đồ thị riêng:** mô hình học trên Food.com không thể gợi ý phim, vì Item khác nhau. Trên ReDial, nhóm huấn luyện một đồ thị hội thoại-phim từ tập train chính thức (10.006 hội thoại, 5.747 phim); tập test có 1.342 hội thoại.
- **Fold-in:** người dùng ở test không có trong train (không seeker nào trùng), nên không có sẵn z_u. Hệ thống suy ra bằng cách lấy trung bình biểu diễn các phim đã nhắc.
- ReDial không có thuộc tính phim, nên trên ReDial chỉ dùng bản đồ thị U–I của mô hình đề xuất.

## 9. Vì sao BLEU, ROUGE thấp?

Hai độ đo này so khớp từ với **một** câu tham chiếu. Câu trả lời khác từ nhưng hợp lý vẫn bị điểm thấp, đặc biệt khi gợi ý phim khác với người thật. Vì vậy chỉ nên so sánh giữa các hệ thống, và cần xem thêm Recall@K.

## 10. Những gì KHÔNG có trong hệ thống hiện tại

Nói thẳng nếu cô hỏi:

- Không có phân loại ý định hay cảm xúc. Trích thực thể (nguyên liệu, khẩu vị, dịp, thời gian) có trong `pcrs/entities.py` nhưng bằng từ điển và quy tắc, chưa phải mô hình học.
- Không có bước kiểm tra sau khi LLM sinh câu trả lời. Báo cáo chỉ đo tỉ lệ tên phim nằm trong danh mục.
- **Không có đánh giá của con người.** Phiếu chấm mù đã tạo (docs/human_eval/, 100 lượt) nhưng chưa có người chấm, nên không có số liệu.
- Chưa có tiếng Việt và thực đơn nhà hàng thật. Thực nghiệm hội thoại là tiếng Anh về phim.
- Đặt bàn chưa được cài đặt.
- Đồ thị thuộc tính chỉ có nguyên liệu và thẻ (1.688 và 388 nút), không có khẩu vị hay dịp ăn vì dữ liệu không có.

## 11. Kết quả chính và câu cô có thể hỏi

Số lấy từ `results/summary_foodcom_k10.json`, `results/ablation_foodcom_k10.json`, `results/redial/*.json`.

**Food.com, 5 seed, Recall@20:** Popularity 0,0488; BPR-MF 0,0531; LightGCN 0,0601; SGL 0,0610; SimGCL 0,0634; GNN+GCL đồ thị U–I 0,0623; GNN+GCL đồ thị thuộc tính (mô hình đề xuất) 0,0630.

- **"Mô hình của em có tốt hơn SimGCL không?"** Không kết luận được. NDCG@20 chênh 0,15%, Wilcoxon p = 0,96. Tốt hơn LightGCN thì có (Recall@20 +4,9%, NDCG@20 +6,7%, p < 0,001).
- **"Contrastive có tác dụng thật không?"** Có. LightGCN 0,0601, SimGCL với λ = 0 (chỉ bỏ tầng 0) 0,0603, SimGCL có InfoNCE 0,0634. Tức khoảng 92% mức tăng so với LightGCN đến từ InfoNCE. Tắt InfoNCE làm cả ba mô hình giảm, p < 0,01. (Kết quả này khác nhận định cũ trên dữ liệu mẫu là "một nửa"; dùng số mới.)
- **"Đồ thị thuộc tính có giúp không?"** Chưa chứng minh được. So với đồ thị U–I, NDCG@20 không khác biệt có ý nghĩa (p = 0,24). Biến thể "nút thuộc tính + cạnh Item–Item" đạt 0,0668, cao nhất, nhưng chỉ được thấy sau khi chạy test, không được chọn bằng validation, nên chỉ là kết quả ablation, cần kiểm lại. Chạy lại đúng cấu hình đề xuất cho 0,0631 so với 0,0630 (p = 0,029): đây là nhiễu giữa các lần chạy trên GPU, nên chênh cỡ 0,001 không có ý nghĩa.
- **"Vì sao λ nhỏ (0,005), khác bài báo?"** Dò trên validation: với mô hình U–I, λ = 0,005 cho 0,0642, λ = 0,02 cho 0,0641, λ = 0,1 cho 0,0630. Chênh nhỏ, giảm dần khi λ lớn. Lưới dừng ở 0,1 nên chưa thử λ lớn hơn.
- **"Vì sao M = 10 chứ không phải 50?"** Chọn trên validation: 0,0642 so với 0,0638. Chênh rất nhỏ, gần mức nhiễu, nên không khẳng định M = 10 vượt trội.
- **"Vì sao Popularity gần BPR-MF?"** 36,2% tương tác test thuộc 10% Item phổ biến nhất và chia ngẫu nhiên giữ nguyên phân bố đó. BPR-MF không lan truyền nên chỉ học từ cạnh trực tiếp.
- **"Điểm yếu lớn nhất?"** Thiên lệch phổ biến: 94,0% Top-20 thuộc 10% Item phổ biến nhất; 83,1% user không trúng Item nào. Coverage thấp hơn LightGCN khoảng 39%.
- **"Vì sao SimGCL tốn 3,05 lần LightGCN mỗi epoch?"** Mỗi batch lan truyền 3 lần: 1 cho gợi ý, 2 cho hai góc nhìn.
- **"Xếp hạng phim trên ReDial?"** 3.201 lượt, không LLM, Recall@10: Popularity 0,0596; RAG-only 0,1251; BPR-MF 0,1565; LightGCN 0,1672; SGL 0,1742; SimGCL 0,1743; GNN+GCL 0,1746. Ba mô hình GCL gần như bằng nhau.
- **"RAG và GNN có làm câu trả lời tốt hơn không?"** Trên 200 lượt Gemini thì chưa có bằng chứng. Recall@10: Vanilla LLM 0,168; Vanilla RAG 0,166; GNN+GCL+RAG 0,155 (danh sách GNN thuần 0,148). ROUGE-L 0,084 / 0,091 / 0,094. Khoảng tin cậy chồng lấn hoàn toàn. Khác biệt rõ duy nhất là độ bám danh mục: 99,9% tên phim thuộc danh mục so với khoảng 89%, tức ít tên phim bịa hơn. Không được nói hệ đầy đủ cải thiện độ chính xác gợi ý trong hội thoại.
- **"Sao GNN hơn RAG-only trên ReDial mà hội thoại lại không hơn?"** Xếp hạng đo trên 3.201 lượt, không có LLM. Hội thoại chỉ 200 lượt và LLM còn tự chọn, sắp lại phim. Hai phép đo khác nhau nên không mâu thuẫn.
- **"Một lần chạy trước cho 0,180 trên 97 lượt?"** Đó là mẫu nhỏ chưa đủ lượt, đã bỏ; số đúng là 200 lượt ở trên.

## 12. Thay đổi so với bản báo cáo cũ

| Bản cũ | Bản mới |
|---|---|
| Có Zomato trong mô tả ReDial (cost for two, online_order) | Bỏ. ReDial mô tả đúng là phim |
| Temporal split 80/20 | Chia theo từng user 80/10/10, có validation |
| Recall@20 của PCRS là 0,0382 ở Bảng 2.1 nhưng 0,0002 ở Bảng 2.4 | Bỏ. Số mới lấy từ JSON |
| Human evaluation, tỷ lệ Intent, 10 ca đối thoại, bảng độ trễ | Bỏ vì không có code hay dữ liệu chứng minh |
| "Triệt tiêu hoàn toàn ảo giác", "vượt trội" | Bỏ. Chỉ nói điều đo được |
| LightGCN 2 tầng ở hình, 3 tầng ở bảng; đồ thị 3 phía | Thống nhất L = 3, đồ thị hai phía (U–I) và bản mở rộng có nút thuộc tính |
| Tài liệu [2] ghi sai tên tác giả | Đã sửa theo arXiv: Yudi Zhang, Jiaying Zhou |
| Số liệu thị trường Grand View, McKinsey không có nguồn kiểm tra | Thay bằng khảo sát có nguồn, ghi rõ giới hạn |
| Dữ liệu mẫu tự dựng | Dữ liệu chính thức: Food.com (Kaggle), ReDial (redialdata.github.io) |
