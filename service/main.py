"""FastAPI điều phối 9 bước. Spring Boot gửi dữ liệu qua /admin/retrain và /chat."""
from __future__ import annotations

import re
import time
from threading import Lock

from fastapi import FastAPI, Header, HTTPException

from service.intent import is_abusive, is_greeting
from service.textnorm import normalize, pattern_for
from service.config import EMBED_MODEL, INTERNAL_KEY, RESTAURANT_INFO
from service.llm_client import get_llm_client, llm_status
from service.schemas import ChatRequest, ChatResponse, Interaction, RetrainRequest
from service.step01_data import restaurant_docs, training_data
from service.step03_train_attrgcl import Recommender
from service.step04_index import MenuIndex
from service.step05_preprocess import mentioned_dishes, preprocess
from service.step06_retrieve import build_query, search
from service.step07_personal_rank import personal_rank
from service.step08_fuse_filter import recommend_items
from service.step09_response import respond

INFO_BLOCKS = [b.strip() for b in RESTAURANT_INFO.read_text(encoding="utf-8").split("# ") if b.strip()]
RECOMMEND_INTENTS = ("GOI_Y_MON", "THONG_TIN_MON", "KHAC")
# câu có nói tới món, ăn, uống thì không coi là ngoài phạm vi dù luật ý định không bắt được ("3 món làm với bò")
FOOD_WORDS = r"(?<!\w)(món|ăn|uống|đồ ăn|thức ăn|trà|cà phê|cafe|bia|rượu|sinh tố|nước ép|nước ngọt|giải khát)(?!\w)"

app = FastAPI(title="Restaurant AI service", version="1.2")
recommender = Recommender()          # bước 3: giữ trong RAM, huấn luyện lại qua /admin/retrain
menu_index = MenuIndex(INFO_BLOCKS)  # bước 4: Vector DB (ChromaDB), đồng bộ khi thực đơn hoặc thông tin quán đổi


index_lock = Lock()


def verify_internal_key(key: str | None) -> None:
    if key != INTERNAL_KEY:
        raise HTTPException(401, "sai X-Internal-Key")


@app.get("/health")
def health():
    return {"status": "ok", "recommender": recommender.meta, "llm": llm_status(), "retriever": "BM25 + " + EMBED_MODEL,
            "vector_db": menu_index.stats()}


@app.post("/admin/retrain")
def retrain(body: RetrainRequest | list[Interaction], x_internal_key: str | None = Header(None)):
    """Bước 1–4. Chuẩn hóa dữ liệu, dựng đồ thị, huấn luyện rồi đồng bộ chỉ mục."""
    verify_internal_key(x_internal_key)
    t0 = time.perf_counter()
    global recommender
    rows, items = training_data(body)
    # Không thay bảng ID của mô hình đang phục vụ chat khi vector mới chưa huấn luyện xong.
    updated = Recommender()
    meta = updated.fit(rows, [i.model_dump() for i in items])
    # BE gửi đúng thực đơn như lúc chat: dựng sẵn chỉ mục và kết nối Gemini ở đây để câu hỏi đầu tiên không phải chờ
    if items:
        with index_lock:
            menu_index.rebuild_if_changed(items, INFO_BLOCKS)
    recommender = updated
    get_llm_client()
    return {**meta, "seconds": round(time.perf_counter() - t0, 2), "trainedAt": time.strftime("%Y-%m-%dT%H:%M:%S")}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest, x_internal_key: str | None = Header(None)) -> ChatResponse:
    """Bước 5–9. Chỉ các món qua lọc mới được đưa vào danh sách gợi ý."""
    verify_internal_key(x_internal_key)
    t0 = time.perf_counter()
    intent, mood, c = preprocess(req)
    # Một lượt phải tra cứu trên đúng thực đơn và thông tin quán vừa đồng bộ.
    with index_lock:
        menu_index.rebuild_if_changed(req.menu, restaurant_docs(INFO_BLOCKS, req.restaurant_info))
        doc_order = search(menu_index, build_query(req))
        info = None
        if intent == "THONG_TIN_NHA_HANG":
            info = next((menu_index.docs[i] for i in doc_order if i >= menu_index.n_items), None)
    # Ý định KHAC: chào hỏi thì vẫn gợi ý vài món; lời thô tục hoặc câu ngoài chủ đề (không ràng buộc, không nhắc món) thì không
    kind = ""
    if intent == "KHAC":
        t = normalize(req.message)
        about_food = re.search(pattern_for(t, FOOD_WORDS), t) or mentioned_dishes(req) or c.exclude or c.vegetarian or c.no_spicy \
            or c.has_price()  # bỏ qua "include": từ chung ("bắc", "tình") dễ khớp nhầm
        kind = "abusive" if is_abusive(req.message) else "greeting" if is_greeting(req.message) else "" if about_food else "off_topic"
    wants_items = intent in RECOMMEND_INTENTS and kind not in ("abusive", "off_topic")
    items, how, hint = [], "none", ""
    if wants_items:
        history_ids = [i for turn in req.history for i in turn.item_ids]
        personal, how = personal_rank(recommender, req.customer_id, history_ids, [i.id for i in req.menu], set())
        items, how, hint = recommend_items(req, c, doc_order, intent, personal, how)

    reply, kept, dropped, model = respond(req, intent, mood, c, items, kind, hint, info)
    return ChatResponse(reply=reply, item_ids=kept, dropped_names=dropped, intent=intent, sentiment=mood, constraints=c.__dict__,
                        ranking=how, llm=model, latency_ms=int(1000 * (time.perf_counter() - t0)))
