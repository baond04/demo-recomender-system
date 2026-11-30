"""ViFoodRec: danh mục 4.000 món Việt (Tran et al., PACLIC 2024) dùng cho thực nghiệm RAG tiếng Việt.

Ba việc:
  stats      kiểm định chất lượng ratings.csv (có tín hiệu sở thích hay chỉ là nhiễu) -> results/dataset_vifoodrec.json
  questions  sinh bộ câu hỏi tiếng Việt có đáp án từ danh mục, seed cố định -> data_processed/vifood_questions.json

Chạy: python -m crs.vifood stats | questions
"""
from __future__ import annotations

import argparse
import json
import re
import unicodedata

import numpy as np
import pandas as pd

from .data import OUT_DIR, RESULTS_DIR, ROOT

DATA_DIR = ROOT / "ViFoodRec_Dataset"
QUESTIONS = OUT_DIR / "vifood_questions.json"
SKIP_HEAD = ("gia vị", "ăn kèm", "nguyên liệu", "phần")  # tiêu đề nhóm trong cột ingredients, không phải nguyên liệu
NOT_INGREDIENT = {"trang trí", "rau thơm", "rau nêm", "nước", "nước sôi", "nước lọc", "đá", "đá viên", "dụng cụ", "khuôn"}


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", str(text)).strip()


def parse_ingredients(text: str) -> list[str]:
    """'Cà tím: 2 trái, Thịt xay: 150g, Gia vị: Dầu ăn, tiêu' -> ['cà tím', 'thịt xay', 'dầu ăn', 'tiêu'].

    Bỏ định lượng (cắt từ chữ số hoặc phân số đầu tiên), bỏ tiêu đề nhóm như 'Gia vị:'.
    """
    out = []
    for part in nfc(text).lower().split(","):
        if ":" in part:
            head, tail = part.split(":", 1)
            part = tail if head.strip().startswith(SKIP_HEAD) else head
        part = re.split(r"[\d½¼¾/]", part)[0]
        part = re.sub(r"\s+", " ", part).strip(" .-")
        if 1 < len(part) <= 30 and part not in out and part not in NOT_INGREDIENT and not part.startswith("trang trí"):
            out.append(part)
    return out


def load_catalog() -> pd.DataFrame:
    f = pd.read_csv(DATA_DIR / "foods.csv")
    for c in ("dish_name", "description", "dish_type", "dish_tags", "serving_size"):
        f[c] = f[c].map(nfc)
    f["ingredient_list"] = f["ingredients"].map(parse_ingredients)
    f["vegetarian"] = f["dish_type"].eq("Món chay")
    return f


def document(row) -> str:
    """Văn bản một món đưa vào chỉ mục vector: đúng các trường khách hay hỏi."""
    return (f"Tên món: {row.dish_name}\nLoại: {row.dish_type}\nMô tả: {row.description}\n"
            f"Nguyên liệu: {', '.join(row.ingredient_list)}\nThẻ: {row.dish_tags}\n"
            f"Khẩu phần: {row.serving_size}. Thời gian nấu: {row.cooking_time} phút. Năng lượng: {row.calories} kcal.")


# ---------------------------------------------------------------- kiểm định ratings

def rating_signal(r: pd.DataFrame, seed: int = 0) -> dict:
    """Nếu rating có sở thích thật thì trung bình theo món lệch nhau nhiều hơn nhiễu, và hai nửa dữ liệu cho cùng thứ hạng món.

    So độ lệch chuẩn quan sát của trung bình theo món (theo người dùng) với mức kỳ vọng nếu rating là nhiễu độc lập
    cùng phương sai: sqrt(var / n_ratings). Thêm tương quan nửa–nửa của trung bình theo món (độ tin cậy chia đôi).
    """
    var = float(r.rating.var())
    out = {}
    for key, name in (("foodId", "item"), ("userId", "user")):
        g = r.groupby(key).rating.agg(["mean", "size"])
        out[f"{name}_mean_std_observed"] = float(g["mean"].std())
        out[f"{name}_mean_std_if_noise"] = float(np.sqrt(var / g["size"]).mean())
    half = np.random.default_rng(seed).random(len(r)) < 0.5
    a, b = r[half].groupby("foodId").rating.mean(), r[~half].groupby("foodId").rating.mean()
    out["split_half_item_mean_corr"] = float(a.corr(b))
    p = r.pivot(index="userId", columns="foodId", values="rating")
    c = p.T.corr(min_periods=200).to_numpy()
    iu = np.triu_indices_from(c, 1)
    out["mean_abs_user_user_corr"] = float(np.nanmean(np.abs(c[iu])))
    return out


def uniformity(values: pd.Series) -> dict:
    """Tỷ lệ của mức xuất hiện nhiều nhất và ít nhất; gần 1 nghĩa là phân bố đều bất thường."""
    vc = values.value_counts()
    return {"levels": int(len(vc)), "max_over_min_count": float(vc.max() / vc.min())}


def cmd_stats(args) -> None:
    f, r = load_catalog(), pd.read_csv(DATA_DIR / "ratings.csv")
    out = {
        "source": "Tran et al., PACLIC 2024; github.com/QuocAn55/DS300, Data/Clean Dataset (tải 13/11/2026)",
        "foods": {"n_dishes": len(f), "n_unique_names": int(f.dish_name.nunique()),
                  "vegetarian": int(f.vegetarian.sum()),
                  "ingredients_per_dish_mean": float(f.ingredient_list.map(len).mean()),
                  "n_unique_ingredients": int(len({i for l in f.ingredient_list for i in l})),
                  "calories_range": [int(f.calories.min()), int(f.calories.max())],
                  "cooking_time_range": [int(f.cooking_time.min()), int(f.cooking_time.max())],
                  "calories_hist_10bins": np.histogram(f.calories, 10)[0].tolist(),
                  "cooking_time_hist_8bins": np.histogram(f.cooking_time, 8)[0].tolist()},
        "ratings": {"n_rows": len(r), "n_users": int(r.userId.nunique()), "n_items": int(r.foodId.nunique()),
                    "per_user_min_max": [int(x) for x in r.groupby("userId").size().agg(["min", "max"])],
                    "rating_levels": uniformity(r.rating),
                    "rating_counts": {str(k): int(v) for k, v in r.rating.value_counts().sort_index().items()},
                    **rating_signal(r, args.seed)},
    }
    for key in ("calories_hist_10bins", "cooking_time_hist_8bins"):
        h = out["foods"][key]
        out["foods"][key.replace("hist", "max_over_min")] = max(h) / min(h)
    out["foods_note"] = ("calories và cooking_time phân bố gần đều trên toàn khoảng (histogram phẳng), khác phân bố thật của món ăn; "
                         "chỉ dùng như thuộc tính danh mục để kiểm tra truy xuất, không như thông tin dinh dưỡng")
    s = out["ratings"]
    out["verdict"] = ("ratings không mang tín hiệu sở thích: độ lệch trung bình theo món bằng mức nhiễu và tương quan nửa–nửa ≈ 0; "
                      "không dùng để huấn luyện hay đánh giá mô hình gợi ý"
                      if abs(s["split_half_item_mean_corr"]) < 0.1 else "ratings có tín hiệu, cần xem xét thêm")
    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / "dataset_vifoodrec.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False))


# ---------------------------------------------------------------- bộ câu hỏi

ATTR_TEMPLATES = [  # (mẫu câu, trường được hỏi)
    ("Món {name} nấu mất bao lâu?", "cooking_time"),
    ("Món {name} có bao nhiêu calo?", "calories"),
    ("Làm {name} cần những nguyên liệu gì?", "ingredients"),
    ("{name} là món chay hay món mặn?", "dish_type"),
]
ING_TEMPLATES = ["Gợi ý cho tôi món có {a} và {b}", "Có món nào nấu với {a} và {b} không?", "Tôi muốn ăn món làm từ {a}, {b}"]
CON_TEMPLATES = [
    "Gợi ý món {veg}có {a}, dưới {kcal} calo",
    "Tôi ăn {veg2}, muốn món có {a} không quá {kcal} kcal",
    "Món nào có {a} mà ít hơn {kcal} calo{veg3}?",
]


def strip_name(desc: str, name: str) -> str:
    """Bỏ tên món khỏi mô tả để câu hỏi không lộ đáp án; còn quá ngắn thì trả rỗng."""
    t = re.sub(re.escape(name), " ", desc, flags=re.IGNORECASE)
    t = re.sub(r"\s+", " ", t).strip(" .,")
    return t if len(t.split()) >= 8 else ""


def make_questions(f: pd.DataFrame, n_per_type: int, seed: int) -> list[dict]:
    rng = np.random.default_rng(seed)
    unique = f[~f.dish_name.duplicated(keep=False)]  # câu hỏi theo tên chỉ dùng tên không trùng, để đáp án là một món
    ing_df = {}  # nguyên liệu -> tập food_id chứa nó
    for fid, ings in zip(f.food_id, f.ingredient_list):
        for i in ings:
            ing_df.setdefault(i, set()).add(int(fid))
    # nguyên liệu "chính": xuất hiện ở 10–300 món (bỏ gia vị phổ biến như muối, đường và tên quá hiếm)
    main_ing = sorted(i for i, s in ing_df.items() if 10 <= len(s) <= 300)
    qs: list[dict] = []

    for row in unique.sample(n_per_type, random_state=seed).itertuples():
        tpl, field = ATTR_TEMPLATES[rng.integers(len(ATTR_TEMPLATES))]
        qs.append({"type": "name_attr", "q": tpl.format(name=row.dish_name), "field": field, "gold": [int(row.food_id)]})

    pool = unique.sample(frac=1, random_state=seed + 1)
    for row in pool.itertuples():
        if len([q for q in qs if q["type"] == "description"]) >= n_per_type:
            break
        d = strip_name(row.description, row.dish_name)
        if d:
            qs.append({"type": "description", "q": f"Tôi muốn ăn món như thế này: {d}", "gold": [int(row.food_id)]})

    while len([q for q in qs if q["type"] == "ingredient"]) < n_per_type:
        a, b = rng.choice(main_ing, 2, replace=False)
        gold = ing_df[a] & ing_df[b]
        if 1 <= len(gold) <= 30:
            tpl = ING_TEMPLATES[rng.integers(len(ING_TEMPLATES))]
            qs.append({"type": "ingredient", "q": tpl.format(a=a, b=b), "gold": sorted(gold),
                       "constraints": {"include": [str(a), str(b)]}})

    cal = dict(zip(f.food_id.astype(int), f.calories))
    veg = dict(zip(f.food_id.astype(int), f.vegetarian))
    while len([q for q in qs if q["type"] == "constraint"]) < n_per_type:
        a = str(rng.choice(main_ing))
        kcal = int(rng.choice([300, 350, 400, 450, 500]))
        want_veg = bool(rng.random() < 0.3)
        gold = {i for i in ing_df[a] if cal[i] < kcal and (veg[i] or not want_veg)}
        if 1 <= len(gold) <= 40:
            tpl = CON_TEMPLATES[rng.integers(len(CON_TEMPLATES))]
            q = tpl.format(a=a, kcal=kcal, veg="chay " if want_veg else "", veg2="chay" if want_veg else "uống bình thường",
                           veg3=" và là món chay" if want_veg else "")
            qs.append({"type": "constraint", "q": q, "gold": sorted(gold),
                       "constraints": {"include": [a], "max_kcal": kcal, "vegetarian": want_veg}})
    split = np.random.default_rng(seed + 7).random(len(qs)) < 0.5  # dev: chọn cấu hình; test: chỉ để báo cáo
    for i, q in enumerate(qs):
        q["id"], q["split"] = i, "dev" if split[i] else "test"
    return qs


def cmd_questions(args) -> None:
    qs = make_questions(load_catalog(), args.n, args.seed)
    OUT_DIR.mkdir(exist_ok=True)
    QUESTIONS.write_text(json.dumps({"seed": args.seed, "n_per_type": args.n, "questions": qs}, ensure_ascii=False, indent=1),
                         encoding="utf-8")
    counts = pd.Series([q["type"] for q in qs]).value_counts().to_dict()
    print(f"{len(qs)} câu hỏi -> {QUESTIONS}", counts)
    for t in counts:
        print(t, "|", next(q["q"] for q in qs if q["type"] == t))


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("stats")
    s.add_argument("--seed", type=int, default=0)
    s.set_defaults(func=cmd_stats)
    q = sub.add_parser("questions")
    q.add_argument("--n", type=int, default=300, help="số câu mỗi loại")
    q.add_argument("--seed", type=int, default=2026)
    q.set_defaults(func=cmd_questions)
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
