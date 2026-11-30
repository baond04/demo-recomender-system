"""Thực nghiệm hội thoại trên ReDial.

    python -m crs.run_redial stats      # thống kê dữ liệu thật
    python -m crs.run_redial train      # GNN+GCL trên đồ thị hội thoại-phim của train_data.jsonl
    python -m crs.run_redial offline    # Recall@K trên toàn bộ lượt gợi ý của test.jsonl, không gọi LLM
    python -m crs.run_redial generate   # 100 lượt x 3 hệ thống bằng Gemini; có cache, chạy lại được
    python -m crs.run_redial evaluate   # BLEU, ROUGE-L, Distinct-n, Recall@K từ phản hồi đã lưu
"""
from __future__ import annotations

import argparse
import json
import os
import logging
import re
import sys
import time

import numpy as np
import torch

from .data import OUT_DIR
from .metrics import ranking_metrics
from .rag import Retriever, load_api_key, query_text
from .redial import (build_graph, build_instances, catalog_titles, dataset_stats, fold_in, load_conversations, norm_title,
                     sample_instances)
from .run_rec import BASE, CE, get_logger, mean_std
from .train import RESULTS, run, save_result, slug

OUT = RESULTS / os.environ.get("REDIAL_RESULTS", "redial_e5")  # bản MiniLM cũ ở results/redial/
EMB = OUT_DIR / "redial"
RESPONSES = OUT / "responses"
SYSTEMS = ["Vanilla LLM", "Vanilla RAG", "GNN+GCL+RAG"]
GRAPH_MODELS = ["BPR-MF", "LightGCN", "SGL", "SimGCL", CE]   # ReDial không có thuộc tính Item nên dùng bản CE, không dùng bản đồ thị thuộc tính
GRAPH_CFG = {"batch_size": 512, "eval_every": 5, "patience": 10, "max_epochs": 500, "reg": 1e-4}
GRAPH_START = {"BPR-MF": {}, "LightGCN": {}, "SGL": {"cl_weight": 0.1}, "SimGCL": {"cl_weight": 0.5},
               CE: {"cl_weight": 0.5, "negatives": 20}}
GRAPH_GRID = {"SGL": [{"cl_weight": x} for x in (0.05, 0.1, 0.5)],
              "SimGCL": [{"cl_weight": x, "eps": e} for x in (0.1, 0.5) for e in (0.1, 0.2)],
              CE: [{"cl_weight": x, "eps": e, "negatives": 20} for x in (0.1, 0.5) for e in (0.1, 0.2)]}
KS = (1, 5, 10, 20, 50)
TOP_N = 10


def cmd_stats(args) -> None:
    print(json.dumps(dataset_stats(), indent=2))


def cmd_train(args) -> None:
    log = get_logger("redial_train")
    ds, items, index, titles, pop, meta = build_graph(args.device)
    EMB.mkdir(parents=True, exist_ok=True)
    (EMB / "items.json").write_text(json.dumps({"items": items, "titles": titles, "popularity": pop.tolist()}), encoding="utf-8")
    best = {}
    for model, grid in GRAPH_GRID.items():
        best_score = -1.0
        for over in grid:
            r = run(BASE[model], ds, 0, {**GRAPH_CFG, **GRAPH_START[model], **over}, label=model, log=log, test=False)
            log.info("TUNE %s %s val_recall@20=%.4f", model, over, r["val"]["recall@20"])
            if r["val"]["recall@20"] > best_score:
                best_score, best[model] = r["val"]["recall@20"], over
    OUT.mkdir(parents=True, exist_ok=True)
    meta["tuned"] = best
    (OUT / "graph_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    for model in GRAPH_MODELS:
        for seed in args.seeds:
            over = {**GRAPH_CFG, **GRAPH_START[model], **best.get(model, {})}
            r = run(BASE[model], ds, seed, over, label=model, log=log, test=False)
            save_result(r, "redial/graph")
            torch.save(r["_emb"][1], EMB / f"{slug(model)}_seed{seed}_items.pt")
            log.info("KQ %s seed=%d val_recall@20=%.4f epoch*=%d %.0fs", model, seed, r["val"]["recall@20"], r["best_epoch"], r["train_seconds"])


def load_items():
    d = json.loads((EMB / "items.json").read_text(encoding="utf-8"))
    return d["items"], d["titles"], np.array(d["popularity"])


@torch.no_grad()
def rank_scores(scores: torch.Tensor, context_ids, gold_ids, n_gold, device) -> dict:
    """Xếp hạng trên toàn bộ phim, loại phim đã nhắc trong ngữ cảnh."""
    for row, ids in enumerate(context_ids):
        if ids:
            scores[row, torch.as_tensor(ids, device=device)] = -torch.inf
    top = torch.topk(scores, max(KS), dim=1).indices
    truth = torch.zeros_like(scores, dtype=torch.bool)
    for row, ids in enumerate(gold_ids):
        if ids:
            truth[row, torch.as_tensor(ids, device=device)] = True
    hits = truth.gather(1, top)
    rel = torch.as_tensor(n_gold, device=device)
    out = {}
    for k in KS:
        for m, v in ranking_metrics(hits, rel, k).items():
            out[f"{m}@{k}"] = float(v.mean())
    return out


def cmd_offline(args) -> None:
    log = get_logger("redial_offline")
    device = torch.device(args.device)
    items, _, pop = load_items()
    index = {m: j for j, m in enumerate(items)}
    inst = build_instances(load_conversations("test"))
    ctx = [[index[m] for m in x.context_movies if m in index] for x in inst]
    gold = [[index[g] for g in x.gold if g in index] for x in inst]
    n_gold = [len(x.gold) for x in inst]
    pop_t = torch.as_tensor(pop, dtype=torch.float32, device=device)
    ceiling = float(np.mean([len(g) / n for g, n in zip(gold, n_gold)]))
    res = {"n_turns": len(inst), "recall_ceiling_gold_in_catalog": ceiling,
           "turns_with_no_known_context_movie": sum(1 for c in ctx if not c), "models": {}}

    def batched(score_fn) -> dict:
        tot, seen = None, 0
        for b in range(0, len(inst), 512):
            s = score_fn(b, b + 512)
            r = rank_scores(s, ctx[b : b + 512], gold[b : b + 512], n_gold[b : b + 512], device)
            size = len(ctx[b : b + 512])
            tot = {k: (tot[k] if tot else 0.0) + v * size for k, v in r.items()}
            seen += size
        return {k: v / seen for k, v in tot.items()}

    res["models"]["Popularity"] = {k: mean_std([v]) for k, v in batched(lambda a, b: pop_t.expand(len(ctx[a:b]), -1).clone()).items()}

    # Chỉ truy xuất: phim trong các đoạn hội thoại gần nhất, cộng dồn độ tương đồng; còn lại xếp theo độ phổ biến
    retriever = Retriever(args.device)
    n_docs = retriever.build(load_conversations("train"))
    res["rag_documents"] = n_docs
    queries = [query_text(x.history) for x in inst]
    rag = torch.zeros(len(inst), len(items), dtype=torch.float32)
    for b in range(0, len(inst), 256):
        found = retriever.search(queries[b : b + 256], m=20)
        for row, (metas, dists) in enumerate(zip(found["metadatas"], found["distances"])):
            for meta, dist in zip(metas, dists):
                for m in set(json.loads(meta["movies"])):
                    if m in index:
                        rag[b + row, index[m]] += 1 - dist
    rag = rag.to(device)
    tiny = pop_t / (pop_t.max() + 1) * 1e-3
    res["models"]["RAG-only"] = {k: mean_std([v]) for k, v in batched(lambda a, b: rag[a:b] + tiny).items()}

    for model in GRAPH_MODELS:
        per_seed = []
        for seed in args.seeds:
            I = torch.load(EMB / f"{slug(model)}_seed{seed}_items.pt", weights_only=True).to(device)
            q, has = fold_in(I, ctx, device)
            scale = pop_t / (pop_t.max() + 1)

            def score(a, b):
                s = q[a:b] @ I.T
                # Không có phim nào trong ngữ cảnh thì không có tín hiệu cá nhân: dùng độ phổ biến
                return torch.where(has[a:b].unsqueeze(1), s, scale.expand(len(s), -1))

            per_seed.append(batched(score))
        res["models"][model] = {k: mean_std([p[k] for p in per_seed]) for k in per_seed[0]}
        log.info("%s Recall@10=%.4f NDCG@10=%.4f", model, res["models"][model]["recall@10"]["mean"], res["models"][model]["ndcg@10"]["mean"])
    (OUT).mkdir(parents=True, exist_ok=True)
    (OUT / "offline_recommendation.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(f"{'model':16s} {'R@1':>8s} {'R@10':>8s} {'R@50':>8s} {'N@10':>8s} {'MRR@10':>8s}")
    for m, r in res["models"].items():
        print(f"{m:16s} {r['recall@1']['mean']:8.4f} {r['recall@10']['mean']:8.4f} {r['recall@50']['mean']:8.4f} {r['ndcg@10']['mean']:8.4f} {r['mrr@10']['mean']:8.4f}")
    print("ceiling", ceiling, "no context", res["turns_with_no_known_context_movie"])


INSTRUCTION = """You are a friendly movie recommendation assistant in a conversation with a seeker.
Write the next reply of the Recommender: natural, short (1-3 sentences), and relevant to the conversation.
Answer using exactly this format:
REPLY: <your reply>
MOVIES: <up to 10 movies you would recommend now, best first, formatted Title (Year), separated by semicolons>"""


def history_block(history) -> str:
    return "\n".join(f"{t.role}: {t.text}" for t in history[-8:])


def build_prompt(system: str, inst, docs: list[str] | None, topn: list[str] | None) -> str:
    blocks = [f"[1. INSTRUCTION]\n{INSTRUCTION}"]
    if system == "GNN+GCL+RAG":
        blocks[0] += "\nPrefer movies from the personalized list; do not recommend a movie the seeker already mentioned."
    blocks.append(f"[2. CONVERSATION SO FAR]\n{history_block(inst.history)}")
    if docs:
        joined = "\n---\n".join(docs)
        blocks.append(f"[3. RELATED PAST CONVERSATIONS]\n{joined}")
    if topn:
        blocks.append("[4. PERSONALIZED MOVIE LIST FROM THE GRAPH MODEL]\n" + "\n".join(f"{j + 1}. {t}" for j, t in enumerate(topn)))
    last = next((t.text for t in reversed(inst.history) if t.role == "Seeker"), "")
    blocks.append(f"[5. CURRENT QUERY]\n{last}")
    return "\n\n".join(blocks)


def parse_output(text: str) -> tuple[str, list[str]]:
    reply, movies = text, []
    m = re.search(r"MOVIES\s*:(.*)", text, flags=re.S | re.I)
    if m:
        reply = text[: m.start()]
        movies = [x.strip(" *\n\t-") for x in m.group(1).split(";") if x.strip(" *\n\t-")]
    return re.sub(r"^\s*\**REPLY\**\s*:\s*\**", "", reply.strip(), flags=re.I).strip(" *"), movies


def llm_config(model: str):
    from google.genai import types

    cfg = types.GenerateContentConfig(temperature=0.2, max_output_tokens=800)
    # Tắt bớt suy luận nội bộ để token đầu ra dành cho câu trả lời; mức hỗ trợ khác nhau theo model
    cfg.thinking_config = types.ThinkingConfig(thinking_level="minimal" if "3.5" in model else "low")
    return cfg


GEMINI_ORDER = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.5-flash"]


def choose_model(client, wanted: str | None) -> str:
    """Danh sách của API có thể còn model đã ngừng phục vụ, nên phải gọi thử mới biết model dùng được."""
    order = [wanted] if wanted else GEMINI_ORDER
    tried = {}
    for name in order:
        try:
            if client.models.generate_content(model=name, contents="Say OK.", config=llm_config(name)).text:
                return name
            tried[name] = "empty"
        except Exception as e:  # noqa: BLE001 - chỉ để báo model nào không dùng được
            tried[name] = str(e)[:100]
    raise SystemExit(f"Không gọi được model Gemini nào: {tried}")


def call_llm(client, model: str, prompt: str, retries: int = 6):
    """Trả về (text, giây, lỗi, phiên bản). Hết quota ngày thì báo để dừng, không tạo câu trả lời giả."""
    from google.genai import errors

    wait = 15.0
    last = ""
    for _ in range(retries):
        t0 = time.perf_counter()
        try:
            r = client.models.generate_content(model=model, contents=prompt, config=llm_config(model))
            if r.text:
                return r.text, time.perf_counter() - t0, None, r.model_version
            last = "empty response"
        except errors.APIError as e:
            text = str(e)
            ids = sorted(set(re.findall(r"quotaId': '([^']+)", text)))
            last = f"{e.code}: {str(e.message)[:120]} {ids}"
            if e.code == 429 and ids and all("PerDay" in x for x in ids):
                return None, 0.0, "DAILY_QUOTA " + last, None
            if e.code not in (429, 500, 502, 503, 504):
                return None, 0.0, last, None
            delay = re.search(r"retryDelay': '(\d+)", text)
            if delay:
                time.sleep(int(delay.group(1)) + 1)
                continue
        except Exception as e:  # noqa: BLE001 - lỗi mạng hoặc hết thời gian chờ thì thử lại
            last = f"{type(e).__name__}: {str(e)[:120]}"
        time.sleep(wait)
        wait = min(wait * 1.6, 120)
    return None, 0.0, last, None


def cmd_generate(args) -> None:
    from google import genai
    from google.genai import types

    log = get_logger("redial_generate")
    key = load_api_key()
    if not key:
        raise SystemExit("Thiếu GOOGLE_API_KEY trong .env; không sinh phản hồi và không có số liệu hội thoại.")
    client = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=120000))
    model_name = choose_model(client, args.llm)
    log.info("Dùng model %s", model_name)
    RESPONSES.mkdir(parents=True, exist_ok=True)

    device = torch.device(args.device)
    items, titles, pop = load_items()
    index = {m: j for j, m in enumerate(items)}
    sample = sample_instances(build_instances(load_conversations("test")), args.n)
    retriever = Retriever(args.device)
    retriever.build(load_conversations("train"))
    I = torch.load(EMB / f"{slug(args.gnn)}_seed{args.gnn_seed}_items.pt", weights_only=True).to(device)
    pop_t = torch.as_tensor(pop, dtype=torch.float32, device=device)

    def top_movies(inst) -> list[str]:
        ids = [index[m] for m in inst.context_movies if m in index]
        s = (I[torch.as_tensor(ids, device=device)].mean(0) @ I.T) if ids else pop_t.clone()
        if ids:
            s[torch.as_tensor(ids, device=device)] = -torch.inf
        return [items[j] for j in torch.topk(s, TOP_N).indices.tolist()]

    (OUT / "generate_meta.json").write_text(json.dumps({
        "llm": model_name, "temperature": 0.2, "max_output_tokens": 800, "n_requested": args.n, "gnn": args.gnn, "gnn_seed": args.gnn_seed,
        "top_n": TOP_N, "rag": {"candidates": 20, "selected": 3, "mmr_lambda": 0.7}, "sample_seed": 2026,
    }, indent=2), encoding="utf-8")

    for system in SYSTEMS:
        path = RESPONSES / f"{slug(system)}.jsonl"
        done = {}
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                d = json.loads(line)
                if d.get("output"):
                    done[d["iid"]] = d
        with open(path, "a", encoding="utf-8") as f:
            for j, inst in enumerate(sample):
                if inst.iid in done:
                    continue
                docs = retriever.retrieve(query_text(inst.history)) if system != "Vanilla LLM" else None
                keys = top_movies(inst) if system == "GNN+GCL+RAG" else None
                topn = [titles.get(k, k) for k in keys] if keys else None
                prompt = build_prompt(system, inst, docs, topn)
                text, sec, err, version = call_llm(client, model_name, prompt)
                if err and err.startswith("DAILY_QUOTA"):
                    log.info("Hết quota ngày tại %s lượt %d: %s. Chạy lại lệnh này để tiếp tục.", system, j, err)
                    return
                rec = {"iid": inst.iid, "system": system, "output": text, "seconds": sec, "error": err, "model_version": version, "topn": keys,
                       "prompt_chars": len(prompt)}
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                f.flush()
                log.info("%s %d/%d %.1fs %s", system, j + 1, len(sample), sec, err or "")
                time.sleep(args.delay)


def distinct_n(texts: list[str], n: int) -> float:
    grams, total = set(), 0
    for t in texts:
        w = t.lower().split()
        g = [tuple(w[i : i + n]) for i in range(len(w) - n + 1)]
        grams.update(g)
        total += len(g)
    return len(grams) / total if total else 0.0


def cmd_evaluate(args) -> None:
    import sacrebleu
    from rouge_score import rouge_scorer

    sample = {x.iid: x for x in sample_instances(build_instances(load_conversations("test")), args.n)}
    catalog = catalog_titles()
    records = {}
    for s in SYSTEMS:
        path = RESPONSES / f"{slug(s)}.jsonl"
        records[s] = {}
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                d = json.loads(line)
                if d.get("output") and d["iid"] in sample:
                    records[s][d["iid"]] = d
    common = sorted(set.intersection(*[set(r) for r in records.values()])) if all(records.values()) else []
    out = {"n_requested": args.n, "n_success_per_system": {s: len(r) for s, r in records.items()},
           "n_evaluated_common": len(common), "systems": {},
           "meta": json.loads((OUT / "generate_meta.json").read_text(encoding="utf-8")) if (OUT / "generate_meta.json").exists() else None}
    if not common:
        (OUT / "conversation_metrics.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
        print("Chưa đủ phản hồi thật để tính metric:", out["n_success_per_system"])
        return
    scorer = rouge_scorer.RougeScorer(["rougeL"], use_stemmer=True)
    refs = [sample[i].reference for i in common]
    rng = np.random.default_rng(2026)
    boot = rng.integers(0, len(common), size=(1000, len(common)))

    def ci(values: np.ndarray) -> dict:
        b = values[boot].mean(1)
        return {"mean": float(values.mean()), "ci95": [float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]}

    for s in SYSTEMS:
        parsed = [parse_output(records[s][i]["output"]) for i in common]
        replies = [p[0] for p in parsed]
        rouge = np.array([scorer.score(r, h)["rougeL"].fmeasure for r, h in zip(refs, replies)])
        recalls = {k: [] for k in (1, 5, 10)}
        catalog_hits, listed, in_list, n_movies_listed = 0, 0, [], []
        for iid, (reply, movies) in zip(common, parsed):
            keys = [norm_title(m) for m in movies]
            gold = set(sample[iid].gold)
            for k in recalls:
                recalls[k].append(len(gold & set(keys[:k])) / len(gold))
            listed += len(keys)
            catalog_hits += sum(k in catalog for k in keys)
            n_movies_listed.append(len(keys))
            cand = records[s][iid].get("topn")
            if cand:
                in_list.append(np.mean([k in set(cand) for k in keys]) if keys else 0.0)
        out["systems"][s] = {
            "BLEU-4": sacrebleu.corpus_bleu(replies, [refs], lowercase=True).score / 100,
            "ROUGE-L": ci(rouge),
            "Distinct-1": distinct_n(replies, 1), "Distinct-2": distinct_n(replies, 2),
            **{f"Recall@{k}": ci(np.array(v)) for k, v in recalls.items()},
            "movie_titles_in_catalog_pct": 100 * catalog_hits / listed if listed else None,
            "avg_movies_listed": float(np.mean(n_movies_listed)),
            "share_from_gnn_list_pct": 100 * float(np.mean(in_list)) if in_list else None,
            "avg_reply_words": float(np.mean([len(r.split()) for r in replies])),
            "latency_seconds_p50": float(np.median([records[s][i]["seconds"] for i in common])),
            "latency_seconds_p95": float(np.percentile([records[s][i]["seconds"] for i in common], 95)),
        }
    out["reference"] = {"Distinct-1": distinct_n(refs, 1), "Distinct-2": distinct_n(refs, 2),
                        "avg_reply_words": float(np.mean([len(r.split()) for r in refs]))}
    # Danh sách top-N thuần của GNN+GCL trên đúng các lượt này, để tách phần đóng góp của đồ thị và của LLM
    gnn = {k: [] for k in (1, 5, 10)}
    for iid in common:
        keys, gold = records["GNN+GCL+RAG"][iid]["topn"], set(sample[iid].gold)
        for k in gnn:
            gnn[k].append(len(gold & set(keys[:k])) / len(gold))
    out["gnn_list_only"] = {f"Recall@{k}": ci(np.array(v)) for k, v in gnn.items()}
    (OUT / "conversation_metrics.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps({s: {k: (v["mean"] if isinstance(v, dict) else v) for k, v in r.items()} for s, r in out["systems"].items()}, indent=1))
    print("gnn only", {k: v["mean"] for k, v in out["gnn_list_only"].items()}, "n", len(common))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["stats", "train", "offline", "generate", "evaluate"])
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4])
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--gnn", default=CE)
    ap.add_argument("--gnn-seed", type=int, default=0)
    ap.add_argument("--llm", default=None, help="tên model Gemini; mặc định tự chọn model còn hợp lệ")
    ap.add_argument("--delay", type=float, default=7.0, help="giây chờ giữa hai lần gọi, tránh vượt giới hạn phút")
    args = ap.parse_args()
    {"stats": cmd_stats, "train": cmd_train, "offline": cmd_offline, "generate": cmd_generate, "evaluate": cmd_evaluate}[args.command](args)


if __name__ == "__main__":
    main()
