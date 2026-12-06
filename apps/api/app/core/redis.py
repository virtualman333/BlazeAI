import logging

import redis as sync_redis
import redis.asyncio as aioredis
from redis.exceptions import ResponseError

from app.core.config import settings

logger = logging.getLogger(__name__)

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

def publish_progress(
    task_id: str,
    status: str,
    progress: int,
    message: str = "",
    ttl: int = 3600,
) -> None:
    """进度推送是尽力而为：Redis 故障或老版本不应该让生成任务失败。

    Redis < 4.0 不支持 HSET key field value field value，逐字段写入兜底。
    """
    try:
        redis = get_sync_redis()
        key = f"task:{task_id}:progress"
        data = {"status": status, "progress": str(progress), "message": message}
        try:
            redis.hset(key, mapping=data)
        except ResponseError:
            for field, value in data.items():
                redis.hset(key, field, value)
        redis.expire(key, ttl)
    except Exception as exc:
        logger.warning("progress publish failed for %s: %s", task_id, exc)

