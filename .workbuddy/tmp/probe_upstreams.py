"""探测导入的上游渠道是否真的可用（每个渠道发一次最小请求）。"""

import asyncio
import json
import sys

sys.path.insert(0, "/app")

import httpx
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import settings
from app.gateway.anthropic import anthropic_endpoint, anthropic_headers, openai_to_anthropic


async def probe(client: httpx.AsyncClient, row) -> dict:
    name, provider_type, base_url, api_key, models_raw = row
    models = json.loads(models_raw or "[]")
    if not models:
        return {"name": name, "result": "无绑定模型，跳过"}
    model = models[0]

    if provider_type == "anthropic":
        url = anthropic_endpoint(base_url or "")
        headers = anthropic_headers(api_key or "")
        body = openai_to_anthropic(
            {"messages": [{"role": "user", "content": "hi"}], "max_tokens": 8}, model
        )
    else:
        base = (base_url or "").rstrip("/")
        if not base.endswith("/v1") and "/v" not in base:
            base += "/v1"
        url = f"{base}/chat/completions"
        headers = {"Authorization": f"Bearer {api_key or ''}", "Content-Type": "application/json"}
        body = {"model": model, "messages": [{"role": "user", "content": "hi"}], "max_tokens": 8}

    try:
        response = await client.post(url, headers=headers, json=body, timeout=45)
        text_body = response.text[:160].replace("\n", " ")
        return {
            "name": name,
            "type": provider_type,
            "model": model,
            "status": response.status_code,
            "body": text_body,
        }
    except Exception as exc:
        return {"name": name, "type": provider_type, "model": model, "error": f"{exc.__class__.__name__}: {exc}"}


async def main() -> None:
    engine = create_async_engine(settings.DATABASE_URL)
    async with engine.connect() as conn:
        result = await conn.execute(
            text(
                "SELECT name, provider_type, base_url, api_key_encrypted, models::text "
                "FROM upstream_configs WHERE enabled = true ORDER BY id"
            )
        )
        rows = list(result)
    await engine.dispose()

    async with httpx.AsyncClient() as client:
        for row in rows:
            info = await probe(client, row)
            print(json.dumps(info, ensure_ascii=False), flush=True)


asyncio.run(main())
