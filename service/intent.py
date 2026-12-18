"""Phân loại ý định và cảm xúc của câu khách (khối M5), bằng luật từ khóa, không huấn luyện.

Ý định quyết định nhánh xử lý: chỉ GOI_Y_MON đi qua M7 (gợi ý cá nhân hóa); các ý định khác chỉ dùng truy xuất (M6).
Cảm xúc tính trên câu chữ (từ điển tích cực/tiêu cực, có xử lý phủ định), không dựa vào điểm rating vì câu hội thoại không có rating.
Thứ tự ưu tiên khi một câu khớp nhiều ý định: PHAN_HOI > BAN_TRONG > THONG_TIN_NHA_HANG > THONG_TIN_MON > GOI_Y_MON;
riêng "còn/có món ... nào" là nhờ gợi ý nên xét trước THONG_TIN_MON. Câu được chuẩn hóa viết tắt và không dấu (textnorm).
"""
from __future__ import annotations

import re

from .textnorm import is_unaccented, normalize, pattern_for

INTENTS = {
    "PHAN_HOI": "Khen, chê, khiếu nại về món hoặc phục vụ",
    "BAN_TRONG": "Hỏi còn bàn trống, muốn đặt bàn (chatbot chỉ trả lời và dẫn sang form đặt bàn)",
    "THONG_TIN_NHA_HANG": "Giờ mở cửa, địa chỉ, nội quy, chỗ đậu xe, thanh toán",
    "THONG_TIN_MON": "Hỏi giá, nguyên liệu, calo, còn hay hết của một món cụ thể",
    "GOI_Y_MON": "Nhờ gợi ý món hoặc combo",
    "KHAC": "Chào hỏi, câu ngoài phạm vi",
}
# Cụm chỉ dùng khi câu CÓ dấu: bỏ dấu thì trùng từ thường gặp (sửa theo lỗi trên tập dev của bộ hội thoại 300 món):
# "nguội" -> "nguoi" trùng "người"; "bẩn" -> "ban" trùng "bàn", "bằng"; "dở lắm" -> "do lam" trùng "món đó làm".
PHAN_HOI_ACCENTED_ONLY = r"|nguội|bẩn|(quá|rất) (dở|tệ)|(dở|tệ) (quá|thật|lắm)"
# "chó" bỏ dấu là "cho" (gặp trong hầu hết câu), "mèo" là "meo": chỉ dùng khi câu có dấu
PET_ACCENTED_ONLY = r"|chó|mèo|\bpet\b"
RULES = [  # (ý định, mẫu); mẫu viết trên câu đã chuẩn hóa chữ thường; luật đầu tiên khớp thì thắng
    ("PHAN_HOI", r"khiếu nại|phàn nàn|góp ý|chậm quá|lâu quá|không ngon|ngon quá|rất ngon|ngon lắm|ngon tuyệt|tuyệt vời|hài lòng|"
                 r"thất vọng|thái độ|cảm ơn|chu đáo|phục vụ (nhanh|tốt|chậm)" + PHAN_HOI_ACCENTED_ONLY),
    # Câu hỏi về quy định có chữ "bàn" ("giữ bàn bao lâu", "đặt bàn trước bao lâu", "phòng VIP ở đâu") là thông tin, không phải xin bàn
    ("THONG_TIN_NHA_HANG", r"bao lâu|mấy tầng|ở đâu|nội quy|thú cưng|chó mèo|mang (đồ|thức ăn|đồ uống|rượu|bia)|ghế (cho )?(trẻ em|em bé)|\bvat\b|hóa đơn đỏ"
                           + PET_ACCENTED_ONLY),
    ("BAN_TRONG", r"còn bàn|bàn trống|đặt bàn|giữ bàn|book bàn|đặt chỗ|còn chỗ|phòng (riêng|vip)"),
    ("THONG_TIN_NHA_HANG", r"hotline|số điện thoại|liên hệ|mấy giờ|giờ mở cửa|giờ đóng cửa|mở cửa|đóng cửa|địa chỉ|đậu xe|gửi xe|wifi|thanh toán bằng|quẹt thẻ|chuyển khoản"),
    # so sánh món ("so sánh món thứ 2 và thứ 5", "món nào cay hơn"): hỏi thông tin các món đó, xét trước luật "món ... nào"
    ("THONG_TIN_MON", r"so sánh|khác (nhau|gì)|giống (nhau|gì)|(món|cái) nào (ngon|rẻ|đắt|cay|nhiều|ít|no|nhẹ|hợp)[\w ]{0,15}(hơn|nhất)"),
    # trỏ tới một món cụ thể ("món đó có gà không", "món thứ 3 giá bao nhiêu", "món cuối có cay không"): hỏi thông tin món đó
    ("THONG_TIN_MON", r"(món|cái) (đó|này|kia|ấy|vừa rồi)|(món|cái) (thứ|số) (\d+|nhất|hai|ba|bốn|tư|năm|sáu|bảy|tám|chín|mười)|món (đầu tiên|cuối)"),
    # "còn món nào", "có món chay nào": nhờ gợi ý, nên xét trước THONG_TIN_MON (vốn bắt "còn món")
    ("GOI_Y_MON", r"(còn|có) món(\s+\w+){0,3}\s+(gì|nào)|món(\s+\w+){0,2}\s+nào"),
    ("THONG_TIN_MON", r"bao nhiêu tiền|giá (bao nhiêu|thế nào)|giá bao nhiêu|bao nhiêu calo|có (cay|chay) không|làm từ|nguyên liệu|thành phần|còn món|hết (món|chưa)|còn (không|ko)\b|còn .{2,40}? không\b"),
    # "3 món làm với bò", "danh sách 10 món ngon nhất": xin danh sách món cũng là nhờ gợi ý (lỗi thấy khi chạy thử 01/12)
    ("GOI_Y_MON", r"gợi ý|tư vấn|nên (ăn|gọi|chọn)|món (gì|nào)|combo|ăn gì|muốn ăn|đề xuất|giới thiệu|"
                  r"\d+ món|(vài|mấy|một số|những|các) món|danh sách|ngon nhất|bán chạy|đặc sản|"
                  r"món khác|đổi món|(?:cho tôi|cho mình|cho em) .{0,40}\bmón\b|"
                  r"(?:có|còn) (?:trà|cà phê|cafe|bia|rượu|sinh tố|nước ép|nước ngọt|đồ uống)\s+(?:gì|nào)"),
]
POS = r"ngon|tuyệt|hài lòng|thích|nhanh|chu đáo|sạch|tốt|vui"
NEG = r"dở|tệ|chậm|lâu quá|nguội|bẩn|thất vọng|khó chịu|mặn quá|nhạt|đắt quá|khiếu nại|phàn nàn"
AMBIGUOUS_WHEN_PLAIN = {"dở", "tệ", "nguội", "bẩn"}  # câu không dấu: "do", "te", "nguoi", "ban" trùng từ khác nên bỏ qua
NEGATION = r"(không|chẳng|chưa|ko)\s+(được\s+|quá\s+|hề\s+)?"  # không có "chả": trùng "bún chả"


GREETING = r"^(chào|xin chào|hello|hi|alo|em ơi|bạn ơi|shop ơi)\b"
ABUSIVE = r"\b(đm|dm|đmm|vcl|vl|đéo|địt|cút|ngu như|óc chó|mẹ mày|con chó)\b"


def is_greeting(text: str) -> bool:
    t = normalize(text)
    return bool(re.search(pattern_for(t, GREETING), t))


def is_abusive(text: str) -> bool:
    """Lời thô tục: trợ lý không lặp lại, trả lời trung tính và kéo về chủ đề nhà hàng."""
    t = normalize(text)
    return bool(re.search(pattern_for(t, ABUSIVE), t))


def classify(text: str) -> str:
    t = normalize(text)
    for intent, pat in RULES:
        if is_unaccented(t):
            pat = pat.replace(PHAN_HOI_ACCENTED_ONLY, "").replace(PET_ACCENTED_ONLY, "")
        if re.search(pattern_for(t, pat), t):
            return intent
    return "KHAC"


def sentiment(text: str) -> str:
    """Đếm từ tích cực và tiêu cực; từ đứng sau phủ định ('không ngon') bị đảo chiều."""
    t = normalize(text)
    score = 0
    plain = is_unaccented(t)
    for pat, sign in ((POS, 1), (NEG, -1)):
        words = "|".join(w for w in pat.split("|") if not (plain and w in AMBIGUOUS_WHEN_PLAIN))
        for m in re.finditer(pattern_for(t, rf"(?<!\w)({words})(?!\w)"), t):
            negated = re.search(pattern_for(t, NEGATION + r"$"), t[: m.start()])
            score += -sign if negated else sign
    return "TICH_CUC" if score > 0 else "TIEU_CUC" if score < 0 else "TRUNG_TINH"
