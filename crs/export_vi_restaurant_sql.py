"""Xuất bộ ViRestaurant (crs/vi_restaurant.py) thành migration dữ liệu demo cho Spring Boot (Flyway).

Để hệ thống chạy và thực nghiệm dùng chung một thực đơn:
  1. Danh mục mới (Gỏi, Hải sản, Món chay) và sắp xếp lại thứ tự danh mục.
  2. Thẻ mới: chất gây dị ứng (Tôm, Cua, Cá, Mực, Trứng, Sữa, Mè, Đậu nành, Gluten) và "Sống/tái", "Có cồn"
     (người mang bầu, trẻ nhỏ nên tránh; trợ lý lọc cứng theo hai thẻ này).
  3. 300 món của ViRestaurant; món đã có trong CSDL (cùng tên) được giữ nguyên để không mất ảnh, chỉ bổ sung thẻ.
     Món mới không có ảnh (ảnh mặc định); mô tả có thêm dòng nguyên liệu để trợ lý truy xuất được.
  4. 1.000 khách mô phỏng (email vrNNNN@mo-phong.local, không có mật khẩu nên không đăng nhập được) và đánh giá của họ (reviews.csv): view v_interactions
     tính đánh giá từ 4 sao là tương tác, nên mô hình gợi ý của hệ thống có dữ liệu để huấn luyện.

Dữ liệu là MÔ PHỎNG (xem ViRestaurant_Dataset/README.md). Chạy: python -m crs.export_vi_restaurant_sql
"""
from __future__ import annotations

import json
import random

import pandas as pd

from .data import ROOT
from .vi_restaurant import DATA_DIR, MENU_FILE, SEED

OUT = ROOT.parent / "restaurant-manager-be/src/main/resources/db/demo/V13__demo_vi_restaurant_menu.sql"
CATEGORY_ORDER = ["Khai vị", "Gỏi", "Bún, phở, mì", "Cơm", "Món chính", "Hải sản", "Món chay", "Rau", "Lẩu", "Đồ uống", "Tráng miệng"]
CATEGORY_OF = {"Rau, canh": "Rau"}  # tên danh mục của ViRestaurant -> tên trong CSDL
NEW_TAGS = [("Tôm", "INGREDIENT"), ("Cua", "INGREDIENT"), ("Cá", "INGREDIENT"), ("Mực", "INGREDIENT"), ("Trứng", "INGREDIENT"),
            ("Sữa", "INGREDIENT"), ("Mè", "INGREDIENT"), ("Đậu nành", "INGREDIENT"), ("Gluten", "INGREDIENT"),
            ("Sống/tái", "DIET"), ("Có cồn", "DIET")]
ALLERGEN_TAG = {"tôm": "Tôm", "cua": "Cua", "cá": "Cá", "mực": "Mực", "nghêu": "Hải sản", "ốc": "Hải sản", "trứng": "Trứng",
                "sữa": "Sữa", "đậu phộng": "Đậu phộng", "mè": "Mè", "đậu nành": "Đậu nành", "gluten": "Gluten"}
PROTEIN_TAG = {"bò": "Bò", "heo": "Heo", "gà": "Gà", "tôm": "Hải sản", "mực": "Hải sản", "cua": "Hải sản", "hải sản khác": "Hải sản"}
PREP = {"Lẩu": 20, "Món chính": 15, "Hải sản": 15, "Đồ uống": 3, "Tráng miệng": 5}
FAMILY = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Huỳnh", "Phan", "Vũ", "Võ", "Đặng", "Bùi", "Đỗ", "Hồ", "Ngô", "Dương", "Lý"]
MIDDLE = ["Văn", "Thị", "Minh", "Thu", "Hoài", "Quang", "Ngọc", "Đức", "Thanh", "Gia", "Bảo", "Khánh"]
GIVEN = ["An", "Bình", "Châu", "Dũng", "Giang", "Hà", "Hải", "Hạnh", "Hiếu", "Hoa", "Hùng", "Hương", "Khoa", "Lan", "Linh", "Long",
         "Mai", "Minh", "Nam", "Ngân", "Nhung", "Phong", "Phương", "Quân", "Quỳnh", "Sơn", "Tâm", "Thảo", "Trang", "Tuấn", "Vy", "Yến"]


def q(s) -> str:
    """Chuỗi SQL có thoát dấu nháy; None -> null."""
    return "null" if s is None else "'" + str(s).replace("'", "''") + "'"


def email(cid: int) -> str:
    """Email của khách mô phỏng: duy nhất, nhìn là biết dữ liệu mô phỏng; không có mật khẩu nên không đăng nhập được."""
    return f"vr{cid:04d}@mo-phong.local"


def tags_of(m: dict) -> list[str]:
    t = {"Chay"} if m["vegetarian"] else set()
    t |= {"Cay"} if m["spicy_level"] >= 2 else {"Ít cay"} if m["spicy_level"] == 1 else set()
    t |= {ALLERGEN_TAG[a] for a in m["allergens"] if a in ALLERGEN_TAG}
    t |= {PROTEIN_TAG[m["protein"]]} if m["protein"] in PROTEIN_TAG else set()
    t |= {"Sống/tái"} if "sống/tái" in m["words"] else set()
    t |= {"Có cồn"} if "có cồn" in m["words"] else set()
    return sorted(t)


def main() -> None:
    menu = json.loads(MENU_FILE.read_text(encoding="utf-8"))
    reviews = pd.read_csv(DATA_DIR / "reviews.csv")
    rng = random.Random(SEED)
    L = ["-- Sinh tự động bởi recommender-system/crs/export_vi_restaurant_sql.py từ bộ ViRestaurant (dữ liệu MÔ PHỎNG). Không sửa tay.",
         "-- 1. Danh mục: thêm Gỏi, Hải sản, Món chay; sắp xếp lại thứ tự hiển thị."]
    for k, name in enumerate(CATEGORY_ORDER, 1):
        L.append(f"insert into categories (name, sort_order, is_active) select {q(name)}, {k}, true "
                 f"where not exists (select 1 from categories where name = {q(name)});")
        L.append(f"update categories set sort_order = {k} where name = {q(name)};")
    L.append("-- 2. Thẻ dị ứng và thẻ cho người mang bầu, trẻ nhỏ.")
    for name, typ in NEW_TAGS:
        L.append(f"insert into tags (name, type) select {q(name)}, {q(typ)} where not exists (select 1 from tags where name = {q(name)});")

    L.append("-- 3. Món: món đã có (cùng tên) giữ nguyên, chỉ thêm thẻ; món mới không có ảnh.")
    for m in menu:
        cat = CATEGORY_OF.get(m["category"], m["category"])
        desc = m["description"] or ""
        if m["source"] != "tự soạn" and m["ingredients"]:
            desc = f"{desc.rstrip('.')}. Nguyên liệu: {', '.join(m['ingredients'])}."
        L.append(f"insert into items (category_id, name, description, price, image, is_available, spicy_level, prep_minutes) "
                 f"select (select id from categories where name = {q(cat)}), {q(m['name'])}, {q(desc[:500])}, {m['price']}, null, "
                 f"{str(m['available']).lower()}, {m['spicy_level']}, {PREP.get(cat, 10)} "
                 f"where not exists (select 1 from items where lower(name) = lower({q(m['name'])}) and deleted_at is null);")
        for t in tags_of(m):
            L.append(f"insert into item_tags (item_id, tag_id) select i.id, t.id from items i, tags t where lower(i.name) = lower({q(m['name'])}) "
                     f"and i.deleted_at is null and t.name = {q(t)} on conflict do nothing;")

    L.append("-- 4. Khách mô phỏng (không mật khẩu) và đánh giá của họ; v_interactions tính đánh giá từ 4 sao.")
    first = reviews.groupby("customer_id").time.min()
    for cid in sorted(reviews.customer_id.unique()):
        name = f"{rng.choice(FAMILY)} {rng.choice(MIDDLE)} {rng.choice(GIVEN)}"
        L.append(f"insert into users (kind, full_name, email, status, created_at) values "
                 f"('CUSTOMER', {q(name)}, {q(email(cid))}, 'ACTIVE', {q(first[cid])}) on conflict (email) do nothing;")
    names = {m["id"]: m["name"] for m in menu}
    rows = [f"({q(email(r.customer_id))}, {q(names[r.item_id])}, {int(r.rating)}, {q(r.time)})" for r in reviews.itertuples()]
    for b in range(0, len(rows), 500):
        L.append("insert into reviews (customer_id, item_id, rating, hidden, created_at) "
                 "select u.id, i.id, v.rating, false, v.ts::timestamptz from (values " + ", ".join(rows[b:b + 500]) + ") v(tag, item, rating, ts) "
                 "join users u on u.email = v.tag and u.kind = 'CUSTOMER' join items i on lower(i.name) = lower(v.item) and i.deleted_at is null;")
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"{OUT}: {len(menu)} món, {reviews.customer_id.nunique()} khách, {len(reviews)} đánh giá, {OUT.stat().st_size // 1024} KB")
    recipes(menu)


def recipes(menu: list[dict]) -> None:
    """V14: công thức (nguyên liệu) cho các món ViRestaurant, để trợ lý lọc theo nguyên liệu thật ("không có hành tây")
    và đồ thị AttrGCL có nút nguyên liệu. Mỗi nguyên liệu tính 1 "phần" cho một suất món (dữ liệu mô phỏng, không có định lượng thật).
    Nguyên liệu trùng tên (không phân biệt hoa thường) với nguyên liệu đã có thì dùng lại; món đã có công thức (36 món demo cũ) giữ nguyên."""
    out = OUT.with_name("V14__demo_vi_restaurant_recipes.sql")
    names = sorted({g.strip() for m in menu for g in m["ingredients"] if g.strip()})
    pairs = [(m["name"], g.strip()) for m in menu for g in dict.fromkeys(m["ingredients"]) if g.strip()]
    L = ["-- Sinh tự động bởi recommender-system/crs/export_vi_restaurant_sql.py từ bộ ViRestaurant (dữ liệu MÔ PHỎNG). Không sửa tay.",
         "-- 1. Nguyên liệu chưa có (so không phân biệt hoa thường); đơn vị 'phần', tồn kho ban đầu 200.",
         "insert into ingredients (name, unit, stock, min_stock) select v.name, 'phần', 200, 20 from (values "
         + ", ".join(f"({q(n[:1].upper() + n[1:])})" for n in names)
         + ") v(name) where not exists (select 1 from ingredients g where lower(g.name) = lower(v.name));",
         "-- 2. Công thức: chỉ thêm cho món chưa có công thức nào.",
         "insert into item_recipe (item_id, ingredient_id, qty) select i.id, min(g.id), 1 from (values "
         + ", ".join(f"({q(a)}, {q(b)})" for a, b in pairs)
         + ") v(item, ing) join items i on lower(i.name) = lower(v.item) and i.deleted_at is null "
           "join ingredients g on lower(g.name) = lower(v.ing) "
           "where not exists (select 1 from item_recipe r where r.item_id = i.id) group by i.id, lower(v.ing) on conflict do nothing;"]
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"{out}: {len(names)} nguyên liệu, {len(pairs)} dòng công thức")


if __name__ == "__main__":
    main()
