from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.apikey import ApiCallLog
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
