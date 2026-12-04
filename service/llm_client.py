"""Bước (7) trên Hình 2.1: LLM GEMINI + HẬU KIỂM (khối M9).

Đầu vào: prompt của bước (6).
Xử lý  : gọi Gemini (hết lượt thì thử model khác) -> tách REPLY và ITEMS -> hậu kiểm: chỉ giữ tên món có trong khối 4.
Đầu ra : câu trả lời; không có khóa hoặc lỗi mạng thì trả None để main dùng câu mẫu dự phòng."""
from __future__ import annotations

import os
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

from service.config import GEMINI_MODEL, LLM_DISABLED

GEMINI_ORDER = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.5-flash"]


def load_api_key() -> str | None:
    """Khóa Gemini: biến môi trường, hoặc file .env tìm từ thư mục code đi lên. Không bao giờ in giá trị."""
    from dotenv import load_dotenv

    root = Path(__file__).resolve().parent.parent
    for p in [root, *root.parents]:
        if (p / ".env").exists():
            load_dotenv(p / ".env")
            break
    return os.environ.get("GOOGLE_API_KEY")


def llm_config(model: str):
    from google.genai import types

    cfg = types.GenerateContentConfig(temperature=0.2, max_output_tokens=800)
    # Tắt bớt suy luận nội bộ để token đầu ra dành cho câu trả lời; mức hỗ trợ khác nhau theo model
    cfg.thinking_config = types.ThinkingConfig(thinking_level="minimal" if "3.5" in model else "low")
    return cfg


def choose_model(client, wanted: str | None) -> str:
    """Danh sách của API có thể còn model đã ngừng phục vụ, nên phải gọi thử mới biết model dùng được."""
    tried = {}
    for name in [wanted] if wanted else GEMINI_ORDER:
        try:
            if client.models.generate_content(model=name, contents="Say OK.", config=llm_config(name)).text:
                return name
            tried[name] = "empty"
        except Exception as e:  # noqa: BLE001 - chỉ để báo model nào không dùng được
            tried[name] = str(e)[:100]
    raise SystemExit(f"Không gọi được model Gemini nào: {tried}")


class LlmClient(NamedTuple):
    client: object | None
    model: str | None
    error: str | None


@lru_cache(maxsize=1)
def get_llm_client() -> LlmClient:
    key = None if LLM_DISABLED else load_api_key()
    if not key:
        return LlmClient(None, None, "không có GOOGLE_API_KEY")
    from google import genai
    from google.genai import types

    try:
        client = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=20000))
        return LlmClient(client, choose_model(client, GEMINI_MODEL), None)
    except BaseException as e:  # noqa: BLE001 - choose_model dừng bằng SystemExit khi không model nào dùng được
        return LlmClient(None, None, str(e)[:160])


def llm_status() -> str:
    """Cho /health: không tự khởi tạo client (tránh gọi mạng khi chỉ kiểm tra sống)."""
    if get_llm_client.cache_info().currsize == 0:
        return "chưa khởi tạo"
    c = get_llm_client()
    return c.model or c.error


_active: str | None = None  # model đang dùng; đổi sang model khác khi model này hết hạn mức


def generate(prompt: str) -> tuple[str | None, str]:
    """Trả (văn bản hoặc None, nhãn model đã dùng). Hết hạn mức (429) thì thử lần lượt các model còn lại,
    vì hạn mức gói miễn phí tính riêng cho từng model; mọi model đều hết thì trả None để dùng câu mẫu."""
    global _active
    c = get_llm_client()
    if c.client is None:
        return None, f"fallback ({c.error})"
    err = ""
    for model in dict.fromkeys([_active or c.model, c.model, *GEMINI_ORDER]):
        try:
            r = c.client.models.generate_content(model=model, contents=prompt, config=llm_config(model))
            _active = model
            return (r.text or None), model
        except Exception as e:  # noqa: BLE001
            err = str(e)[:80]
            if "429" not in err and "RESOURCE_EXHAUSTED" not in err:
                break  # lỗi khác (mạng, khóa sai): đổi model không giúp được
    return None, f"fallback ({err})"


def parse_reply(text: str) -> tuple[str, list[str]]:
    """Tách 'REPLY: ...' và 'ITEMS: a; b' theo định dạng prompt yêu cầu."""
    reply = re.search(r"REPLY\s*:\s*(.+?)(?:\n\s*ITEMS\s*:|$)", text, flags=re.S | re.I)
    names = re.search(r"ITEMS\s*:\s*(.*)$", text, flags=re.S | re.I)
    listed = names.group(1).split(";") if names else []
    return (reply.group(1).strip() if reply else text.strip()), [n.strip(" -*") for n in listed if n.strip(" -*")]


def ground_items(mentioned: list[str], catalog: dict[str, int]) -> tuple[list[int], list[str]]:
    """Hậu kiểm: chỉ giữ tên món có trong danh sách gợi ý (so khớp sau chuẩn hóa chữ thường, NFC, khoảng trắng).
    catalog: tên đã chuẩn hóa -> id. Trả (id giữ lại theo thứ tự, tên bị bỏ vì ngoài danh sách)."""
    kept, dropped = [], []
    for name in mentioned:
        key = " ".join(unicodedata.normalize("NFC", name).lower().split())
        if key in catalog and catalog[key] not in kept:
            kept.append(catalog[key])
        elif key not in catalog:
            dropped.append(name)
    return kept, dropped
