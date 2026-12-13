"""Truy xuất dùng chung cho thực nghiệm (crs.run_vi_rag) và AI service: BM25 và trộn thứ hạng RRF."""
from __future__ import annotations

import numpy as np

RRF_K = 60  # hằng số của Reciprocal Rank Fusion (Cormack et al., 2009)


class BM25:
    """Okapi BM25 trên âm tiết (tiếng Việt viết tách âm tiết bằng khoảng trắng). k1=1,5, b=0,75.

    Điểm(q, d) = sum_{từ t thuộc q} idf(t) * tf(t, d) * (k1 + 1) / (tf(t, d) + k1 * (1 - b + b * |d| / độ dài trung bình)).
    Từ hiếm (idf cao) xuất hiện nhiều trong tài liệu ngắn thì điểm cao. Mạnh khi khách gõ đúng tên món, yếu khi diễn đạt khác chữ.
    """

    def __init__(self, docs: list[str], k1: float = 1.5, b: float = 0.75):
        from sklearn.feature_extraction.text import CountVectorizer

        self.vec = CountVectorizer(token_pattern=r"(?u)\b\w+\b", lowercase=True)
        tf = self.vec.fit_transform(docs).tocsc().astype(np.float32)
        n, dl = tf.shape[0], np.asarray(tf.sum(axis=1)).ravel()
        df = np.diff(tf.indptr)
        self.idf = np.log(1 + (n - df + 0.5) / (df + 0.5)).astype(np.float32)
        tf = tf.tocoo()
        denom = tf.data + k1 * (1 - b + b * dl[tf.row] / dl.mean())
        from scipy import sparse

        self.w = sparse.csr_matrix((tf.data * (k1 + 1) / denom * self.idf[tf.col], (tf.row, tf.col)), shape=tf.shape).T.tocsr()

    def scores(self, queries: list[str]) -> np.ndarray:
        q = (self.vec.transform(queries) > 0).astype(np.float32)
        return np.asarray((q @ self.w).todense())


def ranks_of(scores: np.ndarray) -> np.ndarray:
    """Thứ hạng (bắt đầu từ 1) của từng phần tử theo điểm giảm dần, trên trục cuối."""
    return np.argsort(np.argsort(-scores, axis=-1), axis=-1) + 1


def rrf(rank_lists: list[np.ndarray]) -> np.ndarray:
    """RRF(d) = sum_r 1 / (RRF_K + rank_r(d)); không cần chuẩn hóa thang điểm giữa các bộ truy xuất.
    Ví dụ món A hạng 1 theo BM25, hạng 3 theo E5: 1/61 + 1/63 = 0,0323; món B hạng 2 ở cả hai: 2/62 = 0,0323."""
    return sum(1.0 / (RRF_K + r) for r in rank_lists)
