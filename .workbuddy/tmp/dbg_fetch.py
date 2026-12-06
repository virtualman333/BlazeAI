import asyncio
import traceback

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

URL = "mysql+aiomysql://unitokenhub:unitokenhub@172.17.0.1:3306/unitokenhub?charset=utf8mb4"


async def main() -> None:
    engine = create_async_engine(URL)
    async with engine.connect() as conn:
        for table in ("api_keys", "ai_models", "bills", "tickets", "card_passwords", "usage_logs"):
            try:
                result = await conn.execute(text("SELECT * FROM " + table + " LIMIT 1"))
                rows = [dict(row._mapping) for row in result]
                print(table, "OK", len(rows))
            except Exception:
                print(table, "FAIL")
                traceback.print_exc(limit=3)
    await engine.dispose()


asyncio.run(main())
