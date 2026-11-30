"""Kiểm tra bộ trích ràng buộc tiếng Việt. Chạy: python tests/test_constraints.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from crs.constraints import ConstraintParser, filter_ranked, satisfies

P = ConstraintParser(["tôm", "đậu phộng", "thịt bò", "nấm", "nấm kim châm", "cà rốt"])


def test_full_sentence():
    c = P("Tôi dị ứng tôm, muốn món chay có nấm dưới 400 calo, không cay, tầm 150k cho 4 người")
    assert c.exclude == ["tôm"] and c.include == ["nấm"]
    assert c.vegetarian and c.no_spicy and c.max_kcal == 400 and c.max_price == 150000 and c.party_size == 4


def test_longest_match_and_negation_scope():
    c = P("Không ăn được đậu phộng, gợi ý món có nấm kim châm và thịt bò")
    assert c.exclude == ["đậu phộng"] and c.include == ["nấm kim châm", "thịt bò"]


def test_no_false_positives():
    c = P("Tôi ăn uống bình thường, muốn món có cà rốt không quá 350 kcal")
    assert not c.vegetarian and not c.no_spicy and c.include == ["cà rốt"] and c.max_kcal == 350 and c.max_price is None


def test_money_formats():
    assert P("ngân sách 200.000 đồng").max_price == 200000
    assert P("dưới 1,5 triệu").max_price == 1500000


def test_filter_keeps_order_and_drops_violations():
    items = {
        1: {"ingredients": ["tôm", "bún"], "vegetarian": False},
        2: {"ingredients": ["nấm", "đậu hũ"], "vegetarian": True, "kcal": 300},
        3: {"ingredients": ["nấm"], "vegetarian": True, "kcal": 300, "available": False},
        4: {"ingredients": ["nấm", "cà rốt"], "vegetarian": True, "kcal": 380},
    }
    c = P("món chay có nấm dưới 400 calo, dị ứng tôm")
    assert filter_ranked([1, 2, 3, 4], items, c, n=10) == [2, 4]
    assert not satisfies(items[3], c), "món hết hàng không bao giờ được gợi ý"


def test_exclusion_matches_whole_words_only():
    from crs.constraints import Constraints

    assert satisfies({"ingredients": ["nấm mèo", "khoai môn"]}, Constraints(exclude=["mè"]))
    assert satisfies({"ingredients": ["nấm các loại"]}, Constraints(exclude=["cá"]))
    assert not satisfies({"ingredients": ["nấm hương"]}, Constraints(exclude=["nấm"]))


def test_post_generation_grounding():
    from crs.rag import ground_items

    kept, dropped = ground_items(["Phở bò", "phở  BÒ", "Pizza hải sản"], {"phở bò": 7, "gỏi cuốn": 9})
    assert kept == [7] and dropped == ["Pizza hải sản"], "món ngoài thực đơn phải bị bỏ, trùng tên chỉ giữ một lần"



def test_context_entities_and_special_cases():
    c = P("Liên hoan sinh nhật buổi tối, có bé 3 tuổi")
    assert c.occasion == "sinh nhật" and c.meal_time == "tối" and c.pregnant_or_child
    assert P("minh bi gout va huyet ap").health == ["gout", "huyết áp"]
    assert P("tối nay ăn gì").meal_time == "tối" and not P("tối nay ăn gì").pregnant_or_child
    assert not satisfies({"ingredients": ["có cồn", "bò"]}, P("vợ mình đang mang thai"))



def test_unaccented_function_words_are_not_ingredients():
    """ "goi y" (gợi ý) không được hiểu là món gỏi, "khong" không thành "khổng"; cụm "goi cuon" vẫn khớp."""
    P = ConstraintParser(["gỏi", "gỏi cuốn", "mực", "hành tây", "khổng", "tỏi"])
    c = P("goi y mon muc khong co hanh tay")
    assert c.include == ["mực"] and c.exclude == ["hành tây"], c
    assert P("cho minh 2 phan goi cuon").include == ["gỏi cuốn"]

if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
