"""Kiểm tra luật phân loại ý định và cảm xúc. Chạy: python tests/test_intent.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from crs.intent import INTENTS, classify, sentiment

CASES = [
    ("Gợi ý cho mình vài món cho 4 người, không cay", "GOI_Y_MON"),
    ("Tối nay nên ăn gì nhỉ", "GOI_Y_MON"),
    ("Bò lúc lắc giá bao nhiêu tiền?", "THONG_TIN_MON"),
    ("Món gỏi cuốn có cay không", "THONG_TIN_MON"),
    ("Tối mai 7 giờ còn bàn cho 6 người không?", "BAN_TRONG"),
    ("Nhà hàng mở cửa mấy giờ?", "THONG_TIN_NHA_HANG"),
    ("Có chỗ đậu xe ô tô không", "THONG_TIN_NHA_HANG"),
    ("Món ra chậm quá, tôi muốn khiếu nại", "PHAN_HOI"),
    ("Xin chào", "KHAC"),
    ("Cho mang chó vào không?", "THONG_TIN_NHA_HANG"),
    ("cho minh goi y mon", "GOI_Y_MON"),  # không dấu: "cho" không bị hiểu là "chó"
    ("3 món làm với bò ngon", "GOI_Y_MON"),
    ("Món đó có gà không?", "THONG_TIN_MON"),
    ("So sánh món thứ 2 và món thứ 5", "THONG_TIN_MON"),
    ("cho tôi danh sách 10 món với thịt bò ngon nhất", "GOI_Y_MON"),
]


def test_intents():
    for text, want in CASES:
        assert classify(text) == want, (text, classify(text), want)
    assert {w for _, w in CASES} == set(INTENTS), "mỗi nhãn phải có ít nhất một ca kiểm thử"


def test_sentiment_with_negation():
    assert sentiment("Phở rất ngon, phục vụ nhanh") == "TICH_CUC"
    assert sentiment("Món không ngon, nguội") == "TIEU_CUC"
    assert sentiment("Không tệ lắm") == "TICH_CUC"
    assert sentiment("Cho tôi xem thực đơn") == "TRUNG_TINH"


if __name__ == "__main__":
    test_intents()
    test_sentiment_with_negation()
    print("ok")
