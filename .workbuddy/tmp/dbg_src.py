import asyncio
import sys
import traceback

sys.path.insert(0, "/app")

from scripts.migrate_unitoken import MySQLSource, build_source  # noqa: E402

URL = "mysql+aiomysql://unitokenhub:unitokenhub@172.17.0.1:3306/unitokenhub?charset=utf8mb4"


async def main() -> None:
    src = MySQLSource(URL)
    for table in ("users", "api_keys", "ai_models", "bills"):
        try:
            rows = await src.fetch(table)
            print(table, "OK", len(rows))
        except Exception:
            print(table, "FAIL")
            traceback.print_exc(limit=6)
    await src.close()


asyncio.run(main())
