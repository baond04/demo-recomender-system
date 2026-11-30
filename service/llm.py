"""M9: gọi Gemini sinh câu trả lời. Không có khóa hoặc lỗi mạng thì trả None để dùng câu mẫu dự phòng."""
from __future__ import annotations

import re
from functools import lru_cache
from typing import NamedTuple

from crs.rag import load_api_key
from service.config import GEMINI_MODEL, LLM_DISABLED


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

    from crs.run_redial import choose_model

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
    from crs.run_redial import GEMINI_ORDER, llm_config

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
