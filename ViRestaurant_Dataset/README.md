# ViRestaurant: bộ dữ liệu nhà hàng Việt mô phỏng

Tự xây dựng theo yêu cầu mục 8 của GVHD (dữ liệu tiếng Việt, đúng miền nhà hàng). Sinh bằng `python -m crs.vi_restaurant` (seed 2026).
Mọi luật và tham số nằm ở đầu file `crs/vi_restaurant.py`; số thống kê ở `results/dataset_vi_restaurant.json`.

**Đây là dữ liệu MÔ PHỎNG.** Nó kiểm tra phương pháp trên đúng miền nhà hàng Việt (thực đơn, ràng buộc dị ứng và ăn chay, giờ ăn, gọi lại món),
nhưng không thay dữ liệu khách thật. Mô hình chỉ có thể học lại những quy luật đã cài vào bộ sinh, nên kết luận chính về
chất lượng mô hình vẫn dựa trên Food.com và ReDial.

## Các file

| File | Nội dung |
|---|---|
| `menu.csv` | 300 món: tên, danh mục, giá, mô tả, nguyên liệu chính, chất gây dị ứng, độ cay 0–3, chay, loại thịt, khẩu phần, còn/hết, nguồn |
| `customers.csv` | 1.000 khách: ăn chay, dị ứng, mức chịu cay, ngân sách, cỡ nhóm thường đi, tỉ lệ ăn trưa, số lần đến |
| `orders.csv` | lượt ăn: mã, khách, thời điểm, số người, bữa trưa/tối |
| `order_items.csv` | món trong từng lượt ăn |
| `reviews.csv` | đánh giá 1–5 sao cho khoảng 30% món đã gọi |
| `interactions.csv` | cặp (khách, món) dùng cho mô hình gợi ý: đã gọi ít nhất một lần, bỏ cặp có điểm trung bình ≤ 2 sao |

## Quy trình xây dựng

1. **Thực đơn.**
   - 92 món do nhóm tự soạn (`crs/vi_dialog.py`).
   - 208 món lấy từ ViFoodRec (`foods.csv`, Tran et al., PACLIC 2024):
     - xếp danh mục theo từ khóa trong tên;
     - bỏ tên kiểu công thức nấu ("…đơn giản", "…lò vi sóng");
     - lấy mẫu theo hạn mức mỗi danh mục.
   - Với món ViFoodRec, các trường thực đơn được suy từ nguyên liệu bằng luật:
     - dị ứng (tôm, cua, cá, trứng, sữa, đậu phộng, mè, đậu nành, gluten…);
     - độ cay (số nguyên liệu ớt, sa tế, chữ "cay" trong tên);
     - loại thịt.
   - Giá = giá gốc danh mục × hệ số loại thịt × nhiễu log-normal 12%. 3% món đặt "hết".
2. **Khách.** Hồ sơ quan sát được lấy mẫu theo tỉ lệ cố định: 6% ăn chay, 32% có dị ứng, mức chịu cay 0–3, ngân sách thấp/vừa/cao, cỡ nhóm 1–6. Sở thích ẩn gồm:
   - phân phối Dirichlet trên loại thịt và danh mục;
   - vector khẩu vị 8 chiều.
3. **Lượt ăn.**
   - Số lần đến theo log-normal: trung vị 9, tối thiểu 3. Cuối tuần đông hơn. Trưa 11–13 giờ, tối 18–20 giờ.
   - Mỗi lượt, khách chọn món bằng Gumbel-top-k trên độ hữu dụng, chỉ trong các món không vi phạm dị ứng và ăn chay. Độ hữu dụng là tổng có trọng số của:
     - độ ngon của món;
     - độ phổ biến (thứ hạng Zipf);
     - hợp loại thịt, hợp danh mục;
     - khẩu vị ẩn;
     - phạt cay vượt sức chịu;
     - phạt giá theo ngân sách;
     - hợp bữa trưa/tối;
     - thói quen gọi lại.
   - Đồ uống (60% lượt) và tráng miệng (20%) chọn riêng. Đồ uống hợp món được cộng điểm, ví dụ bia với lẩu, trà đá với bún phở.
4. **Đánh giá.** 30% món đã gọi được chấm. Điểm = độ hữu dụng + nhiễu chuẩn (σ = 0,8), đổi ra sao theo tỉ lệ 4/6/18/30/42% cho 1–5 sao.

## Kiểm tra tín hiệu (so với ViFoodRec)

Phép đo trong `results/dataset_vi_restaurant.json`, mục `signal`:
- 10% món phổ biến nhất chiếm bao nhiêu tương tác;
- độ lệch chuẩn của điểm trung bình theo món, so với mức nhiễu;
- tương quan độ phổ biến món giữa hai nửa khách.

Cùng ba phép đo chạy trên ratings của ViFoodRec (tương tác = rating ≥ 4), kết quả ghi ở mục `signal_vifoodrec_same_checks` của cùng file.
ViFoodRec cho kết quả gần mức ngẫu nhiên ở cả ba phép đo; bộ này cho kết quả xa mức ngẫu nhiên.

## Hạn chế

- Quy luật hành vi do nhóm đặt ra, nên đơn giản và đều hơn khách thật.
- Món ViFoodRec là công thức nấu tại nhà. Tên, giá và khẩu phần đã được chuẩn hóa nhưng vẫn khác thực đơn nhà hàng thật.
- Luật suy dị ứng từ nguyên liệu có thể sót chất ẩn trong nước sốt.
