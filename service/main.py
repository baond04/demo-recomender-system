"""AI service của hệ thống nhà hàng (FastAPI): hệ tư vấn AttrGCL tích hợp trợ lý hội thoại RAG, đúng các bước của Hình 2.1.

Mỗi bước nằm trong một file:
  (1) Mô hình AttrGCL -> Top-N món cá nhân hóa ......... attrgcl_model.py      (POST /admin/retrain)
  (2) Vector embedding -> Vector DB (ChromaDB) ......... vector_index.py
  (3) Tiền xử lý câu hỏi ............................... query_preprocessing.py
  (4) Truy xuất ngữ nghĩa (R của RAG) .................. semantic_retrieval.py
  (5) Xếp hạng Top-N (A của RAG) ....................... topn_ranking.py
  (6) Prompt: ngữ cảnh gửi LLM (A của RAG) ............. prompt_builder.py
  (7) LLM Gemini + hậu kiểm (G của RAG) ................ llm_client.py
File này chỉ nhận yêu cầu HTTP và gọi các bước theo thứ tự (POST /chat).

Chỉ Spring Boot gọi service này (header X-Internal-Key); FE không gọi thẳng. BE gửi kèm thực đơn hiện tại (có trạng thái
còn/hết), hồ sơ khách (dị ứng), tình trạng bàn và thông tin nhà hàng ở trang Cài đặt, nên service không đọc CSDL nghiệp vụ.

Chạy: .venv\Scripts\python -m uvicorn service.main:app --port 8000
"""
from __future__ import annotations

import re
import time

from fastapi import FastAPI, Header, HTTPException

from crs.intent import is_abusive, is_greeting
from crs.textnorm import normalize, pattern_for
from service import semantic_retrieval, topn_ranking
from service.attrgcl_model import Recommender
from service.config import EMBED_MODEL, INTERNAL_KEY, RESTAURANT_INFO
from service.llm_client import generate, get_llm_client, ground_items, llm_status, parse_reply
from service.prompt_builder import build_prompt, fallback_reply
from service.query_preprocessing import mentioned_dishes, parse_constraints, preprocess, resolved_question
from service.schemas import ChatRequest, ChatResponse, Interaction, RetrainRequest
from service.semantic_retrieval import build_query
from service.vector_index import MenuIndex, restaurant_docs

INFO_BLOCKS = [b.strip() for b in RESTAURANT_INFO.read_text(encoding="utf-8").split("# ") if b.strip()]
RECOMMEND_INTENTS = ("GOI_Y_MON", "THONG_TIN_MON", "KHAC")
# câu có nói tới món, ăn, uống thì không coi là ngoài phạm vi dù luật ý định không bắt được ("3 món làm với bò")
FOOD_WORDS = r"(?<!\w)(món|ăn|uống|đồ ăn|thức ăn|trà|cà phê|cafe|bia|rượu|sinh tố|nước ép|nước ngọt|giải khát)(?!\w)"

app = FastAPI(title="Restaurant AI service", version="1.2")
recommender = Recommender()          # bước (1): giữ trong RAM, huấn luyện lại qua /admin/retrain
menu_index = MenuIndex(INFO_BLOCKS)  # bước (2): Vector DB (ChromaDB), đồng bộ khi thực đơn hoặc thông tin quán đổi


def verify_internal_key(key: str | None) -> None:
    if key != INTERNAL_KEY:
        raise HTTPException(401, "sai X-Internal-Key")


def retrieve_context(query: str, n: int = 3) -> tuple[list[str], list[int]]:
    """Bước (4) trên chỉ mục đang dùng của service."""
    return semantic_retrieval.retrieve_context(menu_index, query, n)


def recommend_items(req: ChatRequest, c, doc_order: list[int], intent: str):
    """Bước (5) với mô hình AttrGCL đang dùng của service."""
    return topn_ranking.recommend_items(req, c, doc_order, intent, recommender, menu_index.n_items)


@app.get("/health")
def health():
    return {"status": "ok", "recommender": recommender.meta, "llm": llm_status(), "retriever": "BM25 + " + EMBED_MODEL,
            "vector_db": menu_index.stats()}


@app.post("/admin/retrain")
def retrain(body: RetrainRequest | list[Interaction], x_internal_key: str | None = Header(None)):
    """Bước (1): huấn luyện lại AttrGCL. Nhận {interactions, items} (đồ thị khách–món–thuộc tính) hoặc danh sách tương tác (chỉ khách–món)."""
    verify_internal_key(x_internal_key)
    t0 = time.perf_counter()
    rows, items = (body, []) if isinstance(body, list) else (body.interactions, body.items)
    meta = recommender.fit([r.model_dump(by_alias=True) for r in rows], [i.model_dump() for i in items])
    # BE gửi đúng thực đơn như lúc chat: dựng sẵn chỉ mục và kết nối Gemini ở đây để câu hỏi đầu tiên không phải chờ
    if items:
        menu_index.rebuild_if_changed(items)
    get_llm_client()
    return {**meta, "seconds": round(time.perf_counter() - t0, 2), "trainedAt": time.strftime("%Y-%m-%dT%H:%M:%S")}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest, x_internal_key: str | None = Header(None)) -> ChatResponse:
    """Một lượt hội thoại, đúng thứ tự Hình 2.1: (3) tiền xử lý câu hỏi -> (4) truy xuất ngữ nghĩa -> (5) xếp hạng Top-N
    -> (6) prompt 5 khối -> (7) Gemini sinh câu, hậu kiểm tên món (lỗi thì dùng câu mẫu).
    Món nào được gợi ý do code quyết định ở bước (5); LLM chỉ viết lời văn từ danh sách đã lọc."""
    verify_internal_key(x_internal_key)
    t0 = time.perf_counter()
    # Bước (3): ý định, cảm xúc (luật từ khóa) và ràng buộc tích lũy trong phiên (dị ứng, chay, cay, giá, số người, dịp, bữa...)
    intent, mood, c = preprocess(req)
    # Bước (2): đồng bộ Vector DB với thực đơn và thông tin quán hiện tại (giờ mở cửa, liên hệ, quy định theo trang Cài đặt)
    menu_index.rebuild_if_changed(req.menu, restaurant_docs(INFO_BLOCKS, req.restaurant_info))
    # Bước (4): lấy 20 tài liệu theo RRF(BM25, E5 trên ChromaDB), MMR chọn 3 đoạn đưa vào prompt
    context, doc_order = retrieve_context(build_query(req))
    # Ý định KHAC: chào hỏi thì vẫn gợi ý vài món; lời thô tục hoặc câu ngoài chủ đề (không ràng buộc, không nhắc món) thì không
    kind = ""
    if intent == "KHAC":
        t = normalize(req.message)
        about_food = re.search(pattern_for(t, FOOD_WORDS), t) or mentioned_dishes(req) or c.exclude or c.vegetarian or c.no_spicy \
            or c.max_price or c.max_kcal or c.party_size or c.pregnant_or_child  # bỏ qua "include": từ chung ("bắc", "tình") dễ khớp nhầm
        kind = "abusive" if is_abusive(req.message) else "greeting" if is_greeting(req.message) else "" if about_food else "off_topic"
    wants_items = intent in RECOMMEND_INTENTS and kind not in ("abusive", "off_topic")
    # Bước (5): thứ tự cá nhân hóa (AttrGCL) trộn RRF với thứ tự liên quan câu hỏi, rồi lọc cứng ràng buộc
    items, how, hint = recommend_items(req, c, doc_order, intent) if wants_items else ([], "none", "")

    # Bước (6) + (7): prompt 5 khối -> Gemini; không có khóa, lỗi mạng hoặc hết hạn mức thì text = None
    sold_out = [i.name for i in req.menu if i.id in mentioned_dishes(req) and not i.is_available]  # món khách hỏi mà đang hết
    # hỏi về món cụ thể: ghi rõ tên món khách trỏ tới ("món thứ 2" là món thứ 2 khách thấy, không phải thứ 2 ở khối 4 của prompt)
    asked_about = [i.name for i in items] if intent == "THONG_TIN_MON" and mentioned_dishes(req) else []
    text, model = generate(build_prompt(req, intent, c, context, items, sold_out, kind, asked_about, hint, resolved_question(req)))
    if text:  # Bước (7) hậu kiểm: tên LLM nhắc mà không thuộc danh sách đã gợi ý thì ghi vào dropped
        reply, names = parse_reply(text)
        said, dropped = ground_items(names, {" ".join(i.name.lower().split()): i.id for i in items})
        # thẻ món: xin gợi ý thì hiện đủ món code đã chọn (LLM thường chỉ kể vài món trong 4 câu); hỏi thông tin ("món nào rẻ
        # hơn") thì hiện món câu trả lời nói tới. Giữ thứ tự xếp hạng để "món thứ N" khớp thứ tự khách thấy.
        kept = [i.id for i in items if intent != "THONG_TIN_MON" or hint or len(items) <= 2 or not said or i.id in said]
    else:
        reply, kept, dropped = fallback_reply(intent, mood, req, context, items, sold_out, c, kind), [i.id for i in items], []
    return ChatResponse(reply=reply, item_ids=kept, dropped_names=dropped, intent=intent, sentiment=mood, constraints=c.__dict__,
                        ranking=how, llm=model, latency_ms=int(1000 * (time.perf_counter() - t0)))
