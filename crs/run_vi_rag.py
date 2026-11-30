"""Thực nghiệm RAG tiếng Việt trên danh mục ViFoodRec (4.000 món) với bộ câu hỏi sinh từ danh mục.

1. So sánh bộ truy xuất: BM25 (từ khóa, baseline), ba mô hình embedding (Multilingual-E5-small, Vietnamese-bi-encoder,
   BGE-M3) và bản lai BM25 + embedding tốt nhất trên dev (RRF).
   Độ đo theo loại câu hỏi: Recall@{1,5,10}, MRR@10, nDCG@10, KTC 95% bằng bootstrap; độ trễ một câu trên GPU và CPU.
2. Lọc ràng buộc cứng (crs.constraints) cho câu hỏi có ràng buộc: lấy top-50 rồi lọc, so với lấy thẳng top-10.
   Độ đo: tỷ lệ món vi phạm ràng buộc trong top-10, Precision@10, độ chính xác của bộ trích ràng buộc.

Tìm kiếm chính xác bằng tích vô hướng trên vector đã chuẩn hóa (4.000 món nhỏ, không cần HNSW khi đánh giá).
Chạy: python -m crs.run_vi_rag
"""
from __future__ import annotations

import argparse
import json
import math
import time

import numpy as np

from .constraints import ConstraintParser
from .data import RESULTS_DIR
from .retrieval import BM25, ranks_of, rrf
from .vifood import QUESTIONS, document, load_catalog

ENCODERS = {  # tên hiển thị -> (mô hình HF, tiền tố câu hỏi, tiền tố tài liệu, cần tách từ tiếng Việt)
    "Multilingual-E5-small": ("intfloat/multilingual-e5-small", "query: ", "passage: ", False),
    "Vietnamese-bi-encoder": ("bkai-foundation-models/vietnamese-bi-encoder", "", "", True),  # PhoBERT: đầu vào phải tách từ (pyvi)
    "BGE-M3": ("BAAI/bge-m3", "", "", False),
}
# bge-m3 nhánh main chỉ có pytorch_model.bin (transformers đòi torch >= 2.6 để đọc); bản safetensors do SFconvertbot của HF chuyển
REVISION = {"BAAI/bge-m3": "refs/pr/130"}
CPU_LATENCY_QUERIES = 50  # production chạy CPU trong Docker nên đo thêm độ trễ một câu trên CPU


def segment(texts: list[str]) -> list[str]:
    from pyvi import ViTokenizer

    return [ViTokenizer.tokenize(t) for t in texts]


def query_latency_ms(enc, queries: list[str]) -> dict:
    per = []
    for x in queries:
        t1 = time.perf_counter()
        enc.encode([x], normalize_embeddings=True)
        per.append(1000 * (time.perf_counter() - t1))
    return {"p50": float(np.percentile(per, 50)), "p95": float(np.percentile(per, 95))}
K = 10


def ranking(gold: set[int], ranked: list[int]) -> dict:
    hits = [1.0 if i in gold else 0.0 for i in ranked[:K]]
    first = next((r for r, h in enumerate(hits, 1) if h), None)
    idcg = sum(1 / math.log2(r + 1) for r in range(1, min(len(gold), K) + 1))
    out = {f"recall@{k}": sum(hits[:k]) / min(len(gold), k) for k in (1, 5, 10)}
    out["mrr@10"] = 1 / first if first else 0.0
    out["ndcg@10"] = sum(h / math.log2(r + 1) for r, h in enumerate(hits, 1)) / idcg
    return out


def bootstrap(values: list[float], seed: int = 0, n: int = 1000) -> list[float]:
    v = np.asarray(values)
    idx = np.random.default_rng(seed).integers(0, len(v), (n, len(v)))
    m = v[idx].mean(axis=1)
    return [float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))]


def summarize(rows: list[dict], types: list[str]) -> dict:
    out = {}
    for t in ["all", *types]:
        sel = [r for r in rows if t == "all" or r["type"] == t]
        out[t] = {m: float(np.mean([r[m] for r in sel])) for m in sel[0] if m not in ("type", "id")}
        out[t]["ndcg@10_ci95"] = bootstrap([r["ndcg@10"] for r in sel])
        out[t]["n"] = len(sel)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default="cuda")
    args = ap.parse_args()
    cat = load_catalog()
    ids = cat.food_id.astype(int).to_numpy()
    docs = [document(r) for r in cat.itertuples()]
    qs = json.loads(QUESTIONS.read_text(encoding="utf-8"))["questions"]
    texts = [q["q"] for q in qs]
    types = sorted({q["type"] for q in qs})

    score_mats, latency = {}, {}
    t0 = time.perf_counter()
    bm = BM25(docs)
    score_mats["BM25"] = bm.scores(texts)
    latency["BM25"] = {"index_seconds": time.perf_counter() - t0}
    from sentence_transformers import SentenceTransformer

    for name, (model, qp, dp, seg) in ENCODERS.items():
        enc = SentenceTransformer(model, device=args.device, revision=REVISION.get(model))
        if args.device == "cuda":
            enc.half()  # BGE-M3 (568M) vừa GPU 4 GB ở fp16
        enc.max_seq_length = min(enc.max_seq_length, 256)  # mô tả món ngắn; giới hạn để bge-m3 (8192) không tràn bộ nhớ
        dtexts, qtexts = (segment(docs), segment(texts)) if seg else (docs, texts)
        t0 = time.perf_counter()
        d = enc.encode([dp + x for x in dtexts], batch_size=64, normalize_embeddings=True, convert_to_numpy=True)
        index_s = time.perf_counter() - t0
        q = enc.encode([qp + x for x in qtexts], batch_size=64, normalize_embeddings=True, convert_to_numpy=True)
        gpu = query_latency_ms(enc, [qp + x for x in qtexts[:200]])  # một câu như lúc chạy thật (batch 1)
        score_mats[name] = (q @ d.T).astype(np.float32)
        del enc
        cpu_enc = SentenceTransformer(model, device="cpu", revision=REVISION.get(model))
        cpu_enc.max_seq_length = min(cpu_enc.max_seq_length, 256)
        cpu = query_latency_ms(cpu_enc, [qp + x for x in qtexts[:CPU_LATENCY_QUERIES]])
        params = sum(p.numel() for p in cpu_enc.parameters())
        del cpu_enc
        latency[name] = {"index_seconds": index_s, "query_ms_p50": gpu["p50"], "query_ms_p95": gpu["p95"],
                         "cpu_query_ms_p50": cpu["p50"], "cpu_query_ms_p95": cpu["p95"], "dim": int(d.shape[1]),
                         "params_million": round(params / 1e6, 1), "model": model}
        if args.device == "cuda":
            import torch

            torch.cuda.empty_cache()

    split = {q["id"]: q["split"] for q in qs}

    def evaluate(s: np.ndarray) -> list[dict]:
        top = np.argsort(-s, axis=1)[:, :50]
        return [{"type": q["type"], "id": q["id"], **ranking(set(q["gold"]), ids[top[j]].tolist())} for j, q in enumerate(qs)]

    def dev_score(rows: list[dict]) -> float:
        return float(np.mean([r["ndcg@10"] for r in rows if split[r["id"]] == "dev"]))

    rows_of = {name: evaluate(s) for name, s in score_mats.items()}
    # Lai (RRF, cùng hàm với AI service): BM25 + embedding tốt nhất trên dev
    best_emb = max(ENCODERS, key=lambda n: dev_score(rows_of[n]))
    hybrid = f"Lai BM25 + {best_emb} (RRF)"
    score_mats[hybrid] = rrf([ranks_of(score_mats[n]) for n in ("BM25", best_emb)])
    rows_of[hybrid] = evaluate(score_mats[hybrid])

    dev_ndcg = {name: dev_score(rows) for name, rows in rows_of.items()}
    retrieval = {name: summarize([r for r in rows if split[r["id"]] == "test"], types) for name, rows in rows_of.items()}

    # ---- lọc ràng buộc cứng: bộ truy xuất chọn theo nDCG@10 trên dev, báo cáo trên test
    best = max(dev_ndcg, key=dev_ndcg.get)
    vocab = sorted({i for l in cat.ingredient_list for i in l})
    from collections import Counter

    df = Counter(i for l in cat.ingredient_list for i in set(l))
    parser = ConstraintParser([w for w in vocab if df[w] >= 3])
    items = {int(r.food_id): {"ingredients": r.ingredient_list, "vegetarian": bool(r.vegetarian), "kcal": int(r.calories)}
             for r in cat.itertuples()}
    from .constraints import Constraints, filter_ranked, satisfies

    top50 = ids[np.argsort(-score_mats[best], axis=1)[:, :50]]
    con = {"retriever": best, "variants": {}}
    sel = [(j, q) for j, q in enumerate(qs) if "constraints" in q and q["split"] == "test"]
    parse_ok, per_field = 0, Counter()
    for j, q in sel:
        c, g = parser(q["q"]), q["constraints"]
        ok = {"include": sorted(c.include) == sorted(g["include"]), "max_kcal": c.max_kcal == g.get("max_kcal"),
              "vegetarian": c.vegetarian == g.get("vegetarian", False)}
        per_field.update(k for k, v in ok.items() if v)
        parse_ok += all(ok.values())
    con["parser_exact_match"] = parse_ok / len(sel)
    con["parser_field_accuracy"] = {k: v / len(sel) for k, v in per_field.items()}
    for variant in ("top-10 truy xuất", "top-50 → lọc cứng → top-10"):
        viol, sem, prec, rec = [], [], [], []
        for j, q in sel:
            ranked = top50[j].tolist()
            out = ranked[:K] if variant.startswith("top-10") else filter_ranked(ranked, items, parser(q["q"]), K)
            gold = set(q["gold"])
            g = q["constraints"]
            gc = Constraints(include=g["include"], vegetarian=g.get("vegetarian", False), max_kcal=g.get("max_kcal"))
            viol.append(np.mean([i not in gold for i in out]) if out else 0.0)
            # vi phạm theo nghĩa: món thật sự không thỏa ràng buộc gốc (không tính lệch tên, ví dụ "nấm" với "nấm hương")
            sem.append(np.mean([not satisfies(items[i], gc) for i in out]) if out else 0.0)
            prec.append(np.mean([i in gold for i in out]) if out else 0.0)
            rec.append(len(gold & set(out)) / min(len(gold), K))
        con["variants"][variant] = {"violation_rate@10": float(np.mean(viol)), "violation_ci95": bootstrap(viol),
                                    "semantic_violation_rate@10": float(np.mean(sem)), "semantic_violation_ci95": bootstrap(sem),
                                    "precision@10": float(np.mean(prec)), "recall@10": float(np.mean(rec)), "n": len(sel)}

    out = {"dataset": "ViFoodRec foods.csv (4.000 món)", "questions": str(QUESTIONS.name), "n_questions": len(qs),
           "question_types": {t: sum(q["type"] == t for q in qs) for t in types}, "k": K,
           "split": {"dev": sum(q["split"] == "dev" for q in qs), "test": sum(q["split"] == "test" for q in qs)},
           "selection": {"criterion": "nDCG@10 trên dev", "dev_ndcg@10": dev_ndcg, "chosen": best,
                         "best_embedding": best_emb, "hybrid": hybrid},
           "retrieval_test": retrieval, "latency": latency, "constraint_filter": con}
    (RESULTS_DIR / "vi_rag_vifood.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print("dev nDCG@10:", {k: round(v, 3) for k, v in dev_ndcg.items()}, "-> chọn", best)
    for n, r in retrieval.items():
        print(f"{n:28s} nDCG@10 {r['all']['ndcg@10']:.3f}  " + "  ".join(f"{t}:{r[t]['recall@10']:.3f}" for t in types))
    print(json.dumps(con, indent=1, ensure_ascii=False))
    print(json.dumps(latency, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
