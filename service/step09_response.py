"""Bước 9. Trả thông tin quán trực tiếp hoặc tạo prompt 4 phần, gọi Gemini và hậu kiểm."""
from __future__ import annotations

import re

from service.constraints import Constraints
from service.textnorm import normalize, strip_accents
from service.schemas import ChatRequest, MenuItem
from service.llm_client import generate, ground_items, parse_reply
from service.step05_preprocess import mentioned_dishes, resolved_question


def describe_constraints(req: ChatRequest, c: Constraints) -> str:
    parts = []
    if c.exclude or req.allergy_tags:
        parts.append("tránh: " + ", ".join(dict.fromkeys(x.lower() for x in c.exclude + req.allergy_tags)))  # Bước 8 đã gộp dị ứng hồ sơ vào exclude
    if c.include:
        parts.append("có: " + ", ".join(c.include))
    if c.vegetarian:
        parts.append("món chay")
    if c.no_spicy:
        parts.append("không cay")
    if c.min_price is not None:
        parts.append(f"giá mỗi món {'trên' if c.strict_min else 'từ'} {c.min_price} đồng")
    if c.max_price is not None:
        parts.append(f"giá mỗi món {'dưới' if c.strict_max else 'không quá'} {c.max_price} đồng")
    return "; ".join(parts) or "không có"


OFF_TOPIC = "Nếu khách hỏi ngoài chủ đề nhà hàng, nói rõ bạn không có thông tin và mời khách hỏi về thực đơn hoặc đặt bàn. Không tự động gợi ý món hoặc nhắc lại danh sách món cũ. ITEMS để trống."


def build_prompt(req: ChatRequest, intent: str, c: Constraints, items: list[MenuItem], sold_out: list[str] = (),
                 kind: str = "", asked_about: list[str] = (), hint: str = "", question: str | None = None) -> str:
    """kind: "off_topic" thì dặn LLM cách trả lời câu không trả lời được (thay cho câu từ chối chung).
    asked_about: tên món khách đang hỏi, code đã đổi "món thứ 2", "món đó" thành tên.
    hint: đáp án so sánh code đã tính ("rẻ nhất ..."); question: câu hỏi đã thay "món thứ N" bằng tên (mặc định câu của khách)."""
    hist = "\n".join(f"{'Khách' if t.role == 'USER' else 'Trợ lý'}: {t.content}" for t in req.history[-8:])
    reminder = notes(c, req.allergy_tags, req.message)
    lst = "\n".join(f"- {i.name} ({i.price:,}đ".replace(",", ".") + f"; {i.category}; thẻ: {', '.join(i.tags) or 'không'}; "
                    f"nguyên liệu: {', '.join(i.ingredients) or 'chưa cung cấp'}; "
                    f"{f'cay mức {i.spicy_level}/3' if i.spicy_level else 'không cay'}): {i.description or ''}"
                    for i in items) or "(không có món phù hợp)"
    # bàn trống chỉ đưa vào khi khách hỏi bàn: có sẵn trong mọi prompt thì LLM tự kể bàn trống cả khi khách chỉ hỏi món
    tables = f"Bàn trống hiện tại: {', '.join(req.free_tables) or 'chưa có bàn trống'}\n" if intent == "BAN_TRONG" else ""
    return (
        "[1] Bạn là trợ lý của một nhà hàng Việt Nam. Trả lời bằng tiếng Việt, ngắn gọn, thân thiện, tối đa 4 câu; "
        "xưng \"mình\", gọi khách là \"bạn\". "
        "CHỈ được nhắc tên món có trong danh sách ở khối 3, không bịa món, giá hay khuyến mãi. Nếu khách hỏi đặt bàn thì "
        "nói tình trạng bàn trống và hướng dẫn đặt trên trang Đặt bàn; bạn không tự đặt bàn hay gọi món. "
        "Câu hỏi về giá, thành phần, độ cay hay so sánh món thì chỉ dựa vào thông tin món ở khối 3. "
        "Không tư vấn y tế. Không lặp lại lời thô tục. " + (OFF_TOPIC if kind == "off_topic" else
                                                           "Câu hỏi ngoài chủ đề nhà hàng thì từ chối lịch sự.") + "\n"
        "Định dạng: dòng đầu REPLY: <câu trả lời>, dòng sau ITEMS: <tên các món đã nhắc, cách nhau bằng dấu ;>\n\n"
        f"[2] Hội thoại gần đây:\n{hist or '(mở đầu)'}\nÝ định: {intent}. Ràng buộc: {describe_constraints(req, c)}\n"
        + (f"Phải nhắc khách ý sau:{reminder}\n" if reminder else "")
        + (f"Món khách đang hỏi tới (đã đổi \"món thứ N\", \"món đó\" thành tên): {'; '.join(asked_about)}\n" if asked_about else "")
        + (f"Kết quả so sánh đã tính từ thực đơn, trả lời đúng kết quả này: {hint}\n" if hint else "")
        + (f"Món khách hỏi hôm nay ĐÃ HẾT, phải nói rõ là hết: {', '.join(sold_out)}\n" if sold_out else "") + "\n"
        + tables
        + f"\n[3] Món gợi ý cho khách (đã lọc dị ứng, ràng buộc, món hết):\n{lst}\n\n[4] Câu hỏi: {question or req.message}"
    )


SCOPE = "Mình là trợ lý của nhà hàng: gợi ý món, trả lời về món, giờ mở cửa, đặt bàn và ghi nhận góp ý."


def notes(c: Constraints | None, saved: list[str] = (), message: str = "") -> str:
    """Câu nhắc thêm cho các trường hợp đặc biệt: món phải tránh nói trong lúc chat.
    Chỉ nhắc điều khách nói ở câu hiện tại (message): ràng buộc nhớ từ lượt trước vẫn được lọc nhưng không nhắc lại mỗi lượt.
    saved: dị ứng đã lưu trong hồ sơ tài khoản; không nhắc "chỉ trong cuộc trò chuyện" cho các mục này."""
    if c is None:
        return ""
    t = strip_accents(normalize(message))
    now = lambda pat: re.search(strip_accents(pat), t)  # so trên dạng bỏ dấu: đúng cả câu gõ không dấu
    out = []
    said = [x for x in c.exclude if x not in {a.lower() for a in saved} and now(rf"(?<!\w){re.escape(x)}(?!\w)")]
    if said:
        out.append(f"Mình sẽ tránh {', '.join(said)} trong cuộc trò chuyện này; muốn lưu lâu dài, bạn thêm ở trang Tài khoản.")
    return (" " + " ".join(out)) if out else ""


def fallback_reply(intent: str, mood: str, req: ChatRequest, items: list[MenuItem], sold_out: list[str] = (),
                   c: Constraints | None = None, kind: str = "") -> str:
    """Câu mẫu theo ý định: trợ lý vẫn trả lời khi Gemini lỗi hoặc hết hạn mức.
    kind: "abusive" (lời thô tục), "off_topic" (ngoài chủ đề), "greeting" (chào hỏi) cho ý định KHAC."""
    if kind == "abusive":
        return "Mình xin ghi nhận. " + SCOPE + " Bạn cần mình giúp gì về bữa ăn không?"
    if kind == "off_topic":
        # chỉ dùng khi không gọi được LLM; có LLM thì câu trả lời do LLM viết theo OFF_TOPIC
        return "Mình chưa có thông tin về điều bạn hỏi nên không trả lời đoán. " + SCOPE
    if kind == "greeting":
        return "Chào bạn! Mình có thể giúp gì cho bạn hôm nay?"
    if intent == "BAN_TRONG":
        free = ("Hiện còn bàn: " + ", ".join(req.free_tables[:6]) + ". ") if req.free_tables else "Hiện chưa còn bàn trống. "
        return free + "Bạn đặt bàn trên trang Đặt bàn nhé."
    if intent == "PHAN_HOI":
        if mood == "TIEU_CUC":
            return "Cảm ơn bạn đã góp ý, nhà hàng đã ghi nhận và quản lý sẽ xử lý sớm."
        return "Cảm ơn bạn, nhà hàng rất vui khi bạn hài lòng!"
    head = f"Hôm nay {', '.join(sold_out)} đã hết. " if sold_out else ""  # khách hỏi món đang hết: nói rõ trước khi gợi ý món khác
    if items:
        return head + ("Bạn tham khảo: " if sold_out else "Mình gợi ý: ") + ", ".join(i.name for i in items) + "." + notes(c, req.allergy_tags, req.message)
    return head + "Hiện chưa có món phù hợp yêu cầu, bạn thử đổi yêu cầu nhé." + notes(c, req.allergy_tags, req.message)


def restaurant_info_reply(req: ChatRequest, best_doc: str | None) -> str:
    """Ưu tiên trường Cài đặt đúng với câu hỏi khi có nhiều tài liệu cùng nhắc địa chỉ."""
    info = req.restaurant_info
    question = strip_accents(normalize(req.message))
    if info:
        fields = [
            (r"\b(?:dia chi|o dau)\b", "Địa chỉ", info.address),
            (r"\b(?:so dien thoai|hotline|lien he)\b", "Điện thoại", info.phone),
            (r"\b(?:mo cua|dong cua)\b", "Giờ mở cửa", info.open_hours),
        ]
        answers = [f"{label}: {value}" for pattern, label, value in fields if value and re.search(pattern, question)]
        if answers:
            return "\n".join(answers)
    return best_doc or "Bạn hỏi nhân viên giúp mình nhé."


def respond(req: ChatRequest, intent: str, mood: str, c: Constraints, items: list[MenuItem],
            kind: str, hint: str, info: str | None) -> tuple[str, list[int], list[str], str]:
    if intent == "THONG_TIN_NHA_HANG":
        return restaurant_info_reply(req, info), [], [], "restaurant_info"
    if intent == "KHAC" and kind in ("greeting", "abusive"):
        return fallback_reply(intent, mood, req, [], kind=kind), [], [], "direct"
    mentioned = set(mentioned_dishes(req))
    sold_out = [i.name for i in req.menu if i.id in mentioned and not i.is_available]  # món khách hỏi mà đang hết
    # hỏi về món cụ thể: ghi rõ tên món khách trỏ tới ("món thứ 2" là món thứ 2 khách thấy, không phải thứ 2 ở khối 3 của prompt)
    asked_about = [i.name for i in items] if intent == "THONG_TIN_MON" and mentioned else []
    text, model = generate(build_prompt(req, intent, c, items, sold_out, kind, asked_about, hint, resolved_question(req)))
    if text:  # Hậu kiểm: tên LLM nhắc mà không thuộc danh sách đã gợi ý thì ghi vào dropped
        reply, names = parse_reply(text)
        said, dropped = ground_items(names, {" ".join(i.name.lower().split()): i.id for i in items})
        # thẻ món: xin gợi ý thì hiện đủ món code đã chọn (LLM thường chỉ kể vài món trong 4 câu); hỏi thông tin ("món nào rẻ
        # hơn") thì hiện món câu trả lời nói tới. Giữ thứ tự xếp hạng để "món thứ N" khớp thứ tự khách thấy.
        kept = [i.id for i in items if intent != "THONG_TIN_MON" or hint or len(items) <= 2 or not said or i.id in said]
    else:
        reply, kept, dropped = fallback_reply(intent, mood, req, items, sold_out, c, kind), [i.id for i in items], []
    return reply, kept, dropped, model
