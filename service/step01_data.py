"""Bước 1. Chuẩn hóa đầu vào từ Spring Boot và tạo tài liệu món, thông tin quán."""
from service.schemas import Interaction, MenuItem, RestaurantInfo, RetrainRequest


def training_data(body: RetrainRequest | list[Interaction]) -> tuple[list[dict], list[MenuItem]]:
    """Chấp nhận cả payload cũ. Gộp cặp trùng, bảo toàn trọng số tính độ phổ biến."""
    rows, items = (body, []) if isinstance(body, list) else (body.interactions, body.items)
    weights = {}
    for row in rows:
        key = (row.customer_id, row.item_id)
        weights[key] = weights.get(key, 0.0) + row.weight
    pairs = [{"customerId": u, "itemId": i, "weight": w} for (u, i), w in weights.items()]
    return pairs, items


def item_to_text(it: MenuItem) -> str:
    spicy = f"cay mức {it.spicy_level}/3" if it.spicy_level else "không cay"
    status = "" if it.is_available else " Hôm nay đang hết món."  # để LLM trả lời đúng câu "còn món X không"
    return f"{it.name}. {it.category}. {it.description or ''}. Thẻ: {', '.join(it.tags)}. {spicy.capitalize()}. Giá {it.price} đồng.{status}"


def item_meta(it: MenuItem) -> dict:
    """Metadata lưu kèm vector trong ChromaDB (chỉ kiểu str, int, float, bool)."""
    return {"kind": "item", "item_id": it.id, "name": it.name, "category": it.category, "price": it.price, "spicy_level": it.spicy_level,
            "vegetarian": "chay" in [t.lower() for t in it.tags], "available": it.is_available}


def restaurant_docs(static_blocks: list[str], info: RestaurantInfo | None) -> list[str]:
    """Các mục thông tin nhà hàng, mỗi mục "Tiêu đề\\nNội dung". Mục cố định lấy từ restaurant_info.md; giờ mở cửa, liên hệ và
    quy định lấy theo trang Cài đặt (bảng settings của BE) nếu BE gửi, để quản lý đổi trên web thì trợ lý trả lời theo ngay."""
    blocks = {b.splitlines()[0].strip(): b for b in static_blocks}
    if info:
        if info.open_hours:
            blocks["Giờ mở cửa"] = f"Giờ mở cửa\nNhà hàng mở cửa {info.open_hours}."
        contact = [f"Tên nhà hàng: {info.name}." if info.name else "", f"Địa chỉ: {info.address}." if info.address else "",
                   f"Điện thoại: {info.phone}." if info.phone else ""]
        if any(contact):
            blocks["Liên hệ"] = "Liên hệ\n" + " ".join(x for x in contact if x)
        rules = [x.strip(" -•\t") for x in info.policies.splitlines() if x.strip(" -•\t")]
        if rules:
            blocks["Nội quy"] = "Nội quy\n" + " ".join(x if x.endswith((".", "!", "?")) else x + "." for x in rules)
    return list(blocks.values())
