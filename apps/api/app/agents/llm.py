"""OpenAI 兼容 Chat Completions 客户端，用于 Agent 场景规划。"""

import json
import re

import httpx


class LLMError(Exception):
    pass


async def chat_json(
    base_url: str,
    api_key: str | None,
    model: str,
    system: str,
    user: str,
    timeout: float = 120.0,
) -> dict:
    """调用 LLM 并解析为 JSON 对象。兼容 markdown 代码块与直接 JSON 输出。"""
    url = base_url.rstrip("/") + "/chat/completions"
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": 0.7,
        "response_format": {"type": "json_object"},
    }

    async with httpx.AsyncClient(timeout=timeout) as client:
        try:
            resp = await client.post(url, headers=headers, json=payload)
        except httpx.HTTPError as exc:
            raise LLMError(f"LLM 请求失败: {exc}") from exc
        if resp.status_code >= 400:
            raise LLMError(f"LLM 返回 {resp.status_code}: {resp.text[:300]}")
        try:
            body = resp.json()
        except ValueError as exc:
            raise LLMError("LLM 响应不是合法 JSON") from exc

    try:
        content = body["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMError("LLM 响应缺少 choices/message/content") from exc

    text = content.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as exc:
        raise LLMError(f"LLM 输出不是合法 JSON: {text[:200]}") from exc
    if not isinstance(parsed, dict):
        raise LLMError("LLM 输出必须是 JSON 对象")
    return parsed
