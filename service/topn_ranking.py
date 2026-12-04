"""Bước (5) trên Hình 2.1: XẾP HẠNG TOP-N (khối M7).

Đầu vào: thứ tự liên quan của bước (4), mô hình AttrGCL của bước (1), ràng buộc của bước (3).
Xử lý  : thứ tự cá nhân hóa của khách (AttrGCL; khách mới: món đã nhắc trong hội thoại hoặc độ phổ biến) trộn RRF với thứ tự
         liên quan câu hỏi -> lọc cứng: dị ứng, món tránh, phải có, chay, cay, giá, món hết; hỏi một món cụ thể thì món đó đứng đầu.
Đầu ra : N món gợi ý (khối 4 của prompt), nguồn cá nhân hóa (gnn | context | popularity), gợi ý so sánh đã tính sẵn.
"""
from __future__ import annotations

import re

from crs.constraints import Constraints, _has_word, filter_ranked
from crs.retrieval import RRF_K
from crs.textnorm import normalize, pattern_for
from service.attrgcl_model import Recommender
from service.query_preprocessing import canonical, category_terms, mentioned_dishes, requested_count
from service.schemas import ChatRequest, MenuItem

COMPARE = r"so sánh|hơn|nhất|khác (nhau|gì)|giống"  # "món nào rẻ hơn?" không nêu món: so các món trợ lý vừa nhắc
# khách xin "món" mà không nhắc đồ uống thì không đưa đồ uống vào danh sách ("gợi ý 10 món" mà có Trà đá, Nước mía)
# "món nào rẻ nhất / đắt nhất / cay nhất / ít cay nhất" (hoặc "hơn") trên các món đang so: code tính từ thực đơn, LLM chỉ diễn
# đạt (LLM từng trả lời ngược "rẻ nhất" thành "cao cấp nhất"). (mẫu, khóa so, chọn min/max, nhãn)


# khách xin "món" mà không nhắc đồ uống thì không đưa đồ uống vào danh sách ("gợi ý 10 món" mà có Trà đá, Nước mía)
# "món nào rẻ nhất / đắt nhất / cay nhất / ít cay nhất" (hoặc "hơn") trên các món đang so: code tính từ thực đơn, LLM chỉ diễn
# đạt (LLM từng trả lời ngược "rẻ nhất" thành "cao cấp nhất"). (mẫu, khóa so, chọn min/max, nhãn)
SUPERLATIVES = [(r"ít cay|không cay|đỡ cay", lambda i: i.spicy_level, min, "ít cay nhất"), (r"cay", lambda i: i.spicy_level, max, "cay nhất"),
                (r"rẻ", lambda i: i.price, min, "rẻ nhất"), (r"đắt|mắc|sang", lambda i: i.price, max, "đắt nhất")]


DRINK_WORDS = r"(?<!\w)(uống|đồ uống|nước|trà|cà phê|cafe|bia|rượu|sinh tố|nước ép|giải khát)(?!\w)"


def recommend_items(req: ChatRequest, c: Constraints, doc_order: list[int], intent: str,
                    recommender: Recommender, n_items: int) -> tuple[list[MenuItem], str, str]:
    """M7: trộn RRF thứ tự cá nhân hóa (GNN, món đã nhắc, hoặc phổ biến) với thứ tự liên quan câu hỏi, rồi lọc cứng."""
    menu_ids = [i.id for i in req.menu]
    by_id = {i.id: i for i in req.menu}
    mentioned = [x for t in req.history for x in t.item_ids]
    personal, how = recommender.rank(req.customer_id, mentioned, menu_ids, set())
    relevant = [req.menu[k].id for k in doc_order if k < n_items]
    pinned = mentioned_dishes(req) if intent == "THONG_TIN_MON" else []
    t = normalize(req.message)
    if intent == "THONG_TIN_MON" and not pinned and re.search(pattern_for(t, COMPARE), t):
        # so trên danh sách gần nhất có từ 2 món: "món nào rẻ nhất" sau "món nào cay nhất" (trả 1 món) vẫn so cả danh sách
        pinned = next((h.item_ids for h in reversed(req.history) if h.role == "ASSISTANT" and len(h.item_ids) > 1), [])[:10]
    if intent == "THONG_TIN_MON":  # hỏi về một món cụ thể: món được hỏi phải đứng đầu, không trộn cá nhân hóa
        ranked, how = pinned + [i for i in relevant if i not in pinned], "context"
    else:
        score = {i: 1 / (RRF_K + personal.index(i) + 1) + 1 / (RRF_K + relevant.index(i) + 1) for i in menu_ids}
        ranked = sorted(menu_ids, key=lambda i: -score[i])  # lọc trên cả thực đơn: món hiếm ("bò miền Nam") có thể xếp sau 50
    c.exclude = list(dict.fromkeys(c.exclude + [a.lower() for a in req.allergy_tags]))
    if intent != "THONG_TIN_MON" and not re.search(pattern_for(canonical(req.message), DRINK_WORDS), canonical(req.message)) \
            and not any("đồ uống" in w for w in c.include):
        ranked = [i for i in ranked if "đồ uống" not in category_terms(by_id[i])]
    # Thành phần để so dị ứng = thẻ ∪ nguyên liệu trong công thức ∪ tên món: món có "tôm khô" trong công thức vẫn bị loại khi
    # khách tránh tôm, kể cả khi quên gắn thẻ. Thẻ vẫn cần cho tính chất không suy ra được từ nguyên liệu (Chay, Sống/tái, Có cồn).
    tag_words = rf"(?<!\w)({'|'.join(sorted({re.escape(t.lower()) for i in req.menu for t in i.tags}, key=len, reverse=True))})(?!\w)"
    wanted = lambda i: [t.lower() for t in i.tags] + category_terms(i) + [  # noqa: E731
        re.sub(tag_words, " ", x.lower()) for x in [i.name, *i.ingredients]]
    meta = {i.id: {"wanted": wanted(i), "ingredients": [t.lower() for t in i.tags + i.ingredients] + [i.name.lower()] + category_terms(i), "vegetarian": "chay" in [t.lower() for t in i.tags],
                   "spicy": i.spicy_level, "price": i.price, "available": i.is_available} for i in req.menu}
    asked = requested_count(req) if intent in ("GOI_Y_MON", "KHAC") else None
    n = asked or (5 if intent == "GOI_Y_MON" else max(3, len(pinned)))
    # hỏi thông tin một món ("món đó giá bao nhiêu"): chỉ giữ điều cấm, không đòi "phải có" (chữ "bao" trong "bao nhiêu"
    # trùng tên "Bánh bao" làm món đang hỏi bị loại; lỗi tìm thấy trên tập dev)
    rule = Constraints(**{**c.__dict__, "include": []}) if intent == "THONG_TIN_MON" else c
    picked = filter_ranked(ranked, meta, rule, n)
    # Không món nào có đủ mọi chữ "phải có" ("mực xào" mà món mực xào duy nhất có hành tây khách tránh): bỏ dần chữ có ở nhiều
    # món nhất trước ("xào" phổ biến hơn "mực"), để vẫn gợi ý món mực thay vì món xào bất kỳ. Mọi điều cấm luôn giữ.
    keep = sorted(rule.include, key=lambda w: sum(_has_word(w, set(m["wanted"])) for m in meta.values()))
    while not picked and keep:
        keep = keep[:-1]
        picked = filter_ranked(ranked, meta, Constraints(**{**c.__dict__, "include": keep}), n)
    # "món đó giá bao nhiêu": chỉ trả món được hỏi; món đó bị loại (hết, dị ứng) thì mới đưa món khác thay thế
    picked = [i for i in picked if i in pinned] or picked
    hint = ""
    if intent == "THONG_TIN_MON" and len(picked) > 1 and re.search(pattern_for(t, COMPARE), t):
        sup = next(((k, f, lab) for pat, k, f, lab in SUPERLATIVES if re.search(pattern_for(t, rf"(?<!\w)({pat})(?!\w)"), t)), None)
        if sup:
            key, pick, label = sup
            best = pick(key(by_id[i]) for i in picked)
            picked = [i for i in picked if key(by_id[i]) == best]
            hint = f"{label} trong các món đang so: " + "; ".join(
                f"{by_id[i].name} ({by_id[i].price:,}đ, ".replace(",", ".") + (f"cay mức {by_id[i].spicy_level}/3)" if by_id[i].spicy_level
                                                                                  else "không cay)") for i in picked)
    return [by_id[i] for i in picked], how, hint
