"""RAG: mã hóa hội thoại bằng multilingual-e5-small (cùng mô hình nhúng với hệ thống), lưu ChromaDB, truy xuất cosine rồi đa dạng hóa bằng MMR."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .data import ROOT
from .redial import Conversation

STORE = ROOT / "chroma_store_e5"  # chỉ mục cũ của MiniLM giữ ở chroma_store/
MODEL_NAME = "intfloat/multilingual-e5-small"


def windows(conv: Conversation, size: int = 4, stride: int = 2) -> list[tuple[str, list[str]]]:
    """Cắt hội thoại thành các đoạn trượt size lượt, chồng lấn để không cắt rời câu hỏi và câu trả lời."""
    out = []
    n = len(conv.turns)
    for start in range(0, max(n - size, 0) + 1, stride):
        chunk = conv.turns[start : start + size]
        out.append(("\n".join(f"{t.role}: {t.text}" for t in chunk), [m for t in chunk for m in t.movies]))
    return out


def mmr(query: np.ndarray, docs: np.ndarray, n: int, lam: float = 0.7) -> list[int]:
    """Maximal Marginal Relevance: chọn lần lượt đoạn có điểm lam * sim(q, d) - (1 - lam) * max sim(d, đoạn đã chọn).
    Vector đã chuẩn hóa L2 nên tích vô hướng = cosine. lam = 0,7: ưu tiên liên quan câu hỏi nhưng phạt đoạn trùng ý
    đoạn đã chọn, để 3 đoạn đưa vào prompt không lặp nhau."""
    rel = docs @ query
    sim = docs @ docs.T
    chosen: list[int] = []
    rest = list(range(len(docs)))
    while rest and len(chosen) < n:
        penalty = sim[rest][:, chosen].max(axis=1) if chosen else np.zeros(len(rest))
        score = lam * rel[rest] - (1 - lam) * penalty
        chosen.append(rest.pop(int(np.argmax(score))))
    return chosen


class Retriever:
    def __init__(self, device: str = "cuda"):
        import chromadb
        from sentence_transformers import SentenceTransformer

        self.encoder = SentenceTransformer(MODEL_NAME, device=device)
        self.client = chromadb.PersistentClient(path=str(STORE))
        self.col = self.client.get_or_create_collection("redial_train", metadata={"hnsw:space": "cosine"})

    def encode(self, texts: list[str], batch_size: int = 256, kind: str = "query") -> np.ndarray:
        # e5 được huấn luyện với tiền tố "query: " cho câu hỏi và "passage: " cho đoạn văn
        texts = [f"{kind}: {t}" for t in texts]
        return self.encoder.encode(texts, batch_size=batch_size, normalize_embeddings=True,
                                   convert_to_numpy=True, show_progress_bar=False)

    def build(self, convs: list[Conversation]) -> int:
        if self.col.count() > 0:
            return self.col.count()
        docs, metas, ids = [], [], []
        for c in convs:
            for j, (text, movies) in enumerate(windows(c)):
                docs.append(text)
                metas.append({"cid": c.cid, "movies": json.dumps(movies)})
                ids.append(f"{c.cid}_{j}")
        emb = self.encode(docs, kind="passage")
        for b in range(0, len(ids), 4000):
            self.col.add(ids=ids[b : b + 4000], documents=docs[b : b + 4000],
                         metadatas=metas[b : b + 4000], embeddings=emb[b : b + 4000].tolist())
        return len(ids)

    def search(self, queries: list[str], m: int = 20) -> dict:
        emb = self.encode(queries)
        res = self.col.query(query_embeddings=emb.tolist(), n_results=m,
                             include=["documents", "metadatas", "embeddings", "distances"])
        res["query_embeddings"] = emb
        return res

    def retrieve(self, query: str, m: int = 20, n: int = 3, lam: float = 0.7) -> list[str]:
        res = self.search([query], m)
        docs = np.asarray(res["embeddings"][0])
        return [res["documents"][0][j] for j in mmr(res["query_embeddings"][0], docs, n, lam)]


def ground_items(mentioned: list[str], catalog: dict[str, int]) -> tuple[list[int], list[str]]:
    """Hậu kiểm M9: chỉ giữ tên Item có trong danh mục (so khớp sau chuẩn hóa chữ thường, NFC, khoảng trắng).

    catalog: tên đã chuẩn hóa -> id. Trả về (id giữ lại theo thứ tự, tên bị bỏ vì ngoài danh mục).
    """
    import unicodedata

    kept, dropped = [], []
    for name in mentioned:
        key = " ".join(unicodedata.normalize("NFC", name).lower().split())
        if key in catalog and catalog[key] not in kept:
            kept.append(catalog[key])
        elif key not in catalog:
            dropped.append(name)
    return kept, dropped


def query_text(history: list, last: int = 3) -> str:
    """Truy vấn truy xuất: vài lượt gần nhất để giải quyết đại từ như 'cái đó', 'phim kia'."""
    return "\n".join(f"{t.role}: {t.text}" for t in history[-last:])


def load_api_key() -> str | None:
    """Tìm .env từ thư mục code đi lên; không bao giờ in giá trị."""
    import os

    from dotenv import load_dotenv

    for p in [ROOT, *ROOT.parents]:
        if (p / ".env").exists():
            load_dotenv(p / ".env")
            break
    return os.environ.get("GOOGLE_API_KEY")
