"""逐个渠道用其上架模型探测，报告是否真的可调用。"""

import asyncio
import json
import sys

sys.path.insert(0, "/app")

import httpx
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import settings
from app.gateway.anthropic import anthropic_endpoint, anthropic_headers, openai_to_anthropic


async def call(client, provider_type, base_url, api_key, model):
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
    response = await client.post(url, headers=headers, json=body, timeout=30)
    return response.status_code, response.text[:120].replace("\n", " ")


async def main() -> None:
    engine = create_async_engine(settings.DATABASE_URL)
    async with engine.connect() as conn:
        upstreams = list(
            await conn.execute(
                text(
                    "SELECT name, provider_type, base_url, api_key_encrypted FROM upstream_configs "
                    "WHERE enabled = true ORDER BY id"
                )
            )
        )
        published = {}
        for row in upstreams:
            models = list(
                await conn.execute(
                    text(
                        "SELECT model_key FROM model_catalogs WHERE upstream_name = :n "
                        "AND published = true ORDER BY id"
                    ),
                    {"n": row[0]},
                )
            )
            published[row[0]] = [m[0] for m in models]
    await engine.dispose()

    async with httpx.AsyncClient() as client:
        for name, provider_type, base_url, api_key in upstreams:
            models = published.get(name) or []
            if not models:
                print(json.dumps({"name": name, "result": "无上架模型"}, ensure_ascii=False))
                continue
            ok = None
            for model in models[:3]:
                try:
                    status, body = await call(client, provider_type, base_url, api_key, model)
                except Exception as exc:
                    ok = {"name": name, "model": model, "error": f"{exc.__class__.__name__}"}
                    continue
                ok = {"name": name, "model": model, "status": status, "body": body}
                if status == 200:
                    break
            print(json.dumps(ok, ensure_ascii=False), flush=True)


asyncio.run(main())
