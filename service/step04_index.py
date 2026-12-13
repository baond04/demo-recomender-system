"""Bước 4: VECTOR EMBEDDING -> VECTOR DB (ChromaDB).

Đầu vào: thực đơn BE gửi (mỗi món một đoạn văn) + các mục thông tin nhà hàng: service/data/restaurant_info.md, trong đó giờ mở
         cửa, địa chỉ, điện thoại, quy định lấy theo trang Cài đặt của BE (restaurant_docs).
Xử lý  : nhúng từng đoạn bằng multilingual-e5-small (tiền tố "passage: ", chuẩn hóa L2) rồi lưu vào ChromaDB: mỗi đoạn là một bản
         ghi (id, vector 384 chiều, văn bản, metadata), khoảng cách cosine, lưu xuống đĩa (CHROMA_DIR) nên khởi động lại service
         không phải nhúng lại. Thực đơn đổi thì chỉ nhúng và upsert đoạn đổi, xóa đoạn của món đã bỏ.
         Song song dựng chỉ mục từ khóa BM25 trên cùng các đoạn (ChromaDB không có BM25; dựng trong RAM, vài mili giây).
Đầu ra : MenuIndex (docs, ids, bm25, collection), dùng ở bước 6.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np

from service.retrieval import BM25
from service.config import CHROMA_DIR, EMBED_MODEL
from service.schemas import MenuItem
from service.step01_data import item_to_text, item_meta

COLLECTION = "restaurant_docs"


class MenuIndex:
    """Tài liệu = món trong thực đơn + các mục thông tin nhà hàng; vector nằm trong ChromaDB, BM25 trong RAM."""

    def __init__(self, info_blocks: list[str], path: str | Path = CHROMA_DIR):
        self.info_blocks = list(info_blocks)
        self.path = Path(path)
        self.hash: str | None = None
        self.ids: list[str] = []
        self.docs: list[str] = []
        self.n_items = 0  # n_items đoạn đầu là món (bước 8 dựa vào điều này)
        self.bm25: BM25 | None = None
        self.encoder = None
        self.collection = None
        self.ready = False  # True: ChromaDB và E5 dùng được; False: bước 6 chỉ dùng BM25
        self.embed_error: str | None = None
        self.last_encoded = 0  # số đoạn vừa phải nhúng lại ở lần đồng bộ gần nhất

    def _encoder(self):
        if self.encoder is None:
            from sentence_transformers import SentenceTransformer

            self.encoder = SentenceTransformer(EMBED_MODEL, device="cpu")
        return self.encoder

    def _collection(self):
        if self.collection is None:
            import chromadb

            client = chromadb.PersistentClient(path=str(self.path), settings=chromadb.Settings(anonymized_telemetry=False))
            meta = {"hnsw:space": "cosine", "embed_model": EMBED_MODEL}
            # embedding_function=None: vector do service tự tính bằng E5, ChromaDB chỉ lưu và tìm
            col = client.get_or_create_collection(COLLECTION, embedding_function=None, metadata=meta)
            if (col.metadata or {}).get("embed_model") != EMBED_MODEL:  # vector của mô hình nhúng khác thì không dùng chung được
                client.delete_collection(COLLECTION)
                col = client.create_collection(COLLECTION, embedding_function=None, metadata=meta)
            self.collection = col
        return self.collection

    def _sync(self, metas: list[dict]) -> int:
        """Đồng bộ ChromaDB với tài liệu hiện tại: nhúng + upsert đoạn mới hoặc đã đổi, xóa đoạn không còn. Trả số đoạn đã nhúng."""
        col = self._collection()
        stored = col.get(include=["documents"])
        have = dict(zip(stored["ids"], stored["documents"]))
        todo = [k for k, (i, d) in enumerate(zip(self.ids, self.docs)) if have.get(i) != d]
        if todo:
            emb = self._encoder().encode(["passage: " + self.docs[k] for k in todo], normalize_embeddings=True)
            col.upsert(ids=[self.ids[k] for k in todo], documents=[self.docs[k] for k in todo],
                       metadatas=[metas[k] for k in todo], embeddings=emb.tolist())
        stale = sorted(set(have) - set(self.ids))
        if stale:
            col.delete(ids=stale)
        self._encoder()  # bước 6 cần E5 để nhúng câu hỏi, kể cả khi không đoạn nào phải nhúng lại
        return len(todo)

    def rebuild_if_changed(self, menu: list[MenuItem], info_blocks: list[str] | None = None) -> None:
        """Gọi mỗi lượt chat: thực đơn và thông tin quán không đổi (so mã băm) thì không làm gì."""
        if info_blocks is not None:
            self.info_blocks = list(info_blocks)
        ids = [f"item-{i.id}" for i in menu] + [f"info-{b.splitlines()[0].strip()}" for b in self.info_blocks]
        docs = [item_to_text(i) for i in menu] + self.info_blocks
        h = hashlib.sha256("\n".join(ids + docs).encode()).hexdigest()
        if h == self.hash:
            return
        metas = [item_meta(i) for i in menu] + [{"kind": "info", "title": b.splitlines()[0].strip()} for b in self.info_blocks]
        self.hash, self.ids, self.docs, self.n_items, self.bm25 = h, ids, docs, len(menu), BM25(docs)
        try:
            self.last_encoded = self._sync(metas)
            self.ready, self.embed_error = True, None
        except Exception as e:  # noqa: BLE001 - không mở được ChromaDB hoặc không tải được E5 thì bước 6 chỉ dùng BM25
            self.ready, self.embed_error = False, str(e)[:160]

    def encode_query(self, text: str) -> np.ndarray:
        return self._encoder().encode(["query: " + text], normalize_embeddings=True)[0]

    def query(self, qv: np.ndarray) -> np.ndarray:
        """Đổi khoảng cách cosine sang điểm theo thứ tự tài liệu ban đầu."""
        res = self.collection.query(query_embeddings=[qv.tolist()], n_results=len(self.ids), include=["distances"])
        pos = {doc_id: k for k, doc_id in enumerate(self.ids)}
        sims = np.full(len(self.ids), -1.0, dtype=np.float32)
        for doc_id, distance in zip(res["ids"][0], res["distances"][0]):
            if doc_id in pos:
                sims[pos[doc_id]] = 1.0 - distance
        return sims

    def stats(self) -> dict:
        return {"backend": "ChromaDB", "collection": COLLECTION, "path": str(self.path), "documents": len(self.docs),
                "items": self.n_items, "ready": self.ready, "error": self.embed_error}
