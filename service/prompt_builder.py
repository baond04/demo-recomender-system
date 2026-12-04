"""Bước (6) trên Hình 2.1: PROMPT, NGỮ CẢNH GỬI LLM (khối M8).

Đầu vào: câu hỏi và lịch sử (bước 3), 3 đoạn ngữ cảnh (bước 4), món gợi ý đã lọc (bước 5).
Xử lý  : đóng gói 5 khối: [1] vai trò và luật, [2] hội thoại gần đây + ý định + ràng buộc, [3] ngữ cảnh truy xuất,
         [4] món gợi ý, [5] câu hỏi. Kèm câu mẫu dự phòng khi không gọi được LLM.
Đầu ra : chuỗi prompt gửi bước (7)."""
from __future__ import annotations

import re

from crs.constraints import HEALTH, PREGNANT_OR_CHILD, Constraints
from crs.textnorm import normalize, strip_accents
from service.schemas import ChatRequest, MenuItem


def describe_constraints(req: ChatRequest, c: Constraints) -> str:
    parts = []
    if c.exclude or req.allergy_tags:
        parts.append("tránh: " + ", ".join(dict.fromkeys(x.lower() for x in c.exclude + req.allergy_tags)))  # M7 đã gộp dị ứng hồ sơ vào exclude
    if c.include:
        parts.append("có: " + ", ".join(c.include))
    if c.vegetarian:
        parts.append("món chay")
    if c.no_spicy:
        parts.append("không cay")
    if c.max_price:
        parts.append(f"giá mỗi món không quá {c.max_price} đồng")
    if c.party_size:
        parts.append(f"{c.party_size} người")
    if c.pregnant_or_child:
        parts.append("có người mang bầu hoặc trẻ nhỏ (đã bỏ món sống/tái, có cồn, cay nhiều)")
    if c.health:
        parts.append("khách nhắc bệnh: " + ", ".join(c.health))
    if c.occasion:
        parts.append("dịp: " + c.occasion)
    if c.meal_time:
        parts.append("bữa: " + c.meal_time)
    return "; ".join(parts) or "không có"


OFF_TOPIC = ("Câu này có thể nằm ngoài chuyện nhà hàng. Nếu ngữ cảnh khối 3 trả lời được thì trả lời theo ngữ cảnh. Nếu không, nói thật "
             "là bạn không có thông tin về đúng điều khách hỏi (nhắc lại điều đó bằng lời của bạn), không đoán, không trả lời kiến thức "
             "ngoài nhà hàng, rồi mời khách một việc cụ thể bạn giúp được, gần với câu hỏi nhất. Không dùng câu chung chung kiểu "
             "\"nằm ngoài phạm vi\".")


def build_prompt(req: ChatRequest, intent: str, c: Constraints, context: list[str], items: list[MenuItem], sold_out: list[str] = (),
                 kind: str = "", asked_about: list[str] = (), hint: str = "", question: str | None = None) -> str:
    """kind: "off_topic" thì dặn LLM cách trả lời câu không trả lời được (thay cho câu từ chối chung).
    asked_about: tên món khách đang hỏi, code đã đổi "món thứ 2", "món đó" thành tên.
    hint: đáp án so sánh code đã tính ("rẻ nhất ..."); question: câu hỏi đã thay "món thứ N" bằng tên (mặc định câu của khách)."""
    hist = "\n".join(f"{'Khách' if t.role == 'USER' else 'Trợ lý'}: {t.content}" for t in req.history[-8:])
    lst = "\n".join(f"- {i.name} ({i.price:,}đ".replace(",", ".") + f"; {i.category}; thẻ: {', '.join(i.tags) or 'không'}; "
                    f"{f'cay mức {i.spicy_level}/3' if i.spicy_level else 'không cay'}): {i.description or ''}"
                    for i in items) or "(không có món phù hợp)"
    # bàn trống chỉ đưa vào khi khách hỏi bàn: có sẵn trong mọi prompt thì LLM tự kể bàn trống cả khi khách chỉ hỏi món
    tables = f"Bàn trống hiện tại: {', '.join(req.free_tables)}\n" if intent == "BAN_TRONG" and req.free_tables else ""
    return (
        "[1] Bạn là trợ lý của một nhà hàng Việt Nam. Trả lời bằng tiếng Việt, ngắn gọn, thân thiện, tối đa 4 câu; "
        "xưng \"mình\", gọi khách là \"bạn\". "
        "CHỈ được nhắc tên món có trong danh sách ở khối 4, không bịa món, giá hay khuyến mãi. Nếu khách hỏi đặt bàn thì "
        "nói tình trạng bàn trống và hướng dẫn đặt trên trang Đặt bàn; bạn không tự đặt bàn hay gọi món. "
        "Câu hỏi về giá, thành phần, độ cay hay so sánh món thì chỉ dựa vào thông tin món ở khối 4. "
        "Không tư vấn y tế. Không lặp lại lời thô tục. " + (OFF_TOPIC if kind == "off_topic" else
                                                           "Câu hỏi ngoài chủ đề nhà hàng thì từ chối lịch sự.") + "\n"
        "Định dạng: dòng đầu REPLY: <câu trả lời>, dòng sau ITEMS: <tên các món đã nhắc, cách nhau bằng dấu ;>\n\n"
        f"[2] Hội thoại gần đây:\n{hist or '(mở đầu)'}\nÝ định: {intent}. Ràng buộc: {describe_constraints(req, c)}\n"
        + (f"Phải nhắc khách ý sau:{notes(c, req.allergy_tags, req.message)}\n" if notes(c, req.allergy_tags, req.message) else "")
        + (f"Món khách đang hỏi tới (đã đổi \"món thứ N\", \"món đó\" thành tên): {'; '.join(asked_about)}\n" if asked_about else "")
        + (f"Kết quả so sánh đã tính từ thực đơn, trả lời đúng kết quả này: {hint}\n" if hint else "")
        + (f"Món khách hỏi hôm nay ĐÃ HẾT, phải nói rõ là hết: {', '.join(sold_out)}\n" if sold_out else "") + "\n"
        "[3] Ngữ cảnh truy xuất:\n" + "\n".join(f"- {x}" for x in context) + "\n"
        + tables
        + f"\n[4] Món gợi ý cho khách (đã lọc dị ứng, ràng buộc, món hết):\n{lst}\n\n[5] Câu hỏi: {question or req.message}"
    )


SCOPE = "Mình là trợ lý của nhà hàng: gợi ý món, trả lời về món, giờ mở cửa, đặt bàn và ghi nhận góp ý."


def notes(c: Constraints | None, saved: list[str] = (), message: str = "") -> str:
    """Câu nhắc thêm cho các trường hợp đặc biệt: bệnh, mang bầu/trẻ nhỏ, món phải tránh nói trong lúc chat.
    Chỉ nhắc điều khách nói ở câu hiện tại (message): ràng buộc nhớ từ lượt trước vẫn được lọc nhưng không nhắc lại mỗi lượt.
    saved: dị ứng đã lưu trong hồ sơ tài khoản; không nhắc "chỉ trong cuộc trò chuyện" cho các mục này."""
    if c is None:
        return ""
    t = strip_accents(normalize(message))
    now = lambda pat: re.search(strip_accents(pat), t)  # so trên dạng bỏ dấu: đúng cả câu gõ không dấu
    out = []
    health = [h for h in c.health if now(HEALTH[h])]
    if health:
        out.append(f"Với {', '.join(health)}, bạn nên hỏi ý kiến bác sĩ và báo nhân viên khi gọi món; mình không tư vấn y tế.")
    if c.pregnant_or_child and now(PREGNANT_OR_CHILD):
        out.append("Mình đã bỏ món sống/tái, có cồn và món cay nhiều.")
    said = [x for x in c.exclude if x not in {a.lower() for a in saved} and now(rf"(?<!\w){re.escape(x)}(?!\w)")]
    if said:
        out.append(f"Mình sẽ tránh {', '.join(said)} trong cuộc trò chuyện này; muốn lưu lâu dài, bạn thêm ở trang Tài khoản.")
    return (" " + " ".join(out)) if out else ""


def fallback_reply(intent: str, mood: str, req: ChatRequest, context: list[str], items: list[MenuItem], sold_out: list[str] = (),
                   c: Constraints | None = None, kind: str = "") -> str:
    """Câu mẫu theo ý định: trợ lý vẫn trả lời khi Gemini lỗi hoặc hết hạn mức.
    kind: "abusive" (lời thô tục), "off_topic" (ngoài chủ đề), "greeting" (chào hỏi) cho ý định KHAC."""
    if kind == "abusive":
        return "Mình xin ghi nhận. " + SCOPE + " Bạn cần mình giúp gì về bữa ăn không?"
    if kind == "off_topic":
        # chỉ dùng khi không gọi được LLM; có LLM thì câu trả lời do LLM viết theo OFF_TOPIC
        return "Mình chưa có thông tin về điều bạn hỏi nên không trả lời đoán. " + SCOPE
    if kind == "greeting" and not items:
        return "Chào bạn! " + SCOPE
    if intent == "BAN_TRONG":
        free = ("Hiện còn bàn: " + ", ".join(req.free_tables[:6]) + ". ") if req.free_tables else "Hiện chưa còn bàn trống. "
        return free + "Bạn đặt bàn trên trang Đặt bàn nhé."
    if intent == "THONG_TIN_NHA_HANG":
        return context[0] if context else "Bạn hỏi nhân viên giúp mình nhé."
    if intent == "PHAN_HOI":
        if mood == "TIEU_CUC":
            return "Cảm ơn bạn đã góp ý, nhà hàng đã ghi nhận và quản lý sẽ xử lý sớm."
        return "Cảm ơn bạn, nhà hàng rất vui khi bạn hài lòng!"
    head = f"Hôm nay {', '.join(sold_out)} đã hết. " if sold_out else ""  # khách hỏi món đang hết: nói rõ trước khi gợi ý món khác
    if items:
        return head + ("Bạn tham khảo: " if sold_out else "Mình gợi ý: ") + ", ".join(i.name for i in items) + "." + notes(c, req.allergy_tags, req.message)
    return head + "Hiện chưa có món phù hợp yêu cầu, bạn thử đổi yêu cầu nhé." + notes(c, req.allergy_tags, req.message)
