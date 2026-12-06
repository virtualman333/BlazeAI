from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.billing.runway import estimate_runway
from app.core.database import get_db
from app.models.apikey import ApiCallLog
from app.models.billing import CreditTransaction
from app.models.user import User
from app.schemas.apikey import ApiCallLogOut, ApiCallPage, ModelUsage, UsageSummary
from app.schemas.common import APIResponse

router = APIRouter(prefix="/usage", tags=["usage"])


@router.get("/logs", response_model=APIResponse[ApiCallPage])
async def logs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    model: str = "",
    status_filter: str = Query(default="", alias="status"),
    key_id: int | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    conditions = [ApiCallLog.user_id == user.id]
    if model:
        conditions.append(ApiCallLog.model == model)
    if status_filter == "success":
        conditions.append(ApiCallLog.status_code < 400)
    elif status_filter == "failed":
        conditions.append(ApiCallLog.status_code >= 400)
    if key_id:
        conditions.append(ApiCallLog.api_key_id == key_id)

    total = (
        await db.execute(select(func.count(ApiCallLog.id)).where(*conditions))
    ).scalar_one()
    rows = (
        await db.execute(
            select(ApiCallLog)
            .where(*conditions)
            .order_by(ApiCallLog.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).scalars().all()

    return APIResponse(
        data=ApiCallPage(
            items=[ApiCallLogOut.model_validate(r) for r in rows],
            total=int(total),
            page=page,
            page_size=page_size,
        )
    )


@router.get("/runway", response_model=APIResponse[dict])
async def runway(
    days: int = Query(default=7, ge=1, le=30),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """余额还能撑几天 —— 按最近 N 天的积分消耗估。

    取数用 `credit_transactions` 而不是 `api_call_logs`：生成任务、世界模型、
    API 调用都会写这条流水，只统计 API 会把「重度生成用户」的消耗算漏，
    续航报得比实际长。日期按 UTC 切，与库里 `created_at` 的存法一致。
    """
    since = datetime.utcnow() - timedelta(days=days + 30)
    rows = (
        await db.execute(
            select(
                func.date(CreditTransaction.created_at).label("day"),
                func.coalesce(func.sum(-CreditTransaction.amount), 0),
            )
            .where(
                CreditTransaction.user_id == user.id,
                CreditTransaction.type == "consume",
                CreditTransaction.created_at >= since,
            )
            .group_by(func.date(CreditTransaction.created_at))
        )
    ).all()

    daily = []
    for raw_day, cost in rows:
        if raw_day is None:
            continue
        if isinstance(raw_day, str):
            day = datetime.strptime(raw_day[:10], "%Y-%m-%d").date()
        else:
            day = raw_day
        daily.append((day, float(cost or 0)))

    data = estimate_runway(daily, user.credits, today=datetime.utcnow().date(), window_days=days)
    return APIResponse(data=data)


@router.get("/summary", response_model=APIResponse[UsageSummary])
async def summary(
    days: int = Query(default=7, ge=1, le=90),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    since = datetime.utcnow() - timedelta(days=days)
    conditions = [ApiCallLog.user_id == user.id, ApiCallLog.created_at >= since]

    requests, tokens, cost, ok, latency = (
        await db.execute(
            select(
                func.count(ApiCallLog.id),
                func.coalesce(func.sum(ApiCallLog.input_tokens + ApiCallLog.output_tokens), 0),
                func.coalesce(func.sum(ApiCallLog.cost_credits), 0),
                func.coalesce(
                    func.sum(case((ApiCallLog.status_code < 400, 1), else_=0)), 0
                ),
                func.coalesce(func.avg(ApiCallLog.latency_ms), 0),
            ).where(*conditions)
        )
    ).one()

    by_model_rows = (
        await db.execute(
            select(
                ApiCallLog.model,
                func.count(ApiCallLog.id),
                func.coalesce(func.sum(ApiCallLog.input_tokens + ApiCallLog.output_tokens), 0),
                func.coalesce(func.sum(ApiCallLog.cost_credits), 0),
            )
            .where(*conditions)
            .group_by(ApiCallLog.model)
            .order_by(func.count(ApiCallLog.id).desc())
            .limit(10)
        )
    ).all()

    requests = int(requests or 0)
    return APIResponse(
        data=UsageSummary(
            days=days,
            requests=requests,
            tokens=int(tokens or 0),
            cost_credits=int(cost or 0),
            success_rate=round(int(ok or 0) / requests * 100, 1) if requests else 0.0,
            avg_latency_ms=int(latency or 0),
            by_model=[
                ModelUsage(
                    model=row[0] or "unknown",
                    requests=int(row[1]),
                    tokens=int(row[2] or 0),
                    cost_credits=int(row[3] or 0),
                )
                for row in by_model_rows
            ],
        )
    )
