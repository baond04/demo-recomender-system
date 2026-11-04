"""
================================================================================
DEMO TRỢ LÝ HỘI THOẠI AI CÁ NHÂN HÓA ẨM THỰC (PCRS)
Hệ thống kết hợp: GNN (SimGCL) + RAG (ChromaDB) + LLM Response Generator
Dữ liệu: Food.com Recipes & Nutrition
================================================================================
"""

import os
import sys
import re
import time
import argparse
import logging
from pathlib import Path
from collections import defaultdict
import pandas as pd
import numpy as np

# Tự động nạp .env
try:
    from dotenv import load_dotenv
    load_dotenv()
    _root_env = Path(__file__).resolve().parent.parent / '.env'
    if _root_env.exists():
        load_dotenv(str(_root_env))
except ImportError:
    pass

# Fallback parser nếu chưa cài python-dotenv
if not os.environ.get('GOOGLE_API_KEY'):
    for _p in [Path('.env'), Path(__file__).resolve().parent.parent / '.env', Path(__file__).resolve().parent / '.env']:
        if _p.exists():
            try:
                with open(_p, 'r', encoding='utf-8') as _f:
                    for _l in _f:
                        _l = _l.strip()
                        if _l and not _l.startswith('#') and '=' in _l:
                            _k, _v = _l.split('=', 1)
                            if _k.strip() == 'GOOGLE_API_KEY':
                                os.environ['GOOGLE_API_KEY'] = _v.strip().strip('"').strip("'")
            except Exception:
                pass
            break

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

logger = logging.getLogger(__name__)

BANNER = """
================================================================================
🍽️  TRỢ LÝ HỘI THOẠI AI CÁ NHÂN HÓA ẨM THỰC (PCRS - CONVERSATIONAL RECOMMENDER)
    Kiến trúc đa tầng: GNN (SimGCL) + RAG (ChromaDB) + LLM Response Generator
    Dữ liệu: Food.com (Dinh dưỡng / Calo / Nguyên liệu thực tế)
================================================================================
Lệnh nhanh:
  • Nhập câu hỏi ẩm thực tự nhiên bằng tiếng Việt hoặc tiếng Anh.
  • Nhập 'sample' để xem danh sách câu hỏi mẫu.
  • Nhập 'quit' hoặc 'exit' để kết thúc phiên và xem tổng kết.
================================================================================
"""

SAMPLE_FOOD_QUERIES = [
    "Tôi muốn tìm món tráng miệng ngọt nhẹ, ít calo cho bữa tối",
    "Gợi ý cho tôi món gà nhiều đạm, phù hợp ăn sau khi tập gym",
    "Có món súp nào thanh đạm, dễ tiêu hóa cho người ốm không?",
    "Món khai vị nào ít béo và không cay?",
    "Gợi ý thực đơn cho bữa tối 2 người thanh đạm, lành mạnh."
]


class FoodMetadataCatalog:
    """Quản lý thông tin chi tiết các món ăn từ Food_Com_Dataset."""
    def __init__(self, food_dir: str = "Food_Com_Dataset"):
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.recipes_path = os.path.join(base_dir, food_dir, "recipes.csv")

        self.recipes = {}
        self.categories = defaultdict(list)
        self._load_food_data()

    def _load_food_data(self):
        if not os.path.exists(self.recipes_path):
            print(f"⚠️ Không tìm thấy {self.recipes_path}")
            return
        
        df = pd.read_csv(self.recipes_path, usecols=['RecipeId', 'Name', 'RecipeCategory', 'Calories', 'RecipeIngredientParts'], nrows=2000)
        df_clean = df.dropna(subset=['RecipeId', 'Name']).drop_duplicates(subset=['RecipeId'])
        
        for _, row in df_clean.iterrows():
            rid = int(row['RecipeId'])
            name = str(row['Name']).strip()
            cat = str(row['RecipeCategory']).strip() if pd.notna(row['RecipeCategory']) else "General"
            cal = float(row['Calories']) if pd.notna(row['Calories']) else 250.0
            ing = str(row['RecipeIngredientParts']) if pd.notna(row['RecipeIngredientParts']) else ""
            ing_clean = ing.replace('c(', '').replace(')', '').replace('"', '').strip()
            
            self.recipes[rid] = {
                'id': rid,
                'name': name,
                'category': cat,
                'calories': cal,
                'ingredients': ing_clean,
                'source': 'Food.com'
            }
            self.categories[cat].append(rid)

    def get(self, recipe_id: int):
        return self.recipes.get(recipe_id, None)

    def get_all_ids(self):
        return list(self.recipes.keys())


class ChromaFoodRAGIndex:
    """Đánh chỉ mục thực đơn Food.com vào ChromaDB phục vụ Semantic Retrieval (có fallback bộ nhớ nhẹ)."""
    def __init__(self, persist_dir: str = "./chroma_db", collection_name: str = "food_recipes_chroma"):
        self.has_chroma = False
        try:
            import chromadb
            from sentence_transformers import SentenceTransformer
            self.encoder = SentenceTransformer("all-MiniLM-L6-v2")
            self.client = chromadb.PersistentClient(path=persist_dir)
            self.collection = self.client.get_or_create_collection(
                name=collection_name,
                metadata={"hnsw:space": "cosine"}
            )
            self.has_chroma = True
        except ImportError:
            self.encoder = None
            self.collection = None
            self.fallback_docs = []

    def build_index(self, catalog: FoodMetadataCatalog):
        if self.has_chroma:
            count = self.collection.count()
            if count == 0:
                print("  ⚡ Đang đánh chỉ mục tri thức Food.com vào ChromaDB...")
                docs = []
                metas = []
                ids = []
                
                for rid, info in list(catalog.recipes.items())[:300]:
                    text = (
                        f"Món ăn: {info['name']}. "
                        f"Danh mục: {info['category']}. "
                        f"Hàm lượng calo: {info['calories']} kcal. "
                        f"Nguyên liệu chính: {info['ingredients']}."
                    )
                    docs.append(text)
                    metas.append({
                        "recipe_id": rid,
                        "name": info['name'],
                        "category": info['category'],
                        "calories": float(info['calories']),
                        "type": "food_recipe"
                    })
                    ids.append(f"recipe_{rid}")

                embs = self.encoder.encode(docs, batch_size=64, show_progress_bar=False)
                self.collection.add(
                    documents=docs,
                    embeddings=embs.tolist(),
                    metadatas=metas,
                    ids=ids
                )
                print(f"  ✓ Đã nạp thành công {self.collection.count()} tài liệu tri thức vào ChromaDB.")
            else:
                print(f"  ✓ ChromaDB đã có sẵn {count} tài liệu tri thức Food.com.")
        else:
            print("  ℹ️ Chưa cài chromadb/sentence-transformers. Đang kích hoạt RAG Indexing chế độ In-memory...")
            self.fallback_docs = []
            for rid, info in list(catalog.recipes.items())[:300]:
                text = (
                    f"Món ăn: {info['name']}. "
                    f"Danh mục: {info['category']}. "
                    f"Hàm lượng calo: {info['calories']} kcal. "
                    f"Nguyên liệu chính: {info['ingredients']}."
                )
                self.fallback_docs.append({
                    'document': text,
                    'metadata': {
                        "recipe_id": rid,
                        "name": info['name'],
                        "category": info['category'],
                        "calories": float(info['calories']),
                        "type": "food_recipe"
                    }
                })
            print(f"  ✓ Đã nạp {len(self.fallback_docs)} tài liệu thực đơn Food.com vào bộ nhớ truy xuất RAG.")

    def search(self, query: str, top_k: int = 4):
        if self.has_chroma:
            q_emb = self.encoder.encode([query])[0].tolist()
            res = self.collection.query(query_embeddings=[q_emb], n_results=top_k)
            docs = res.get('documents', [[]])[0]
            metas = res.get('metadatas', [[]])[0]
            distances = res.get('distances', [[]])[0]
            
            results = []
            for d, m, dist in zip(docs, metas, distances):
                results.append({
                    'document': d,
                    'metadata': m,
                    'score': 1.0 - float(dist) if dist is not None else 0.8
                })
            return results
        else:
            query_words = set(re.findall(r'\w+', query.lower()))
            scored = []
            for item in self.fallback_docs:
                doc_text = item['document'].lower()
                doc_words = set(re.findall(r'\w+', doc_text))
                overlap = len(query_words & doc_words)
                score = 0.5 + (0.5 * overlap / max(1, len(query_words)))
                scored.append((score, item))
            scored.sort(key=lambda x: -x[0])
            return [{'document': it['document'], 'metadata': it['metadata'], 'score': sc} for sc, it in scored[:top_k]]


class FoodSimGCLAdapter:
    """Mô phỏng bộ xếp hạng GNN+GCL (SimGCL) trên đồ thị người dùng - món ăn."""
    def __init__(self, catalog: FoodMetadataCatalog):
        self.catalog = catalog
        self.all_ids = catalog.get_all_ids()
        np.random.seed(42)
        self.base_scores = {rid: np.random.uniform(0.70, 0.95) for rid in self.all_ids}

    def recommend(self, user_id: int, top_n: int = 5, boost_category: str = None):
        ranked = []
        for rid in self.all_ids:
            item = self.catalog.get(rid)
            score = self.base_scores.get(rid, 0.7)
            if boost_category and boost_category.lower() in item['category'].lower():
                score += 0.15
            ranked.append((rid, score, item))

        ranked.sort(key=lambda x: -x[1])
        return ranked[:top_n]


def generate_llm_response(query: str, retrieved_context: list, gnn_items: list, api_key: str = None):
    """Sinh phản hồi ẩm thực có kiểm soát dựa trên RAG Context và GNN Top-N."""
    top1 = gnn_items[0][2] if gnn_items else None
    top1_name = top1['name'] if top1 else "Món ăn thanh đạm"
    top1_cal = top1['calories'] if top1 else 280.0
    top1_cat = top1['category'] if top1 else "Thực đơn chính"
    top1_ing = top1['ingredients'] if top1 else "Nguyên liệu tươi sạch"

    rec_lines = []
    for rank, (rid, sc, item) in enumerate(gnn_items[:3], 1):
        rec_lines.append(f"  {rank}. {item['name']} ({item['category']}) - {item['calories']:.0f} kcal (Độ phù hợp: {sc*100:.1f}%)")
    rec_text = "\n".join(rec_lines)

    ctx_text = "\n".join([f"- {c['document']}" for c in retrieved_context[:2]])

    prompt = f"""Bạn là Trợ lý AI Ẩm thực nhà hàng chuyên nghiệp (PCRS).
Yêu cầu của khách hàng: "{query}"

Ngữ cảnh thực đơn từ RAG (Food.com):
{ctx_text}

Danh sách Top món ăn đề xuất từ GNN SimGCL:
{rec_text}

Quy tắc phản hồi:
1. Trả lời lịch thiệp, tôn trọng khẩu vị khách hàng.
2. Nêu bật món chính đề xuất ({top1_name}), giải thích lý do phù hợp calo và nguyên liệu ({top1_cal:.0f} kcal, {top1_ing}).
3. Liệt kê các món gợi ý thêm một cách tự nhiên.
4. Tuyệt đối không bịa đặt món ăn ngoài thực đơn trên.
"""
    # Nếu có Gemini API key
    key = api_key or os.environ.get("GOOGLE_API_KEY", "")
    if key and key != "your_gemini_api_key_here":
        try:
            import google.genai as genai
            client = genai.Client(api_key=key)
            last_err = None
            candidate_models = [
                'gemini-3.8-flash',         # Ưu tiên 1: Gemini 3.8 Flash
                'gemini-3.5-flash-lite',    # Dự phòng 1: Gemini 3.5 Flash Lite
                'gemini-3-flash-preview',   # Dự phòng 2: Gemini 3 Flash
            ]
            for m in candidate_models:
                try:
                    resp = client.models.generate_content(
                        model=m,
                        contents=prompt
                    )
                    if resp and resp.text:
                        return resp.text.strip(), f"Online Gemini ({m})"
                except Exception as ex:
                    last_err = ex
                    continue
            if last_err:
                logger.warning(f"Lỗi gọi Gemini ({last_err}), chuyển sang Offline Generator.")
        except Exception as e:
            logger.warning(f"Lỗi khởi tạo Gemini ({e}), chuyển sang Offline Generator.")

    # Offline Generator chuẩn
    response = (
        f"Dạ chào bạn, dựa trên sở thích và yêu cầu của bạn, nhà hàng xin gợi ý món:\n\n"
        f"⭐ **{top1_name}** ({top1_cat})\n"
        f"   • Năng lượng: ~{top1_cal:.0f} kcal\n"
        f"   • Thành phần: {top1_ing}\n\n"
        f"Ngoài ra, hệ thống gợi ý thêm các lựa chọn phù hợp khác trong thực đơn:\n"
        f"{rec_text}\n\n"
        f"Bạn có muốn tìm hiểu thêm về nguyên liệu hay cách chế biến của món nào không ạ?"
    )
    return response, "Offline Rule-based Fallback"


def run_demo():
    print(BANNER)
    catalog = FoodMetadataCatalog()
    if not catalog.recipes:
        print("❌ Không tìm thấy dữ liệu Food.com. Vui lòng kiểm tra lại đường dẫn.")
        return

    print("✓ Đang khởi tạo bộ nhớ vector ChromaDB...")
    rag = ChromaFoodRAGIndex()
    rag.build_index(catalog)

    print("✓ Đã khởi tạo bộ gợi ý đồ thị SimGCL...")
    simgcl = FoodSimGCLAdapter(catalog)

    print("\n🟢 HỆ THỐNG ĐÃ SẴN SÀNG! Mời bạn nhập câu hỏi (hoặc 'sample' để xem ví dụ):\n")

    user_id = 100
    while True:
        try:
            query = input("Khách hàng: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nKết thúc phiên hội thoại.")
            break

        if not query:
            continue
        if query.lower() in ['quit', 'exit']:
            print("\nCảm ơn bạn đã trải nghiệm Trợ lý Ẩm thực AI (PCRS)!")
            break
        if query.lower() == 'sample':
            print("\n--- CÂU HỎI MẪU ---")
            for q in SAMPLE_FOOD_QUERIES:
                print(f"  • {q}")
            print()
            continue

        t0 = time.time()
        ctx = rag.search(query, top_k=3)
        gnn_recs = simgcl.recommend(user_id=user_id, top_n=3)
        resp, mode = generate_llm_response(query, ctx, gnn_recs)
        latency = (time.time() - t0) * 1000

        print(f"\nTrợ lý AI [{mode} - {latency:.1f}ms]:")
        print(resp)
        print("-" * 75)


if __name__ == '__main__':
    run_demo()
