import asyncio
import sys

sys.path.insert(0, "/app")

from scripts.migrate_unitoken import MySQLSource, to_credits  # noqa: E402

URL = "mysql+aiomysql://unitokenhub:unitokenhub@172.17.0.1:3306/unitokenhub?charset=utf8mb4"


async def main() -> None:
    src = MySQLSource(URL)
    users = await src.fetch("users")
    bills = await src.fetch("bills")
    user_ids = {u["id"] for u in users}
    print("users", len(users), "bills", len(bills))
    print("bills with unknown user", sum(1 for b in bills if b.get("user_id") not in user_ids))
    zero = [b for b in bills if to_credits(b.get("amount")) == 0]
    print("zero amount (by to_credits)", len(zero))
    sample = [b for b in bills if to_credits(b.get("amount")) == 0][:3]
    for b in sample:
        print("  sample:", {k: b[k] for k in ("id", "type", "amount", "balance", "user_id")})
    types = {}
    for b in bills:
        types[b.get("type")] = types.get(b.get("type"), 0) + 1
    print("types", types)
    await src.close()


asyncio.run(main())
