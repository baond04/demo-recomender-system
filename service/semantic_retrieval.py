"""Bước (4) trên Hình 2.1: TRUY XUẤT NGỮ NGHĨA (khối M6).

Đầu vào: câu hỏi (ghép thêm tên món khách đang trỏ tới), chỉ mục của bước (2).
Xử lý  : nhúng câu hỏi bằng E5 (tiền tố "query: ") -> hỏi ChromaDB lấy cosine với mọi đoạn; song song điểm BM25 trên cùng tài liệu
         -> trộn hai thứ hạng bằng RRF -> MMR chọn 3 đoạn vừa liên quan vừa không trùng ý trong 20 tài liệu đầu.
Đầu ra : thứ tự mọi tài liệu theo mức liên quan (dùng ở bước 5) và 3 đoạn ngữ cảnh (khối 3 của prompt ở bước 6).
"""
from __future__ import annotations

import numpy as np

from crs.retrieval import ranks_of, rrf
from service.query_preprocessing import mentioned_dishes
from service.schemas import ChatRequest
from service.vector_index import MenuIndex


def search(index: MenuIndex, query: str) -> tuple[list[int], np.ndarray | None, np.ndarray | None]:
    """Thứ tự chỉ số tài liệu theo RRF(BM25, cosine E5 từ ChromaDB), vector câu hỏi và ma trận vector tài liệu (để chạy MMR).
    ChromaDB hoặc E5 không dùng được thì chỉ xếp theo BM25, hai giá trị sau là None."""
    ranks = [ranks_of(index.bm25.scores([query])[0])]
    qv = emb = None
    if index.ready and index.ids:
        qv = index.encode_query(query)
        sims, emb = index.query(qv)
        ranks.append(ranks_of(sims))
    return list(np.argsort(-rrf(ranks))), qv, emb


def mmr(query: np.ndarray, docs: np.ndarray, n: int, lam: float = 0.7) -> list[int]:
    """Maximal Marginal Relevance: chọn lần lượt đoạn có điểm lam * sim(câu hỏi, đoạn) - (1 - lam) * max sim(đoạn, đoạn đã chọn).
    Vector đã chuẩn hóa L2 nên tích vô hướng = cosine. lam = 0,7: ưu tiên liên quan nhưng phạt đoạn trùng ý đoạn đã chọn."""
    rel = docs @ query
    sim = docs @ docs.T
    chosen: list[int] = []
    rest = list(range(len(docs)))
    while rest and len(chosen) < n:
        penalty = sim[rest][:, chosen].max(axis=1) if chosen else np.zeros(len(rest))
        chosen.append(rest.pop(int(np.argmax(lam * rel[rest] - (1 - lam) * penalty))))
    return chosen

def build_query(req: ChatRequest) -> str:
    """M6: câu có từ chỉ trỏ ("món đó có cay không") được ghép tên món được trỏ tới, để truy xuất đúng món."""
    names = {i.id: i.name for i in req.menu}
    return " ".join([*(names[i] for i in mentioned_dishes(req) if i in names), req.message])


def retrieve_context(index: MenuIndex, query: str, n: int = 3) -> tuple[list[str], list[int]]:
    """M6: lấy 20 tài liệu đầu theo RRF, chọn n đoạn đa dạng bằng MMR. Trả (đoạn văn, thứ tự toàn bộ tài liệu)."""
    order, qv, emb = search(index, query)
    top = order[:20]
    chosen = mmr(qv, emb[top], n) if qv is not None else list(range(n))
    return [index.docs[top[k]] for k in chosen if k < len(top)], order
