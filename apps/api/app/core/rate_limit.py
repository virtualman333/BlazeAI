"""轻量限流：基于 Redis 计数器，Redis 故障时 fail-open（不阻断登录）。

老版本 Redis 不支持 EXPIRE NX，这里先查 TTL 再设置，语义足够用。
"""

from app.core.redis import get_redis


async def hit_limit(key: str, limit: int, window: int = 60) -> bool:
    """返回 True 表示本窗口内请求超过 limit。"""
    if limit <= 0:
        return False
    try:
        redis = get_redis()
        count = await redis.incr(key)
        if await redis.ttl(key) < 0:
            await redis.expire(key, window)
        return int(count) > limit
    except Exception:
        return False
