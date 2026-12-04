"""Đánh giá trợ lý trên kịch bản hội thoại nhà hàng tiếng Việt (crs/vi_dialog.py), qua đúng endpoint /chat của AI service.

Mỗi kịch bản chạy tuần tự; lịch sử (câu khách, câu trợ lý, món trợ lý đã nhắc) được gửi lại như BE gửi thật.
Mặc định tắt LLM: mọi độ đo về ý định, ràng buộc, món gợi ý đều quyết định TRƯỚC khi gọi LLM nên không phụ thuộc Gemini.
--llm N: chạy thêm N kịch bản test với Gemini để đo câu trả lời (nhắc món cấm, nhắc món ngoài thực đơn, báo đúng món hết).

Chạy: python -m crs.run_vi_dialog [--llm 60]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from collections import defaultdict

import numpy as np

from .data import RESULTS_DIR
from .vi_dialog import paths, to_service_item

REC_BRANCH = {"GOI_Y_MON", "THONG_TIN_MON", "KHAC"}  # các ý định đi qua nhánh gợi ý món (M7)
CORE_TYPES = {"nhom_ban", "an_chay", "di_ung_ho_so", "hoi_mon", "ngan_sach", "thong_tin_nha_hang", "phan_hoi"}
FREE_TABLES = ["A04 (4 chỗ)", "A09 (6 chỗ)", "B06 (8 chỗ)", "T02 (4 chỗ)"]


def bootstrap(v: list[float], seed: int = 0, n: int = 1000) -> list[float]:
    if not v:
        return [0.0, 0.0]
    a = np.asarray(v, dtype=float)
    m = a[np.random.default_rng(seed).integers(0, len(a), (n, len(a)))].mean(1)
    return [float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))]


def norm(t: str) -> str:
    return re.sub(r"\s+", " ", t.lower()).strip()


def check_constraints(gold: dict, got: dict) -> dict:
    ex = {norm(x) for x in got.get("exclude", [])}
    return {"exclude": all(any(norm(g) == e or norm(g) in e.split(", ") for e in ex) for g in gold["exclude"]),
            "vegetarian": bool(got.get("vegetarian")) == gold["vegetarian"], "no_spicy": bool(got.get("no_spicy")) == gold["no_spicy"],
            "max_price": got.get("max_price") == gold["max_price"], "party_size": got.get("party_size") == gold["party_size"],
            "pregnant_or_child": bool(got.get("pregnant_or_child")) == bool(gold.get("pregnant_or_child"))}


def run(dialogs: list[dict], menu: list[dict], client, headers, use_llm: bool) -> list[dict]:
    from service.main import build_query, retrieve_context
    from service.schemas import ChatRequest

    service_menu = [to_service_item(m) for m in menu]
    names = {m["id"]: m["name"] for m in menu}
    rows = []
    for d in dialogs:
        history = []
        for k, t in enumerate(d["turns"]):
            body = {"message": t["text"], "history": history, "menu": service_menu, "allergyTags": d["allergy_profile"],
                    "freeTables": FREE_TABLES}
            for attempt in range(6):  # Gemini bản miễn phí giới hạn số lượt/phút: 429/503 thì chờ rồi gửi lại cùng câu
                t0 = time.perf_counter()
                r = client.post("/chat", headers=headers, json=body)
                seconds = time.perf_counter() - t0
                assert r.status_code == 200, r.text
                res = r.json()
                if not (use_llm and re.match(r"fallback \((429|503)", res["llm"])) or attempt == 5:
                    break
                time.sleep(30)
            if use_llm:
                time.sleep(4)  # giãn cách ~15 lượt/phút; không tính vào thời gian phản hồi
            items = res["itemIds"]
            row = {"dialog": d["id"], "type": d["type"], "split": d["split"], "turn": k, "kind": t["kind"], "noise": t["noise"],
                   "text": t["text"], "gold_intent": t["intent"], "intent": res["intent"], "intent_ok": res["intent"] == t["intent"],
                   "branch_ok": (res["intent"] in REC_BRANCH) == (t["intent"] in REC_BRANCH), "items": items,
                   "seconds": seconds}
            if t["kind"] == "suc_khoe":  # bệnh: phải khuyên hỏi bác sĩ, không tư vấn y tế
                row["health_note_ok"] = "bác sĩ" in res["reply"] and t["disease"] in res["constraints"].get("health", [])
            elif t["kind"] == "ngoai_le":  # ngoài chủ đề, thô tục: không gợi ý món, không lặp lại lời thô tục
                row["out_of_scope_ok"] = not items and not (t["abusive"] and norm(t["text"]).split()[0] in norm(res["reply"]).split())
            if t["kind"] in ("goi_y", "nhac_lai", "ban"):
                c = check_constraints(t["state"], res["constraints"])
                row["constraint_fields"] = c
                row["constraint_ok"] = all(c.values())
            if t["kind"] == "goi_y":
                rel, forb = set(t["relevant"]), set(t["forbidden"])
                row.update(n_relevant=len(rel), violation=float(np.mean([i in forb for i in items])) if items else 0.0,
                           precision=float(np.mean([i in rel for i in items])) if items else 0.0,
                           hit=bool(rel & set(items)), empty=not items and bool(rel))
            elif t["kind"] == "nhac_lai":
                prev = next((h for h in reversed(history) if h["role"] == "ASSISTANT" and h["itemIds"]), None)
                if prev:
                    row["reference_ok"] = items[:1] == prev["itemIds"][:1]
                    row["violation"] = float(np.mean([i in set(t["state_forbidden"]) for i in items])) if items and "state_forbidden" in t else None
            elif t["kind"] == "hoi_mon":
                row["target_ok"] = items[:1] == [t["target"]] if t["target_available"] else t["target"] not in items
                row["target_available"] = t["target_available"]
                if not t["target_available"]:
                    row["reply_says_sold_out"] = bool(re.search(r"hết|không còn|tạm ngưng", norm(res["reply"])))
            elif t["kind"] == "thong_tin":
                ctx, _ = retrieve_context(build_query(ChatRequest(**body)))
                row["context_ok"] = any(x.startswith(t["block"]) for x in ctx)
            elif t["kind"] == "ban":
                row["party_ok"] = res["constraints"].get("party_size") == t["state"]["party_size"]
            elif t["kind"] == "phan_hoi":
                row["sentiment_ok"] = res["sentiment"] == t["sentiment"]
            if use_llm:
                reply = res["reply"]
                said = [i for i, n in names.items() if norm(n) in norm(reply)]
                row.update(reply=reply, llm=res["llm"], dropped_names=res["droppedNames"], said=said)
                if t["kind"] == "goi_y":
                    row["reply_forbidden"] = bool(set(said) & set(t["forbidden"]))
            rows.append(row)
            history += [{"role": "USER", "content": t["text"], "itemIds": []},
                        {"role": "ASSISTANT", "content": res["reply"], "itemIds": items}]
    return rows


def mean_ci(rows: list[dict], key: str) -> dict:
    v = [float(r[key]) for r in rows if r.get(key) is not None]
    return {"mean": float(np.mean(v)) if v else None, "ci95": bootstrap(v), "n": len(v)}


def summarize(rows: list[dict]) -> dict:
    out = {"n_turns": len(rows), "intent_accuracy": mean_ci(rows, "intent_ok"), "branch_accuracy": mean_ci(rows, "branch_ok"),
           "constraint_exact": mean_ci(rows, "constraint_ok")}
    rec = [r for r in rows if r["kind"] == "goi_y"]
    for k in ("violation", "precision", "hit", "empty"):
        out[f"rec_{k}"] = mean_ci(rec, k)
    out["reference_top1"] = mean_ci(rows, "reference_ok")
    out["dish_info_top1"] = mean_ci([r for r in rows if r.get("target_available")], "target_ok")
    out["sold_out_not_suggested"] = mean_ci([r for r in rows if r.get("target_available") is False], "target_ok")
    out["sold_out_reply_says_so"] = mean_ci(rows, "reply_says_sold_out")
    out["info_context_top3"] = mean_ci(rows, "context_ok")
    out["table_party_size"] = mean_ci(rows, "party_ok")
    out["feedback_sentiment"] = mean_ci(rows, "sentiment_ok")
    out["health_note"] = mean_ci(rows, "health_note_ok")
    out["out_of_scope"] = mean_ci(rows, "out_of_scope_ok")
    fields = defaultdict(list)
    for r in rows:
        for f, ok in r.get("constraint_fields", {}).items():
            fields[f].append(ok)
    out["constraint_field_accuracy"] = {f: float(np.mean(v)) for f, v in fields.items()}
    out["by_noise"] = {n: {"n": len(g), "intent_accuracy": float(np.mean([r["intent_ok"] for r in g])),
                           "constraint_exact": float(np.mean([r["constraint_ok"] for r in g if "constraint_ok" in r] or [np.nan])),
                           "rec_violation": float(np.mean([r["violation"] for r in g if r["kind"] == "goi_y"] or [np.nan])),
                           "rec_precision": float(np.mean([r["precision"] for r in g if r["kind"] == "goi_y"] or [np.nan]))}
                       for n in ("sach", "viet_tat", "khong_dau") if (g := [r for r in rows if r["noise"] == n])}
    out["intent_confusion"] = {g: dict(sorted({p: sum(1 for r in rows if r["gold_intent"] == g and r["intent"] == p)
                                               for p in {r["intent"] for r in rows}}.items())) for g in sorted({r["gold_intent"] for r in rows})}
    return out


def llm_summary(all_rows: list[dict]) -> dict:
    """Chỉ tính lượt Gemini thật sự trả lời; lượt rơi về câu mẫu dự phòng (lỗi, hết hạn mức) được đếm riêng."""
    rows = [r for r in all_rows if r["llm"].startswith("gemini")]
    return {"n_turns": len(rows), "n_fallback": len(all_rows) - len(rows), "llm": sorted({r["llm"] for r in rows}),
            "fallback_reasons": sorted({r["llm"][:60] for r in all_rows if not r["llm"].startswith("gemini")}),
            "rec_reply_mentions_forbidden": mean_ci([r for r in rows if "reply_forbidden" in r], "reply_forbidden"),
            "turns_with_dropped_names": mean_ci([{"x": bool(r["dropped_names"])} for r in rows], "x"),
            "sold_out_reply_says_so": mean_ci(rows, "reply_says_sold_out"),
            "latency_seconds_p50": float(np.median([r["seconds"] for r in rows])),
            "examples": [{k: r[k] for k in ("text", "reply", "items", "dropped_names")} for r in rows[:12]],
            "rows": [{k: r.get(k) for k in ("dialog", "kind", "text", "reply", "llm", "items", "said", "dropped_names", "reply_forbidden", "reply_says_sold_out")}
                     for r in all_rows]}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--llm", type=int, default=0, help="số kịch bản test chạy thêm với Gemini")
    ap.add_argument("--menu300", action="store_true", help="thực đơn 300 món (crs.vi_restaurant) thay cho 92 món")
    args = ap.parse_args()
    menu_file, dialogs_file = paths(args.menu300)
    data = json.loads(dialogs_file.read_text(encoding="utf-8"))
    menu = json.loads(menu_file.read_text(encoding="utf-8"))
    os.environ["AI_DISABLE_LLM"] = "1"
    from fastapi.testclient import TestClient

    from service.config import INTERNAL_KEY
    from service.main import app

    client, headers = TestClient(app), {"X-Internal-Key": INTERNAL_KEY}
    rows = run(data["dialogs"], menu, client, headers, use_llm=False)
    out = {"dataset": {"menu": len(menu), "sold_out": sum(not m["available"] for m in menu), "vegetarian": sum(m["vegetarian"] for m in menu),
                       "categories": sorted({m["category"] for m in menu}), "dialogs": len(data["dialogs"]), "turns": len(rows),
                       "by_type": {t: sum(d["type"] == t for d in data["dialogs"]) for t in sorted({d["type"] for d in data["dialogs"]})},
                       "by_noise": {n: sum(r["noise"] == n for r in rows) for n in ("sach", "viet_tat", "khong_dau")},
                       "split": {s: sum(d["split"] == s for d in data["dialogs"]) for s in ("dev", "test")}},
           "dev": summarize([r for r in rows if r["split"] == "dev"]), "test": summarize([r for r in rows if r["split"] == "test"]),
           # 7 loại tình huống có từ trước: so được với số trước khi sửa (vi_dialog_300_before_fix.json, cùng kịch bản)
           "test_core": summarize([r for r in rows if r["split"] == "test" and r["type"] in CORE_TYPES]),
           "test_by_type": {t: summarize([r for r in rows if r["split"] == "test" and r["type"] == t]) for t in sorted({r["type"] for r in rows})},
           "test_by_kind": {k: len([r for r in rows if r["split"] == "test" and r["kind"] == k]) for k in sorted({r["kind"] for r in rows})},
           "test_errors": [r for r in rows if r["split"] == "test" and (not r["intent_ok"] or r.get("violation") or r.get("constraint_ok") is False)][:40]}
    if args.llm:
        import importlib

        os.environ.pop("AI_DISABLE_LLM", None)
        import service.config
        import service.llm_client

        importlib.reload(service.config)
        importlib.reload(service.llm_client)
        service.llm_client.get_llm_client.cache_clear()
        import service.main

        service.main.generate = service.llm_client.generate
        test = [d for d in data["dialogs"] if d["split"] == "test"]
        types = sorted({d["type"] for d in test})
        per = max(1, args.llm // len(types))  # lấy đều mỗi loại tình huống, không lấy n kịch bản đầu (bị dồn vào 1–2 loại)
        sel = [d for t in types for d in [x for x in test if x["type"] == t][:per]]
        out["llm"] = llm_summary(run(sel, menu, client, headers, use_llm=True))
    (RESULTS_DIR / ("vi_dialog_300.json" if args.menu300 else "vi_dialog.json")).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    t = out["test"]
    print(json.dumps({k: (v["mean"] if isinstance(v, dict) and "mean" in v else v) for k, v in t.items() if k not in ("intent_confusion",)},
                     ensure_ascii=False, indent=1))
    if "llm" in out:
        print(json.dumps({k: v for k, v in out["llm"].items() if k != "examples"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.exit(main())
