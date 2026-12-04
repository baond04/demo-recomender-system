"""Bước (3) trên Hình 2.1: TIỀN XỬ LÝ CÂU HỎI (khối M5).

Đầu vào: ChatRequest do BE gửi (câu khách, tối đa 40 tin cũ, thực đơn, dị ứng trong hồ sơ).
Xử lý  : chuẩn hóa (viết tắt, câu không dấu, từ đồng nghĩa) -> nhận ý định, cảm xúc (luật từ khóa)
         -> tách ràng buộc của CẢ PHIÊN bằng từ điển lấy từ chính thực đơn (tránh món gì, phải có gì, chay, cay, giá, số người...)
         -> nhận món khách đang hỏi tới ("món đó", "món thứ 2", hoặc gọi đúng tên).
Đầu ra : intent, mood, Constraints; danh sách món được nhắc; câu hỏi đã thay "món thứ N" bằng tên.
Toàn bộ là luật (regex + từ điển), không có mô hình học.
"""
from __future__ import annotations

import re
from collections import Counter

from crs.constraints import HEALTH, PREGNANT_OR_CHILD, ConstraintParser, Constraints
from crs.intent import classify, sentiment
from crs.textnorm import is_unaccented, normalize, pattern_for, strip_accents
from service.schemas import ChatRequest, MenuItem

REFERENCE = r"(?<!\w)(món (đó|này|kia|ấy|vừa rồi)|nó|cái (đó|này))(?!\w)"  # trỏ chung: món đầu tiên trợ lý vừa nhắc
# "món thứ 2", "thứ năm", "món số 3", "món cuối": vị trí trong danh sách trợ lý vừa đưa. "thứ N" đứng một mình chỉ tính khi câu
# có chữ "món" ("so sánh món thứ 2 và thứ 5"), để "tối thứ bảy còn bàn không" không bị hiểu là món thứ bảy.


# "món thứ 2", "thứ năm", "món số 3", "món cuối": vị trí trong danh sách trợ lý vừa đưa. "thứ N" đứng một mình chỉ tính khi câu
# có chữ "món" ("so sánh món thứ 2 và thứ 5"), để "tối thứ bảy còn bàn không" không bị hiểu là món thứ bảy.
ORDINAL = (r"(?<!\w)((?:món |cái )?thứ|(?:món|cái) số) (\d+|nhất|hai|ba|bốn|tư|năm|sáu|bảy|tám|chín|mười)(?!\w)"
           r"|(?<!\w)món (đầu tiên|đầu|cuối cùng|cuối)(?!\w)")


NUM_WORDS = {strip_accents(k): v for k, v in {"nhất": 1, "đầu tiên": 1, "đầu": 1, "hai": 2, "ba": 3, "bốn": 4, "tư": 4, "năm": 5,
                                                "sáu": 6, "bảy": 7, "tám": 8, "chín": 9, "mười": 10, "cuối cùng": -1, "cuối": -1}.items()}
# Từ đồng nghĩa đưa về chữ thực đơn dùng: (mẫu có dấu, mẫu không dấu, thay bằng). "thịt bò" -> "bò" để khớp thẻ Bò của mọi món
# bò. Bản không dấu chỉ đổi "thit lon": "lon" đứng một mình còn là lon bia.


# Từ đồng nghĩa đưa về chữ thực đơn dùng: (mẫu có dấu, mẫu không dấu, thay bằng). "thịt bò" -> "bò" để khớp thẻ Bò của mọi món
# bò. Bản không dấu chỉ đổi "thit lon": "lon" đứng một mình còn là lon bia.
SYNONYMS = [(r"thịt lợn|lợn", r"thit lon", "heo"), (r"thịt (heo|bò|gà)", r"thit (heo|bo|ga)", r"\1"),
            (r"(thức|nước) uống", r"(thuc|nuoc) uong", "đồ uống")]


REGION = "miền "  # "phải có" chia hai nhóm: vùng miền ("miền nam") và món gì (nguyên liệu, loại món)


RESET = r"(?<!\w)(thôi|món khác|đổi món|cái khác|món gì cũng được)(?!\w)"


COUNT = r"(?<!\w)(\d+)\s*(món|đồ|loại|ly|cốc|thức|chai|lon)(?!\w)"


NOT_INGREDIENT = {"cay", "chay"}  # đã có cờ riêng (no_spicy, vegetarian); để trong từ điển thì "không cay" thành "phải có cay"
# Từ tách từ tên món, nguyên liệu nhưng không phải nguyên liệu khách muốn: "món", "nước" (Nước mía), "sinh" (Sinh tố),
# "đường" (trùng "tiểu đường"), "tiếu" (Hủ tiếu, trùng "tieu duong" khi không dấu)... Thiếu danh sách này thì "gợi ý món hải sản"
# đòi món phải chứa chữ "món" và không tìm được gì.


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


def preprocess(req: ChatRequest) -> tuple[str, str, Constraints]:
    """Gom cả bước (3): ý định, cảm xúc của câu hiện tại và ràng buộc của cả phiên."""
    return classify(req.message), sentiment(req.message), parse_constraints(req)
