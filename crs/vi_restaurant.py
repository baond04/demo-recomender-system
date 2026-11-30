"""Bộ dữ liệu nhà hàng Việt MÔ PHỎNG (yêu cầu mục 8 của GVHD): 300 món, 1.000 khách, lịch sử gọi món và đánh giá.

Vì sao mô phỏng: không có bộ dữ liệu công khai nào về khách nhà hàng Việt; ratings của ViFoodRec không có tín hiệu
(results/dataset_vifoodrec.json). Bộ này kiểm tra phương pháp trên đúng miền nhà hàng, KHÔNG thay dữ liệu khách thật.

Quy trình (mỗi bước là một hàm bên dưới, seed cố định):
1. Thực đơn 300 món = 92 món nhóm tự soạn (crs/vi_dialog.py) + 208 món lấy từ ViFoodRec (foods.csv). Món ViFoodRec được
   xếp danh mục theo từ khóa trong tên (CAT_RULES), lấy mẫu theo hạn mức mỗi danh mục (QUOTA). Dị ứng, độ cay, loại thịt suy
   từ nguyên liệu bằng luật (ALLERGEN_RULES, CHILI, PROTEIN_RULES); giá = giá gốc danh mục × hệ số loại thịt × nhiễu 12%.
2. Khách: hồ sơ quan sát được (ăn chay, dị ứng, mức ăn cay, ngân sách, cỡ nhóm, giờ ăn) và sở thích ẩn (loại thịt, danh mục,
   vector khẩu vị 8 chiều) lấy mẫu từ các phân phối ở CUSTOMER.
3. Lượt ăn: mỗi lần đến, khách chọn món bằng Gumbel-top-k trên độ hữu dụng (hàm utility, trọng số W) trong các món không vi
   phạm ràng buộc cứng (dị ứng, ăn chay). Đồ uống, tráng miệng chọn riêng; đồ uống hợp món (PAIRING) được cộng điểm.
4. Đánh giá: 30% món đã gọi được chấm sao, điểm = độ hữu dụng + nhiễu, đổi ra 1–5 sao theo tỉ lệ RATING_SHARE.
5. Tương tác cho mô hình gợi ý: cặp (khách, món) đã gọi ít nhất một lần, bỏ cặp có điểm trung bình ≤ 2 sao.

Chạy: python -m crs.vi_restaurant   ->  ViRestaurant_Dataset/*.csv, data_processed/vi_menu_300.json,
                                        results/dataset_vi_restaurant.json
"""
from __future__ import annotations

import json
import re

import numpy as np
import pandas as pd

from .data import OUT_DIR, RESULTS_DIR, ROOT
from .vi_dialog import SEAFOOD, build_menu
from .vifood import load_catalog

SEED = 2026
DATA_DIR = ROOT / "ViRestaurant_Dataset"
MENU_FILE = OUT_DIR / "vi_menu_300.json"

# ---------------------------------------------------------------- 1. thực đơn
QUOTA = {"Món chính": 48, "Hải sản": 34, "Rau, canh": 22, "Bún, phở, mì": 22, "Khai vị": 18, "Lẩu": 16, "Gỏi": 16,
         "Cơm": 12, "Tráng miệng": 10, "Món chay": 10}  # tổng 208 món từ ViFoodRec
SEAFOOD_WORDS = ["tôm", "cua", "ghẹ", "mực", "bạch tuộc", "nghêu", "sò", "ốc", "hàu", "hến", "cá", "hải sản"]
CAT_RULES = [  # (danh mục, từ khóa trong tên), lấy luật khớp đầu tiên
    ("Lẩu", ["lẩu"]),
    ("Tráng miệng", ["chè", "flan", "rau câu", "thạch", "sữa chua", "pudding"]),
    ("Gỏi", ["gỏi", "nộm", "salad"]),
    ("Bún, phở, mì", ["bún", "phở", "mì", "miến", "hủ tiếu", "bánh canh", "cháo", "bánh đa"]),
    ("Cơm", ["cơm", "xôi"]),
    ("Rau, canh", ["canh", "súp", "rau", "cải", "bầu", "bí", "mướp"]),
    ("Khai vị", ["chả giò", "nem", "cuốn", "bánh xèo", "bánh khọt", "khoai"]),
    ("Hải sản", SEAFOOD_WORDS),
    ("Món chính", ["kho", "xào", "nướng", "rang", "hấp", "rim", "om", "quay", "chiên", "áp chảo", "sốt", "luộc", "hầm",
                   "tiềm", "chưng", "ram", "rô ti", "nấu"]),
]
ALLERGEN_RULES = {"tôm": ["tôm"], "cua": ["cua", "ghẹ"], "mực": ["mực", "bạch tuộc"], "nghêu": ["nghêu", "sò", "hàu", "hến"],
                  "ốc": ["ốc"], "cá": ["cá"], "trứng": ["trứng"], "sữa": ["sữa", "phô mai", "bơ lạt", "kem tươi", "whipping"],
                  "đậu phộng": ["đậu phộng", "lạc"], "mè": ["mè", "vừng"],
                  "đậu nành": ["nước tương", "đậu hũ", "tàu hủ", "đậu nành", "tương hột", "chao"],
                  "gluten": ["bột mì", "bánh mì", "bột chiên"]}
CHILI = ["ớt", "sa tế", "tương ớt", "ớt bột", "ớt hiểm", "ớt sừng"]
SEASONING = ("muối", "dầu", "đường", "tiêu", "nước mắm", "hạt nêm", "bột ngọt", "tỏi", "hành", "nước tương", "giấm", "bột năng",
             "bột bắp", "rượu", "nước", "ngò", "gừng", "ớt", "tương", "sả", "bột nêm", "mì chính", "bột canh", "dầu hào", "chanh")
PROTEIN_RULES = [("cua", ["cua", "ghẹ"]), ("tôm", ["tôm"]), ("mực", ["mực", "bạch tuộc"]),
                 ("hải sản khác", ["nghêu", "sò", "ốc", "hàu", "hến", "hải sản"]), ("cá", ["cá"]), ("bò", ["bò"]),
                 ("gà", ["gà"]), ("vịt", ["vịt"]),
                 ("heo", ["heo", "lợn", "ba chỉ", "sườn", "giò", "thịt xay", "chân giò", "dồi", "lạp xưởng", "nem chua"])]
PROTEINS = ["bò", "gà", "heo", "vịt", "cá", "tôm", "mực", "cua", "hải sản khác", "chay", "khác"]
BASE_PRICE = {"Khai vị": 70000, "Gỏi": 90000, "Bún, phở, mì": 70000, "Cơm": 75000, "Rau, canh": 60000, "Món chính": 140000,
              "Hải sản": 180000, "Lẩu": 280000, "Tráng miệng": 40000, "Món chay": 80000, "Đồ uống": 30000}
PROTEIN_PRICE = {"bò": 1.25, "cua": 1.4, "tôm": 1.2, "mực": 1.2, "hải sản khác": 1.15, "cá": 1.1, "vịt": 1.15, "chay": 0.85}
SERVES = {"Bún, phở, mì": "1 tô", "Cơm": "1 suất", "Lẩu": "4 người", "Tráng miệng": "1 phần", "Đồ uống": "1 ly"}
SOLD_OUT_SHARE = 0.03


def has(word: str, texts) -> bool:
    """Từ đứng riêng (không phải một phần của từ khác): 'cá' không khớp 'các'."""
    pat = re.compile(rf"(?<!\w){re.escape(word)}(?!\w)")
    return any(pat.search(t) for t in texts)


RECIPE_WORDS = ["đơn giản", "lò vi sóng", "nồi chiên", "sinh nhật", "eatclean", "eat clean", "cách", "tại nhà", "dễ làm", "giảm cân",
                "cho bé", "ăn dặm", "bánh mì", "thơm ngon", "siêu", "kiểu mới", "gói bánh", "làm bánh", "snack"]  # tên kiểu công thức nấu, không phải tên món trên thực đơn


def menu_name(name: str) -> str:
    """'MỰC CHAY CHIÊN XÙ', 'Vịt Quay Chay' -> 'Mực chay chiên xù', 'Vịt quay chay' (viết hoa chữ đầu như thực đơn)."""
    words = name.split()
    if name.isupper() or all(w[:1].isupper() for w in words):
        name = name[:1].upper() + name[1:].lower()
    return name


def category_of(name: str, vegetarian: bool) -> str | None:
    n = name.lower()
    if any(w in n for w in RECIPE_WORDS):
        return None
    for cat, words in CAT_RULES:
        if any(has(w, [n]) for w in words):
            return "Món chay" if vegetarian and cat in ("Món chính", "Hải sản") else cat
    return None


def protein_of(name: str, ingredients: list[str], vegetarian: bool) -> str:
    if vegetarian:
        return "chay"
    texts = [name.lower()] + [i for i in ingredients if "trứng" not in i]  # 'trứng gà' không phải món gà
    for p, words in PROTEIN_RULES:
        if any(has(w, texts) for w in words):
            return p
    return "khác"


RAW = r"(?<!rau )(?<!\w)(tái|sống)(?!\w)"    # món sống/tái (không tính "rau sống"): người mang bầu, trẻ nhỏ nên tránh
ALCOHOL = r"(?<!\w)(bia|rượu)(?!\w)"         # món có cồn ("vang" đứng riêng trùng tên "Nam Vang"; rượu vang đã có "rượu")


def sensitive_tags(name: str, description: str, ingredients: list[str]) -> list[str]:
    tags = ["sống/tái"] if re.search(RAW, f"{name} {description}".lower()) else []
    return tags + (["có cồn"] if any(re.search(ALCOHOL, i) for i in ingredients) or re.search(ALCOHOL, name.lower()) else [])


def words_of(ingredients, allergens, protein) -> list[str]:
    """Từ dùng để so ràng buộc (giống vi_dialog.build_menu): nguyên liệu, dị ứng, loại thịt, 'hải sản' nếu có hải sản."""
    w = set(ingredients) | set(allergens) | ({protein} if protein not in ("khác", "chay") else set())
    if set(allergens) & (SEAFOOD | {"nghêu", "ốc"}) or protein in ("tôm", "mực", "cua", "hải sản khác"):
        w.add("hải sản")
    return sorted(w)


def vifood_dish(row, rng) -> dict:
    ings = row.ingredient_list
    allergens = [a for a, ws in ALLERGEN_RULES.items() if any(has(w, ings) for w in ws)]
    main = [i for i in ings if not i.startswith(SEASONING)][:6]
    chili = sum(any(has(c, [i]) for c in CHILI) for i in ings) + ("cay" in row.dish_name.lower())
    protein = protein_of(row.dish_name, main, row.vegetarian)
    price = BASE_PRICE[row.category] * PROTEIN_PRICE.get(protein, 1.0) * rng.lognormal(0, 0.12)
    desc = re.split(r"(?<=[.!])\s", row.description)[0][:200]
    return {"name": menu_name(row.dish_name), "category": row.category, "price": int(round(price / 5000) * 5000), "description": desc,
            "ingredients": main, "allergens": allergens, "spicy_level": int(min(3, chili)), "vegetarian": bool(row.vegetarian),
            "serves": SERVES.get(row.category, "2 người"), "protein": protein, "source": f"ViFoodRec food_id={row.food_id}"}


def build_menu_300(rng) -> list[dict]:
    menu = []
    for m in build_menu():  # 92 món tự soạn: giữ nguyên các trường đã soạn tay
        m = {k: v for k, v in m.items() if k not in ("id", "words")}
        m["protein"] = protein_of(m["name"], m["ingredients"], m["vegetarian"])
        menu.append({**m, "source": "tự soạn"})
    f = load_catalog()
    f = f[~f.dish_name.duplicated(keep=False) & (f.dish_name.str.len() <= 40)]
    f = f[~f.dish_name.str.lower().isin({m["name"].lower() for m in menu})].copy()
    f["category"] = [category_of(n, v) for n, v in zip(f.dish_name, f.vegetarian)]
    f = f[f.category.notna()]
    picked = []
    for cat, n in QUOTA.items():
        pool = f[f.category == cat]
        picked.append(pool.sample(min(n, len(pool)), random_state=SEED))
    picked = pd.concat(picked)
    short = sum(QUOTA.values()) - len(picked)
    if short:  # danh mục thiếu món thì bù bằng món chính
        rest = f[(f.category == "Món chính") & ~f.food_id.isin(picked.food_id)]
        picked = pd.concat([picked, rest.sample(short, random_state=SEED + 1)])
    for row in picked.itertuples():
        m = vifood_dish(row, rng)
        m["available"] = True
        menu.append(m)
    sold = rng.choice(len(menu), int(SOLD_OUT_SHARE * len(menu)), replace=False)
    for k, m in enumerate(menu, 1):
        m["id"] = k
        m["available"] = m["available"] and (k - 1) not in sold
        m["words"] = sorted(set(words_of(m["ingredients"], m["allergens"], m["protein"]))
                            | set(sensitive_tags(m["name"], m["description"], m["ingredients"])))
    return menu


# ---------------------------------------------------------------- 2. khách
CUSTOMER = {
    "n": 1000, "vegetarian": 0.06,
    "allergy_count_p": [0.68, 0.25, 0.07],  # 0, 1, 2 thứ dị ứng
    "allergies": {"tôm": 0.22, "hải sản": 0.2, "đậu phộng": 0.15, "sữa": 0.1, "trứng": 0.08, "cua": 0.08, "cá": 0.06,
                  "mè": 0.05, "đậu nành": 0.03, "gluten": 0.03},
    "spice_p": [0.25, 0.35, 0.25, 0.15],  # chịu cay mức 0..3
    "budget": {"thấp": 0.3, "vừa": 0.5, "cao": 0.2}, "price_sensitivity": {"thấp": 1.6, "vừa": 0.8, "cao": 0.2},
    "visits_median": 9, "visits_sigma": 0.7, "visits_min": 3, "visits_max": 80,  # số lần đến ~ log-normal (khách quen, khách vãng lai)
    "party_p": {1: 0.12, 2: 0.33, 3: 0.17, 4: 0.2, 5: 0.08, 6: 0.1},
    "latent_dim": 8,
}
W = {  # trọng số hàm hữu dụng (đơn vị logit)
    "quality": 1.0,     # món ngon thật: mọi khách cùng thấy
    "popular": 0.6,     # món "đinh" của quán (log của thứ hạng Zipf)
    "protein": 1.0,     # hợp loại thịt ưa thích
    "category": 0.7,    # hợp danh mục ưa thích
    "latent": 1.2,      # khẩu vị ẩn: tích vô hướng vector khách và món (tín hiệu cộng tác, không suy được từ thuộc tính)
    "spice": 1.2,       # phạt mỗi mức cay vượt sức chịu
    "price": 1.0,       # phạt theo log giá × độ nhạy giá
    "meal": 0.5,        # trưa: cơm, bún phở; tối: lẩu, hải sản, món chính, gỏi
    "repeat": 0.8,      # gọi lại món đã gọi (khách quen)
    "pair": 1.0,        # đồ uống hợp món
}
LUNCH_CATS = {"Cơm", "Bún, phở, mì"}
DINNER_CATS = {"Lẩu", "Hải sản", "Món chính", "Gỏi"}
PAIRING = {"Bia Hà Nội": {"Lẩu", "Hải sản", "Món chính", "Khai vị", "Gỏi"}, "Trà đá": {"Bún, phở, mì", "Cơm"},
           "Trà chanh": {"Bún, phở, mì", "Cơm", "Khai vị"}}
RATED_SHARE = 0.3
RATING_SHARE = [0.04, 0.06, 0.18, 0.30, 0.42]  # tỉ lệ 1..5 sao, gần phân bố đánh giá nhà hàng thực tế (lệch về điểm cao)
START, DAYS = pd.Timestamp("2025-11-21"), 365


def make_customers(rng) -> pd.DataFrame:
    c = CUSTOMER
    n = c["n"]
    names, probs = list(c["allergies"]), np.array(list(c["allergies"].values()))
    allergy = []
    for k in rng.choice(3, n, p=c["allergy_count_p"]):
        allergy.append(sorted(rng.choice(names, k, replace=False, p=probs / probs.sum()).tolist()))
    budget = rng.choice(list(c["budget"]), n, p=list(c["budget"].values()))
    visits = np.clip(np.rint(c["visits_median"] * rng.lognormal(0, c["visits_sigma"], n)), c["visits_min"], c["visits_max"])
    return pd.DataFrame({
        "customer_id": np.arange(1, n + 1), "vegetarian": rng.random(n) < c["vegetarian"],
        "allergies": allergy, "spice_tolerance": rng.choice(4, n, p=c["spice_p"]), "budget": budget,
        "usual_party_size": rng.choice(list(c["party_p"]), n, p=list(c["party_p"].values())),
        "lunch_share": rng.beta(2, 2, n).round(2), "n_visits": visits.astype(int),
    })


# ---------------------------------------------------------------- 3–4. lượt ăn, đánh giá
def utility_base(menu, cust, rng) -> tuple[np.ndarray, np.ndarray]:
    """Độ hữu dụng không phụ thuộc lượt đến (khách × món) và mặt nạ món được phép (ràng buộc cứng)."""
    n_i, n_u, d = len(menu), len(cust), CUSTOMER["latent_dim"]
    cats = sorted({m["category"] for m in menu})
    cat = np.array([cats.index(m["category"]) for m in menu])
    prot = np.array([PROTEINS.index(m["protein"]) for m in menu])
    quality = rng.normal(0, 1, n_i)
    popular = -np.log(rng.permutation(n_i) + 1.0)  # thứ hạng Zipf ngẫu nhiên, độc lập với giá và danh mục
    popular -= popular.mean()
    z_i = rng.normal(0, 1, (n_i, d)) / np.sqrt(d)
    z_u = rng.normal(0, 1, (n_u, d))
    pref_p = np.log(rng.dirichlet(np.full(len(PROTEINS), 0.7), n_u) * len(PROTEINS) + 1e-3)
    pref_c = np.log(rng.dirichlet(np.full(len(cats), 1.0), n_u) * len(cats) + 1e-3)
    spicy = np.array([m["spicy_level"] for m in menu])
    log_price = np.log([m["price"] for m in menu])
    log_price -= np.median(log_price)
    sens = cust.budget.map(CUSTOMER["price_sensitivity"]).to_numpy()
    over = np.maximum(0, spicy[None, :] - cust.spice_tolerance.to_numpy()[:, None])
    u = (W["quality"] * quality[None] + W["popular"] * popular[None] + W["protein"] * pref_p[:, prot] + W["category"] * pref_c[:, cat]
         + W["latent"] * z_u @ z_i.T - W["spice"] * over - W["price"] * sens[:, None] * log_price[None])
    allowed = np.ones((n_u, n_i), bool)
    for r, row in enumerate(cust.itertuples()):
        for j, m in enumerate(menu):
            if (row.vegetarian and not m["vegetarian"]) or any(has(a, m["words"]) for a in row.allergies):
                allowed[r, j] = False
    return u, allowed


def gumbel_top(score: np.ndarray, pool: np.ndarray, k: int, rng) -> np.ndarray:
    """Chọn k món không lặp trong pool với xác suất theo softmax(score) (mẹo Gumbel-top-k)."""
    k = min(k, len(pool))
    g = score[pool] + rng.gumbel(size=len(pool))
    return pool[np.argsort(-g)[:k]]


def simulate(menu, cust, rng):
    u, allowed = utility_base(menu, cust, rng)
    cats = np.array([m["category"] for m in menu])
    names = [m["name"] for m in menu]
    is_drink, is_dessert = cats == "Đồ uống", cats == "Tráng miệng"
    lunch_bonus = np.isin(cats, list(LUNCH_CATS)) * W["meal"]
    dinner_bonus = np.isin(cats, list(DINNER_CATS)) * W["meal"]
    day_w = np.array([1.0, 0.9, 0.9, 1.0, 1.3, 1.7, 1.6])  # thứ 2..CN: cuối tuần đông hơn
    days = pd.date_range(START, periods=DAYS)
    p_day = day_w[days.dayofweek] / day_w[days.dayofweek].sum()
    orders, lines = [], []
    for r, row in enumerate(cust.itertuples()):
        count = np.zeros(len(menu))
        for day in np.sort(rng.choice(DAYS, row.n_visits, p=p_day)):
            lunch = rng.random() < row.lunch_share
            hour = rng.choice([11, 12, 13]) if lunch else rng.choice([18, 19, 20])
            party = int(np.clip(row.usual_party_size + rng.integers(-1, 2), 1, 8))
            score = u[r] + (lunch_bonus if lunch else dinner_bonus) + W["repeat"] * np.log1p(count)
            ok = allowed[r]
            food = gumbel_top(score, np.flatnonzero(ok & ~is_drink & ~is_dessert), max(1, round(0.8 * party + rng.poisson(0.4))), rng)
            chosen = list(food)
            if rng.random() < 0.6:
                food_cats = set(cats[food])
                bonus = np.array([W["pair"] * bool(PAIRING.get(n, set()) & food_cats) for n in names])
                chosen += list(gumbel_top(score + bonus, np.flatnonzero(ok & is_drink), rng.integers(1, 3), rng))
            if rng.random() < 0.2:
                chosen += list(gumbel_top(score, np.flatnonzero(ok & is_dessert), 1, rng))
            oid = len(orders) + 1
            t = days[day] + pd.Timedelta(hours=int(hour), minutes=int(rng.integers(0, 60)))
            orders.append((oid, row.customer_id, t, party, "trưa" if lunch else "tối"))
            for j in chosen:
                lines.append((oid, row.customer_id, menu[j]["id"], t, u[r, j]))
            count[chosen] += 1
    orders = pd.DataFrame(orders, columns=["order_id", "customer_id", "time", "party_size", "meal"])
    lines = pd.DataFrame(lines, columns=["order_id", "customer_id", "item_id", "time", "_u"])
    rated = lines[rng.random(len(lines)) < RATED_SHARE].copy()
    s = rated._u + rng.normal(0, 0.8, len(rated))
    cuts = np.quantile(s, np.cumsum(RATING_SHARE)[:-1])
    rated["rating"] = 1 + np.searchsorted(cuts, s)
    return orders, lines.drop(columns="_u"), rated.drop(columns="_u")


def interactions(lines: pd.DataFrame, reviews: pd.DataFrame) -> pd.DataFrame:
    """Cặp (khách, món) đã gọi, bỏ cặp có điểm trung bình ≤ 2 sao."""
    pairs = lines.groupby(["customer_id", "item_id"]).agg(n_orders=("order_id", "size"), first=("time", "min")).reset_index()
    bad = reviews.groupby(["customer_id", "item_id"]).rating.mean().le(2)
    bad = bad[bad].index
    return pairs[~pairs.set_index(["customer_id", "item_id"]).index.isin(bad)].reset_index(drop=True)


# ---------------------------------------------------------------- 5. kiểm tra tín hiệu (cùng phép đo đã dùng cho ViFoodRec)
def signal_checks(inter: pd.DataFrame, reviews: pd.DataFrame, item_ids, rng) -> dict:
    """inter, reviews có cột customer_id, item_id (reviews thêm rating); item_ids: toàn bộ món của danh mục."""
    deg = inter.groupby("item_id").size().reindex(item_ids, fill_value=0).sort_values(ascending=False)
    top = int(np.ceil(0.1 * len(item_ids)))
    var = reviews.rating.var()
    g = reviews.groupby("item_id").rating.agg(["mean", "size"])
    g = g[g["size"] >= 5]
    users = inter.customer_id.unique()
    half = set(rng.choice(users, len(users) // 2, replace=False))
    a = inter[inter.customer_id.isin(half)].groupby("item_id").size().reindex(deg.index, fill_value=0)
    b = inter[~inter.customer_id.isin(half)].groupby("item_id").size().reindex(deg.index, fill_value=0)
    return {
        "top10pct_items_share_of_interactions": float(deg.iloc[:top].sum() / deg.sum()),
        "item_mean_rating_std_observed": float(g["mean"].std()),
        "item_mean_rating_std_if_noise": float(np.sqrt(var / g["size"]).mean()),
        "split_half_item_popularity_corr": float(np.corrcoef(a, b)[0, 1]),
        "note": "Nếu không có tín hiệu: top 10% món ≈ 10% tương tác, độ lệch trung bình theo món ≈ mức nhiễu, tương quan nửa–nửa ≈ 0",
    }


def vifood_signal() -> dict:
    """Cùng phép đo trên ratings.csv của ViFoodRec (tương tác = rating >= 4, như run_vifood_rec), để so trực tiếp."""
    from .vifood import DATA_DIR as VF
    r = pd.read_csv(VF / "ratings.csv").rename(columns={"userId": "customer_id", "foodId": "item_id"})
    return signal_checks(r[r.rating >= 4], r, np.unique(r.item_id), np.random.default_rng(SEED))


def main() -> None:
    rng = np.random.default_rng(SEED)
    menu = build_menu_300(rng)
    cust = make_customers(rng)
    orders, lines, reviews = simulate(menu, cust, rng)
    inter = interactions(lines, reviews)

    DATA_DIR.mkdir(exist_ok=True)
    mcols = ["id", "name", "category", "price", "description", "ingredients", "allergens", "spicy_level", "vegetarian", "protein",
             "serves", "available", "source"]
    md = pd.DataFrame(menu)[mcols]
    for c in ("ingredients", "allergens"):
        md[c] = md[c].map("; ".join)
    md.to_csv(DATA_DIR / "menu.csv", index=False)
    cd = cust.assign(allergies=cust.allergies.map("; ".join))
    cd.to_csv(DATA_DIR / "customers.csv", index=False)
    orders.to_csv(DATA_DIR / "orders.csv", index=False)
    lines[["order_id", "item_id"]].to_csv(DATA_DIR / "order_items.csv", index=False)
    reviews[["order_id", "customer_id", "item_id", "rating", "time"]].to_csv(DATA_DIR / "reviews.csv", index=False)
    inter.to_csv(DATA_DIR / "interactions.csv", index=False)
    OUT_DIR.mkdir(exist_ok=True)
    MENU_FILE.write_text(json.dumps(menu, ensure_ascii=False, indent=1), encoding="utf-8")

    per_user = inter.groupby("customer_id").size()
    stats = {
        "dataset": "Nhà hàng Việt mô phỏng (tự xây dựng)", "seed": SEED, "generator": "crs/vi_restaurant.py",
        "menu": {"n_items": len(menu), "from_handwritten": sum(m["source"] == "tự soạn" for m in menu),
                 "from_vifoodrec": sum(m["source"] != "tự soạn" for m in menu),
                 "by_category": pd.Series([m["category"] for m in menu]).value_counts().to_dict(),
                 "vegetarian": sum(m["vegetarian"] for m in menu), "spicy": sum(m["spicy_level"] > 0 for m in menu),
                 "sold_out": sum(not m["available"] for m in menu),
                 "price_min_median_max": [int(x) for x in np.percentile([m["price"] for m in menu], [0, 50, 100])]},
        "customers": {"n": len(cust), "vegetarian": int(cust.vegetarian.sum()), "with_allergy": int((cust.allergies.map(len) > 0).sum()),
                      "visits_mean": float(cust.n_visits.mean()), "visits_min_max": [int(cust.n_visits.min()), int(cust.n_visits.max())]},
        "orders": len(orders), "order_lines": len(lines), "lines_per_order": len(lines) / len(orders),
        "reviews": len(reviews), "rating_counts": {int(k): int(v) for k, v in reviews.rating.value_counts().sort_index().items()},
        "interactions": {"n": len(inter), "density": len(inter) / (len(cust) * len(menu)),
                         "per_user_min_median_max": [int(x) for x in per_user.quantile([0, 0.5, 1])],
                         "repeat_pairs_share": float((inter.n_orders > 1).mean())},
        "time_range": [str(orders.time.min()), str(orders.time.max())],
        "signal": signal_checks(inter, reviews, range(1, len(menu) + 1), np.random.default_rng(SEED)),
        "signal_vifoodrec_same_checks": vifood_signal(),
        "config": {"customer": {k: v for k, v in CUSTOMER.items()}, "utility_weights": W, "rated_share": RATED_SHARE,
                   "rating_share": RATING_SHARE, "quota_vifoodrec": QUOTA},
    }
    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / "dataset_vi_restaurant.json").write_text(json.dumps(stats, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in stats.items() if k != "config"}, indent=1, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
