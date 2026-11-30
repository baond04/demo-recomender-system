"""Trích ràng buộc cứng từ câu tiếng Việt và lọc danh sách ứng viên (mục 2.2 và 2.5 của báo cáo).

Không huấn luyện: từ điển nguyên liệu lấy từ chính danh mục món, còn lại là biểu thức chính quy.
Đầu vào: câu của khách. Đầu ra: dict ràng buộc, ví dụ
  "tôi dị ứng tôm, muốn món chay dưới 400 calo, không cay, tầm 150k cho 4 người"
  -> {include: [], exclude: ['tôm'], vegetarian: True, max_kcal: 400, no_spicy: True, max_price: 150000, party_size: 4}
Hàm satisfies() kiểm một món có thỏa mọi ràng buộc không; filter_ranked() giữ thứ tự gốc của bộ xếp hạng (GNN hoặc RAG)
và chỉ bỏ món vi phạm, nên thứ hạng cá nhân hóa không bị thay đổi.

Ngoài ràng buộc cứng, bộ trích còn lấy các thực thể ngữ cảnh theo khung mục 2.2 của GVHD (dịp ăn uống, thời gian) và các
trường hợp đặc biệt về sức khỏe:
  - mang bầu, trẻ nhỏ: LỌC CỨNG món có thẻ "Sống/tái", "Có cồn" và món cay từ mức 2;
  - bệnh (tiểu đường, gout...): KHÔNG lọc theo bệnh (không tư vấn y tế), chỉ ghi nhận để câu trả lời khuyên hỏi bác sĩ, nhân viên.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from .textnorm import is_unaccented, normalize, strip_accents

# Thẻ món mà người mang bầu, trẻ nhỏ nên tránh (gắn ở BE); cùng với món cay từ mức này trở lên
SENSITIVE_TAGS = ("sống/tái", "có cồn")
SENSITIVE_SPICY = 2
PREGNANT_OR_CHILD = r"mang bầu|có bầu|mang thai|bà bầu|đang bầu|trẻ (em|nhỏ|con)|em bé|con nhỏ|cho (bé|con)\b|các bé|bé \d+ tuổi"
HEALTH = {"tiểu đường": r"tiểu đường|đái tháo đường", "gout": r"\bgout\b|\bgút\b", "huyết áp": r"huyết áp",
          "dạ dày": r"dạ dày|bao tử", "mỡ máu": r"mỡ máu|cholesterol"}
OCCASION = {"sinh nhật": r"sinh nhật", "liên hoan": r"liên hoan|tất niên|họp lớp|tụ tập|tiệc",
            "hẹn hò": r"hẹn hò|kỷ niệm|người yêu|lãng mạn", "gia đình": r"gia đình|bố mẹ|ông bà",
            "tiếp khách": r"tiếp khách|đối tác|khách hàng công ty"}
MEAL_TIME = {"sáng": r"bữa sáng|buổi sáng|ăn sáng", "trưa": r"\btrưa\b", "tối": r"\btối\b", "khuya": r"\bkhuya\b|ăn đêm"}

# Câu gõ không dấu: âm tiết đơn trùng từ hay dùng khi hỏi thì không coi là nguyên liệu ("goi y" của "gợi ý" trùng "gỏi",
# "khong" trùng "khổng", "toi" (tôi) trùng "tỏi"). Cụm nhiều âm tiết ("goi cuon") vẫn khớp. Tìm thấy khi chạy thử hệ thống 29/11.
PLAIN_FUNCTION_WORDS = {"khong", "goi", "mon", "con", "nao", "gia", "bao", "nhieu", "tam", "toi", "minh", "cho", "voi", "nen",
                        "lam", "qua", "roi", "do", "chi", "an", "duoc", "co", "di", "nha"}
NEG = r"(?:không ăn được|không ăn|không có|không dùng|không muốn|không thích|kiêng|tránh|dị ứng(?: với)?|bỏ|trừ)"
NUM = r"(\d+(?:[.,]\d+)?)"


@dataclass
class Constraints:
    include: list[str] = field(default_factory=list)
    exclude: list[str] = field(default_factory=list)
    vegetarian: bool = False
    no_spicy: bool = False
    max_kcal: int | None = None
    max_price: int | None = None
    party_size: int | None = None
    pregnant_or_child: bool = False                          # mang bầu hoặc đi cùng trẻ nhỏ
    health: list[str] = field(default_factory=list)          # bệnh khách nhắc tới, ví dụ ["tiểu đường"]
    occasion: str | None = None                              # dịp ăn uống: sinh nhật, liên hoan, hẹn hò, gia đình, tiếp khách
    meal_time: str | None = None                             # bữa: sáng, trưa, tối, khuya

    def is_empty(self) -> bool:
        return not (self.include or self.exclude or self.vegetarian or self.no_spicy or self.max_kcal or self.max_price
                    or self.pregnant_or_child)


def _norm(text: str) -> str:
    t = unicodedata.normalize("NFC", text).lower()
    return re.sub(r"\s+", " ", t).strip()


def _money(value: str, unit: str | None) -> int:
    v = float(value.replace(",", ".")) if unit else float(value.replace(".", "").replace(",", ""))
    unit = strip_accents(unit) if unit else None
    if unit in ("k", "nghin", "ngan"):
        v *= 1000
    elif unit in ("tr", "trieu"):
        v *= 1_000_000
    return int(v)


class ConstraintParser:
    def __init__(self, vocabulary: list[str]):
        """vocabulary: tên nguyên liệu (chữ thường) có trong danh mục; khớp từ dài nhất trước.
        Thêm bản bỏ dấu của từ điển để đọc câu gõ không dấu ("di ung tom" -> tôm). Hai từ trùng nhau khi bỏ dấu thì lấy từ
        đứng trước trong vocabulary (người gọi xếp từ phổ biến trước); không dùng set để thứ tự không đổi giữa các lần chạy."""
        words = sorted(dict.fromkeys(_norm(w) for w in vocabulary if len(w) > 1), key=len, reverse=True)
        alt = lambda ws: re.compile(r"(?<!\w)(" + "|".join(re.escape(w) for w in ws) + r")(?!\w)") if ws else None
        self.vocab = alt(words)
        self.plain_to_word = {}
        for w in words:
            p = strip_accents(w)
            if " " not in p and p in PLAIN_FUNCTION_WORDS:
                continue
            self.plain_to_word.setdefault(p, w)
        self.vocab_plain = alt(sorted(self.plain_to_word, key=len, reverse=True))

    def __call__(self, text: str) -> Constraints:
        t = normalize(text)  # chữ thường, bung viết tắt ("ko ăn đc" -> "không ăn được")
        plain = is_unaccented(t)
        P = (lambda pat: strip_accents(pat)) if plain else (lambda pat: pat)
        c = Constraints()
        vocab = self.vocab_plain if plain else self.vocab
        if vocab:
            for m in vocab.finditer(t):
                before = t[max(0, m.start() - 40) : m.start()]
                # phủ định gần nhất phía trước, chưa bị một mệnh đề khẳng định ("muốn", "có", dấu phẩy) cắt ngang
                last = list(re.finditer(P(NEG), before))
                neg = bool(last) and not re.search(P(r"[,.;]|\b(muốn|cần|thích ăn|gợi ý)\b"), before[last[-1].end():])
                word = self.plain_to_word[m.group(1)] if plain else m.group(1)
                (c.exclude if neg else c.include).append(word)
        c.include = [w for w in dict.fromkeys(c.include) if w not in c.exclude]
        c.exclude = list(dict.fromkeys(c.exclude))
        c.vegetarian = bool(re.search(P(r"\b(ăn chay|món chay|đồ chay|chay)\b"), t)) and not re.search(P(r"không (ăn )?chay"), t)
        c.no_spicy = bool(re.search(P(r"(không|ít|chưa|kém) (ăn được )?cay|không ăn cay"), t))
        m = re.search(P(r"(?:dưới|không quá|ít hơn|tối đa|<)\s*") + NUM + r"\s*(?:calo|kcal|cal)\b", t)
        c.max_kcal = int(float(m.group(1).replace(",", "."))) if m else None
        m = re.search(P(r"(?:dưới|không quá|tối đa|tầm|khoảng|ngân sách|chỉ có|<)\s*") + NUM + P(r"\s*(k|nghìn|ngàn|tr|triệu|đ|đồng|vnd)\b"), t)
        if m:
            unit = m.group(2) if strip_accents(m.group(2)) in ("k", "nghin", "ngan", "tr", "trieu") else None
            c.max_price = _money(m.group(1), unit)
        m = re.search(P(r"(?:cho|nhóm|bàn|đi)\s*") + NUM + P(r"\s*(?:người|khách|bạn)"), t) or re.search(NUM + P(r"\s*người"), t)
        c.party_size = int(float(m.group(1))) if m else None
        # Thực thể ngữ cảnh và trường hợp đặc biệt: so mẫu trên câu đã chuẩn hóa (câu không dấu so với mẫu bỏ dấu)
        found = lambda pat: bool(re.search(P(pat), t))
        c.pregnant_or_child = found(PREGNANT_OR_CHILD)
        c.health = [name for name, pat in HEALTH.items() if found(pat)]
        c.occasion = next((name for name, pat in OCCASION.items() if found(pat)), None)
        c.meal_time = next((name for name, pat in MEAL_TIME.items() if found(pat)), None)
        return c


def _has_word(word: str, phrases: set[str]) -> bool:
    """Khớp nguyên từ: "nấm" khớp "nấm hương" nhưng "mè" không khớp "nấm mèo", "cá" không khớp "các loại"."""
    pat = re.compile(rf"(?<!\w){re.escape(_norm(word))}(?!\w)")
    return any(pat.search(p) for p in phrases)


def satisfies(item: dict, c: Constraints) -> bool:
    """item cần các khóa: ingredients (list[str]); tùy chọn: vegetarian, spicy, kcal, price, available, allergens."""
    ings = {_norm(i) for i in item.get("ingredients", [])} | {_norm(a) for a in item.get("allergens", [])}
    # "phải có" so với "wanted" nếu có (hệ thống: thẻ món cho chữ là tên thẻ, để "món gà" không khớp "trứng gà" trong công thức);
    # điều cấm luôn so với mọi thành phần
    wanted = {_norm(i) for i in item["wanted"]} if "wanted" in item else ings
    if item.get("available") is False:
        return False
    if any(_has_word(x, ings) for x in c.exclude):
        return False
    if c.include and not all(_has_word(x, wanted) for x in c.include):
        return False
    if c.vegetarian and not item.get("vegetarian", False):
        return False
    if c.no_spicy and item.get("spicy", 0) > 0:
        return False
    if c.pregnant_or_child and (any(_has_word(x, ings) for x in SENSITIVE_TAGS) or item.get("spicy", 0) >= SENSITIVE_SPICY):
        return False
    if c.max_kcal is not None and item.get("kcal") is not None and item["kcal"] >= c.max_kcal:
        return False
    if c.max_price is not None and item.get("price") is not None and item["price"] > c.max_price:
        return False
    return True


def filter_ranked(ranked_ids: list[int], items: dict[int, dict], c: Constraints, n: int) -> list[int]:
    """Lọc cứng rồi cắt n: giữ nguyên thứ tự của bộ xếp hạng, chỉ bỏ món vi phạm hoặc đã hết."""
    return [i for i in ranked_ids if satisfies(items[i], c)][:n]
