"""Tiền xử lý văn bản và trích thực thể cho 2.2: món ăn, nguyên liệu, khẩu vị, dịp ăn, thời gian.

Cách làm là từ điển + biểu thức chính quy, không huấn luyện. Từ điển món và nguyên liệu lấy từ chính Food.com
(tên công thức và nút nguyên liệu của đồ thị), từ điển khẩu vị và dịp ăn viết tay (xem TASTE, OCCASION).
Không có nhãn thật nên chỉ báo cáo độ phủ và ví dụ, không báo cáo độ chính xác.

Chạy: python -m pcrs.entities --n 20000
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import unicodedata

import numpy as np
import pandas as pd

from .data import OUT_DIR, RAW_DIR, RESULTS_DIR

TASTE = {
    "spicy": ["spicy", "hot", "fiery", "chili", "peppery"], "sweet": ["sweet", "sugary", "dessert-like"],
    "sour": ["sour", "tart", "tangy", "citrusy"], "salty": ["salty", "savory", "briny"],
    "creamy": ["creamy", "rich", "buttery"], "crispy": ["crispy", "crunchy", "crisp"],
    "mild": ["mild", "light", "delicate", "bland"], "smoky": ["smoky", "grilled", "charred"],
}
OCCASION = {
    "christmas": ["christmas", "xmas"], "thanksgiving": ["thanksgiving"], "easter": ["easter"], "halloween": ["halloween"],
    "birthday": ["birthday"], "party": ["party", "potluck", "gathering", "game day", "super bowl"],
    "brunch": ["brunch"], "breakfast": ["breakfast"], "lunch": ["lunch"], "dinner": ["dinner", "supper"],
    "picnic": ["picnic", "bbq", "barbecue", "cookout"], "date night": ["date night", "anniversary", "valentine"],
    "weeknight": ["weeknight", "busy night", "after work"], "kids": ["kids", "children", "toddler"],
}
TIME = re.compile(r"\b(\d{1,3})\s*(?:-|to)?\s*(\d{1,3})?\s*(minutes?|mins?|hours?|hrs?)\b")


def normalize(text: str) -> str:
    """Chuẩn hóa: Unicode NFKC, chữ thường, bỏ thẻ HTML/URL, gộp khoảng trắng, giữ chữ số và dấu nối."""
    t = unicodedata.normalize("NFKC", str(text)).lower()
    t = re.sub(r"<[^>]+>|https?://\S+", " ", t)
    t = re.sub(r"[^a-z0-9\-' ]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def _compile(table: dict[str, list[str]]) -> list[tuple[str, re.Pattern]]:
    return [(k, re.compile(r"\b(?:" + "|".join(re.escape(w) for w in ws) + r")\b")) for k, ws in table.items()]


class Extractor:
    def __init__(self, ingredients: list[str], dishes: list[str]):
        self.ing = {w for w in ingredients if len(w) > 2}
        self.dish = {normalize(d) for d in dishes if len(normalize(d).split()) >= 2}
        self.taste, self.occ = _compile(TASTE), _compile(OCCASION)

    def __call__(self, text: str) -> dict:
        t = normalize(text)
        words = t.split()
        grams = {" ".join(words[i : i + n]) for n in range(1, 7) for i in range(len(words) - n + 1)}
        minutes = []
        for m in TIME.finditer(t):
            hi = int(m.group(2) or m.group(1)) if m.group(2) else int(m.group(1))
            minutes.append(hi * (60 if m.group(3).startswith(("h")) else 1))
        return {
            "dish": sorted(grams & self.dish), "ingredient": sorted(grams & self.ing),
            "taste": [k for k, p in self.taste if p.search(t)], "occasion": [k for k, p in self.occ if p.search(t)],
            "time_minutes": minutes,
        }


def build_extractor() -> Extractor:
    z = np.load(OUT_DIR / "foodcom_k10.npz")
    kinds, names = z["attr_kind"], z["attr_names"]
    return Extractor([str(n) for n, k in zip(names, kinds) if k == "ingredient"], [str(x) for x in z["item_name"]])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=2026)
    args = ap.parse_args()
    ex = build_extractor()
    rev = pd.read_csv(RAW_DIR / "RAW_interactions.csv", usecols=["review"]).dropna()
    rev = rev.sample(args.n, random_state=args.seed)["review"].tolist()
    count = collections.defaultdict(collections.Counter)
    has = collections.Counter()
    examples = []
    for r in rev:
        e = ex(r)
        for k, v in e.items():
            if v:
                has[k] += 1
                if k != "time_minutes":
                    count[k].update(v)
        if len(examples) < 6 and sum(bool(v) for v in e.values()) >= 3:
            examples.append({"text": r[:220], "entities": e})
    out = {"source": "RAW_interactions.csv, cột review", "n_reviews": len(rev), "seed": args.seed,
           "share_of_reviews_with_entity_pct": {k: 100 * has[k] / len(rev) for k in ("dish", "ingredient", "taste", "occasion", "time_minutes")},
           "top_entities": {k: c.most_common(8) for k, c in count.items()}, "examples": examples}
    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / "entities_demo.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False)[:2500])


if __name__ == "__main__":
    main()
