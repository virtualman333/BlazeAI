"""API 密钥：生成、摘要校验、限流与 IP 白名单。"""

import hashlib
import secrets
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.apikey import ApiKey
from app.models.user import User

API_KEY_PREFIX = "sk-"


def _utcnow_naive() -> datetime:
    """库中 expires_at 是无时区 naive 时间，这里保持同样语义但不使用废弃的 utcnow。"""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def hash_api_key(raw: str) -> str:
    return hashlib.sha256(raw.strip().encode("utf-8")).hexdigest()


def generate_api_key() -> tuple[str, str, str]:
    """返回 (明文, 展示前缀, 摘要)。明文只在创建/轮换时返回一次。"""
    raw = f"{API_KEY_PREFIX}{secrets.token_urlsafe(32)}"
    return raw, raw[:12], hash_api_key(raw)


def mask_key(key: ApiKey) -> str:
    return f"{key.key_prefix}…"


async def resolve_api_key(db: AsyncSession, raw: str) -> tuple[ApiKey, User] | None:
    if not raw or not raw.strip():
        return None
    result = await db.execute(select(ApiKey).where(ApiKey.key_hash == hash_api_key(raw)))
    key = result.scalar_one_or_none()
    if key is None:
        return None
    user = (
        await db.execute(select(User).where(User.id == key.user_id))
    ).scalar_one_or_none()
    if user is None:
        return None
    return key, user


def key_rejection_reason(key: ApiKey, user: User, client_ip: str | None = None) -> str | None:
    """返回拒绝原因；None 表示可用。"""
    if not key.is_active:
        return "API key 已被禁用"
    if key.expires_at and key.expires_at < _utcnow_naive():
        return "API key 已过期"
    if not user.is_active:
        return "账号已被禁用"
    if key.remaining_calls is not None and key.remaining_calls <= 0:
        return "API key 调用额度已用完"
    allowed = [ip.strip() for ip in (key.allow_ips or "").replace("\n", ",").split(",") if ip.strip()]
    if allowed and (not client_ip or client_ip not in allowed):
        return "当前 IP 不在白名单"
    return None


async def allow_rate(key: ApiKey, redis_client) -> tuple[bool, int]:
    """滑动分钟窗口限流，返回 (是否放行, 当前分钟计数)。Redis 不可用时放行。"""
    if not key.rate_limit or key.rate_limit <= 0:
        return True, 0
    if redis_client is None:
        return True, 0
    minute = int(_utcnow_naive().timestamp() // 60)
    cache_key = f"rl:apikey:{key.id}:{minute}"
    try:
        count = int(await redis_client.incr(cache_key))
        if count == 1:
            await redis_client.expire(cache_key, 70)
    except Exception:
        return True, 0
    return count <= key.rate_limit, count
