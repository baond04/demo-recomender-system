"""AI service của hệ thống nhà hàng (FastAPI): trợ lý hội thoại GNN+GCL+RAG theo luồng Hình 2.5 (M5–M9) của báo cáo.

Chỉ Spring Boot gọi service này (header X-Internal-Key); FE không gọi thẳng. BE gửi kèm thực đơn hiện tại (có trạng thái
còn/hết), hồ sơ khách (dị ứng) và tình trạng bàn, nên service không đọc CSDL nghiệp vụ.

Chạy: .venv\\Scripts\\python -m uvicorn service.main:app --port 8000
"""
from __future__ import annotations

import re
import time
from collections import Counter

from fastapi import FastAPI, Header, HTTPException

from crs.constraints import HEALTH, PREGNANT_OR_CHILD, ConstraintParser, Constraints, _has_word, filter_ranked
from crs.intent import classify, is_abusive, is_greeting, sentiment
from crs.rag import ground_items, mmr
from crs.retrieval import RRF_K
from crs.textnorm import is_unaccented, normalize, pattern_for, strip_accents
from service.config import EMBED_MODEL, INTERNAL_KEY, RESTAURANT_INFO
from service.llm import generate, get_llm_client, llm_status, parse_reply
from service.prompt import build_prompt, fallback_reply
from service.recommender import Recommender
from service.retrieval import MenuIndex
from service.schemas import ChatRequest, ChatResponse, Interaction, MenuItem, RetrainRequest

INFO_BLOCKS = [b.strip() for b in RESTAURANT_INFO.read_text(encoding="utf-8").split("# ") if b.strip()]
RECOMMEND_INTENTS = ("GOI_Y_MON", "THONG_TIN_MON", "KHAC")
# câu có nói tới món, ăn, uống thì không coi là ngoài phạm vi dù luật ý định không bắt được ("3 món làm với bò")
FOOD_WORDS = r"(?<!\w)(món|ăn|uống|đồ ăn|thức ăn|trà|cà phê|cafe|bia|rượu|sinh tố|nước ép|nước ngọt|giải khát)(?!\w)"

app = FastAPI(title="Restaurant AI service", version="1.1")
recommender = Recommender()
menu_index = MenuIndex(INFO_BLOCKS)


def verify_internal_key(key: str | None) -> None:
    if key != INTERNAL_KEY:
        raise HTTPException(401, "sai X-Internal-Key")


REFERENCE = r"(?<!\w)(món (đó|này|kia|ấy|vừa rồi)|nó|cái (đó|này))(?!\w)"  # trỏ chung: món đầu tiên trợ lý vừa nhắc
# "món thứ 2", "thứ năm", "món số 3", "món cuối": vị trí trong danh sách trợ lý vừa đưa. "thứ N" đứng một mình chỉ tính khi câu
# có chữ "món" ("so sánh món thứ 2 và thứ 5"), để "tối thứ bảy còn bàn không" không bị hiểu là món thứ bảy.
ORDINAL = (r"(?<!\w)((?:món |cái )?thứ|(?:món|cái) số) (\d+|nhất|hai|ba|bốn|tư|năm|sáu|bảy|tám|chín|mười)(?!\w)"
           r"|(?<!\w)món (đầu tiên|đầu|cuối cùng|cuối)(?!\w)")
NUM_WORDS = {strip_accents(k): v for k, v in {"nhất": 1, "đầu tiên": 1, "đầu": 1, "hai": 2, "ba": 3, "bốn": 4, "tư": 4, "năm": 5,
                                                "sáu": 6, "bảy": 7, "tám": 8, "chín": 9, "mười": 10, "cuối cùng": -1, "cuối": -1}.items()}
# Từ đồng nghĩa đưa về chữ thực đơn dùng: (mẫu có dấu, mẫu không dấu, thay bằng). "thịt bò" -> "bò" để khớp thẻ Bò của mọi món
# bò. Bản không dấu chỉ đổi "thit lon": "lon" đứng một mình còn là lon bia.
SYNONYMS = [(r"thịt lợn|lợn", r"thit lon", "heo"), (r"thịt (heo|bò|gà)", r"thit (heo|bo|ga)", r"\1"),
            (r"(thức|nước) uống", r"(thuc|nuoc) uong", "đồ uống")]
REGION = "miền "  # "phải có" chia hai nhóm: vùng miền ("miền nam") và món gì (nguyên liệu, loại món)
RESET = r"(?<!\w)(thôi|món khác|đổi món|cái khác|món gì cũng được)(?!\w)"
COUNT = r"(?<!\w)(\d+)\s*(món|đồ|loại|ly|cốc|thức|chai|lon)(?!\w)"
COMPARE = r"so sánh|hơn|nhất|khác (nhau|gì)|giống"  # "món nào rẻ hơn?" không nêu món: so các món trợ lý vừa nhắc
# khách xin "món" mà không nhắc đồ uống thì không đưa đồ uống vào danh sách ("gợi ý 10 món" mà có Trà đá, Nước mía)
# "món nào rẻ nhất / đắt nhất / cay nhất / ít cay nhất" (hoặc "hơn") trên các món đang so: code tính từ thực đơn, LLM chỉ diễn
# đạt (LLM từng trả lời ngược "rẻ nhất" thành "cao cấp nhất"). (mẫu, khóa so, chọn min/max, nhãn)
SUPERLATIVES = [(r"ít cay|không cay|đỡ cay", lambda i: i.spicy_level, min, "ít cay nhất"), (r"cay", lambda i: i.spicy_level, max, "cay nhất"),
                (r"rẻ", lambda i: i.price, min, "rẻ nhất"), (r"đắt|mắc|sang", lambda i: i.price, max, "đắt nhất")]
DRINK_WORDS = r"(?<!\w)(uống|đồ uống|nước|trà|cà phê|cafe|bia|rượu|sinh tố|nước ép|giải khát)(?!\w)"
NOT_INGREDIENT = {"cay", "chay"}  # đã có cờ riêng (no_spicy, vegetarian); để trong từ điển thì "không cay" thành "phải có cay"
# Từ tách từ tên món, nguyên liệu nhưng không phải nguyên liệu khách muốn: "món", "nước" (Nước mía), "sinh" (Sinh tố),
# "đường" (trùng "tiểu đường"), "tiếu" (Hủ tiếu, trùng "tieu duong" khi không dấu)... Thiếu danh sách này thì "gợi ý món hải sản"
# đòi món phải chứa chữ "món" và không tìm được gì.
NOT_WISHED = {"món", "nước", "sinh", "nhật", "đường", "tiểu", "tiếu", "liên", "hoan", "tối", "trưa", "nay", "người", "bạn", "mình",
              "nhà", "hàng", "ngon", "đặc", "biệt", "kiểu", "loại", "các", "với", "cho", "theo", "phần", "đĩa", "chén", "ly",
              "bao", "nhiêu", "giá", "không", "nào", "còn", "hôm",
              "gợi", "giới", "thiệu", "danh", "sách", "nhất", "xuất", "bán", "chạy", "làm",
              "bầu", "thai", "trẻ", "nhỏ", "tuổi"}  # "mang bầu" mà thành "phải có bầu" (quả bầu) thì mất điều kiện "món bò" trước đó  # từ dùng để hỏi ("bao nhiêu" trùng "Bánh bao",
# "giới thiệu" trùng một từ trong tên món: thành "phải có giới" và gợi ý sai món, lỗi thấy khi chạy thử 01/12)


def parse_constraints(req: ChatRequest) -> Constraints:
    """M5: từ vựng nguyên liệu lấy từ thẻ, nguyên liệu trong công thức và tên món của thực đơn hiện tại.

    Ràng buộc là trạng thái của cả phiên: món tránh, chay, không cay khách đã nói ở lượt trước vẫn giữ; giá, calo, số người
    lấy lần nói gần nhất. Riêng "có nguyên liệu X" chỉ tính ở câu hiện tại vì khách hay đổi món muốn hỏi.
    """
    # cụm đầy đủ ("tôm khô") và từng từ ("tôm") của tên món, nguyên liệu: khách thường chỉ nói "tôm"
    freq = Counter(t.lower() for i in req.menu for t in i.tags + i.ingredients + category_terms(i))
    freq.update(w for i in req.menu for text in [i.name, *i.ingredients] for w in re.findall(r"\w+", text.lower()) if len(w) > 2)
    # từ phổ biến trước: câu không dấu "dau nanh" khớp "đậu nành" (nhiều món) chứ không khớp chữ gõ sai "đâu nanh" (một món).
    # So cả dạng không dấu với NOT_INGREDIENT: "cây" bỏ dấu là "cay", để lại thì "khong cay" thành "phải có cây".
    parser = ConstraintParser(sorted((w for w in freq if w not in NOT_WISHED and strip_accents(w) not in NOT_INGREDIENT),
                                     key=lambda w: (-freq[w], w)))
    def parse(text: str) -> Constraints:
        t = canonical(text)
        c = parser(t)
        # cụm đã đọc là mang bầu, trẻ nhỏ, bệnh thì không tìm nguyên liệu trong đó: "toi dang mang bau" bỏ dấu có "mang" trùng
        # "măng", "tieu duong" trùng "tiêu"; để lại thì "phải có măng" thay mất "món bò" của câu trước
        spans = "|".join([PREGNANT_OR_CHILD, *HEALTH.values()])
        if c.pregnant_or_child or c.health:
            c.include = parser(re.sub(pattern_for(t, spans), " ", t)).include
        return c
    c = parse(req.message)
    # "phải có": câu nói tiếp ("tôi mang bầu", "món miền Nam") thêm điều kiện cho yêu cầu trước ("10 món bò"), nên mỗi nhóm
    # (món gì, vùng miền) lấy theo câu gần nhất có nói tới nhóm đó; nói nhóm mới ("còn món gà?") thì thay nhóm cũ. Chỉ kế thừa từ
    # câu xin gợi ý (ý định GOI_Y_MON, KHAC), dừng ở câu "thôi", "món khác".
    what = [w for w in c.include if not w.startswith(REGION)]
    region = [w for w in c.include if w.startswith(REGION)]
    inherit = not re.search(pattern_for(normalize(req.message), RESET), normalize(req.message))
    for turn in reversed([t for t in req.history if t.role == "USER"]):
        p = parse(turn.content)
        if inherit and classify(turn.content) in ("GOI_Y_MON", "KHAC"):
            what = what or [w for w in p.include if not w.startswith(REGION)]
            region = region or [w for w in p.include if w.startswith(REGION)]
        inherit = inherit and not re.search(pattern_for(normalize(turn.content), RESET), normalize(turn.content))
        c.exclude = list(dict.fromkeys(c.exclude + p.exclude))
        c.vegetarian, c.no_spicy = c.vegetarian or p.vegetarian, c.no_spicy or p.no_spicy
        # mang bầu/trẻ nhỏ, bệnh: cũng là trạng thái của cả phiên (lượt sau "có món gà không?" vẫn phải tránh món tái, có cồn)
        c.pregnant_or_child = c.pregnant_or_child or p.pregnant_or_child
        c.health = list(dict.fromkeys(c.health + p.health))
        c.occasion, c.meal_time = c.occasion or p.occasion, c.meal_time or p.meal_time
        c.max_price, c.max_kcal, c.party_size = c.max_price or p.max_price, c.max_kcal or p.max_kcal, c.party_size or p.party_size
    c.include = [w for w in what + region if w not in c.exclude]
    return c


def canonical(text: str) -> str:
    """Câu đã chuẩn hóa (viết tắt) và đổi từ đồng nghĩa về chữ của thực đơn: "thịt lợn" -> "heo", "thức uống" -> "đồ uống"."""
    t = normalize(text)
    plain = is_unaccented(t)
    for accented, unaccented, rep in SYNONYMS:
        t = re.sub(rf"(?<!\w)(?:{unaccented if plain else accented})(?!\w)", strip_accents(rep) if plain else rep, t)
    return t


def category_terms(item: MenuItem) -> list[str]:
    """Danh mục như một thuộc tính để khách xin theo loại ("10 đồ uống", "món tráng miệng"). "Bún, phở, mì" tách từng phần;
    bỏ phần có chữ chay/cay vì đã có cờ riêng ("Món chay" mà thành "phải có món chay" thì loại món chay ở danh mục khác)."""
    parts = [p.strip() for p in item.category.lower().split(",") if p.strip()]
    return [p for p in parts if not set(strip_accents(p).split()) & NOT_INGREDIENT]


def requested_count(req: ChatRequest) -> int | None:
    """Số món khách xin ("gợi ý 10 món", "5 đồ uống"); câu nói tiếp không nêu số thì lấy số của câu xin gợi ý gần nhất."""
    for k, text in enumerate([req.message, *(t.content for t in reversed(req.history) if t.role == "USER")]):
        t = normalize(text)
        m = re.search(pattern_for(t, COUNT), t)
        if m and int(m.group(1)) > 0:
            return min(int(m.group(1)), 10)  # tối đa 10 thẻ món trong hộp chat
        if k > 0 and classify(text) == "GOI_Y_MON":
            return None  # câu xin gợi ý gần nhất không nêu số: dùng mặc định
    return None


def ordinal_refs(req: ChatRequest) -> list[tuple[re.Match, int]]:
    """Các cụm "món thứ N", "món cuối" trong câu và id món chúng trỏ tới, trên danh sách gợi ý gần nhất (từ 2 món): "món cuối"
    sau câu hỏi giá một món vẫn là món cuối của danh sách khách đã thấy."""
    t = normalize(req.message)
    last = next((h.item_ids for h in reversed(req.history) if h.role == "ASSISTANT" and h.item_ids), [])
    lst = next((h.item_ids for h in reversed(req.history) if h.role == "ASSISTANT" and len(h.item_ids) > 1), last)
    has_mon = re.search(pattern_for(t, r"(?<!\w)món(?!\w)"), t)
    out = []
    for m in re.finditer(pattern_for(t, ORDINAL), t):
        if m.group(1) in ("thứ", "thu") and not has_mon:
            continue
        word = strip_accents(m.group(2) or m.group(3))
        k = int(word) if word.isdigit() else NUM_WORDS.get(word)
        pos = k - 1 if k and k > 0 else k
        if k and -len(lst) <= pos < len(lst):
            out.append((m, lst[pos]))
    return out


def resolved_question(req: ChatRequest) -> str:
    """Câu hỏi gửi LLM, đã thay "món thứ 2" bằng tên món: LLM hay đếm theo khối 4 của prompt thay vì danh sách khách đã thấy."""
    refs = ordinal_refs(req)
    if not refs:
        return req.message
    names = {i.id: i.name for i in req.menu}
    t = normalize(req.message)
    for m, i in reversed(refs):
        t = t[: m.start()] + f"món {names.get(i, m.group(0))}" + t[m.end():]
    return t


def mentioned_dishes(req: ChatRequest) -> list[int]:
    """Món khách đang hỏi tới: món được trỏ ("món đó", "món thứ hai" -> món trợ lý vừa nhắc), hoặc món gọi đúng tên trong câu."""
    t = normalize(req.message)
    key = strip_accents if is_unaccented(t) else (lambda x: x)
    hits = [(m.start(), i) for m, i in ordinal_refs(req)]  # (vị trí trong câu, id món): trả theo thứ tự khách nhắc
    last = next((h for h in reversed(req.history) if h.role == "ASSISTANT" and h.item_ids), None)
    if last and not hits and re.search(pattern_for(t, REFERENCE), t):
        hits.append((0, last.item_ids[0]))
    found = [i for i in sorted(req.menu, key=lambda i: -len(i.name)) if key(normalize(i.name)) in key(t)]
    hits += [(key(t).find(key(normalize(i.name))), i.id) for i in found
             if not any(normalize(i.name) in normalize(o.name) and o is not i for o in found)]
    return list(dict.fromkeys(i for _, i in sorted(hits)))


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


def recommend_items(req: ChatRequest, c: Constraints, doc_order: list[int], intent: str) -> tuple[list[MenuItem], str, str]:
    """M7: trộn RRF thứ tự cá nhân hóa (GNN, món đã nhắc, hoặc phổ biến) với thứ tự liên quan câu hỏi, rồi lọc cứng."""
    menu_ids = [i.id for i in req.menu]
    by_id = {i.id: i for i in req.menu}
    mentioned = [x for t in req.history for x in t.item_ids]
    personal, how = recommender.rank(req.customer_id, mentioned, menu_ids, set())
    relevant = [req.menu[k].id for k in doc_order if k < menu_index.n_items]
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
    # BE gửi đúng thực đơn như lúc chat: dựng sẵn chỉ mục và kết nối Gemini ở đây để câu hỏi đầu tiên không phải chờ
    if items:
        menu_index.rebuild_if_changed(items)
    get_llm_client()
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
        t = normalize(req.message)
        about_food = re.search(pattern_for(t, FOOD_WORDS), t) or mentioned_dishes(req) or c.exclude or c.vegetarian or c.no_spicy \
            or c.max_price or c.max_kcal or c.party_size or c.pregnant_or_child  # bỏ qua "include": từ chung ("bắc", "tình") dễ khớp nhầm
        kind = "abusive" if is_abusive(req.message) else "greeting" if is_greeting(req.message) else "" if about_food else "off_topic"
    wants_items = intent in RECOMMEND_INTENTS and kind not in ("abusive", "off_topic")
    # M7: thứ tự cá nhân hóa (GNN+GCL) trộn RRF với thứ tự liên quan câu hỏi, rồi lọc cứng ràng buộc
    items, how, hint = recommend_items(req, c, doc_order, intent) if wants_items else ([], "none", "")

    # M8 + M9: prompt 5 khối -> Gemini; không có khóa, lỗi mạng hoặc hết hạn mức thì text = None
    sold_out = [i.name for i in req.menu if i.id in mentioned_dishes(req) and not i.is_available]  # món khách hỏi mà đang hết
    # hỏi về món cụ thể: ghi rõ tên món khách trỏ tới ("món thứ 2" là món thứ 2 khách thấy, không phải thứ 2 ở khối 4 của prompt)
    asked_about = [i.name for i in items] if intent == "THONG_TIN_MON" and mentioned_dishes(req) else []
    text, model = generate(build_prompt(req, intent, c, context, items, sold_out, kind, asked_about, hint, resolved_question(req)))
    if text:  # M9 hậu kiểm: tên LLM nhắc mà không thuộc danh sách đã gợi ý thì ghi vào dropped
        reply, names = parse_reply(text)
        said, dropped = ground_items(names, {" ".join(i.name.lower().split()): i.id for i in items})
        # thẻ món: xin gợi ý thì hiện đủ món code đã chọn (LLM thường chỉ kể vài món trong 4 câu); hỏi thông tin ("món nào rẻ
        # hơn") thì hiện món câu trả lời nói tới. Giữ thứ tự xếp hạng để "món thứ N" khớp thứ tự khách thấy.
        kept = [i.id for i in items if intent != "THONG_TIN_MON" or hint or len(items) <= 2 or not said or i.id in said]
    else:
        reply, kept, dropped = fallback_reply(intent, mood, req, context, items, sold_out, c, kind), [i.id for i in items], []
    return ChatResponse(reply=reply, item_ids=kept, dropped_names=dropped, intent=intent, sentiment=mood, constraints=c.__dict__,
                        ranking=how, llm=model, latency_ms=int(1000 * (time.perf_counter() - t0)))
