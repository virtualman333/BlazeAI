import asyncio
import json
import sys

sys.path.insert(0, "/app")

import httpx
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import settings


async def main() -> None:
    engine = create_async_engine(settings.DATABASE_URL)
    async with engine.connect() as conn:
        row = (
            await conn.execute(
                text(
                    "SELECT name, base_url, api_key_encrypted FROM upstream_configs "
                    "WHERE name = :n"
                ),
                {"n": "xiaomi账号"},
            )
        ).first()
    await engine.dispose()

    name, base_url, api_key = row
    base = (base_url or "").rstrip("/")
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.get(
            f"{base}/models", headers={"Authorization": f"Bearer {api_key}"}
        )
        print("status", response.status_code)
        try:
            data = response.json()
            ids = [item.get("id") for item in (data.get("data") or [])]
            print("models:", ids[:40])
        except Exception:
            print(response.text[:300])


asyncio.run(main())
