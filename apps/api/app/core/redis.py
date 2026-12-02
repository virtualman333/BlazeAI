import redis as sync_redis
import redis.asyncio as aioredis

from app.core.config import settings

_redis: aioredis.Redis | None = None
_sync_redis: sync_redis.Redis | None = None


def get_redis() -> aioredis.Redis:
    global _redis
    if _redis is None:
        _redis = aioredis.from_url(settings.REDIS_URL, decode_responses=False)
    return _redis


def get_sync_redis() -> sync_redis.Redis:
    global _sync_redis
    if _sync_redis is None:
        _sync_redis = sync_redis.from_url(settings.REDIS_URL, decode_responses=True)
    return _sync_redis


async def close_redis() -> None:
    global _redis
    if _redis is not None:
        await _redis.aclose()
        _redis = None
