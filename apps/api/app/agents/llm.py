"""Agent 的 LLM 调用：自定义接入（OpenAI 兼容）与平台模型库两种来源。

平台模型库这条路是 Agent 模式的核心：用户在界面上选一个已上架的文本模型，
Agent 就用它拆解目标、写每一步的提示词。上游可能是 OpenAI 协议也可能是
Anthropic 协议，所以这里复用网关那套适配，而不是只认 `/chat/completions`。
"""

import json
import re

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.gateway.anthropic import (
    anthropic_endpoint,
    anthropic_headers,
    anthropic_to_openai,
    openai_to_anthropic,
)
from app.models.catalog import ModelCatalog
from app.models.gateway import UpstreamConfig
from app.services.apiproxy import pick_upstream, upstream_endpoint


class LLMError(Exception):
    pass


def parse_json_content(content: str) -> dict:
    """把 LLM 的文本输出解析成 JSON 对象（兼容 ```json 包裹与前后废话）。"""
    text = (content or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        # 有些模型会在 JSON 前后带一句解释：把最外层的 {...} 抠出来再试一次
        match = re.search(r"\{.*\}", text, re.S)
        if not match:
            raise LLMError(f"LLM 输出不是合法 JSON: {text[:200]}") from None
        try:
            parsed = json.loads(match.group(0))
        except json.JSONDecodeError as exc:
            raise LLMError(f"LLM 输出不是合法 JSON: {text[:200]}") from exc
    if not isinstance(parsed, dict):
        raise LLMError("LLM 输出必须是 JSON 对象")
    return parsed


async def chat_json(
    base_url: str,
    api_key: str | None,
    model: str,
    system: str,
    user: str,
    timeout: float = 120.0,
) -> dict:
    """调用自定义接入的 OpenAI 兼容端点并解析为 JSON。"""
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

    return parse_json_content(content)


async def chat_json_via_catalog(
    db: AsyncSession,
    model_key: str,
    system: str,
    user: str,
    timeout: float = 120.0,
) -> dict:
    """用平台模型库里已上架的文本模型调用，并解析为 JSON。

    走的是与 `/v1/chat/completions` 同一套上游选择与协议适配，只是调用方是 Agent 自己。
    """
    catalog = (
        await db.execute(
            select(ModelCatalog).where(
                ModelCatalog.model_key == model_key,
                ModelCatalog.kind == "text",
                ModelCatalog.published.is_(True),
            )
        )
    ).scalar_one_or_none()
    if catalog is None:
        raise LLMError(f"模型 {model_key} 未上架或不是文本模型")

    upstream = await pick_upstream(db, catalog)
    if upstream is None:
        raise LLMError(f"模型 {model_key} 暂无可用上游")

    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
    upstream_model = catalog.upstream_model or catalog.model_key

    if upstream.provider_type == "anthropic":
        url = anthropic_endpoint(upstream.base_url or "")
        headers = anthropic_headers(upstream.api_key_encrypted or "")
        body = openai_to_anthropic({"messages": messages, "max_tokens": 2048}, upstream_model)
    else:
        url = upstream_endpoint(upstream.base_url or "", "chat/completions")
        headers = {
            "Authorization": f"Bearer {upstream.api_key_encrypted or ''}",
            "Content-Type": "application/json",
        }
        body = {"model": upstream_model, "messages": messages, "temperature": 0.7}

    async with httpx.AsyncClient(timeout=timeout) as client:
        try:
            response = await client.post(url, headers=headers, json=body)
        except httpx.HTTPError as exc:
            raise LLMError(f"LLM 请求失败: {exc}") from exc

    if response.status_code >= 400:
        raise LLMError(f"LLM 返回 {response.status_code}: {response.text[:300]}")
    try:
        data = response.json()
    except ValueError as exc:
        raise LLMError("LLM 响应不是合法 JSON") from exc

    if upstream.provider_type == "anthropic":
        data = anthropic_to_openai(data)

    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMError("LLM 响应缺少 choices/message/content") from exc

    return parse_json_content(content)


async def list_llm_models(db: AsyncSession) -> list[dict]:
    """可选的驱动模型：已上架的文本模型。"""
    rows = (
        await db.execute(
            select(ModelCatalog)
            .where(ModelCatalog.kind == "text", ModelCatalog.published.is_(True))
            .order_by(ModelCatalog.sort_order, ModelCatalog.id)
        )
    ).scalars().all()
    return [
        {
            "model": item.model_key,
            "label": item.display_name,
            "upstream": item.upstream_name,
            "description": item.description,
        }
        for item in rows
    ]
