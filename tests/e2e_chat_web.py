"""Kiểm thử trợ lý qua giao diện web thật (Playwright): gõ câu vào hộp chat, đối chiếu món hiện ra với CSDL.

Cần hệ thống đang chạy (docker compose ở restaurant-manager-be/deploy, http://localhost:8088) và:
    .venv\\Scripts\\python -m pip install playwright      (dùng Chrome có sẵn trên máy, không tải thêm trình duyệt)
Chạy:  .venv\\Scripts\\python tests/e2e_chat_web.py [tên kịch bản ...]
Kết quả: in từng lượt ĐẠT/LỖI và ghi results/e2e_chat_web.json.

Đáp án lấy thẳng từ CSDL (thẻ, danh mục, nguyên liệu trong công thức, độ cay, còn/hết), không lấy từ AI service, nên kiểm được
cả việc AI đọc sai câu. Mỗi lượt kiểm: ý định, từng món có thỏa điều kiện không, số món, thẻ món trên giao diện khớp API.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from pathlib import Path

BASE = "http://localhost:8088"
CUSTOMER = ("anhnguyen0@gmail.com", "Nhahang@2026")  # khách demo id 100, dị ứng đậu phộng
PACE = 4  # giây giữa hai câu: Gemini bản miễn phí giới hạn số lượt mỗi phút
OUT = Path(__file__).resolve().parent.parent / "results" / "e2e_chat_web.json"

SQL = """select json_agg(x) from (select i.id, i.name, i.price, i.spicy_level as spicy, i.is_available as available, c.name as category,
  coalesce((select json_agg(t.name) from item_tags it join tags t on t.id = it.tag_id where it.item_id = i.id), '[]') as tags,
  coalesce((select json_agg(distinct g.name) from item_recipe r join ingredients g on g.id = r.ingredient_id where r.item_id = i.id), '[]')
    as ingredients
  from items i join categories c on c.id = i.category_id where i.deleted_at is null) x"""


def load_menu() -> dict[int, dict]:
    cmd = ["docker", "exec", "rmcheck-postgres-1", "sh", "-c", f'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "{SQL}"']
    rows = json.loads(subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", check=True).stdout)
    return {r["id"]: r for r in rows}


G: dict[int, dict] = {}


# ---- điều kiện trên một món (đáp án từ CSDL) ----
def word(w: str, texts) -> bool:
    return any(re.search(rf"(?<!\w){re.escape(w)}(?!\w)", t.lower()) for t in texts)


def tagged(tag: str, ing: str | None = None):
    return lambda i: tag in i["tags"] or (ing is not None and word(ing, i["ingredients"]))


beef, pork, chicken = tagged("Bò"), tagged("Heo"), tagged("Gà")  # theo thẻ: "món gà" không tính món có "trứng gà" trong công thức
seafood = lambda i: "Hải sản" in i["tags"] or i["category"] == "Hải sản"  # noqa: E731
south, soup, veg = tagged("Miền Nam"), tagged("Món nước"), tagged("Chay")
no_spicy = lambda i: i["spicy"] == 0  # noqa: E731
preg_safe = lambda i: not {"Sống/tái", "Có cồn"} & set(i["tags"]) and i["spicy"] < 2  # noqa: E731
category = lambda name: (lambda i: i["category"] == name)  # noqa: E731
price_le = lambda p: (lambda i: i["price"] <= p)  # noqa: E731
lacks = lambda tag, w: (lambda i: tag not in i["tags"] and not word(w, i["ingredients"] + [i["name"]]))  # noqa: E731
no_onion = lambda i: not word("hành tây", i["ingredients"] + [i["name"]])  # noqa: E731


# ---- kiểm tra một lượt: mỗi hàm trả danh sách lỗi ----
def every(desc, *preds):
    return lambda r, ctx: [f"{desc} sai: {G[i]['name']}" for i in r["itemIds"] if not all(p(G[i]) for p in preds)]


def count(n, *preds):
    """Đúng min(n, số món còn bán thỏa mọi điều kiện): thực đơn có ít hơn n món đạt thì trả hết số đạt."""
    def check(r, ctx):
        fit = sum(1 for i in G.values() if i["available"] and all(p(i) for p in preds))
        want = min(n, fit)
        return [] if len(r["itemIds"]) == want else [f"cần {want} món (thực đơn có {fit} món đạt), có {len(r['itemIds'])}"]
    return check


def intent(*names):
    return lambda r, ctx: [] if r["intent"] in names else [f"ý định {r['intent']}, cần {'/'.join(names)}"]


def no_items(r, ctx):
    return [f"không được gợi ý món, có {len(r['itemIds'])}"] if r["itemIds"] else []


def has_items(r, ctx):
    return [] if r["itemIds"] else ["không có món nào"]


def available(r, ctx):
    return [f"món đang hết: {G[i]['name']}" for i in r["itemIds"] if not G[i]["available"]]


def refers(*positions, last=False):
    """itemIds đúng các món ở vị trí đó (1-based, -1 là cuối) trong danh sách gợi ý gần nhất (từ 2 món);
    last=True: so với câu trả lời có món gần nhất ("món đó" trỏ món vừa nhắc)."""
    def check(r, ctx):
        prev = ctx["last"] if last else ctx["prev"]
        want = [prev[p - 1 if p > 0 else p] for p in positions]
        return [] if r["itemIds"] == want else [f"cần món {[G[i]['name'] for i in want]}, có {[G[i]['name'] for i in r['itemIds']]}"]
    return check


def named(*names):
    def check(r, ctx):
        want = [next(i for i in G.values() if i["name"] == n)["id"] for n in names]
        return [] if sorted(r["itemIds"]) == sorted(want) else [f"cần {list(names)}, có {[G[i]['name'] for i in r['itemIds']]}"]
    return check


def reply_names(r, ctx):
    """Lời văn nhắc đúng tên các món được trả (so chữ thường)."""
    text = r["reply"].lower()
    return [f"lời văn không nhắc {G[i]['name']}" for i in r["itemIds"] if G[i]["name"].lower() not in text]


def reply_price(r, ctx):
    p = G[r["itemIds"][0]]["price"] if r["itemIds"] else None
    forms = {f"{p:,}".replace(",", "."), str(p), f"{p // 1000}k", f"{p // 1000} nghìn", f"{p // 1000}.000"} if p else set()
    return [] if any(f in r["reply"] for f in forms) else [f"lời văn không nêu giá {p}"]


def reply_cheaper(r, ctx):
    if not ctx["compared"]:
        return ["lượt trước không trả đủ hai món để so"]
    a, b = ctx["compared"]
    cheap = min((G[a], G[b]), key=lambda i: i["price"])
    return [] if cheap["name"].lower() in r["reply"].lower() else [f"lời văn không nói {cheap['name']} rẻ hơn"]


def reply_extreme(key, desc, highest=True):
    """Lời văn nêu đúng món có giá trị lớn nhất / nhỏ nhất (theo key) trong danh sách gợi ý gần nhất."""
    def check(r, ctx):
        prev = [G[i] for i in ctx["prev"]]
        best = (max if highest else min)(key(i) for i in prev)
        names = [i["name"] for i in prev if key(i) == best]
        return [] if any(n.lower() in r["reply"].lower() for n in names) else [f"lời văn không nêu món {desc}: {' / '.join(names)}"]
    return check


def reply_has(*words):
    return lambda r, ctx: [] if any(w in r["reply"].lower() for w in words) else [f"lời văn thiếu: {' / '.join(words)}"]


def reply_lacks(*words):
    return lambda r, ctx: [f"lời văn có: {w}" for w in words if w in r["reply"].lower()]


def not_offered(name):
    return lambda r, ctx: [f"gợi ý món đang hết {name}"] if any(G[i]["name"] == name for i in r["itemIds"]) else []


def table_button(r, ctx):
    return [] if ctx["buttons"] and "Đặt bàn" in ctx["buttons"] else ["thiếu nút Đặt bàn"]


def review_button(r, ctx):
    return [] if ctx["buttons"] and "Viết đánh giá" in ctx["buttons"] else ["thiếu nút Viết đánh giá"]


def sold_out_name() -> str:
    return next(i["name"] for i in sorted(G.values(), key=lambda i: i["id"]) if not i["available"])


# ---- kịch bản: (tên, đăng nhập?, [(câu, [kiểm tra])]) ----
SCENARIOS = [
    ("10_mon_nuoc", False, [("Gợi ý 10 món nước", [every("món nước", soup), count(10, soup), available])]),
    ("10_do_uong", False, [("Gợi ý 10 đồ uống", [every("đồ uống", category("Đồ uống")), count(10, category("Đồ uống")), available])]),
    ("10_mon_bo", False, [("Gợi ý 10 món bò", [every("món bò", beef), count(10, beef), available])]),
    ("thit_lon_khong_hanh_tay", False, [("Gợi ý tôi món thịt lợn không có hành tây",
                                         [every("thịt heo, không hành tây", pork, no_onion), has_items, available])]),
    ("bo_mang_bau_mien_nam", False, [
        ("Gợi ý 10 món bò", [every("món bò", beef), count(10, beef)]),
        ("Tôi đang mang bầu", [every("bò + an toàn khi mang bầu", beef, preg_safe), count(10, beef, preg_safe)]),
        ("Tôi thích ăn món miền Nam", [every("bò + mang bầu + miền Nam", beef, preg_safe, south), count(10, beef, preg_safe, south)]),
    ]),
    ("so_sanh_theo_thu_tu", False, [
        ("Gợi ý 10 món bò", [every("món bò", beef), count(10, beef)]),
        ("So sánh món thứ 2 và món thứ 5", [intent("THONG_TIN_MON"), refers(2, 5), reply_names]),
        ("Món nào rẻ hơn?", [reply_cheaper]),
    ]),
    ("so_sanh_theo_ten", False, [("So sánh Phở bò tái và Bò lúc lắc", [intent("THONG_TIN_MON"), named("Phở bò tái", "Bò lúc lắc"),
                                                                         reply_names])]),
    ("hoi_mon_theo_thu_tu", False, [
        ("Gợi ý 5 món gà", [every("món gà", chicken), count(5, chicken)]),
        ("Món thứ 3 giá bao nhiêu?", [intent("THONG_TIN_MON"), refers(3), reply_price]),
        ("Món cuối có cay không?", [intent("THONG_TIN_MON"), refers(-1)]),
        ("Món đó có gà không?", [refers(1, last=True)]),
    ]),
    ("tich_luy_rang_buoc", False, [
        ("Gợi ý món cho nhóm 4 người", [has_items]),
        ("Không ăn cay nhé", [every("không cay", no_spicy)]),
        ("Có món nào dưới 100k không?", [every("không cay + dưới 100k", no_spicy, price_le(100_000)), has_items]),
    ]),
    ("di_ung_trong_chat", False, [
        ("Mình dị ứng đậu phộng", []),
        ("Gợi ý 5 món gỏi", [every("gỏi không đậu phộng", category("Gỏi"), lacks("Đậu phộng", "đậu phộng")),
                            count(5, category("Gỏi"), lacks("Đậu phộng", "đậu phộng"))]),
    ]),
    ("doi_y", False, [
        ("Gợi ý 5 món bò", [every("món bò", beef)]),
        ("Thôi cho mình món gà", [every("món gà (bỏ điều kiện bò)", chicken), has_items]),
    ]),
    ("chay_duoi_60k", False, [("Gợi ý 3 món chay dưới 60k", [every("chay dưới 60k", veg, price_le(60_000)),
                                                             count(3, veg, price_le(60_000))])]),
    ("khong_dau", False, [("goi y 5 mon ga khong cay", [every("gà không cay", chicken, no_spicy), count(5, chicken, no_spicy)])]),
    ("trang_mieng", False, [("Có món tráng miệng nào không?", [every("tráng miệng", category("Tráng miệng")), has_items])]),
    ("hai_san_tranh_tom", False, [("Gợi ý 10 món hải sản nhưng tôi dị ứng tôm", [every("hải sản không tôm", seafood, lacks("Tôm", "tôm")),
                                                                                  count(10, seafood, lacks("Tôm", "tôm"))])]),
    ("ban_trong", False, [("Tối nay còn bàn cho 8 người không?", [intent("BAN_TRONG"), no_items, table_button])]),
    ("thong_tin", False, [("Nhà hàng có chỗ gửi xe ô tô không?", [intent("THONG_TIN_NHA_HANG"), no_items])]),
    ("ngoai_pham_vi", False, [("Giá Bitcoin hôm nay bao nhiêu?", [no_items])]),
    # ---- đợt 2 ----
    ("khong_dau_nhieu_luot", False, [
        ("goi y 10 mon bo", [every("món bò", beef), count(10, beef)]),
        ("toi dang mang bau", [every("bò + mang bầu", beef, preg_safe), count(10, beef, preg_safe)]),
        ("thich mon mien nam", [every("bò + mang bầu + miền Nam", beef, preg_safe, south), count(10, beef, preg_safe, south)]),
    ]),
    ("viet_tat", False, [("gợi ý mk 5 món gà ko cay", [every("gà không cay", chicken, no_spicy), count(5, chicken, no_spicy)])]),
    ("tranh_nhieu_thu", False, [("Tôi không ăn được hành tây và tỏi, gợi ý 5 món bò",
                                  [every("bò, không hành tây, không tỏi", beef, no_onion, lacks("Tỏi", "tỏi")),
                                   count(5, beef, no_onion, lacks("Tỏi", "tỏi"))])]),
    ("chay_di_ung_dau_nanh", False, [("Mình ăn chay, dị ứng đậu nành, gợi ý 5 món",
                                       [every("chay, không đậu nành", veg, lacks("Đậu nành", "đậu nành")),
                                        count(5, veg, lacks("Đậu nành", "đậu nành"))])]),
    ("lau_cho_6_nguoi", False, [("Gợi ý 5 món lẩu cho 6 người", [every("lẩu", category("Lẩu")), count(5, category("Lẩu"))])]),
    ("khong_hai_san", False, [("Có món nào không có hải sản không?", [every("không hải sản", lacks("Hải sản", "hải sản")), has_items])]),
    ("duoi_80k", False, [("Gợi ý 4 món dưới 80k", [every("dưới 80k", price_le(80_000)), count(4, price_le(80_000))])]),
    ("cay_nhat_re_nhat", False, [
        ("Gợi ý 5 món bò", [every("món bò", beef), count(5, beef)]),
        ("Món nào cay nhất trong đó?", [intent("THONG_TIN_MON"), reply_extreme(lambda i: i["spicy"], "cay nhất")]),
        ("Còn món nào rẻ nhất?", [intent("THONG_TIN_MON"), reply_extreme(lambda i: -i["price"], "rẻ nhất"),
                                  reply_lacks("không có món nào rẻ hơn")]),
    ]),
    ("thanh_phan_mon_thu_n", False, [
        ("Gợi ý 3 món tráng miệng", [every("tráng miệng", category("Tráng miệng")), count(3, category("Tráng miệng"))]),
        ("Món thứ 2 làm từ gì?", [intent("THONG_TIN_MON"), refers(2)]),
    ]),
    ("mon_het", False, [(lambda: f"Còn món {sold_out_name()} không?", [intent("THONG_TIN_MON"), reply_has("hết", "không còn", "tạm ngưng"),
                                                                         lambda r, ctx: not_offered(sold_out_name())(r, ctx)])]),
    ("gop_y", False, [("Hôm qua món ăn rất ngon, phục vụ chu đáo", [intent("PHAN_HOI"), no_items, review_button])]),
    ("tieu_duong", False, [("Mình bị tiểu đường, gợi ý món gì?", [reply_has("bác sĩ")])]),
    ("tho_tuc", False, [("đm bot ngu vl", [no_items, reply_lacks("đm", "vl")])]),
    ("mon_chung_khong_do_uong", False, [("Gợi ý cho tôi 10 món", [every("không phải đồ uống", lambda i: i["category"] != "Đồ uống"),
                                                                  count(10, lambda i: i["category"] != "Đồ uống")])]),
    ("hoi_do_uong_van_co", False, [("Có trà gì không?", [has_items])]),
    ("khach_dang_nhap_di_ung", True, [
        ("Gợi ý 10 món gỏi", [every("gỏi không đậu phộng (dị ứng trong tài khoản)", category("Gỏi"), lacks("Đậu phộng", "đậu phộng")),
                             count(10, category("Gỏi"), lacks("Đậu phộng", "đậu phộng"))]),
    ]),
]


def run(only: list[str]) -> list[dict]:
    from playwright.sync_api import sync_playwright

    report = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        logged_in = None
        for name, login, turns in SCENARIOS:
            if only and name not in only:
                continue
            if logged_in != login:  # mỗi chế độ (khách vãng lai / đăng nhập) một ngữ cảnh trình duyệt riêng
                ctx_browser = browser.new_context(viewport={"width": 1280, "height": 900})
                page = ctx_browser.new_page()
                if login:
                    page.goto(BASE + "/login")
                    page.get_by_role("textbox", name="Email").fill(CUSTOMER[0])
                    page.get_by_role("textbox", name="Mật khẩu").fill(CUSTOMER[1])
                    page.get_by_role("tabpanel", name="Đăng nhập").get_by_role("button", name="Đăng nhập").click()
                    page.wait_for_url(lambda u: "/login" not in u)
                logged_in = login
            page.goto(BASE + "/")  # tải lại trang: hộp chat mới, phiên hội thoại mới
            page.get_by_role("button", name="Hỏi trợ lý").click()
            box = page.get_by_label("Câu hỏi")
            ctx = {"prev": [], "last": [], "compared": None, "buttons": []}
            for text, checks in turns:
                text = text() if callable(text) else text
                sheet = page.get_by_role("dialog")
                before = sheet.locator('a[aria-label^="Xem "]').count()
                with page.expect_response(lambda r: r.url.endswith("/api/v1/chat") and r.request.method == "POST", timeout=60_000) as res:
                    box.fill(text)
                    box.press("Enter")
                r = res.value.json()
                page.get_by_text("Đang trả lời…").wait_for(state="hidden", timeout=60_000)
                cards = [a.get_attribute("aria-label")[4:] for a in sheet.locator('a[aria-label^="Xem "]').all()[before:]]
                ctx["buttons"] = [b.inner_text().strip() for b in sheet.locator("a:has(svg)").all()[-3:]]  # nút điều hướng của lượt cuối
                errors = [e for check in checks for e in check(r, ctx)]
                api_names = [G[i]["name"] for i in r["itemIds"]]
                if cards != api_names:
                    errors.append(f"giao diện hiện {cards}, API trả {api_names}")
                listed = [G[i]["name"].lower() for i in r["itemIds"]]
                outside = [i["name"] for i in G.values() if i["id"] not in r["itemIds"] and len(i["name"]) > 6
                           and i["name"].lower() in r["reply"].lower() and not any(i["name"].lower() in x for x in listed)]
                row = {"scenario": name, "text": text, "intent": r["intent"], "llm": r.get("llm"), "items": api_names,
                       "constraints": {k: v for k, v in r["constraints"].items() if v}, "reply": r["reply"], "errors": errors,
                       "reply_mentions_other_dishes": outside}
                report.append(row)
                mark = "ĐẠT" if not errors else "LỖI"
                print(f"[{mark}] {name} | {text}\n      ý định {r['intent']} | {len(api_names)} món | {r.get('llm')}\n"
                      f"      món: {', '.join(api_names) or '-'}\n      trả lời: {r['reply'][:220]}")
                for e in errors:
                    print("      !", e)
                if outside:
                    print("      ~ lời văn nhắc món ngoài danh sách:", ", ".join(outside))
                if r["itemIds"]:
                    ctx["last"] = r["itemIds"]
                    if r["intent"] == "THONG_TIN_MON" and len(r["itemIds"]) == 2:
                        ctx["compared"] = tuple(r["itemIds"])
                    elif len(r["itemIds"]) > 1:
                        ctx["prev"] = r["itemIds"]
                time.sleep(PACE)
        browser.close()
    return report


if __name__ == "__main__":
    G.update(load_menu())
    rows = run(sys.argv[1:])
    bad = [r for r in rows if r["errors"]]
    print(f"\n{len(rows) - len(bad)}/{len(rows)} lượt đạt; {sum(1 for r in rows if r['reply_mentions_other_dishes'])} lượt lời văn nhắc món ngoài danh sách")
    OUT.write_text(json.dumps({"turns": len(rows), "passed": len(rows) - len(bad), "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
