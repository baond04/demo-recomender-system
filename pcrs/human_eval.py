"""Bộ công cụ đánh giá bởi con người cho ReDial. Chưa có người chấm thì chỉ tạo phiếu, KHÔNG có số liệu.

    python -m pcrs.human_eval make      # tạo phiếu chấm mù (docs/human_eval/phieu_cham.csv) và file khóa (không đưa cho người chấm)
    python -m pcrs.human_eval analyze   # đọc các phiếu đã điền (docs/human_eval/da_cham/*.csv), tổng hợp điểm theo hệ thống

Ba tiêu chí, thang 1 đến 5: tự nhiên, phù hợp ngữ cảnh, hữu ích. Thứ tự hệ thống bị xáo ngẫu nhiên và ẩn tên.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from .redial import build_instances, load_conversations, sample_instances
from .run_redial import RESPONSES, SYSTEMS, parse_output
from .train import ROOT, slug

OUT = ROOT / "docs" / "human_eval"
CRITERIA = ["tu_nhien", "phu_hop", "huu_ich"]


def make(args) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    sample = {x.iid: x for x in sample_instances(build_instances(load_conversations("test")), args.n)}
    rec = {}
    for s in SYSTEMS:
        rec[s] = {}
        for line in (RESPONSES / f"{slug(s)}.jsonl").read_text(encoding="utf-8").splitlines():
            d = json.loads(line)
            if d.get("output") and d["iid"] in sample:
                rec[s][d["iid"]] = parse_output(d["output"])[0]
    common = sorted(set.intersection(*[set(r) for r in rec.values()]))
    rng = np.random.default_rng(2026)
    rows, key = [], []
    for iid in common:
        inst = sample[iid]
        context = " | ".join(f"{t.role}: {t.text}" for t in inst.history[-3:])
        order = rng.permutation(len(SYSTEMS))
        for slot, j in zip("ABC", order):
            system = SYSTEMS[j]
            rows.append({"id": iid, "ngu_canh": context, "phuong_an": slot, "phan_hoi": rec[system][iid], **{c: "" for c in CRITERIA}})
            key.append({"id": iid, "phuong_an": slot, "he_thong": system})
    for name, data in (("phieu_cham.csv", rows), ("khoa_KHONG_GUI_NGUOI_CHAM.csv", key)):
        with open(OUT / name, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0]))
            w.writeheader()
            w.writerows(data)
    print(f"Đã tạo {len(rows)} dòng cho {len(common)} lượt trong {OUT}")


def analyze(args) -> None:
    folder = OUT / "da_cham"
    sheets = sorted(folder.glob("*.csv")) if folder.exists() else []
    if not sheets:
        print("Chưa có phiếu nào đã điền trong docs/human_eval/da_cham/. Chưa có số liệu human evaluation.")
        return
    key = {(r["id"], r["phuong_an"]): r["he_thong"] for r in csv.DictReader(open(OUT / "khoa_KHONG_GUI_NGUOI_CHAM.csv", encoding="utf-8-sig"))}
    scores = {s: {c: [] for c in CRITERIA} for s in SYSTEMS}
    by_rater = []
    for sheet in sheets:
        rater = {}
        for r in csv.DictReader(open(sheet, encoding="utf-8-sig")):
            if all(r[c].strip() for c in CRITERIA):
                for c in CRITERIA:
                    scores[key[(r["id"], r["phuong_an"])]][c].append(int(r[c]))
                    rater[(r["id"], r["phuong_an"], c)] = int(r[c])
        by_rater.append(rater)
    out = {"n_raters": len(sheets), "systems": {s: {c: {"mean": float(np.mean(v)), "std": float(np.std(v, ddof=1)), "n": len(v)}
                                                     for c, v in cs.items() if v} for s, cs in scores.items()}}
    if len(by_rater) > 1:
        shared = set.intersection(*[set(r) for r in by_rater])
        pairs = [(a[k], b[k]) for a, b in zip(by_rater, by_rater[1:]) for k in shared]
        out["exact_agreement_pct_between_consecutive_raters"] = 100 * float(np.mean([x == y for x, y in pairs])) if pairs else None
    (OUT / "ket_qua.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["make", "analyze"])
    ap.add_argument("--n", type=int, default=100)
    a = ap.parse_args()
    {"make": make, "analyze": analyze}[a.command](a)
