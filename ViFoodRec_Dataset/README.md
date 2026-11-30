# ViFoodRec (bản sạch)

Nguồn: Tran, Dang, Dang, Huynh, "A New Dataset and Empirical Evaluation for Vietnamese Food Recommendation System", PACLIC 38 (2024), trang 35–45. https://aclanthology.org/2024.paclic-1.4 . Dữ liệu tải ngày 13/11/2026 từ https://github.com/QuocAn55/DS300 (thư mục `Data/Clean Dataset`). Repo không ghi giấy phép; chỉ dùng cho nghiên cứu, có trích dẫn.

- `foods.csv`: 4.000 món Việt crawl từ monngonmoingay.com và cooky.vn. 16 cột: food_id, dish_name, description, dish_type (Món mặn/Món chay), serving_size, cooking_time, ingredients, cooking_method, dish_tags, calories, fat, fiber, sugar, protein, image_link, nutrient_content.
- `ratings.csv`: 182.678 dòng (userId, foodId, rating 0–5 bước 0,5), 101 người dùng. Theo bài báo, khoảng 40% ô thiếu đã được điền bằng trung vị.

Dùng trong đồ án: `foods.csv` làm danh mục món tiếng Việt cho thực nghiệm RAG. `ratings.csv` **không** dùng để train; lý do và kiểm định ở `results/dataset_vifoodrec.json` (`python -m crs.vifood stats`).
