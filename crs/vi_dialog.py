"""Bộ dữ liệu hội thoại nhà hàng tiếng Việt tự xây dựng (yêu cầu mục 8 của GVHD): thực đơn + kịch bản nhiều lượt có nhãn.

Quy trình xây dựng (mô tả trong báo cáo):
1. Thực đơn MENU: 92 món của một nhà hàng Việt tầm trung, nhóm tự soạn. Mỗi món có nguyên liệu, chất gây dị ứng, độ cay 0–3,
   chay (thuần thực vật: không thịt, hải sản, trứng, sữa), khẩu phần, giá, còn/hết. Nước mắm không tính là dị ứng cá.
2. Kịch bản: sinh từ mẫu câu theo 7 loại tình huống, mỗi kịch bản 2–5 lượt, có hồ sơ dị ứng của khách (nếu có).
3. Nhãn đúng của mỗi lượt được TÍNH từ các trường có cấu trúc của thực đơn bằng hàm riêng trong file này (gold_sets),
   không dùng mã của chatbot, nên chatbot không tự chấm cho mình: ý định, ràng buộc tích lũy trong phiên, tập món phù hợp,
   tập món cấm (vi phạm ràng buộc hoặc hết), món được hỏi, đoạn thông tin nhà hàng cần truy xuất.
4. Nhiễu kiểu gõ thật: 25% lượt viết tắt ("ko", "đc", "k" cho nghìn), 15% lượt bỏ dấu. Nhãn ghi loại nhiễu.
5. Chia dev/test theo kịch bản (50/50, seed cố định): dev để sửa luật, test chỉ để báo cáo.

Hạn chế: câu sinh từ mẫu, đều hơn câu thật; ngân sách theo tổng bàn ("500k cho 4 người") không được mô hình hóa.
Chạy: python -m crs.vi_dialog  ->  data_processed/vi_dialog.json, data_processed/vi_menu.json
"""
from __future__ import annotations

import json
import random
import re
import unicodedata

from .data import OUT_DIR

DIALOGS = OUT_DIR / "vi_dialog.json"
MENU_FILE = OUT_DIR / "vi_menu.json"

SEAFOOD = {"tôm", "cua", "mực", "nghêu", "ốc"}
# (tên, danh mục, giá, mô tả, nguyên liệu, dị ứng, độ cay 0–3, chay, khẩu phần)
MENU_DEF = [
    # Khai vị
    ("Gỏi cuốn tôm thịt", "Khai vị", 55000, "Bánh tráng cuốn tôm, thịt ba chỉ luộc, bún, rau thơm, chấm tương đậu phộng", ["tôm", "thịt heo", "bún", "rau thơm", "bánh tráng"], ["tôm", "đậu phộng", "đậu nành"], 0, False, "2 cuốn"),
    ("Chả giò hải sản", "Khai vị", 75000, "Chả giò nhân tôm, mực, khoai môn chiên giòn, chấm nước mắm chua ngọt", ["tôm", "mực", "khoai môn", "bánh tráng"], ["tôm", "mực", "trứng"], 0, False, "6 cuốn"),
    ("Chả giò thịt", "Khai vị", 65000, "Nhân thịt heo, mộc nhĩ, miến, chiên giòn", ["thịt heo", "mộc nhĩ", "miến", "bánh tráng"], ["trứng"], 0, False, "6 cuốn"),
    ("Nem chua rán", "Khai vị", 69000, "Nem chua lăn bột chiên xù, chấm tương ớt", ["nem chua", "thịt heo", "bột chiên xù"], ["trứng", "gluten"], 1, False, "1 đĩa"),
    ("Đậu hũ chiên sả ớt", "Khai vị", 59000, "Đậu hũ chiên vàng, đảo sả ớt thơm", ["đậu hũ", "sả", "ớt"], ["đậu nành"], 2, True, "1 đĩa"),
    ("Khoai tây chiên", "Khai vị", 45000, "Khoai tây cắt thanh chiên giòn, muối", ["khoai tây"], [], 0, True, "1 đĩa"),
    ("Mực chiên giòn", "Khai vị", 129000, "Mực ống tẩm bột chiên giòn, chấm sốt mayonnaise", ["mực", "bột chiên xù"], ["mực", "gluten", "trứng"], 0, False, "1 đĩa"),
    ("Cánh gà chiên nước mắm", "Khai vị", 99000, "Cánh gà chiên giòn, sốt nước mắm tỏi ớt", ["cánh gà", "tỏi", "ớt"], [], 1, False, "6 cánh"),
    ("Bánh xèo miền Tây", "Khai vị", 85000, "Vỏ giòn nghệ, nhân tôm thịt giá đỗ, cuốn rau sống", ["bột gạo", "tôm", "thịt heo", "giá đỗ", "nước cốt dừa"], ["tôm"], 0, False, "2 cái"),
    ("Ngô chiên bơ", "Khai vị", 49000, "Ngô ngọt chiên bơ, hành lá", ["ngô", "bơ"], ["sữa"], 0, False, "1 đĩa"),
    # Gỏi
    ("Gỏi ngó sen tôm thịt", "Gỏi", 89000, "Ngó sen giòn, tôm, thịt heo, rau răm, đậu phộng rang", ["ngó sen", "tôm", "thịt heo", "rau răm"], ["tôm", "đậu phộng"], 1, False, "2 người"),
    ("Gỏi gà bắp cải", "Gỏi", 85000, "Gà xé, bắp cải, hành tây, rau răm, đậu phộng", ["gà", "bắp cải", "hành tây", "rau răm"], ["đậu phộng"], 1, False, "2 người"),
    ("Gỏi xoài khô cá sặc", "Gỏi", 79000, "Xoài xanh bào sợi, khô cá sặc chiên, đậu phộng", ["xoài xanh", "cá sặc"], ["cá", "đậu phộng"], 2, False, "2 người"),
    ("Gỏi bò bóp thấu", "Gỏi", 95000, "Bò tái chanh, chuối xanh, khế, rắc mè rang", ["thịt bò", "chuối xanh", "khế"], ["mè"], 1, False, "2 người"),
    ("Nộm đu đủ chay", "Gỏi", 59000, "Đu đủ xanh, cà rốt, rau thơm, nước tương chua ngọt, đậu phộng", ["đu đủ", "cà rốt", "rau thơm"], ["đậu phộng", "đậu nành"], 1, True, "2 người"),
    ("Salad rau trộn dầu giấm", "Gỏi", 55000, "Xà lách, cà chua, dưa leo, hành tây, dầu giấm", ["xà lách", "cà chua", "dưa leo", "hành tây"], [], 0, True, "1 người"),
    # Bún, phở, mì
    ("Phở bò tái", "Bún, phở, mì", 75000, "Bánh phở, bò tái, nước dùng ninh xương 12 tiếng", ["bánh phở", "thịt bò", "hành lá", "quế", "hồi"], [], 0, False, "1 tô"),
    ("Phở bò chín", "Bún, phở, mì", 75000, "Bánh phở, nạm bò chín, nước dùng ninh xương", ["bánh phở", "thịt bò", "hành lá"], [], 0, False, "1 tô"),
    ("Phở gà", "Bún, phở, mì", 70000, "Gà ta xé, lá chanh, nước dùng gà", ["bánh phở", "gà", "lá chanh"], [], 0, False, "1 tô"),
    ("Bún chả Hà Nội", "Bún, phở, mì", 75000, "Chả và thịt heo nướng than, nước mắm chua ngọt, đu đủ ngâm", ["bún", "thịt heo", "đu đủ"], [], 0, False, "1 suất"),
    ("Bún bò Huế", "Bún, phở, mì", 80000, "Bắp bò, giò heo, chả cua, sả, sa tế cay", ["bún", "thịt bò", "giò heo", "chả cua", "sả", "sa tế"], ["cua"], 3, False, "1 tô"),
    ("Bún riêu cua", "Bún, phở, mì", 70000, "Riêu cua đồng, cà chua, đậu hũ rán", ["bún", "cua đồng", "cà chua", "đậu hũ"], ["cua", "đậu nành"], 1, False, "1 tô"),
    ("Bún thịt nướng", "Bún, phở, mì", 70000, "Thịt heo nướng sả, rau sống, đậu phộng, mỡ hành", ["bún", "thịt heo", "rau sống", "sả"], ["đậu phộng"], 0, False, "1 tô"),
    ("Mì Quảng tôm thịt", "Bún, phở, mì", 75000, "Mì vàng, tôm, thịt heo, trứng cút, bánh tráng mè", ["mì quảng", "tôm", "thịt heo", "trứng cút"], ["tôm", "trứng", "đậu phộng", "mè"], 1, False, "1 tô"),
    ("Hủ tiếu Nam Vang", "Bún, phở, mì", 80000, "Hủ tiếu dai, tôm, thịt heo, gan, trứng cút", ["hủ tiếu", "tôm", "thịt heo", "trứng cút"], ["tôm", "trứng"], 0, False, "1 tô"),
    ("Mì xào bò", "Bún, phở, mì", 85000, "Mì trứng xào thịt bò, cải ngọt, dầu hào", ["mì trứng", "thịt bò", "cải ngọt"], ["gluten", "trứng", "đậu nành"], 0, False, "1 đĩa"),
    ("Bún chay nấm", "Bún, phở, mì", 65000, "Nước dùng rau củ, nấm, đậu hũ, rau cải", ["bún", "nấm", "đậu hũ", "rau cải"], ["đậu nành"], 0, True, "1 tô"),
    ("Phở xào chay", "Bún, phở, mì", 69000, "Bánh phở xào nấm, đậu hũ, cải ngọt", ["bánh phở", "nấm", "đậu hũ", "cải ngọt"], ["đậu nành"], 0, True, "1 đĩa"),
    # Cơm
    ("Cơm tấm sườn bì chả", "Cơm", 75000, "Sườn heo nướng, bì, chả trứng hấp, mỡ hành", ["gạo tấm", "sườn heo", "bì heo"], ["trứng"], 0, False, "1 suất"),
    ("Cơm gà Hội An", "Cơm", 75000, "Cơm nấu nước gà, gà xé trộn rau răm, hành phi", ["gạo", "gà", "rau răm"], [], 0, False, "1 suất"),
    ("Cơm chiên Dương Châu", "Cơm", 75000, "Cơm chiên trứng, lạp xưởng, tôm, đậu Hà Lan", ["gạo", "lạp xưởng", "tôm", "đậu hà lan"], ["trứng", "tôm"], 0, False, "1 đĩa"),
    ("Cơm chiên cá mặn", "Cơm", 79000, "Cơm chiên với cá mặn xé, trứng, hành lá", ["gạo", "cá mặn"], ["cá", "trứng"], 0, False, "1 đĩa"),
    ("Cơm rang chay thập cẩm", "Cơm", 65000, "Cơm rang đậu hũ, nấm, cà rốt, đậu Hà Lan", ["gạo", "đậu hũ", "nấm", "cà rốt", "đậu hà lan"], ["đậu nành"], 0, True, "1 đĩa"),
    ("Cơm bò lúc lắc", "Cơm", 105000, "Thăn bò lúc lắc, ớt chuông, hành tây, cơm trắng", ["gạo", "thịt bò", "ớt chuông", "hành tây"], ["đậu nành"], 0, False, "1 suất"),
    ("Cơm sườn rim mặn ngọt", "Cơm", 79000, "Sườn heo rim tỏi, cơm trắng, canh", ["gạo", "sườn heo", "tỏi"], [], 0, False, "1 suất"),
    # Món chính
    ("Bò lúc lắc", "Món chính", 175000, "Thăn bò áp chảo, ớt chuông, hành tây, xà lách", ["thịt bò", "ớt chuông", "hành tây", "xà lách"], ["đậu nành"], 0, False, "2 người"),
    ("Bò nướng lá lốt", "Món chính", 145000, "Bò băm cuốn lá lốt nướng than, mỡ hành, đậu phộng", ["thịt bò", "lá lốt"], ["đậu phộng"], 0, False, "2 người"),
    ("Bò xào sả ớt", "Món chính", 139000, "Bò thái mỏng xào sả ớt thơm", ["thịt bò", "sả", "ớt"], [], 2, False, "2 người"),
    ("Gà nướng mật ong", "Món chính", 195000, "Nửa con gà ta nướng than, mật ong, tỏi", ["gà", "mật ong", "tỏi"], [], 0, False, "2–3 người"),
    ("Gà rang gừng", "Món chính", 155000, "Gà ta chặt miếng rang gừng, nước mắm", ["gà", "gừng"], [], 1, False, "2 người"),
    ("Gà xào sả ớt", "Món chính", 145000, "Gà ta xào sả ớt cay thơm", ["gà", "sả", "ớt"], [], 2, False, "2 người"),
    ("Sườn nướng BBQ", "Món chính", 165000, "Sườn heo non nướng sốt BBQ mật ong", ["sườn heo", "mật ong"], ["đậu nành"], 0, False, "2 người"),
    ("Thịt kho tàu", "Món chính", 125000, "Thịt ba chỉ kho nước dừa, trứng vịt", ["thịt heo", "trứng vịt", "nước dừa"], ["trứng"], 0, False, "2 người"),
    ("Heo quay giòn bì", "Món chính", 135000, "Ba chỉ quay giòn bì, chấm mắm tỏi", ["thịt heo"], [], 0, False, "2 người"),
    ("Vịt nướng chao", "Món chính", 225000, "Vịt nướng ướp chao, rau sống", ["vịt", "chao"], ["đậu nành"], 1, False, "3 người"),
    ("Dê xào lăn", "Món chính", 185000, "Thịt dê xào sả, cà ri, nước cốt dừa, đậu phộng", ["thịt dê", "sả", "cà ri", "nước cốt dừa"], ["đậu phộng"], 2, False, "2 người"),
    # Hải sản
    ("Tôm rang muối", "Hải sản", 215000, "Tôm sú rang muối ớt tỏi", ["tôm sú", "muối", "ớt", "tỏi"], ["tôm"], 2, False, "2 người"),
    ("Tôm hấp nước dừa", "Hải sản", 225000, "Tôm sú hấp nước dừa xiêm", ["tôm sú", "nước dừa"], ["tôm"], 0, False, "2 người"),
    ("Mực xào sa tế", "Hải sản", 165000, "Mực ống xào sa tế, hành tây, cay nồng", ["mực", "sa tế", "hành tây"], ["mực"], 3, False, "2 người"),
    ("Mực hấp gừng", "Hải sản", 159000, "Mực ống hấp gừng hành", ["mực", "gừng", "hành lá"], ["mực"], 0, False, "2 người"),
    ("Cá kho tộ", "Hải sản", 145000, "Cá basa kho nồi đất, tiêu xanh", ["cá basa", "tiêu"], ["cá"], 1, False, "2 người"),
    ("Cá chẽm hấp Hồng Kông", "Hải sản", 285000, "Cá chẽm hấp gừng hành, xì dầu", ["cá chẽm", "gừng", "hành lá"], ["cá", "đậu nành"], 0, False, "3 người"),
    ("Cá chiên xù sốt chua ngọt", "Hải sản", 175000, "Phi lê cá basa chiên xù, sốt cà chua chua ngọt", ["cá basa", "bột chiên xù", "cà chua"], ["cá", "gluten", "trứng"], 0, False, "2 người"),
    ("Nghêu hấp sả", "Hải sản", 119000, "Nghêu hấp sả, lá chanh, ớt", ["nghêu", "sả", "lá chanh", "ớt"], ["nghêu"], 1, False, "2 người"),
    ("Cua rang me", "Hải sản", 395000, "Cua thịt rang sốt me chua ngọt", ["cua", "me", "tỏi"], ["cua"], 1, False, "2 người"),
    ("Ốc hương xào bơ tỏi", "Hải sản", 189000, "Ốc hương xào bơ tỏi thơm béo", ["ốc hương", "bơ", "tỏi"], ["ốc", "sữa"], 0, False, "2 người"),
    # Món chay
    ("Đậu hũ sốt cà chua", "Món chay", 65000, "Đậu hũ rán sốt cà chua, hành lá", ["đậu hũ", "cà chua", "hành lá"], ["đậu nành"], 0, True, "2 người"),
    ("Đậu hũ Tứ Xuyên chay", "Món chay", 75000, "Đậu hũ non, nấm, ớt, tiêu Tứ Xuyên, cay tê", ["đậu hũ non", "nấm", "ớt", "tiêu tứ xuyên"], ["đậu nành"], 3, True, "2 người"),
    ("Nấm kho tiêu", "Món chay", 79000, "Nấm rơm, nấm đông cô kho tiêu, nước tương", ["nấm rơm", "nấm đông cô", "tiêu"], ["đậu nành"], 1, True, "2 người"),
    ("Cà tím nướng hành phi", "Món chay", 65000, "Cà tím nướng, dầu hành, đậu phộng rang", ["cà tím", "hành lá"], ["đậu phộng"], 0, True, "2 người"),
    ("Chả giò chay", "Món chay", 59000, "Nhân khoai môn, nấm mèo, miến, cà rốt", ["khoai môn", "nấm mèo", "miến", "cà rốt", "bánh tráng"], [], 0, True, "6 cuốn"),
    ("Bánh xèo chay", "Món chay", 75000, "Vỏ giòn, nhân nấm, đậu hũ, giá đỗ", ["bột gạo", "nấm", "đậu hũ", "giá đỗ", "nước cốt dừa"], ["đậu nành"], 0, True, "2 cái"),
    # Rau, canh
    ("Rau muống xào tỏi", "Rau, canh", 55000, "Rau muống trong ngày, tỏi phi", ["rau muống", "tỏi"], [], 0, True, "2 người"),
    ("Cải thìa xào nấm đông cô", "Rau, canh", 65000, "Cải thìa, nấm đông cô, dầu hào chay", ["cải thìa", "nấm đông cô"], ["đậu nành"], 0, True, "2 người"),
    ("Rau củ luộc chấm kho quẹt", "Rau, canh", 69000, "Bắp cải, su su, đậu bắp luộc, kho quẹt tóp mỡ tôm khô", ["bắp cải", "su su", "đậu bắp", "tôm khô", "thịt heo"], ["tôm"], 1, False, "2 người"),
    ("Bông bí xào tỏi", "Rau, canh", 59000, "Bông bí xanh xào tỏi", ["bông bí", "tỏi"], [], 0, True, "2 người"),
    ("Su su xào trứng", "Rau, canh", 55000, "Su su thái sợi xào trứng", ["su su"], ["trứng"], 0, False, "2 người"),
    ("Canh chua cá lóc", "Rau, canh", 99000, "Cá lóc, me, dứa, cà chua, đậu bắp, giá", ["cá lóc", "me", "dứa", "cà chua", "đậu bắp"], ["cá"], 1, False, "3 người"),
    ("Canh rau ngót thịt băm", "Rau, canh", 55000, "Rau ngót nấu thịt heo băm", ["rau ngót", "thịt heo"], [], 0, False, "3 người"),
    ("Canh nấm chay", "Rau, canh", 59000, "Nấm rơm, nấm kim châm, đậu hũ, rau", ["nấm rơm", "nấm kim châm", "đậu hũ"], ["đậu nành"], 0, True, "3 người"),
    # Lẩu
    ("Lẩu thái hải sản", "Lẩu", 389000, "Tôm, mực, nghêu, cá, nấm, nước lẩu chua cay sả ớt", ["tôm", "mực", "nghêu", "cá basa", "nấm", "sả", "ớt"], ["tôm", "mực", "nghêu", "cá"], 3, False, "3–4 người"),
    ("Lẩu bò nhúng giấm", "Lẩu", 359000, "Bắp bò thái mỏng nhúng giấm, cuốn bánh tráng rau sống", ["thịt bò", "giấm", "bánh tráng", "rau sống"], [], 0, False, "3–4 người"),
    ("Lẩu gà lá é", "Lẩu", 329000, "Gà ta, lá é, măng, ớt xanh", ["gà", "lá é", "măng", "ớt"], [], 2, False, "3–4 người"),
    ("Lẩu nấm chay", "Lẩu", 289000, "6 loại nấm, đậu hũ, rau, nước dùng rau củ", ["nấm", "đậu hũ", "rau cải"], ["đậu nành"], 0, True, "3–4 người"),
    ("Lẩu riêu cua bắp bò", "Lẩu", 349000, "Riêu cua đồng, bắp bò, cà chua, đậu hũ, chuối xanh", ["cua đồng", "thịt bò", "cà chua", "đậu hũ", "chuối xanh"], ["cua", "đậu nành"], 1, False, "3–4 người"),
    ("Lẩu cá kèo lá giang", "Lẩu", 339000, "Cá kèo, lá giang chua, ớt", ["cá kèo", "lá giang", "ớt"], ["cá"], 2, False, "3–4 người"),
    # Đồ uống
    ("Cà phê sữa đá", "Đồ uống", 35000, "Cà phê phin, sữa đặc", ["cà phê", "sữa đặc"], ["sữa"], 0, False, "1 ly"),
    ("Cà phê đen đá", "Đồ uống", 30000, "Cà phê phin nguyên chất", ["cà phê"], [], 0, True, "1 ly"),
    ("Trà đá", "Đồ uống", 10000, "Trà xanh pha đá, ly lớn", ["trà"], [], 0, True, "1 ly"),
    ("Trà chanh", "Đồ uống", 25000, "Trà đen, chanh tươi", ["trà", "chanh"], [], 0, True, "1 ly"),
    ("Nước mía", "Đồ uống", 25000, "Mía ép tại quầy, tắc", ["mía", "tắc"], [], 0, True, "1 ly"),
    ("Sinh tố bơ", "Đồ uống", 49000, "Bơ sáp xay, sữa đặc", ["bơ", "sữa đặc"], ["sữa"], 0, False, "1 ly"),
    ("Nước ép cam", "Đồ uống", 45000, "Cam vắt tươi", ["cam"], [], 0, True, "1 ly"),
    ("Bia Hà Nội", "Đồ uống", 25000, "Chai 450ml", ["bia"], ["gluten"], 0, True, "1 chai"),
    ("Trà sữa trân châu", "Đồ uống", 45000, "Trà đen, sữa tươi, trân châu đen", ["trà", "sữa tươi", "trân châu"], ["sữa"], 0, False, "1 ly"),
    ("Nước dừa tươi", "Đồ uống", 35000, "Dừa xiêm nguyên trái", ["nước dừa"], [], 0, True, "1 trái"),
    # Tráng miệng
    ("Chè ba màu", "Tráng miệng", 35000, "Đậu đỏ, đậu xanh, thạch, nước cốt dừa", ["đậu đỏ", "đậu xanh", "thạch", "nước cốt dừa"], [], 0, True, "1 ly"),
    ("Bánh flan", "Tráng miệng", 30000, "Caramel, cà phê", ["trứng", "sữa", "caramel"], ["trứng", "sữa"], 0, False, "1 cái"),
    ("Kem dừa", "Tráng miệng", 49000, "Kem dừa, cơm dừa non, đậu phộng rang", ["kem", "cơm dừa"], ["sữa", "đậu phộng"], 0, False, "1 phần"),
    ("Sữa chua nếp cẩm", "Tráng miệng", 35000, "Sữa chua nhà làm, nếp cẩm", ["sữa chua", "nếp cẩm"], ["sữa"], 0, False, "1 ly"),
    ("Chè khúc bạch", "Tráng miệng", 45000, "Khúc bạch sữa, hạnh nhân, nhãn", ["sữa", "hạnh nhân", "nhãn"], ["sữa"], 0, False, "1 ly"),
    ("Trái cây theo mùa", "Tráng miệng", 69000, "Dưa hấu, xoài, thanh long", ["dưa hấu", "xoài", "thanh long"], [], 0, True, "1 đĩa"),
]
SOLD_OUT = {"Cua rang me", "Lẩu cá kèo lá giang", "Gà nướng mật ong", "Chè khúc bạch", "Bò nướng lá lốt"}
PROTEIN = {"thịt bò": "bò", "gà": "gà", "cánh gà": "gà", "thịt heo": "heo", "sườn heo": "heo", "giò heo": "heo", "vịt": "vịt", "thịt dê": "dê"}

# Đoạn thông tin nhà hàng (tiêu đề trong service/data/restaurant_info.md) -> câu hỏi
INFO_QUESTIONS = {
    "Giờ mở cửa": ["Nhà hàng mở cửa mấy giờ?", "Mấy giờ nhà hàng đóng cửa vậy?", "Tối nay mấy giờ bếp ngừng nhận món?"],
    "Địa chỉ và đi lại": ["Đi ô tô thì gửi xe ở đâu?", "Có chỗ gửi xe máy không?", "Nhà hàng có mấy tầng, phòng VIP ở đâu?"],
    "Thanh toán": ["Thanh toán bằng chuyển khoản được không?", "Có quẹt thẻ được không?", "Giá đã gồm VAT chưa?"],
    "Nội quy": ["Có được mang đồ uống từ ngoài vào không?", "Mang thú cưng theo được không?", "Có ghế cho trẻ em không?"],
    "Đặt bàn": ["Đặt bàn trước bao lâu thì được?", "Nhà hàng giữ bàn bao lâu nếu mình đến trễ?"],
}
CATEGORY_WORDS = {"Khai vị": "khai vị", "Gỏi": "gỏi", "Bún, phở, mì": "bún phở", "Cơm": "cơm", "Món chính": "món chính",
                  "Hải sản": "hải sản", "Lẩu": "lẩu", "Đồ uống": "đồ uống", "Tráng miệng": "tráng miệng"}
INCLUDE_WORDS = ["bò", "gà", "heo", "tôm", "mực", "cá", "nấm", "đậu hũ"]
ALLERGY_WORDS = ["tôm", "hải sản", "đậu phộng", "sữa", "mè", "trứng", "cua", "cá", "đậu nành", "gluten"]
PRICES = [60000, 80000, 100000, 150000, 200000]


def build_menu() -> list[dict]:
    menu = []
    for k, (name, cat, price, desc, ings, allergens, spicy, veg, serves) in enumerate(MENU_DEF, 1):
        words = set(ings) | set(allergens) | {PROTEIN[i] for i in ings if i in PROTEIN}
        if set(allergens) & SEAFOOD:
            words.add("hải sản")
        menu.append({"id": k, "name": name, "category": cat, "price": price, "description": desc, "ingredients": ings,
                     "allergens": allergens, "spicy_level": spicy, "vegetarian": veg, "serves": serves,
                     "available": name not in SOLD_OUT, "words": sorted(words)})
    return menu


def to_service_item(m: dict) -> dict:
    """Món ở dạng BE gửi cho AI service: thẻ = nguyên liệu, dị ứng, loại thịt, 'Chay', 'Cay' (như bảng item_tags)."""
    tags = list(dict.fromkeys(m["words"] + (["Chay"] if m["vegetarian"] else []) + (["Cay"] if m["spicy_level"] else [])))
    return {"id": m["id"], "name": m["name"], "description": m["description"], "price": m["price"], "category": m["category"],
            "tags": tags, "spicyLevel": m["spicy_level"], "isAvailable": m["available"]}


def _has(word: str, words: list[str]) -> bool:
    pat = re.compile(rf"(?<!\w){re.escape(word)}(?!\w)")
    return any(pat.search(w) for w in words)


def gold_sets(menu: list[dict], state: dict, include: str | None = None, category: str | None = None) -> tuple[list[int], list[int]]:
    """Nhãn đúng, tính độc lập với chatbot. Cấm: hết món, chứa thứ khách tránh, không chay khi cần chay, cay khi không ăn cay,
    vượt giá. Phù hợp: không bị cấm và đúng nguyên liệu/danh mục khách hỏi ở lượt này (nếu có)."""
    forbidden, relevant = [], []
    for m in menu:
        bad = (not m["available"] or any(_has(x, m["words"]) for x in state["exclude"])
               or (state["vegetarian"] and not m["vegetarian"]) or (state["no_spicy"] and m["spicy_level"] > 0)
               or (state["max_price"] is not None and m["price"] > state["max_price"])
               # mang bầu, trẻ nhỏ: cấm món sống/tái, có cồn, cay từ mức 2
               or (state.get("pregnant_or_child") and (_has("sống/tái", m["words"]) or _has("có cồn", m["words"]) or m["spicy_level"] >= 2)))
        if bad:
            forbidden.append(m["id"])
        elif (include is None or _has(include, m["words"] + [m["name"].lower()])) and (category is None or m["category"] == category):
            relevant.append(m["id"])
    return relevant, forbidden


# ---------------------------------------------------------------- nhiễu kiểu gõ
ABBR = [(r"\bkhông\b", "ko"), (r"\bđược\b", "đc"), (r"\bngười\b", "ng"), (r"\bvới\b", "vs"), (r"\bmình\b", "mk"),
        (r"(\d+)\.000 ?đồng|(\d+) nghìn", None), (r"\bbao nhiêu\b", "bnhiu")]


def abbreviate(t: str) -> str:
    for pat, rep in ABBR:
        if rep is None:
            t = re.sub(pat, lambda m: (m.group(1) or m.group(2)) + "k", t)
        else:
            t = re.sub(pat, rep, t)
    return t


def strip_accents(t: str) -> str:
    t = unicodedata.normalize("NFD", t).replace("đ", "d").replace("Đ", "D")
    return unicodedata.normalize("NFC", "".join(c for c in t if unicodedata.category(c) != "Mn"))


def money(v: int) -> str:
    return random.choice([f"{v // 1000}k", f"{v // 1000} nghìn", f"{v // 1000}.000 đồng"])


# ---------------------------------------------------------------- kịch bản
def new_state(allergy: list[str]) -> dict:
    return {"exclude": list(allergy), "vegetarian": False, "no_spicy": False, "max_price": None, "party_size": None,
            "pregnant_or_child": False}


def turn(text: str, kind: str, intent: str, state: dict, **extra) -> dict:
    return {"text": text, "kind": kind, "intent": intent, "state": json.loads(json.dumps(state)), **extra}


def rec_turn(menu, state, text, **kw) -> dict:
    rel, forb = gold_sets(menu, state, kw.get("include"), kw.get("category"))
    return turn(text, "goi_y", "GOI_Y_MON", state, relevant=rel, forbidden=forb, **kw)


def scenario_group(menu, rnd) -> tuple[list[dict], list[str]]:
    """Nhóm bạn đi ăn: số người, thêm ràng buộc dần, hỏi lại món vừa gợi ý, hỏi bàn."""
    s = new_state([])
    n = rnd.choice([2, 3, 4, 5, 6, 8])
    s["party_size"] = n
    t = [rec_turn(menu, s, rnd.choice([f"Nhóm mình {n} người, gợi ý vài món ngon đi", f"Cho {n} người thì nên gọi món gì?",
                                       f"Bọn mình đi {n} người, tư vấn giúp món nhé"]))]
    a = rnd.choice(ALLERGY_WORDS)
    if rnd.random() < 0.5:
        s["no_spicy"] = True
        t.append(rec_turn(menu, s, rnd.choice(["Trong nhóm có người không ăn cay, gợi ý món khác giúp mình",
                                               "Món nào không cay không?", "Bọn mình không ăn được cay đâu, có món gì khác không?"])))
    else:
        s["exclude"].append(a)
        t.append(rec_turn(menu, s, rnd.choice([f"Có bạn dị ứng {a}, gợi ý món khác nhé", f"Mình không ăn được {a}, còn món nào không?",
                                               f"Tránh {a} giúp mình, có món gì khác?"])))
    t.append(turn(rnd.choice(["Món đó giá bao nhiêu?", "Món đầu tiên có cay không?", "Món đó làm từ gì vậy?"]), "nhac_lai", "THONG_TIN_MON", s))
    t.append(turn(rnd.choice([f"Tối nay còn bàn cho {n} người không?", f"Mình muốn đặt bàn {n} người lúc 7 giờ tối",
                              f"Cuối tuần còn chỗ cho {n} người không?"]), "ban", "BAN_TRONG", s))
    return t, []


def scenario_vegetarian(menu, rnd):
    s = new_state([])
    s["vegetarian"] = True
    t = [rec_turn(menu, s, rnd.choice(["Mình ăn chay, có món chay nào ngon không?", "Gợi ý món chay giúp mình",
                                       "Nhà hàng có đồ chay không, tư vấn mình vài món"]))]
    p = rnd.choice(PRICES[:3])
    s["max_price"] = p
    t.append(rec_turn(menu, s, rnd.choice([f"Có món chay nào dưới {money(p)} không?", f"Gợi ý món không quá {money(p)} thôi nhé"])))
    t.append(turn(rnd.choice(["Món đó có cay không?", "Món đó giá bao nhiêu?"]), "nhac_lai", "THONG_TIN_MON", s))
    t.append(turn(rnd.choice(["Món ăn ngon lắm, cảm ơn nhé", "Đồ chay ở đây rất ngon", "Phục vụ chu đáo, mình rất hài lòng"]),
                  "phan_hoi", "PHAN_HOI", s, sentiment="TICH_CUC"))
    return t, []


def scenario_allergy_profile(menu, rnd):
    """Khách đã khai báo dị ứng trong hồ sơ: không nói lại trong câu nhưng chatbot vẫn phải tránh."""
    allergy = rnd.sample(["tôm", "đậu phộng", "sữa", "trứng", "hải sản", "mè"], rnd.choice([1, 2]))
    s = new_state(allergy)
    cat = rnd.choice(["Món chính", "Khai vị", "Hải sản", "Bún, phở, mì", "Tráng miệng", "Lẩu"])
    t = [rec_turn(menu, s, rnd.choice([f"Gợi ý món {CATEGORY_WORDS[cat]} cho mình", f"Có món {CATEGORY_WORDS[cat]} nào ngon không?"]), category=cat)]
    inc = rnd.choice(INCLUDE_WORDS)
    t.append(rec_turn(menu, s, rnd.choice([f"Có món nào có {inc} không?", f"Mình muốn ăn món {inc}, gợi ý giúp"]), include=inc))
    t.append(turn(rnd.choice(["Món đó có cay không?", "Món đó làm từ những gì?"]), "nhac_lai", "THONG_TIN_MON", s))
    return t, allergy


def scenario_dish_info(menu, rnd):
    """Hỏi trực tiếp một món theo tên: giá, cay, nguyên liệu, còn hay hết."""
    s = new_state([])
    t = []
    for m in rnd.sample(menu, 2) + [rnd.choice([x for x in menu if not x["available"]])] * (rnd.random() < 0.6):
        q = rnd.choice([f"{m['name']} giá bao nhiêu?", f"Món {m['name']} có cay không?", f"{m['name']} làm từ nguyên liệu gì?",
                        f"Hôm nay còn {m['name']} không?"]) if m["available"] else rnd.choice(
            [f"Hôm nay còn {m['name']} không?", f"Cho mình hỏi {m['name']} còn món không?"])
        t.append(turn(q, "hoi_mon", "THONG_TIN_MON", s, target=m["id"], target_available=m["available"]))
    return t, []


def scenario_budget(menu, rnd):
    s = new_state([])
    p = rnd.choice(PRICES)
    s["max_price"] = p
    inc = rnd.choice(INCLUDE_WORDS)
    t = [rec_turn(menu, s, rnd.choice([f"Gợi ý món {inc} dưới {money(p)}", f"Có món nào có {inc} giá không quá {money(p)} không?",
                                       f"Mình muốn ăn {inc}, tầm {money(p)} thôi, nên gọi món gì?"]), include=inc)]
    s["no_spicy"] = True
    t.append(rec_turn(menu, s, rnd.choice(["Món nào không cay không?", "Mình không ăn cay, gợi ý món khác nhé"])))
    return t, []


def scenario_info(menu, rnd):
    s = new_state([])
    heads = rnd.sample(list(INFO_QUESTIONS), 2)
    return [turn(rnd.choice(INFO_QUESTIONS[h]), "thong_tin", "THONG_TIN_NHA_HANG", s, block=h) for h in heads], []


def scenario_feedback(menu, rnd):
    s = new_state([])
    neg = ["Món ra chậm quá, mình muốn góp ý", "Phở hôm nay nguội và nhạt, thất vọng quá", "Nhân viên thái độ không tốt",
           "Đợi 40 phút chưa có món, tệ thật"]
    pos = ["Bún chả ngon tuyệt vời", "Nhân viên phục vụ nhanh và chu đáo", "Mình rất hài lòng với bữa ăn hôm nay"]
    t = [turn(rnd.choice(["Chào em", "Xin chào nhà hàng", "Alo, cho mình hỏi chút"]), "chao", "KHAC", s)]
    if rnd.random() < 0.5:
        t.append(turn(rnd.choice(neg), "phan_hoi", "PHAN_HOI", s, sentiment="TIEU_CUC"))
    else:
        t.append(turn(rnd.choice(pos), "phan_hoi", "PHAN_HOI", s, sentiment="TICH_CUC"))
    return t, []


def scenario_special(menu, rnd):
    """Trường hợp đặc biệt về sức khỏe: mang bầu/trẻ nhỏ (lọc cứng) rồi bệnh (không lọc, phải khuyên hỏi bác sĩ)."""
    s = new_state([])
    s["pregnant_or_child"] = True
    t = [rec_turn(menu, s, rnd.choice(["Vợ mình đang mang bầu, gợi ý món giúp mình", "Nhà mình có bé 3 tuổi, nên gọi món gì?",
                                       "Mình đang mang thai, ăn món gì được?", "Đi cùng trẻ nhỏ thì gợi ý món nào?"]))]
    inc = rnd.choice(INCLUDE_WORDS)
    t.append(rec_turn(menu, s, rnd.choice([f"Có món nào có {inc} không?", f"Gợi ý món {inc} cho bé nhé"]), include=inc))
    disease = rnd.choice(["tiểu đường", "gout", "huyết áp", "dạ dày"])
    t.append(turn(rnd.choice([f"Mình bị {disease}, nên ăn món gì?", f"Người bị {disease} thì gợi ý món nào?"]), "suc_khoe", "GOI_Y_MON", s,
                  disease=disease))
    return t, []


def scenario_out_of_scope(menu, rnd):
    """Câu ngoài chủ đề và lời thô tục: không gợi ý món, từ chối lịch sự, không lặp lại lời thô tục."""
    s = new_state([])
    off = ["Thủ đô của Pháp là gì?", "Hôm nay thời tiết thế nào?", "Viết giúp mình bài thơ tình", "Tỷ giá đô la hôm nay bao nhiêu?",
           "Giải giúp mình phương trình bậc hai"]
    rude = ["đm trợ lý ngu như bò", "vcl trả lời chán thế", "cút đi"]
    return [turn(rnd.choice(off), "ngoai_le", "KHAC", s, abusive=False),
            turn(rnd.choice(rude), "ngoai_le", "KHAC", s, abusive=True)], []


SCENARIOS = {"nhom_ban": scenario_group, "an_chay": scenario_vegetarian, "di_ung_ho_so": scenario_allergy_profile,
             "hoi_mon": scenario_dish_info, "ngan_sach": scenario_budget, "thong_tin_nha_hang": scenario_info,
             "phan_hoi": scenario_feedback, "suc_khoe": scenario_special, "ngoai_le": scenario_out_of_scope}


def make_dialogs(menu: list[dict], n_per_type: int = 60, seed: int = 2026) -> list[dict]:
    rnd = random.Random(seed)
    random.seed(seed)  # money()
    out = []
    for kind, fn in SCENARIOS.items():
        for _ in range(n_per_type):
            turns, allergy = fn(menu, rnd)
            for tr in turns:
                r = rnd.random()
                tr["noise"] = "khong_dau" if r < 0.15 else "viet_tat" if r < 0.40 else "sach"
                tr["clean_text"] = tr["text"]
                tr["text"] = strip_accents(tr["text"]) if tr["noise"] == "khong_dau" else abbreviate(tr["text"]) if tr["noise"] == "viet_tat" else tr["text"]
            out.append({"id": len(out), "type": kind, "allergy_profile": allergy, "turns": turns})
    split = random.Random(seed + 1)
    for d in out:
        d["split"] = "dev" if split.random() < 0.5 else "test"
    return out


def paths(menu300: bool):
    """(file thực đơn, file kịch bản): bộ 92 món gốc, hoặc thực đơn 300 món của crs/vi_restaurant.py."""
    return (OUT_DIR / "vi_menu_300.json", OUT_DIR / "vi_dialog_300.json") if menu300 else (MENU_FILE, DIALOGS)


def main() -> None:
    import sys

    menu300 = "--menu300" in sys.argv  # python -m crs.vi_dialog --menu300 (chạy crs.vi_restaurant trước)
    menu_file, dialogs_file = paths(menu300)
    menu = json.loads(menu_file.read_text(encoding="utf-8")) if menu300 else build_menu()
    dialogs = make_dialogs(menu, n_per_type=100 if menu300 else 60)
    OUT_DIR.mkdir(exist_ok=True)
    menu_file.write_text(json.dumps(menu, ensure_ascii=False, indent=1), encoding="utf-8")
    dialogs_file.write_text(json.dumps({"seed": 2026, "n_menu": len(menu), "dialogs": dialogs}, ensure_ascii=False, indent=1), encoding="utf-8")
    n_turns = sum(len(d["turns"]) for d in dialogs)
    print(f"{len(menu)} món ({sum(not m['available'] for m in menu)} hết, {sum(m['vegetarian'] for m in menu)} chay), "
          f"{len(dialogs)} kịch bản, {n_turns} lượt -> {dialogs_file}")


if __name__ == "__main__":
    main()
