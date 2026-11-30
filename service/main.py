"""AI service của hệ thống nhà hàng (FastAPI): trợ lý hội thoại GNN+GCL+RAG theo luồng Hình 2.5 (M5–M9) của báo cáo.

Chỉ Spring Boot gọi service này (header X-Internal-Key); FE không gọi thẳng. BE gửi kèm thực đơn hiện tại (có trạng thái
còn/hết), hồ sơ khách (dị ứng) và tình trạng bàn, nên service không đọc CSDL nghiệp vụ.

Chạy: .venv\\Scripts\\python -m uvicorn service.main:app --port 8000
"""
from __future__ import annotations

import re
import time

from fastapi import FastAPI, Header, HTTPException

from crs.constraints import ConstraintParser, Constraints, _has_word, filter_ranked
from crs.intent import classify, is_abusive, is_greeting, sentiment
from crs.rag import ground_items, mmr
from crs.retrieval import RRF_K
from crs.textnorm import is_unaccented, normalize, pattern_for, strip_accents
from service.config import EMBED_MODEL, INTERNAL_KEY, RESTAURANT_INFO
from service.llm import generate, llm_status, parse_reply
from service.prompt import build_prompt, fallback_reply
from service.recommender import Recommender
from service.retrieval import MenuIndex
from service.schemas import ChatRequest, ChatResponse, Interaction, MenuItem, RetrainRequest

INFO_BLOCKS = [b.strip() for b in RESTAURANT_INFO.read_text(encoding="utf-8").split("# ") if b.strip()]
RECOMMEND_INTENTS = ("GOI_Y_MON", "THONG_TIN_MON", "KHAC")

app = FastAPI(title="Restaurant AI service", version="1.1")
recommender = Recommender()
menu_index = MenuIndex(INFO_BLOCKS)


def verify_internal_key(key: str | None) -> None:
    if key != INTERNAL_KEY:
        raise HTTPException(401, "sai X-Internal-Key")


REFERENCE = r"(?<!\w)(món (đó|này|kia|ấy|vừa rồi|đầu tiên|thứ (nhất|hai|ba|2|3))|nó|cái (đó|này))(?!\w)"
ORDINAL = [(r"thứ (hai|2)", 1), (r"thứ (ba|3)", 2)]  # mặc định: món đầu tiên trợ lý vừa nhắc
NOT_INGREDIENT = {"cay", "chay"}  # đã có cờ riêng (no_spicy, vegetarian); để trong từ điển thì "không cay" thành "phải có cay"
# Từ tách từ tên món, nguyên liệu nhưng không phải nguyên liệu khách muốn: "món", "nước" (Nước mía), "sinh" (Sinh tố),
# "đường" (trùng "tiểu đường"), "tiếu" (Hủ tiếu, trùng "tieu duong" khi không dấu)... Thiếu danh sách này thì "gợi ý món hải sản"
# đòi món phải chứa chữ "món" và không tìm được gì.
NOT_WISHED = {"món", "nước", "sinh", "nhật", "đường", "tiểu", "tiếu", "liên", "hoan", "tối", "trưa", "nay", "người", "bạn", "mình",
              "nhà", "hàng", "ngon", "đặc", "biệt", "kiểu", "loại", "các", "với", "cho", "theo", "phần", "đĩa", "chén", "ly",
              "bao", "nhiêu", "giá", "không", "nào", "còn", "hôm"}  # từ dùng để hỏi ("bao nhiêu" trùng "Bánh bao")


def parse_constraints(req: ChatRequest) -> Constraints:
    """M5: từ vựng nguyên liệu lấy từ thẻ, nguyên liệu trong công thức và tên món của thực đơn hiện tại.

    Ràng buộc là trạng thái của cả phiên: món tránh, chay, không cay khách đã nói ở lượt trước vẫn giữ; giá, calo, số người
    lấy lần nói gần nhất. Riêng "có nguyên liệu X" chỉ tính ở câu hiện tại vì khách hay đổi món muốn hỏi.
    """
    # cụm đầy đủ ("tôm khô") và từng từ ("tôm") của tên món, nguyên liệu: khách thường chỉ nói "tôm"
    vocab = {t.lower() for i in req.menu for t in i.tags + i.ingredients} | {
        w for i in req.menu for text in [i.name, *i.ingredients] for w in re.findall(r"\w+", text.lower()) if len(w) > 2}
    parse = ConstraintParser(sorted(vocab - NOT_INGREDIENT - NOT_WISHED))
    c = parse(req.message)
    for turn in reversed([t for t in req.history if t.role == "USER"]):
        p = parse(turn.content)
        c.exclude = list(dict.fromkeys(c.exclude + p.exclude))
        c.vegetarian, c.no_spicy = c.vegetarian or p.vegetarian, c.no_spicy or p.no_spicy
        # mang bầu/trẻ nhỏ, bệnh: cũng là trạng thái của cả phiên (lượt sau "có món gà không?" vẫn phải tránh món tái, có cồn)
        c.pregnant_or_child = c.pregnant_or_child or p.pregnant_or_child
        c.health = list(dict.fromkeys(c.health + p.health))
        c.occasion, c.meal_time = c.occasion or p.occasion, c.meal_time or p.meal_time
        c.max_price, c.max_kcal, c.party_size = c.max_price or p.max_price, c.max_kcal or p.max_kcal, c.party_size or p.party_size
    c.include = [w for w in c.include if w not in c.exclude]
    return c


def mentioned_dishes(req: ChatRequest) -> list[int]:
    """Món khách đang hỏi tới: món được trỏ ("món đó", "món thứ hai" -> món trợ lý vừa nhắc), hoặc món gọi đúng tên trong câu."""
    t = normalize(req.message)
    if re.search(pattern_for(t, REFERENCE), t):
        last = next((h for h in reversed(req.history) if h.role == "ASSISTANT" and h.item_ids), None)
        if last:
            k = next((k for pat, k in ORDINAL if re.search(pattern_for(t, pat), t)), 0)
            return last.item_ids[k : k + 1] or last.item_ids[:1]
    key = strip_accents if is_unaccented(t) else (lambda x: x)
    found = [i for i in sorted(req.menu, key=lambda i: -len(i.name)) if key(normalize(i.name)) in key(t)]
    return [i.id for i in found if not any(normalize(i.name) in normalize(o.name) and o is not i for o in found)]


def build_query(req: ChatRequest) -> str:
    """M6: câu có từ chỉ trỏ ("món đó có cay không") được ghép tên món được trỏ tới, để truy xuất đúng món."""
    names = {i.id: i.name for i in req.menu}
    return " ".join([*(names[i] for i in mentioned_dishes(req) if i in names), req.message])


def retrieve_context(query: str, n: int = 3) -> tuple[list[str], list[int]]:
    """M6: lấy 20 tài liệu đầu theo RRF, chọn n đoạn đa dạng bằng MMR. Trả (đoạn văn, thứ tự toàn bộ tài liệu)."""
    order, qv = menu_index.search(query)
    top = order[:20]
    chosen = mmr(qv, menu_index.emb[top], n) if qv is not None else list(range(n))
    return [menu_index.docs[top[k]] for k in chosen if k < len(top)], order


def recommend_items(req: ChatRequest, c: Constraints, doc_order: list[int], intent: str) -> tuple[list[MenuItem], str]:
    """M7: trộn RRF thứ tự cá nhân hóa (GNN, món đã nhắc, hoặc phổ biến) với thứ tự liên quan câu hỏi, rồi lọc cứng."""
    menu_ids = [i.id for i in req.menu]
    by_id = {i.id: i for i in req.menu}
    mentioned = [x for t in req.history for x in t.item_ids]
    personal, how = recommender.rank(req.customer_id, mentioned, menu_ids, set())
    relevant = [req.menu[k].id for k in doc_order if k < menu_index.n_items]
    if intent == "THONG_TIN_MON":  # hỏi về một món cụ thể: món được hỏi phải đứng đầu, không trộn cá nhân hóa
        pinned = mentioned_dishes(req)
        ranked, how = (pinned + [i for i in relevant if i not in pinned])[:50], "context"
    else:
        score = {i: 1 / (RRF_K + personal.index(i) + 1) + 1 / (RRF_K + relevant.index(i) + 1) for i in menu_ids}
        ranked = sorted(menu_ids, key=lambda i: -score[i])[:50]
    c.exclude = list(dict.fromkeys(c.exclude + [a.lower() for a in req.allergy_tags]))
    # Thành phần để so dị ứng = thẻ ∪ nguyên liệu trong công thức ∪ tên món: món có "tôm khô" trong công thức vẫn bị loại khi
    # khách tránh tôm, kể cả khi quên gắn thẻ. Thẻ vẫn cần cho tính chất không suy ra được từ nguyên liệu (Chay, Sống/tái, Có cồn).
    meta = {i.id: {"ingredients": [t.lower() for t in i.tags + i.ingredients] + [i.name.lower()], "vegetarian": "chay" in [t.lower() for t in i.tags],
                   "spicy": i.spicy_level, "price": i.price, "available": i.is_available} for i in req.menu}
    n = 5 if intent == "GOI_Y_MON" else 3
    # hỏi thông tin một món ("món đó giá bao nhiêu"): chỉ giữ điều cấm, không đòi "phải có" (chữ "bao" trong "bao nhiêu"
    # trùng tên "Bánh bao" làm món đang hỏi bị loại; lỗi tìm thấy trên tập dev)
    rule = Constraints(**{**c.__dict__, "include": []}) if intent == "THONG_TIN_MON" else c
    picked = filter_ranked(ranked, meta, rule, n)
    # Không món nào có đủ mọi chữ "phải có" ("mực xào" mà món mực xào duy nhất có hành tây khách tránh): bỏ dần chữ có ở nhiều
    # món nhất trước ("xào" phổ biến hơn "mực"), để vẫn gợi ý món mực thay vì món xào bất kỳ. Mọi điều cấm luôn giữ.
    keep = sorted(rule.include, key=lambda w: sum(_has_word(w, set(m["ingredients"])) for m in meta.values()))
    while not picked and keep:
        keep = keep[:-1]
        picked = filter_ranked(ranked, meta, Constraints(**{**c.__dict__, "include": keep}), n)
    return [by_id[i] for i in picked], how


@app.get("/health")
def health():
    return {"status": "ok", "recommender": recommender.meta, "llm": llm_status(), "retriever": "BM25 + " + EMBED_MODEL}


@app.post("/admin/retrain")
def retrain(body: RetrainRequest | list[Interaction], x_internal_key: str | None = Header(None)):
    """Huấn luyện lại GNN+GCL. Nhận {interactions, items} (đồ thị khách–món–thuộc tính) hoặc danh sách tương tác (chỉ khách–món)."""
    verify_internal_key(x_internal_key)
    t0 = time.perf_counter()
    rows, items = (body, []) if isinstance(body, list) else (body.interactions, body.items)
    meta = recommender.fit([r.model_dump(by_alias=True) for r in rows], [i.model_dump() for i in items])
    return {**meta, "seconds": round(time.perf_counter() - t0, 2), "trainedAt": time.strftime("%Y-%m-%dT%H:%M:%S")}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest, x_internal_key: str | None = Header(None)) -> ChatResponse:
    """Một lượt hội thoại, đúng thứ tự Hình 2.5 của báo cáo:
    M5 hiểu câu (ý định, cảm xúc, ràng buộc) -> M6 truy xuất ngữ cảnh -> M7 gợi ý cá nhân hóa + lọc cứng
    -> M8 ghép prompt 5 khối -> M9 Gemini sinh câu, hậu kiểm tên món (lỗi thì dùng câu mẫu).
    Món nào được gợi ý do code quyết định ở M7; LLM chỉ viết lời văn từ danh sách đã lọc."""
    verify_internal_key(x_internal_key)
    t0 = time.perf_counter()
    # M5: ý định, cảm xúc (luật từ khóa) và ràng buộc tích lũy trong phiên (dị ứng, chay, cay, giá, số người, dịp, bữa...)
    intent, mood = classify(req.message), sentiment(req.message)
    c = parse_constraints(req)
    # M4 + M6: dựng lại chỉ mục khi thực đơn đổi; lấy 20 tài liệu theo RRF(BM25, E5), MMR chọn 3 đoạn đưa vào prompt
    menu_index.rebuild_if_changed(req.menu)
    context, doc_order = retrieve_context(build_query(req))
    # Ý định KHAC: chào hỏi thì vẫn gợi ý vài món; lời thô tục hoặc câu ngoài chủ đề (không ràng buộc, không nhắc món) thì không
    kind = ""
    if intent == "KHAC":
        kind = "abusive" if is_abusive(req.message) else "greeting" if is_greeting(req.message) else \
            "off_topic" if not (c.exclude or c.vegetarian or c.no_spicy or c.max_price or c.max_kcal or c.party_size or c.pregnant_or_child) \
            and not mentioned_dishes(req) else ""  # bỏ qua "include": từ chung ("bắc", "tình") dễ khớp nhầm từ điển
    wants_items = intent in RECOMMEND_INTENTS and kind not in ("abusive", "off_topic")
    # M7: thứ tự cá nhân hóa (GNN+GCL) trộn RRF với thứ tự liên quan câu hỏi, rồi lọc cứng ràng buộc
    items, how = recommend_items(req, c, doc_order, intent) if wants_items else ([], "none")

    # M8 + M9: prompt 5 khối -> Gemini; không có khóa, lỗi mạng hoặc hết hạn mức thì text = None
    sold_out = [i.name for i in req.menu if i.id in mentioned_dishes(req) and not i.is_available]  # món khách hỏi mà đang hết
    text, model = generate(build_prompt(req, intent, c, context, items, sold_out))
    if text:  # M9 hậu kiểm: chỉ giữ tên món thuộc danh sách đã gợi ý
        reply, names = parse_reply(text)
        kept, dropped = ground_items(names, {" ".join(i.name.lower().split()): i.id for i in items})
    else:
        reply, kept, dropped = fallback_reply(intent, mood, req, context, items, sold_out, c, kind), [i.id for i in items], []
    return ChatResponse(reply=reply, item_ids=kept, dropped_names=dropped, intent=intent, sentiment=mood, constraints=c.__dict__,
                        ranking=how, llm=model, latency_ms=int(1000 * (time.perf_counter() - t0)))
