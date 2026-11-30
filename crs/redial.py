"""Dữ liệu ReDial (hội thoại gợi ý phim, tiếng Anh).

Nguồn: bản chính thức redial_dataset.zip (redialdata.github.io/website, CC BY 4.0), đặt ở data_raw/redial_official/.
- train_data.jsonl (10.006 hội thoại): kho tri thức của RAG + đồ thị hội thoại-phim để huấn luyện GNN+GCL.
- test_data.jsonl (1.342 hội thoại): chỉ để đánh giá; người dùng ở test không có trong train nên biểu diễn người dùng
  được suy ra từ các phim đã nhắc trong ngữ cảnh (fold-in), không tra bảng.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from .data import OUT_DIR, RESULTS_DIR, ROOT, make_dataset

RAW = ROOT / "data_raw" / "redial_official"
FILES = {"train": "train_data.jsonl", "test": "test_data.jsonl"}
MENTION = re.compile(r"@(\d+)")


def norm_title(title: str) -> str:
    """Khóa so khớp phim: bỏ năm, dấu câu, chữ hoa. Hai id của cùng một phim gộp về một khóa."""
    t = re.sub(r"\(\s*\d{4}\s*\)", " ", title.lower())
    t = re.sub(r"[^a-z0-9 ]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def load_catalog() -> dict[int, str]:
    m = pd.read_csv(RAW / "movies_with_mentions.csv")
    return {int(a): str(b).strip() for a, b in zip(m["movieId"], m["movieName"]) if isinstance(b, str)}


def catalog_titles() -> set[str]:
    """Mọi tên phim trong movies_with_mentions.csv (danh mục phim được nhắc đến trong ReDial)."""
    return {norm_title(t) for t in load_catalog().values()} - {""}


def load_jsonl(split: str) -> list[dict]:
    with open(RAW / FILES[split], encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


@dataclass
class Turn:
    role: str                # "Seeker" hoặc "Recommender"
    text: str                # đã thay @id bằng tên phim
    movies: list[str]        # khóa phim nhắc trong lượt này


@dataclass
class Conversation:
    cid: str
    seeker: int
    turns: list[Turn]
    answers: dict[str, dict]            # khóa phim -> {suggested, seen, liked}
    titles: dict[str, str] = field(default_factory=dict)


def parse_conversation(raw: dict, catalog: dict[int, str]) -> Conversation:
    mentions = raw.get("movieMentions") or {}
    if not isinstance(mentions, dict):
        mentions = {}

    def title_of(mid: str) -> str | None:
        t = mentions.get(mid)
        if isinstance(t, str) and t.strip():
            return t.strip()
        return catalog.get(int(mid))

    titles: dict[str, str] = {}
    turns: list[Turn] = []
    for msg in raw["messages"]:
        ids = MENTION.findall(msg["text"])
        keys = []
        for mid in ids:
            t = title_of(mid)
            if t and norm_title(t):
                k = norm_title(t)
                keys.append(k)
                titles.setdefault(k, t)
        text = MENTION.sub(lambda m: title_of(m.group(1)) or "a movie", msg["text"]).strip()
        role = "Seeker" if msg["senderWorkerId"] == raw["initiatorWorkerId"] else "Recommender"
        if turns and turns[-1].role == role:
            turns[-1].text += " " + text
            turns[-1].movies += keys
        else:
            turns.append(Turn(role, text, keys))
    answers: dict[str, dict] = {}
    for source in (raw.get("initiatorQuestions"), raw.get("respondentQuestions")):
        if isinstance(source, dict):
            for mid, a in source.items():
                t = title_of(mid)
                if t and norm_title(t):
                    merged = answers.setdefault(norm_title(t), {})
                    for key in ("suggested", "seen", "liked"):
                        merged.setdefault(key, a.get(key))
    return Conversation(str(raw["conversationId"]), raw["initiatorWorkerId"], turns, answers, titles)


def load_conversations(split: str) -> list[Conversation]:
    catalog = load_catalog()
    return [parse_conversation(r, catalog) for r in load_jsonl(split)]


@dataclass
class Instance:
    """Một lượt cần sinh phản hồi: ngữ cảnh trước đó -> câu trả lời thật của Recommender."""
    iid: str
    cid: str
    history: list[Turn]
    reference: str
    gold: list[str]            # phim mới mà Recommender gợi ý ở lượt này
    context_movies: list[str]


def build_instances(convs: list[Conversation]) -> list[Instance]:
    out = []
    for c in convs:
        seen: list[str] = []
        for t, turn in enumerate(c.turns):
            if turn.role == "Recommender" and t > 0:
                gold = sorted({m for m in turn.movies if m not in seen and c.answers.get(m, {}).get("suggested") == 1})
                if gold:
                    out.append(Instance(f"{c.cid}_{t}", c.cid, c.turns[:t], turn.text, gold, list(dict.fromkeys(seen))))
            seen += turn.movies
    return out


def sample_instances(instances: list[Instance], n: int, seed: int = 2026) -> list[Instance]:
    """Lấy n lượt, mỗi hội thoại tối đa một lượt, để các mẫu độc lập."""
    rng = np.random.default_rng(seed)
    picked, used = [], set()
    for j in rng.permutation(len(instances)):
        inst = instances[int(j)]
        if inst.cid not in used:
            used.add(inst.cid)
            picked.append(inst)
            if len(picked) == n:
                break
    return picked


def build_graph(device: str = "cuda", seed: int = 2026):
    """Đồ thị hai phía hội thoại-phim từ train_data.jsonl; cạnh = phim được nhắc và không bị chê (liked != 0)."""
    convs = load_conversations("train")
    items = sorted({m for c in convs for t in c.turns for m in t.movies})
    index = {m: j for j, m in enumerate(items)}
    titles: dict[str, str] = {}
    for c in convs:
        for k, v in c.titles.items():
            titles.setdefault(k, v)
    us, its, dropped_disliked = [], [], 0
    for cu, c in enumerate(convs):
        for m in dict.fromkeys(m for t in c.turns for m in t.movies):
            if c.answers.get(m, {}).get("liked") == 0:
                dropped_disliked += 1
                continue
            us.append(cu)
            its.append(index[m])
    u, i = np.array(us), np.array(its)
    # Giữ 1 cạnh mỗi hội thoại (>=3 cạnh) làm val để dừng sớm; không tạo tập test ở đây.
    rng = np.random.default_rng(seed)
    split = np.zeros(len(u), dtype=np.int8)
    for cu in np.unique(u):
        where = np.nonzero(u == cu)[0]
        if len(where) >= 3:
            split[rng.choice(where)] = 1
    ds = make_dataset("redial_train_graph", len(convs), len(items), u, i, split, device)
    pop = np.bincount(i[split == 0], minlength=len(items))
    meta = {
        "n_conversations": len(convs), "n_items": len(items), "n_edges": len(u),
        "n_train_edges": int((split == 0).sum()), "n_val_edges": int((split == 1).sum()),
        "dropped_disliked_pairs": dropped_disliked,
        "density_percent": 100 * len(u) / (len(convs) * len(items)),
    }
    return ds, items, index, titles, pop, meta


def dataset_stats() -> dict:
    catalog = load_catalog()
    out = {"source": "redial_dataset.zip, https://redialdata.github.io/website (CC BY 4.0)",
           "catalog_rows_movies_with_mentions": len(catalog), "catalog_unique_titles": len(catalog_titles())}
    train_items = set()
    for split in ("train", "test"):
        raw = load_jsonl(split)
        convs = [parse_conversation(r, catalog) for r in raw]
        inst = build_instances(convs)
        items = {m for c in convs for t in c.turns for m in t.movies}
        gold = [g for x in inst for g in x.gold]
        out[split] = {
            "conversations": len(convs), "seekers": len({c.seeker for c in convs}),
            "messages": sum(len(r["messages"]) for r in raw), "merged_turns": sum(len(c.turns) for c in convs),
            "avg_turns": float(np.mean([len(c.turns) for c in convs])), "movies": len(items),
            "recommendation_turns": len(inst), "avg_gold_per_turn": float(np.mean([len(x.gold) for x in inst])),
            "turns_without_context_movie": sum(1 for x in inst if not x.context_movies),
        }
        if split == "train":
            train_items, train_seekers = items, {c.seeker for c in convs}
        else:
            out["test"]["movies_also_in_train_pct"] = 100 * len(items & train_items) / len(items)
            out["test"]["gold_also_in_train_pct"] = 100 * float(np.mean([g in train_items for g in gold]))
            out["test"]["seekers_also_in_train"] = len({c.seeker for c in convs} & train_seekers)
    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / "dataset_redial.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


def fold_in(item_emb: torch.Tensor, context: list[list[int]], device) -> tuple[torch.Tensor, torch.Tensor]:
    """q = trung bình embedding các phim trong ngữ cảnh. Trả về (q, cờ có ngữ cảnh)."""
    q = torch.zeros(len(context), item_emb.shape[1], device=device)
    has = torch.zeros(len(context), dtype=torch.bool, device=device)
    for row, ids in enumerate(context):
        if ids:
            q[row] = item_emb[torch.as_tensor(ids, device=device)].mean(0)
            has[row] = True
    return q, has
