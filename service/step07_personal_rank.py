"""Bước 7. Xếp hạng theo vector khách, món trong hội thoại hoặc độ phổ biến."""
import numpy as np


def personal_rank(model, customer_id: int | None, context_items: list[int], candidates: list[int], exclude: set[int]) -> tuple[list[int], str]:
    """Thứ tự món cho một khách (Thuật toán 2.4 của báo cáo):
    - khách đã có vector  -> xếp theo z_u · z_i ("gnn"), món khách CHƯA thử đứng trước món đã gọi (để giới thiệu món mới;
      món quen vẫn có thể lên đầu danh sách cuối nhờ thứ tự liên quan câu hỏi khi trộn RRF ở bước 8);
    - khách mới nhưng đã nhắc món trong hội thoại -> dùng trung bình vector các món đó làm sở thích tạm ("context");
    - còn lại -> theo độ phổ biến ("popularity")."""
    pool = [c for c in candidates if c not in exclude]
    if model.U is not None and customer_id in model.user_index:
        q, how = model.U[model.user_index[customer_id]], "gnn"
    else:
        ctx = [model.I[model.item_index[c]] for c in context_items if model.I is not None and c in model.item_index]
        q, how = (np.mean(ctx, axis=0), "context") if ctx else (None, "popularity")
    if q is None:
        return sorted(pool, key=lambda c: -model.popularity.get(c, 0)), how
    score = lambda c: float(model.I[model.item_index[c]] @ q) if c in model.item_index else -1e9
    tried = model.seen.get(customer_id, set()) if how == "gnn" else set()
    return sorted(pool, key=lambda c: (c in tried, -score(c), -model.popularity.get(c, 0))), how
