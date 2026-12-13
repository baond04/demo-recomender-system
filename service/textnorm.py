"""Chuẩn hóa câu tiếng Việt trước khi áp luật (khối M5): viết tắt kiểu chat và câu gõ không dấu.

Hai lỗi lớn nhất tìm thấy trên tập dev của bộ hội thoại tự xây (crs/vi_dialog.py): luật chỉ khớp chữ có dấu đầy đủ.
- Viết tắt được bung ra trước: "ko"/"k" -> "không", "đc" -> "được", "mk" -> "mình", "4 ng" -> "4 người"...
- Câu không có ký tự có dấu nào được coi là gõ không dấu: luật và từ điển được so trên bản bỏ dấu của chúng.
"""
from __future__ import annotations

import re
import unicodedata

ABBREVIATIONS = [(r"\b(ko|k|hok|hông|kh)\b(?!\s*(?:đồng|vnd))", "không"), (r"\b(đc|dc|dk)\b", "được"), (r"\b(mk|mik)\b", "mình"),
                 (r"(\d)\s*(ng)\b", r"\1 người"), (r"\b(bnhiu|bn|bao nhieu)\b", "bao nhiêu"), (r"\bvs\b", "với"), (r"\b(j|gi)\b(?=\s*(?:\?|$))", "gì")]


def strip_accents(text: str) -> str:
    t = unicodedata.normalize("NFD", text).replace("đ", "d").replace("Đ", "D")
    return unicodedata.normalize("NFC", "".join(c for c in t if unicodedata.category(c) != "Mn"))


def is_unaccented(text: str) -> bool:
    """Câu có chữ cái nhưng không có chữ nào mang dấu tiếng Việt."""
    return bool(re.search(r"[a-zA-Z]", text)) and strip_accents(text) == text


def normalize(text: str) -> str:
    """Chữ thường, NFC, gộp khoảng trắng, bung viết tắt. Số liền "k" (200k) giữ nguyên vì là đơn vị tiền."""
    t = re.sub(r"\s+", " ", unicodedata.normalize("NFC", text).lower()).strip()
    t = re.sub(r"(\d)\s+k\b", r"\1k", t)
    plain = is_unaccented(t)
    for pat, rep in ABBREVIATIONS:  # câu không dấu thì bung ra cũng không dấu, để cả câu vẫn so với mẫu bỏ dấu
        t = re.sub(pat, strip_accents(rep) if plain else rep, t)
    return t


def pattern_for(text: str, pattern: str) -> str:
    """Mẫu regex phù hợp với câu: câu không dấu thì so với mẫu đã bỏ dấu."""
    return strip_accents(pattern) if is_unaccented(text) else pattern
