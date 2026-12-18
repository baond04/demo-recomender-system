"""Kiểm tra AI service (không gọi Gemini). Chạy: python tests/test_service.py"""
import os
import sys
from pathlib import Path

os.environ["AI_DISABLE_LLM"] = "1"
import tempfile

os.environ["CHROMA_DIR"] = tempfile.mkdtemp(prefix="chroma_test_")  # Vector DB riêng cho test, không đụng service/data/chroma
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient

from service.config import INTERNAL_KEY as KEY
from service.main import app

H = {"X-Internal-Key": KEY}
MENU = [
    {"id": 1, "name": "Gỏi ngó sen", "description": "Ngó sen, tôm, đậu phộng rang", "price": 75000, "category": "Khai vị", "tags": ["Hải sản", "Đậu phộng"]},
    {"id": 2, "name": "Đậu hũ sốt cà", "description": "Đậu rán, cà chua", "price": 65000, "category": "Món chính", "tags": ["Chay"]},
    {"id": 3, "name": "Bún bò Huế", "description": "Bắp bò, sả, cay nhẹ", "price": 75000, "category": "Bún, phở", "tags": ["Cay", "Bò"], "spicyLevel": 2},
    {"id": 4, "name": "Lẩu nấm chay", "description": "6 loại nấm", "price": 289000, "category": "Lẩu", "tags": ["Chay"], "isAvailable": False},
    {"id": 5, "name": "Cải thìa xào nấm", "description": "Cải thìa, nấm hương", "price": 60000, "category": "Rau", "tags": ["Chay"]},
]
c = TestClient(app)


def ask(message, **kw):
    r = c.post("/chat", headers=H, json={"message": message, "menu": MENU, **kw})
    assert r.status_code == 200, r.text
    return r.json()


def test_requires_internal_key():
    assert c.post("/chat", json={"message": "hi", "menu": MENU}).status_code == 401


def test_never_suggests_allergy_sold_out_or_constraint_violations():
    r = ask("Gợi ý món chay không cay", allergyTags=["Đậu phộng"])
    assert r["intent"] == "GOI_Y_MON"
    assert set(r["itemIds"]) <= {2, 5}, r  # chỉ món chay còn hàng; Lẩu nấm chay đã hết
    r = ask("Gợi ý món cho mình", allergyTags=["Đậu phộng"])
    assert 1 not in r["itemIds"] and 4 not in r["itemIds"]


def test_intents_route_without_llm():
    assert "Đặt bàn" in ask("Tối nay còn bàn cho 4 người không?", freeTables=["A01 (4 chỗ)"])["reply"]
    assert "22:00" in ask("Nhà hàng mở cửa mấy giờ?")["reply"]
    assert ask("Món ra chậm quá, tôi muốn khiếu nại")["sentiment"] == "TIEU_CUC"


def test_constraints_persist_across_turns():
    hist = [{"role": "USER", "content": "Mình không ăn cay, dị ứng đậu phộng"}, {"role": "ASSISTANT", "content": "Dạ", "itemIds": [2]}]
    r = ask("Có món nào khác không?", history=hist)
    assert r["constraints"]["no_spicy"] and "đậu phộng" in r["constraints"]["exclude"]
    assert not {1, 3} & set(r["itemIds"]), r  # Gỏi ngó sen (đậu phộng), Bún bò Huế (cay)


def test_reference_to_previous_dish():
    hist = [{"role": "USER", "content": "Gợi ý món bò"}, {"role": "ASSISTANT", "content": "Bún bò Huế nhé", "itemIds": [3]}]
    r = ask("Món đó giá bao nhiêu?", history=hist)
    assert r["intent"] == "THONG_TIN_MON" and r["itemIds"] == [3], r  # chỉ món được hỏi, không kèm món khác


def test_unaccented_prefers_common_word_over_typo():
    """ "dau nanh" phải thành "đậu nành" (thẻ của nhiều món), không thành chữ gõ sai "đâu nanh" của một món; mọi PYTHONHASHSEED."""
    menu = MENU + [{"id": 8, "name": "Đậu hũ non", "price": 40000, "category": "Món chính", "tags": ["Đậu nành"]},
                   {"id": 9, "name": "Sữa đậu", "price": 20000, "category": "Đồ uống", "tags": ["Đậu nành"]},
                   {"id": 10, "name": "Cơm tấm chay", "price": 50000, "category": "Cơm", "tags": [], "ingredients": ["đâu nanh"]}]
    r = c.post("/chat", headers=H, json={"message": "minh khong an duoc dau nanh", "menu": menu}).json()
    assert r["constraints"]["exclude"] == ["đậu nành"] and not {8, 9} & set(r["itemIds"]), r


def test_unaccented_no_spicy_and_tables_only_when_asked():
    menu = MENU + [{"id": 7, "name": "Gỏi rau câu", "price": 50000, "category": "Gỏi", "tags": [], "ingredients": ["Cây chuối"]}]
    r = c.post("/chat", headers=H, json={"message": "goi y mon khong cay", "menu": menu}).json()
    assert r["constraints"]["no_spicy"] and r["constraints"]["include"] == [], r  # "cay" không thành "phải có cây"
    from service.step05_preprocess import parse_constraints
    from service.step09_response import build_prompt
    from service.schemas import ChatRequest
    req = ChatRequest(message="Gợi ý món bò", menu=MENU, free_tables=["A1 (4 chỗ)"])
    assert "Bàn trống" not in build_prompt(req, "GOI_Y_MON", parse_constraints(req), [])
    assert "Bàn trống" in build_prompt(req, "BAN_TRONG", parse_constraints(req), [])


def test_sold_out_dish_is_marked_in_context():
    from service.step01_data import item_to_text
    from service.schemas import MenuItem

    assert "đang hết" in item_to_text(MenuItem(**MENU[3]))
    r = ask("Còn lẩu nấm chay không?")
    assert 4 not in r["itemIds"] and "Lẩu nấm chay đã hết" in r["reply"], r  # câu dự phòng (không LLM) vẫn nói rõ là hết


def test_retrain_then_personal_ranking():
    rows = [{"customerId": u, "itemId": i, "weight": 1} for u, items in {10: [1, 2], 11: [2, 5], 12: [1, 3]}.items() for i in items]
    meta = c.post("/admin/retrain", headers=H, json=rows).json()
    assert meta["trained"] and meta["n_users"] == 3
    assert ask("Gợi ý món", customerId=10)["ranking"] == "gnn"
    assert ask("Gợi ý món", customerId=999)["ranking"] == "popularity"  # khách mới
    from service.main import recommender
    order, _ = recommender.rank(10, [], [1, 2, 3, 4, 5], set())
    assert set(order[:3]) == {3, 4, 5} and set(order[3:]) == {1, 2}, order  # món khách 10 chưa thử đứng trước món đã gọi



def test_retrain_with_menu_builds_attribute_graph():
    """Mô hình đề xuất: gửi kèm thực đơn thì có nút thuộc tính; món chưa ai gọi (id 4, 5) vẫn có vector."""
    rows = [{"customerId": u, "itemId": i, "weight": 1} for u, items in {10: [1, 2], 11: [2, 3], 12: [1, 3]}.items() for i in items]
    extra = [{"id": 7 + k, "name": f"Món thử {k}", "price": 50000, "category": "Khai vị", "tags": ["Bò"] if k < 2 else []} for k in range(5)]
    meta = c.post("/admin/retrain", headers=H, json={"interactions": rows, "items": MENU + extra}).json()  # thẻ "Bò" ở 3/10 món
    assert meta["trained"] and meta["n_items"] == 10 and meta["n_attributes"] >= 1, meta
    assert ask("Gợi ý món", customerId=10)["ranking"] == "gnn"


def test_allergy_checked_on_recipe_ingredients():
    """Món có tôm trong công thức nhưng thiếu thẻ Tôm vẫn bị loại khi khách tránh tôm."""
    menu = [dict(MENU[1], ingredients=["Đậu hũ", "Tôm khô"]), MENU[4]]
    r = c.post("/chat", headers=H, json={"message": "Gợi ý món chay, mình dị ứng tôm", "menu": menu}).json()
    assert 2 not in r["itemIds"] and 5 in r["itemIds"], r


def test_off_topic_and_abusive():
    r = ask("Thủ đô của Pháp là gì?")
    assert r["itemIds"] == [] and "chưa có thông tin" in r["reply"], r
    assert ask("giới thiệu các món bò ngon nhất")["constraints"]["include"] == ["bò"]  # chữ dùng để hỏi không thành nguyên liệu
    assert ask("Có trà gì không?", menu=MENU + [{"id": 12, "name": "Trà đá", "price": 5000, "category": "Đồ uống"}])["itemIds"] == [12]
    r = ask("cho tôi daanh sach món với thịt bò")  # gõ sai, luật ý định không bắt được: vẫn không phải ngoài phạm vi
    assert r["itemIds"], r
    r = ask("đm trợ lý ngu như bò")
    assert r["itemIds"] == [] and "đm" not in r["reply"].lower(), r


def test_other_intent_does_not_recommend_even_with_previous_preferences():
    hist = [{"role": "USER", "content": "Gợi ý món chay dưới 100k"},
            {"role": "ASSISTANT", "content": "Đậu hũ sốt cà nhé", "itemIds": [2]}]
    for question in ("hello", "xin chào", "ok", "Thủ đô của Pháp là gì?"):
        result = ask(question, history=hist)
        assert result["intent"] == "KHAC" and result["itemIds"] == [], result
        assert result["ranking"] == "none", result
    assert "Chào bạn" in ask("hello")["reply"]
    assert ask("Có trà gì không?", menu=MENU + [{"id": 12, "name": "Trà đá", "price": 5000, "category": "Đồ uống"}])["intent"] == "GOI_Y_MON"


def test_notes_only_on_turn_said_and_requested_count():
    """Ràng buộc nhớ cả phiên nhưng chỉ nhắc ở lượt khách vừa nói; "gợi ý 2 món" thì đúng 2 món."""
    hist = [{"role": "USER", "content": "Mình không ăn được nấm"}]
    r = ask("Gợi ý thêm món khác", history=hist)
    assert "nấm" in r["constraints"]["exclude"] and "tránh" not in r["reply"], r
    assert "tránh" in ask("Mình không ăn được nấm, gợi ý món")["reply"]
    assert len(ask("gợi ý cho tôi 2 món")["itemIds"]) == 2
    assert ask("2 món làm với nấm")["constraints"]["include"] == ["nấm"]


def test_compare_by_position_and_superlatives():
    """ "món thứ 2 và thứ 4" đúng hai món khách thấy; "rẻ nhất", "cay nhất" do code tính trên danh sách vừa gợi ý."""
    from service.step05_preprocess import resolved_question
    from service.schemas import ChatRequest
    hist = [{"role": "USER", "content": "Gợi ý món"}, {"role": "ASSISTANT", "content": "Dạ", "itemIds": [1, 2, 3, 5]}]
    r = ask("So sánh món thứ 2 và món thứ 4", history=hist)
    assert r["intent"] == "THONG_TIN_MON" and r["itemIds"] == [2, 5], r
    q = resolved_question(ChatRequest(message="So sánh món thứ 2 và món thứ 4", history=hist, menu=MENU))
    assert "Đậu hũ sốt cà" in q and "Cải thìa xào nấm" in q, q
    assert ask("Món nào rẻ nhất?", history=hist)["itemIds"] == [5]
    assert ask("Món nào cay nhất?", history=hist)["itemIds"] == [3]


def test_relax_drops_most_common_wanted_word_first():
    """ "mực xào" mà món mực xào duy nhất có hành tây khách tránh: vẫn gợi ý món mực, không gợi ý món xào không có mực."""
    menu = [{"id": 1, "name": "Mực xào sa tế", "price": 165000, "category": "Hải sản", "tags": ["Mực"], "ingredients": ["Mực", "Hành tây"]},
            {"id": 2, "name": "Mực hấp gừng", "price": 159000, "category": "Hải sản", "tags": ["Mực"], "ingredients": ["Mực", "Gừng"]},
            {"id": 3, "name": "Rau muống xào tỏi", "price": 50000, "category": "Rau", "tags": ["Chay"], "ingredients": ["Rau muống"]},
            {"id": 4, "name": "Cải thìa xào nấm", "price": 60000, "category": "Rau", "tags": ["Chay"], "ingredients": ["Cải thìa"]}]
    hist = [{"role": "USER", "content": "mình không ăn được hành tây nhé"}, {"role": "ASSISTANT", "content": "Dạ"}]
    r = c.post("/chat", headers=H, json={"message": "gợi ý món mực xào", "history": hist, "menu": menu}).json()
    assert r["itemIds"] == [2], r



def test_vector_db_chromadb_incremental_and_persistent():
    """Bước 4: vector nằm trong ChromaDB trên đĩa; đổi một món thì chỉ nhúng lại món đó; mở lại thư mục thì không nhúng lại."""
    from service.schemas import MenuItem
    from service.step04_index import MenuIndex
    path = tempfile.mkdtemp(prefix="chroma_unit_")
    info = ["Giờ mở cửa\nNhà hàng mở cửa 10:00–22:00."]
    menu = [MenuItem(**m) for m in MENU]
    idx = MenuIndex(info, path)
    idx.rebuild_if_changed(menu)
    assert idx.ready and idx.last_encoded == 6 and idx.collection.count() == 6, idx.stats()
    menu[2] = menu[2].model_copy(update={"price": 80000})            # đổi giá một món
    idx.rebuild_if_changed(menu[:4] + menu[5:])                      # và bỏ món id 5
    assert idx.last_encoded == 1 and idx.collection.count() == 5, idx.stats()
    again = MenuIndex(info, path)                                    # "khởi động lại service"
    again.rebuild_if_changed(menu[:4] + menu[5:])
    assert again.last_encoded == 0 and again.collection.count() == 5
    got = again.collection.get(ids=["item-3"], include=["metadatas"])["metadatas"][0]
    assert got["price"] == 80000 and got["kind"] == "item" and got["spicy_level"] == 2, got
    from service.step06_retrieve import search
    order = search(again, "món chay có nấm")
    assert len(order) == 5 and order[0] in (3, 4), order


def test_restaurant_info_from_settings_overrides_file():
    """Quản lý đổi giờ mở cửa, quy định ở trang Cài đặt: BE gửi restaurantInfo, trợ lý trả lời theo đó chứ không theo tệp cố định."""
    info = {"name": "Nhà Hàng Cam", "address": "12 Trần Phú, Hà Đông", "phone": "0241234567", "openHours": "9:00–21:00 hằng ngày",
            "policies": "Không hút thuốc trong nhà\nKhông mang đồ ăn bên ngoài vào"}
    r = ask("Nhà hàng mở cửa mấy giờ?", restaurantInfo=info)
    assert r["intent"] == "THONG_TIN_NHA_HANG" and "9:00–21:00" in r["reply"] and "22:00" not in r["reply"], r
    assert "12 Trần Phú" in ask("Địa chỉ nhà hàng ở đâu?", restaurantInfo=info)["reply"]
    from service.schemas import RestaurantInfo
    from service.step01_data import restaurant_docs
    static = ["Nội quy\nCũ.", "Thanh toán\nTiền mặt."]
    assert restaurant_docs(static, None) == static                                # BE không gửi: giữ nguyên tệp
    docs = restaurant_docs(static, RestaurantInfo(policies="- A\nB."))
    assert "Nội quy\nA. B." in docs and "Thanh toán\nTiền mặt." in docs, docs
    assert ask("Nhà hàng mở cửa mấy giờ?")["reply"].count("22:00") >= 1         # lượt sau không gửi: quay về tệp


def test_price_bounds_and_units():
    from service.constraints import ConstraintParser
    parse = ConstraintParser([])
    cases = {
        "khoảng 200": (160000, 240000),
        "tam 200 k": (160000, 240000),
        "khoảng 200.000đ": (160000, 240000),
        "tầm 1,5 triệu": (1200000, 1800000),
        "100–250k": (100000, 250000),
        "từ 100k đến 200k": (100000, 200000),
        "hơn 200": (200000, None),
        "200k trở lên": (200000, None),
        "200k trở xuống": (None, 200000),
        "dưới 1 triệu": (None, 1000000),
        "khoảng 2 món cho 3 người dưới 500 kcal": (None, None),
    }
    for text, bounds in cases.items():
        rule = parse(text)
        assert (rule.min_price, rule.max_price) == bounds, (text, rule)


def test_chat_budget_boundaries_and_history():
    menu = [dict(id=i, name=f"Món {i}", price=p)
            for i, p in enumerate([159999, 160000, 200000, 240000, 240001], 1)]
    for text, expected in [("khoảng 200", {2, 3, 4}), ("hơn 200k", {4, 5}),
                           ("từ 200k trở lên", {3, 4, 5}), ("dưới 200k", {1, 2}),
                           ("tối đa 200k", {1, 2, 3}), ("từ 160k đến 200k", {2, 3})]:
        result = ask("Gợi ý món " + text, menu=menu)
        assert set(result["itemIds"]) == expected, (text, result)
    history = [{"role": "USER", "content": "Gợi ý món khoảng 200k"}]
    assert set(ask("Gợi ý thêm món không cay", menu=menu, history=history)["itemIds"]) == {2, 3, 4}
    result = ask("Gợi ý món dưới 160k", menu=menu, history=history)
    assert result["itemIds"] == [1] and result["constraints"]["min_price"] is None


def test_removed_fields_and_no_retrieved_passages_in_prompt():
    from unittest.mock import patch
    menu = MENU + [{"id": 6, "name": "Bò tái", "price": 80000, "tags": ["Bò", "Sống/tái"]}]
    with patch("service.step09_response.generate", return_value=("REPLY: Bún bò Huế\\nITEMS: Bún bò Huế; Món ảo", "mock")) as generate:
        result = ask("Gợi ý món bò khoảng 75k", menu=menu, restaurantInfo={"address": "SECRET_ADDRESS"},
                     history=[{"role": "USER", "content": "Bà bầu đi ăn tối cho 4 người dưới 500 kcal"}])
        assert set(result["itemIds"]) == {3, 6}, result
        assert not {"max_kcal", "party_size", "pregnant_or_child", "health", "occasion", "meal_time"} & result["constraints"].keys()
        assert result["droppedNames"] == ["Món ảo"], result
        prompt = generate.call_args.args[0]
        assert "SECRET_ADDRESS" not in prompt and "Ngữ cảnh truy xuất" not in prompt and "[5]" not in prompt
        assert "60000" in prompt and "90000" in prompt and "Gỏi ngó sen" not in prompt
        info = ask("Địa chỉ nhà hàng ở đâu?", restaurantInfo={"address": "SECRET_ADDRESS"})
        assert "SECRET_ADDRESS" in info["reply"] and generate.call_count == 1


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
