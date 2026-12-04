"""Cấu hình AI service: mọi biến môi trường đọc ở một chỗ."""
from __future__ import annotations

import os
from pathlib import Path

INTERNAL_KEY = os.environ.get("AI_INTERNAL_KEY", "dev-internal-key")  # BE gửi trong header X-Internal-Key
EMBED_MODEL = "intfloat/multilingual-e5-small"  # mô hình nhúng của bước (2) và (4), trộn RRF với BM25
LLM_DISABLED = bool(os.environ.get("AI_DISABLE_LLM"))  # test bật để không tốn hạn mức Gemini
GEMINI_MODEL = os.environ.get("GEMINI_MODEL")  # None: tự chọn model còn dùng được
RESTAURANT_INFO = Path(__file__).parent / "data" / "restaurant_info.md"
# Thư mục ChromaDB (Vector DB của bước 2); trong Docker đặt CHROMA_DIR=/data/chroma trên volume để giữ qua các lần khởi động lại
CHROMA_DIR = Path(os.environ.get("CHROMA_DIR", Path(__file__).parent / "data" / "chroma"))
