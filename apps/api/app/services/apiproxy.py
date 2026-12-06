"""API 转发的计价、扣费、上游选择与用量落库。

计价单位：积分，1 积分 = 0.01 元。模型价格存「积分 / 百万 tokens」，
请求结束时按实际 token 向上取整到整数积分，避免小额请求零成本。
"""

import json
import re
import time
from datetime import datetime
from decimal import ROUND_CEILING, Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.apikey import ApiCallLog, ApiKey
from app.models.billing import CreditTransaction
from app.models.catalog import ModelCatalog
from app.models.gateway import UpstreamConfig
from app.models.user import User

MILLION = Decimal(1_000_000)
CREDITS_PER_YUAN = 100


def has_api_pricing(catalog: ModelCatalog) -> bool:
    return (catalog.input_credits_per_mtok or 0) > 0 or (catalog.output_credits_per_mtok or 0) > 0


def compute_cost(
    catalog: ModelCatalog, input_tokens: int, output_tokens: int, cached_tokens: int = 0
) -> tuple[int, int]:
    """返回 (用户费用积分, 上游成本积分)，均向上取整。"""
    input_tokens = max(0, int(input_tokens or 0))
    output_tokens = max(0, int(output_tokens or 0))
    cached_tokens = min(max(0, int(cached_tokens or 0)), input_tokens)
    plain_input = input_tokens - cached_tokens

    input_price = Decimal(catalog.input_credits_per_mtok or 0)
    cached_price = Decimal(catalog.cached_credits_per_mtok or 0) or input_price
    output_price = Decimal(catalog.output_credits_per_mtok or 0)

    cost = (
        Decimal(plain_input) * input_price
        + Decimal(cached_tokens) * cached_price
        + Decimal(output_tokens) * output_price
    ) / MILLION

    upstream = (
        Decimal(plain_input) * Decimal(catalog.cost_input_credits_per_mtok or 0)
        + Decimal(output_tokens) * Decimal(catalog.cost_output_credits_per_mtok or 0)
    ) / MILLION

    def ceil_credits(value: Decimal) -> int:
        if value <= 0:
            return 0
        return int(value.to_integral_value(rounding=ROUND_CEILING))

    return ceil_credits(cost), ceil_credits(upstream)


def estimate_tokens(value) -> int:
    """兜底估算：中文约 1 字 1 token，英文约 4 字符 1 token，取中间值 3 字符。"""
    if value is None:
        return 0
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    return max(0, int(len(text) / 3))


def extract_usage(payload: dict) -> tuple[int, int, int]:
    usage = (payload or {}).get("usage") or {}
    input_tokens = int(usage.get("prompt_tokens") or usage.get("input_tokens") or 0)
    output_tokens = int(usage.get("completion_tokens") or usage.get("output_tokens") or 0)
    details = usage.get("prompt_tokens_details") or {}
    cached = int(details.get("cached_tokens") or usage.get("cached_tokens") or 0)
    return input_tokens, output_tokens, cached


async def charge_api_credits(
    db: AsyncSession, user_id: int, amount: int, ref_id: str, description: str
) -> int:
    """扣费（不超过当前余额），返回实际扣减积分。"""
    if amount <= 0:
        return 0
    result = await db.execute(select(User).where(User.id == user_id).with_for_update())
    user = result.scalar_one_or_none()
    if user is None:
        return 0
    billed = min(amount, max(user.credits, 0))
    if billed <= 0:
        return 0
    user.credits -= billed
    db.add(
        CreditTransaction(
            user_id=user_id,
            amount=-billed,
            balance_after=user.credits,
            type="consume",
            ref_type="api_call",
            ref_id=ref_id,
            description=description,
        )
    )
    await db.flush()
    return billed


async def write_call_log(
    db: AsyncSession,
    *,
    user_id: int,
    api_key_id: int | None,
    endpoint: str,
    model: str,
    upstream: str,
    status_code: int,
    latency_ms: int,
    stream: bool,
    input_tokens: int = 0,
    output_tokens: int = 0,
    cached_tokens: int = 0,
    cost_credits: int = 0,
    upstream_cost_credits: int = 0,
    ip: str | None = None,
    error: str | None = None,
) -> ApiCallLog:
    log = ApiCallLog(
        user_id=user_id,
        api_key_id=api_key_id,
        endpoint=endpoint,
        method="POST",
        model=model,
        upstream=upstream,
        status_code=status_code,
        latency_ms=latency_ms,
        stream=stream,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cached_tokens=cached_tokens,
        cost_credits=cost_credits,
        upstream_cost_credits=upstream_cost_credits,
        ip=ip,
        error=error,
    )
    db.add(log)
    await db.flush()
    return log


async def bump_key_counters(db: AsyncSession, api_key_id: int | None, tokens: int) -> None:
    if api_key_id is None:
        return
    result = await db.execute(select(ApiKey).where(ApiKey.id == api_key_id))
    key = result.scalar_one_or_none()
    if key is None:
        return
    key.total_calls += 1
    key.total_tokens += max(0, tokens)
    key.last_used_at = datetime.utcnow()
    if key.remaining_calls is not None and key.remaining_calls > 0:
        key.remaining_calls -= 1
    await db.flush()


def normalize_base_url(base_url: str) -> str:
    """上游基础地址：**已经带版本路径的一律原样用**，只有裸域名才补 /v1。

    旧实现无条件拼 `/v1`：`https://ark.cn-beijing.volces.com/api/v3` 会变成
    `.../api/v3/v1`，`https://xxx/v1beta` 也会多一层 —— 两者都是 404，
    而报错落在上游，排查时看不出是本地拼错的。这与 uniTokenHub 后来
    「移除自动添加 /v1 后缀」是同一条教训：路径前缀是渠道配置的一部分，
    代理不该替渠道猜。
    """
    base = (base_url or "").strip().rstrip("/")
    if not base:
        return "https://api.openai.com/v1"
    if re.search(r"/v\d", base, re.I) or "/api/" in base.lower():
        return base
    return f"{base}/v1"


def upstream_endpoint(base_url: str, path: str) -> str:
    return f"{normalize_base_url(base_url)}/{path.lstrip('/')}"


def upstream_model_of(catalog: ModelCatalog) -> str:
    return catalog.upstream_model or catalog.model_key


async def pick_upstream(
    db: AsyncSession, catalog: ModelCatalog, redis_client=None
) -> UpstreamConfig | None:
    """按绑定优先、优先级次之选择启用上游；跳过最近失败的冷却上游。"""
    result = await db.execute(
        select(UpstreamConfig)
        .where(UpstreamConfig.enabled.is_(True))
        .order_by(UpstreamConfig.priority, UpstreamConfig.id)
    )
    configs = list(result.scalars().all())

    candidates: list[UpstreamConfig] = []
    for cfg in configs:
        models = list(cfg.models or [])
        if catalog.upstream_name and cfg.name != catalog.upstream_name:
            continue
        if models and upstream_model_of(catalog) not in models and catalog.model_key not in models:
            continue
        candidates.append(cfg)

    if not candidates and catalog.upstream_name:
        candidates = [c for c in configs if c.name == catalog.upstream_name]

    healthy: list[UpstreamConfig] = []
    for cfg in candidates:
        if redis_client is None:
            healthy.append(cfg)
            continue
        try:
            cooling = await redis_client.get(f"upstream:cool:{cfg.name}")
        except Exception:
            cooling = None
        if not cooling:
            healthy.append(cfg)
    return (healthy or candidates or [None])[0]


async def mark_upstream_failure(cfg: UpstreamConfig, redis_client=None) -> None:
    if redis_client is None:
        return
    try:
        await redis_client.set(f"upstream:cool:{cfg.name}", "1", ex=60)
    except Exception:
        pass


def elapsed_ms(start: float) -> int:
    return int((time.perf_counter() - start) * 1000)
