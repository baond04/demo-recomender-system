"""M4 + M6: chỉ mục thực đơn và truy xuất lai BM25 + E5 trộn bằng RRF."""
from __future__ import annotations

import hashlib

import numpy as np

from crs.retrieval import BM25, ranks_of, rrf
from service.config import EMBED_MODEL
from service.schemas import MenuItem


def item_to_text(it: MenuItem) -> str:
    spicy = f"cay mức {it.spicy_level}/3" if it.spicy_level else "không cay"
    status = "" if it.is_available else " Hôm nay đang hết món."  # để LLM trả lời đúng câu "còn món X không"
    return f"{it.name}. {it.category}. {it.description or ''}. Thẻ: {', '.join(it.tags)}. {spicy.capitalize()}. Giá {it.price} đồng.{status}"


class MenuIndex:
    """Tài liệu = món trong thực đơn + các đoạn thông tin nhà hàng. Dựng lại khi thực đơn đổi (so hash)."""

    def __init__(self, info_blocks: list[str]):
        self.info_blocks = info_blocks
        self.hash: str | None = None
        self.docs: list[str] = []
        self.n_items = 0
        self.bm25: BM25 | None = None
        self.encoder = None
        self.emb: np.ndarray | None = None
        self.embed_error: str | None = None

    def rebuild_if_changed(self, menu: list[MenuItem]) -> None:
        docs = [item_to_text(i) for i in menu] + self.info_blocks
        h = hashlib.sha256("\n".join(docs).encode()).hexdigest()
        if h == self.hash:
            return
        self.hash, self.docs, self.n_items, self.bm25, self.emb = h, docs, len(menu), BM25(docs), None
        try:
            if self.encoder is None:
                from sentence_transformers import SentenceTransformer

                self.encoder = SentenceTransformer(EMBED_MODEL, device="cpu")
            self.emb = self.encoder.encode(["passage: " + d for d in docs], normalize_embeddings=True)
        except Exception as e:  # noqa: BLE001 - không tải được mô hình nhúng thì chỉ dùng BM25
            self.embed_error = str(e)[:120]

    def search(self, query: str) -> tuple[list[int], np.ndarray | None]:
        """Thứ tự chỉ số tài liệu theo RRF, và vector câu hỏi (None nếu không có E5) để chạy MMR."""
        ranks = [ranks_of(self.bm25.scores([query])[0])]
        qv = None
        if self.emb is not None:
            qv = self.encoder.encode(["query: " + query], normalize_embeddings=True)[0]
            ranks.append(ranks_of(self.emb @ qv))
        return list(np.argsort(-rrf(ranks))), qv
