"""Hợp đồng dữ liệu giữa Spring Boot BE và AI service.

Thuộc tính Python viết snake_case; JSON vào và ra là camelCase (alias) để khớp DTO phía Java.
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class Schema(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class MenuItem(Schema):
    id: int
    name: str
    description: str | None = ""
    price: int
    category: str = ""
    tags: list[str] = []
    ingredients: list[str] = []  # tên nguyên liệu trong công thức món (bảng recipe của BE): dùng để lọc dị ứng
    spicy_level: int = 0
    is_available: bool = True


class ChatTurn(Schema):
    role: str  # USER | ASSISTANT
    content: str
    item_ids: list[int] = []


class RestaurantInfo(Schema):
    """Thông tin nhà hàng quản lý sửa ở trang Cài đặt (bảng settings của BE, SettingsService.PublicInfo)."""
    name: str = ""
    address: str = ""
    phone: str = ""
    open_hours: str = ""
    policies: str = ""  # quy định, mỗi dòng một ý


class ChatRequest(Schema):
    message: str = Field(max_length=500)
    history: list[ChatTurn] = []
    customer_id: int | None = None
    allergy_tags: list[str] = []  # tên thẻ khách khai báo dị ứng, ví dụ "Đậu phộng"
    ordered_item_ids: list[int] = []  # món khách đã gọi trước đây
    free_tables: list[str] = []  # tóm tắt bàn trống hiện tại, BE tính sẵn
    menu: list[MenuItem]
    restaurant_info: RestaurantInfo | None = None  # None: dùng service/data/restaurant_info.md


class ChatResponse(Schema):
    reply: str
    item_ids: list[int]  # món được nhắc trong câu trả lời, đã hậu kiểm thuộc thực đơn
    dropped_names: list[str]  # tên LLM nhắc nhưng không có trong danh sách gợi ý (bị loại)
    intent: str
    sentiment: str
    constraints: dict
    ranking: str  # nguồn thứ tự cá nhân hóa: gnn | context | popularity | none
    llm: str
    latency_ms: int


class Interaction(Schema):
    customer_id: int
    item_id: int
    weight: float = 1.0


class RetrainRequest(Schema):
    """Dữ liệu huấn luyện lại: tương tác (view v_interactions) và thực đơn (để dựng nút thuộc tính của đồ thị)."""
    interactions: list[Interaction]
    items: list[MenuItem] = []
