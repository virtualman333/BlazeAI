import asyncio
import json
import sys

sys.path.insert(0, "/app")

import httpx
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import settings
from app.gateway.anthropic import anthropic_endpoint, anthropic_headers, openai_to_anthropic


async def main() -> None:
    engine = create_async_engine(settings.DATABASE_URL)
    async with engine.connect() as conn:
        rows = list(
            await conn.execute(
                text(
                    "SELECT name, provider_type, base_url, api_key_encrypted FROM upstream_configs "
                    "WHERE enabled = true AND provider_type = 'anthropic' ORDER BY id"
                )
            )
        )
    await engine.dispose()

    async with httpx.AsyncClient(timeout=60) as client:
        for name, provider_type, base_url, api_key in rows:
            url = anthropic_endpoint(base_url or "")
            body = openai_to_anthropic(
                {"messages": [{"role": "user", "content": "hi"}], "max_tokens": 8},
                "claude-sonnet-4-5",
            )
            try:
                response = await client.post(url, headers=anthropic_headers(api_key or ""), json=body)
                print(
                    json.dumps(
                        {
                            "name": name,
                            "url": url,
                            "status": response.status_code,
                            "body": response.text[:140].replace("\n", " "),
                        },
                        ensure_ascii=False,
                    ),
                    flush=True,
                )
            except Exception as exc:
                print(
                    json.dumps(
                        {"name": name, "url": url, "error": f"{exc.__class__.__name__}: {exc}"},
                        ensure_ascii=False,
                    ),
                    flush=True,
                )


asyncio.run(main())
