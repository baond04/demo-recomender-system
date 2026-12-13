"""Ràng buộc thực đơn dùng chung cho bước 5 và 8."""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from decimal import Decimal

from .textnorm import is_unaccented, normalize, strip_accents

# Câu gõ không dấu: âm tiết đơn trùng từ hay dùng khi hỏi thì không coi là nguyên liệu ("goi y" của "gợi ý" trùng "gỏi",
# "khong" trùng "khổng", "toi" (tôi) trùng "tỏi"). Cụm nhiều âm tiết ("goi cuon") vẫn khớp. Tìm thấy khi chạy thử hệ thống 29/11.
PLAIN_FUNCTION_WORDS = {"khong", "goi", "mon", "con", "nao", "gia", "bao", "nhieu", "tam", "toi", "minh", "cho", "voi", "nen",
                        "lam", "qua", "roi", "do", "chi", "an", "duoc", "co", "di", "nha"}
NEG = r"(?:không ăn được|không ăn|không có|không dùng|không muốn|không thích|kiêng|tránh|dị ứng(?: với)?|bỏ|trừ)"
# Dấu chấm/phẩy có 3 chữ số sau là phân cách hàng nghìn.
NUMBER = r"(?:\d{1,3}(?:[., ]\d{3})+|\d+(?:[.,]\d+)?)"
UNIT = r"(?:trieu|tr|nghin|ngan|k|dong|vnd|d)"
# Tránh đọc số món, năng lượng, số người... thành giá khi thiếu đơn vị.
OTHER = r"(?!\s*(?:mon|loai|ly|coc|chai|nguoi|khach|ban|phan|suat|kcal|calo|cal|gio|phut|tuoi|kg|gram|g|ml)\b)"
AMOUNT = rf"({NUMBER})(?:\s*({UNIT})\b|\b{OTHER})(?![.,]\d)"
RANGE = re.compile(rf"(?<!\w)(?:tu\s+)?{AMOUNT}\s*(?:den|toi|[-–—])\s*{AMOUNT}")
SUFFIX = re.compile(rf"(?<!\w){AMOUNT}\s*tro (len|xuong)\b")
PRICE = re.compile(
    rf"(?<!\w)(khong vuot qua|khong qua|khong hon|toi da|it hon|thap hon|duoi|ngan sach|chi co|khoang|tam|xap xi|"
    rf"it nhat|toi thieu|hon|tren|tu|[<>]=?|[≤≥])\s*{AMOUNT}")


@dataclass
class Constraints:
    include: list[str] = field(default_factory=list)
    exclude: list[str] = field(default_factory=list)
    vegetarian: bool = False
    no_spicy: bool = False
    min_price: int | None = None
    max_price: int | None = None
    strict_min: bool = False
    strict_max: bool = False

    def has_price(self) -> bool:
        return self.min_price is not None or self.max_price is not None

    def is_empty(self) -> bool:
        return not (self.include or self.exclude or self.vegetarian or self.no_spicy or self.has_price())


def _norm(text: str) -> str:
    t = unicodedata.normalize("NFC", text).lower()
    return re.sub(r"\s+", " ", t).strip()


def _money(value: str, unit: str | None) -> int:
    grouped = re.fullmatch(r"\d{1,3}(?:[., ]\d{3})+", value)
    amount = Decimal(re.sub(r"\D", "", value) if grouped else value.replace(",", "."))
    if unit in ("tr", "trieu"):
        return int(amount * 1_000_000)
    if unit in ("k", "nghin", "ngan") or (not unit and amount < 1000):
        return int(amount * 1000)
    return int(amount)


def parse_price(text: str, c: Constraints) -> None:
    """Giá mỗi món bằng đồng. Khoảng n lấy cả hai biên 80% và 120%."""
    plain = strip_accents(text)
    plain = re.sub(r"\b(khoang|tam) gia\b", r"\1", plain)
    span = RANGE.search(plain)
    if span:
        a, ua, b, ub = span.groups()
        c.min_price, c.max_price = sorted((_money(a, ua or ub), _money(b, ub or ua)))
        return
    for match in SUFFIX.finditer(plain):
        num, unit, direction = match.groups()
        if direction == "len":
            c.min_price = _money(num, unit)
        else:
            c.max_price = _money(num, unit)
    for match in PRICE.finditer(plain):
        op, num, unit = match.groups()
        value = _money(num, unit)
        if op in ("khoang", "tam", "xap xi"):
            c.min_price, c.max_price = (value * 80 + 99) // 100, value * 120 // 100
            c.strict_min = c.strict_max = False
        elif op in ("tu", "it nhat", "toi thieu", "hon", "tren", ">", ">=", "≥"):
            c.min_price = value
            c.strict_min = op in ("hon", "tren", ">")
        else:
            c.max_price = value
            c.strict_max = op in ("duoi", "it hon", "thap hon", "<")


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
        parse_price(t, c)
        return c


def _has_word(word: str, phrases: set[str]) -> bool:
    """Khớp nguyên từ: "nấm" khớp "nấm hương" nhưng "mè" không khớp "nấm mèo", "cá" không khớp "các loại"."""
    pat = re.compile(rf"(?<!\w){re.escape(_norm(word))}(?!\w)")
    return any(pat.search(p) for p in phrases)


def satisfies(item: dict, c: Constraints) -> bool:
    """item cần các khóa: ingredients (list[str]); tùy chọn: vegetarian, spicy, price, available, allergens."""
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
    if c.has_price():
        price = item.get("price")
        if price is None:
            return False
        if c.min_price is not None and (price < c.min_price or (c.strict_min and price == c.min_price)):
            return False
        if c.max_price is not None and (price > c.max_price or (c.strict_max and price == c.max_price)):
            return False
    return True


def filter_ranked(ranked_ids: list[int], items: dict[int, dict], c: Constraints, n: int) -> list[int]:
    """Lọc cứng rồi cắt n: giữ nguyên thứ tự của bộ xếp hạng, chỉ bỏ món vi phạm hoặc đã hết."""
    return [i for i in ranked_ids if satisfies(items[i], c)][:n]
