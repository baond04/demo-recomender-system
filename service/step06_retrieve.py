"""Bước 6. Xếp hạng tài liệu bằng BM25 và E5, hợp nhất RRF₁."""
import numpy as np

from service.retrieval import ranks_of, rrf
from service.schemas import ChatRequest
from service.step04_index import MenuIndex
from service.step05_preprocess import canonical, mentioned_dishes


def search(index: MenuIndex, query: str) -> list[int]:
    """Chỉ trả thứ hạng. Dùng BM25 riêng khi chỉ mục vector chưa sẵn sàng."""
    if not index.docs:
        return []
    ranks = [ranks_of(index.bm25.scores([query])[0])]
    if index.ready and index.ids:
        ranks.append(ranks_of(index.query(index.encode_query(query))))
    return np.argsort(-rrf(ranks), kind="stable").tolist()


def build_query(req: ChatRequest) -> str:
    """M6: câu có từ chỉ trỏ ("món đó có cay không") được ghép tên món được trỏ tới, để truy xuất đúng món."""
    names = {i.id: i.name for i in req.menu}
    return " ".join([*(names[i] for i in mentioned_dishes(req) if i in names), canonical(req.message)])
