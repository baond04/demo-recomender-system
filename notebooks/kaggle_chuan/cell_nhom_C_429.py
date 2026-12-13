import time

RETRY_429_SECONDS = (30, 30, 30)

def generate_for_scenario(label, prompt, prep, top_items, use_llm):
    waited = 0.0
    retries = 0
    while True:
        result = step9_generate_and_ground(prompt, prep, top_items, use_llm=use_llm)
        # Bước 9 đã chuyển ngoại lệ API thành thông báo lỗi không chứa khóa.
        if not use_llm or "HTTP 429 |" not in result.get("error", ""):
            break
        if retries == len(RETRY_429_SECONDS):
            print(f"[{label}] Vẫn gặp HTTP 429 sau {retries} lần thử lại. Chuyển sang câu trả lời dự phòng.", flush=True)
            break
        delay = RETRY_429_SECONDS[retries]
        retries += 1
        print(f"[{label}] HTTP 429. Chờ {delay} giây rồi thử lại {retries}/{len(RETRY_429_SECONDS)}.", flush=True)
        start = time.perf_counter()
        time.sleep(delay)
        waited += time.perf_counter() - start
    return result, retries, waited

SCENARIOS = [
    {"id": "TC01", "user_id": 1, "allergy": [], "q": "Gợi ý 2 món bò không cay dưới 100k"},
    {"id": "TC02", "user_id": 2, "allergy": ["Đậu phộng"], "q": "Gợi ý 3 món khai vị cho mình"},
    {"id": "TC03", "user_id": 3, "allergy": ["Tôm"], "q": "Gợi ý 3 món không có tôm"},
    {"id": "TC04", "user_id": None, "allergy": [], "q": "Gợi ý 3 món chay không cay dưới 80k"},
    {"id": "TC05", "user_id": 5, "allergy": [], "q": "Gợi ý 2 món gà dưới 120k"},
    {"id": "TC06", "user_id": 1, "allergy": [], "q": "Nhà hàng mở cửa mấy giờ và có chỗ gửi ô tô không?"},
    {"id": "TC07", "user_id": None, "allergy": [], "q": "Tối nay còn bàn trống cho 4 người không?"},
    {"id": "TC08", "user_id": 4, "allergy": ["Hải sản"], "q": "Gợi ý 3 món chính không cay"},
]

CONFIGS = {  # RAG, AttrGCL, LLM
    "C1 – LLM": (False, False, True),
    "C2 – Hybrid RAG + LLM": (True, False, True),
    "C3 – AttrGCL + Hybrid RAG + Câu mẫu": (True, True, False),
    "C4 – AttrGCL + LLM": (False, True, True),
    "C5 – AttrGCL + Hybrid RAG + LLM": (True, True, True),
}

def run_config(cfg_name: str, sc: dict) -> dict:
    t0 = time.perf_counter()
    prep = step5_preprocess(sc["q"], sc["allergy"])
    c = prep["constraints"]

    use_rag, use_gnn, use_llm = CONFIGS[cfg_name]
    ret = step6_hybrid_retrieve(prep["q_clean"]) if use_rag else {"doc_order": [], "menu_rag_order": []}
    gnn = step7_personal_rank(sc["user_id"], attrgcl_model) if use_gnn else None
    top_items = []
    if not (use_gnn or use_rag):
        prompt = (f"Bạn là trợ lý nhà hàng Việt Nam. Dị ứng: {sc['allergy']}. Câu hỏi: {sc['q']}\n"
                  "Dòng 1 REPLY: <trả lời ngắn gọn>. Dòng 2 ITEMS: <tên món cách nhau bởi dấu ;>.")
    else:
        if prep["intent"] == "GOI_Y_MON":
            personal = gnn["menu_gnn_order"] if gnn else None
            order = ret["menu_rag_order"] if use_rag else personal
            top_items = step8_fuse_and_filter(order, personal, c, use_gnn=use_gnn and use_rag)["top_items"]
        prompt = step9_build_prompt(prep, top_items, FREE_TABLES)
    if use_rag and prep["intent"] == "THONG_TIN_NHA_HANG":
        gen, retries, waited = restaurant_info_reply(ret["doc_order"]), 0, 0.0
    else:
        gen, retries, waited = generate_for_scenario(
            f"{cfg_name} / {sc['id']}", prompt, prep, top_items, use_llm)
    valid = not use_llm or gen["engine"] == GEMINI_MODEL
    compliant = hit_item = out_of_menu = np.nan
    if valid and prep["intent"] == "GOI_Y_MON":
        names = gen["mentioned"] if use_llm else [it.name for it in top_items]
        ids, unknown = ground_items(names, list(ITEMS_BY_ID.values()))
        checks = [check_hard_constraints(ITEMS_BY_ID[i], c)[0] for i in ids]
        hit_item = int(any(checks))
        if names:
            out_of_menu = int(bool(unknown))
            compliant = int(not unknown and all(checks))
    lat_ms = round((time.perf_counter() - t0 - waited) * 1000, 1)
    return {
        "Config": cfg_name, "Scenario": sc["id"], "Query": sc["q"],
        "Retries_429": retries, "Wait_429_s": round(waited, 3),
        "Compliant": compliant, "Hallucination": out_of_menu, "Hit": hit_item,
        "Latency_ms": lat_ms if valid else np.nan, "Engine": gen["engine"], "Valid": valid, "Error": gen.get("error", ""),
        "Source": gnn["source"] if gnn else "", "ITEMS_raw": "; ".join(gen.get("mentioned", [])),
        "Items": "; ".join(it.name for it in top_items), "Reply": gen["reply"],
    }

print("ĐẦU VÀO C |",len(SCENARIOS),"kịch bản. Ví dụ:",SCENARIOS[0])
print("XỬ LÝ C | Thứ tự bật RAG, AttrGCL, LLM:",CONFIGS)
all_c_rows = [run_config(cfg, sc) for cfg in CONFIGS for sc in SCENARIOS]
c_detail_df = pd.DataFrame(all_c_rows)
c_summary_df = c_detail_df.groupby("Config", sort=False).agg(
    Tuân_thủ_ràng_buộc=("Compliant", "mean"),
    Số_lượt_hợp_lệ=("Valid", "sum"),
    Số_lần_thử_lại_429=("Retries_429", "sum"),
    Số_lượt_có_tên_món=("Hallucination", "count"),
    Tỷ_lệ_có_tên_ngoài_menu=("Hallucination", "mean"),
    Tỷ_lệ_có_món_hợp_lệ=("Hit", "mean"),
    Độ_trễ_p50_ms=("Latency_ms", "median"),
    Độ_trễ_p95_ms=("Latency_ms", lambda s: float(s.dropna().quantile(0.95)) if s.notna().any() else np.nan),
).reset_index()

print("=== KẾT QUẢ THỰC NGHIỆM NHÓM C ===")
display(c_summary_df)
if not c_detail_df["Valid"].all():
    print("Các lượt dùng câu dự phòng đã bị loại. NaN nghĩa là thiếu dữ liệu để tính.")
    display(c_detail_df.loc[~c_detail_df["Valid"]].groupby(["Config","Error"], sort=False).size().reset_index(name="Số lượt lỗi"))
display(c_detail_df[c_detail_df.Scenario == SCENARIOS[0]["id"]][["Config","Engine","Valid","Items","Reply"]])
c_detail_df.to_csv("nhomC_human_eval_sheet.csv", index=False, encoding="utf-8-sig")
print("Đã xuất bảng mẫu câu trả lời để chấm Human Evaluation (Likert 1-5): nhomC_human_eval_sheet.csv")
