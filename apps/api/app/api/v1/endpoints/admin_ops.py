import secrets
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.api.v1.endpoints.tickets import _to_out as ticket_to_out
from app.core.database import get_db
from app.models.apikey import ApiCallLog, ApiKey
from app.models.billing import CreditTransaction, RechargeOrder
from app.models.commerce import CardSecret, RechargePlan, Ticket
from app.models.user import User
from app.schemas.apikey import ApiCallLogOut
from app.schemas.commerce import (
    CardIn,
    CardOut,
    CardPage,
    PlanIn,
    PlanOut,
    TicketOut,
    TicketPage,
    TicketPatch,
    TicketReplyIn,
)
from app.schemas.common import APIResponse
from app.schemas.user import UserOut

router = APIRouter(prefix="/admin", tags=["admin-ops"])

CARD_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
CARD_STATUS_LABEL = {"unused": "未使用", "used": "已使用", "disabled": "已作废"}


def require_admin(user: User) -> None:
    if not user.is_superuser:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin only")


def new_card_code(length: int = 20) -> str:
    return "".join(secrets.choice(CARD_ALPHABET) for _ in range(length))


# ---------------- 卡密 ----------------


@router.get("/cards", response_model=APIResponse[CardPage])
async def list_cards(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=30, ge=1, le=200),
    card_status: str = Query(default="", alias="status"),
    batch_no: str = "",
    keyword: str = "",
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    require_admin(user)
    conditions = []
    if card_status:
        conditions.append(CardSecret.status == card_status)
    if batch_no:
        conditions.append(CardSecret.batch_no == batch_no)
    if keyword:
        conditions.append(CardSecret.code.ilike(f"%{keyword.strip().upper()}%"))

    total = (await db.execute(select(func.count(CardSecret.id)).where(*conditions))).scalar_one()
    unused = (
        await db.execute(
            select(func.count(CardSecret.id)).where(CardSecret.status == "unused")
        )
    ).scalar_one()

    rows = (
        await db.execute(
            select(CardSecret)
            .where(*conditions)
            .order_by(CardSecret.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).scalars().all()

    users = {}
    used_ids = {c.used_by_id for c in rows if c.used_by_id}
    if used_ids:
        name_rows = (
            await db.execute(select(User.id, User.username).where(User.id.in_(used_ids)))
        ).all()
        users = {row[0]: row[1] for row in name_rows}

    items = [
        CardOut(
            id=c.id,
            code=c.code,
            credits=c.credits,
            status=c.status,
            batch_no=c.batch_no,
            used_by_id=c.used_by_id,
            used_by_name=users.get(c.used_by_id) if c.used_by_id else None,
            used_at=c.used_at,
            remark=c.remark,
            created_at=c.created_at,
        )
        for c in rows
    ]
    return APIResponse(
        data=CardPage(
            items=items, total=int(total), page=page, page_size=page_size, unused=int(unused)
        )
    )


@router.post("/cards", response_model=APIResponse[dict])
async def generate_cards(
    payload: CardIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    require_admin(user)
    batch_no = payload.batch_no.strip() or f"B{datetime.utcnow():%Y%m%d%H%M%S}"
    codes: list[str] = []
    for _ in range(payload.count):
        while True:
            code = new_card_code()
            exists = (
                await db.execute(select(CardSecret.id).where(CardSecret.code == code))
            ).scalar_one_or_none()
            if exists is None:
                break
        db.add(
            CardSecret(
                code=code,
                credits=payload.credits,
                batch_no=batch_no,
                remark=payload.remark or "",
            )
        )
        codes.append(code)
    await db.flush()
    return APIResponse(data={"batch_no": batch_no, "count": len(codes), "codes": codes})


@router.delete("/cards/{card_id}", response_model=APIResponse[dict])
async def disable_card(
    card_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    require_admin(user)
    card = (
        await db.execute(select(CardSecret).where(CardSecret.id == card_id))
    ).scalar_one_or_none()
    if card is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="卡密不存在")
    if card.status == "used":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="已使用的卡密无法作废")
    card.status = "disabled"
    await db.flush()
    return APIResponse(data={"id": card_id, "status": card.status})


# ---------------- 充值套餐 ----------------


@router.get("/plans", response_model=APIResponse[list[PlanOut]])
async def list_plans(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    require_admin(user)
    rows = (
        await db.execute(
            select(RechargePlan).order_by(RechargePlan.sort_order, RechargePlan.credits)
        )
    ).scalars().all()
    return APIResponse(data=[PlanOut.model_validate(p) for p in rows])


@router.post("/plans", response_model=APIResponse[PlanOut])
async def create_plan(
    payload: PlanIn, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    require_admin(user)
    plan = RechargePlan(**payload.model_dump())
    db.add(plan)
    await db.flush()
    await db.refresh(plan)
    return APIResponse(data=PlanOut.model_validate(plan))


@router.patch("/plans/{plan_id}", response_model=APIResponse[PlanOut])
async def update_plan(
    plan_id: int,
    payload: PlanIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    require_admin(user)
    plan = (
        await db.execute(select(RechargePlan).where(RechargePlan.id == plan_id))
    ).scalar_one_or_none()
    if plan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="套餐不存在")
    for field, value in payload.model_dump().items():
        setattr(plan, field, value)
    await db.flush()
    await db.refresh(plan)
    return APIResponse(data=PlanOut.model_validate(plan))


@router.delete("/plans/{plan_id}", response_model=APIResponse[dict])
async def delete_plan(
    plan_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    require_admin(user)
    plan = (
        await db.execute(select(RechargePlan).where(RechargePlan.id == plan_id))
    ).scalar_one_or_none()
    if plan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="套餐不存在")
    plan.enabled = False
    await db.flush()
    return APIResponse(data={"id": plan_id, "enabled": False})


# ---------------- 工单 ----------------


@router.get("/tickets", response_model=APIResponse[TicketPage])
async def admin_tickets(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    ticket_status: str = Query(default="", alias="status"),
    keyword: str = "",
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    require_admin(user)
    conditions = []
    if ticket_status:
        conditions.append(Ticket.status == ticket_status)
    if keyword:
        conditions.append(
            or_(Ticket.title.ilike(f"%{keyword}%"), Ticket.content.ilike(f"%{keyword}%"))
        )

    total = (await db.execute(select(func.count(Ticket.id)).where(*conditions))).scalar_one()
    rows = (
        await db.execute(
            select(Ticket)
            .where(*conditions)
            .order_by(Ticket.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).scalars().all()
    return APIResponse(
        data=TicketPage(
            items=[await ticket_to_out(db, t) for t in rows],
            total=int(total),
            page=page,
            page_size=page_size,
        )
    )


@router.get("/tickets/{ticket_id}", response_model=APIResponse[TicketOut])
async def admin_ticket_detail(
    ticket_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    require_admin(user)
    ticket = (
        await db.execute(select(Ticket).where(Ticket.id == ticket_id))
    ).scalar_one_or_none()
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="工单不存在")
    return APIResponse(data=await ticket_to_out(db, ticket, with_replies=True))


@router.patch("/tickets/{ticket_id}", response_model=APIResponse[TicketOut])
async def admin_patch_ticket(
    ticket_id: int,
    payload: TicketPatch,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    require_admin(user)
    ticket = (
        await db.execute(select(Ticket).where(Ticket.id == ticket_id))
    ).scalar_one_or_none()
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="工单不存在")
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(ticket, field, value)
    if data.get("status") == "resolved":
        ticket.resolved_at = datetime.utcnow()
    ticket.updated_at = datetime.utcnow()
    await db.flush()
    await db.refresh(ticket)
    return APIResponse(data=await ticket_to_out(db, ticket, with_replies=True))


@router.post("/tickets/{ticket_id}/replies", response_model=APIResponse[TicketOut])
async def admin_reply_ticket(
    ticket_id: int,
    payload: TicketReplyIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    require_admin(user)
    from app.models.commerce import TicketReply

    ticket = (
        await db.execute(select(Ticket).where(Ticket.id == ticket_id))
    ).scalar_one_or_none()
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="工单不存在")
    db.add(
        TicketReply(
            ticket_id=ticket.id,
            user_id=user.id,
            content=payload.content.strip(),
            is_staff=True,
        )
    )
    ticket.status = "resolved" if ticket.status == "resolved" else "processing"
    ticket.updated_at = datetime.utcnow()
    await db.flush()
    await db.refresh(ticket)
    return APIResponse(data=await ticket_to_out(db, ticket, with_replies=True))


# ---------------- 密钥与用量 ----------------


@router.get("/api-keys", response_model=APIResponse[dict])
async def admin_api_keys(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=30, ge=1, le=100),
    keyword: str = "",
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    require_admin(user)
    conditions = []
    if keyword:
        conditions.append(
            or_(ApiKey.name.ilike(f"%{keyword}%"), ApiKey.key_prefix.ilike(f"%{keyword}%"))
        )

    total = (await db.execute(select(func.count(ApiKey.id)).where(*conditions))).scalar_one()
    rows = (
        await db.execute(
            select(ApiKey, User.username)
            .join(User, User.id == ApiKey.user_id)
            .where(*conditions)
            .order_by(ApiKey.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()

    items = [
        {
            "id": key.id,
            "name": key.name,
            "prefix": key.key_prefix,
            "username": username,
            "is_active": key.is_active,
            "total_calls": key.total_calls,
            "total_tokens": key.total_tokens,
            "rate_limit": key.rate_limit,
            "remaining_calls": key.remaining_calls,
            "last_used_at": key.last_used_at.isoformat() if key.last_used_at else None,
            "created_at": key.created_at.isoformat(),
        }
        for key, username in rows
    ]
    return APIResponse(
        data={"items": items, "total": int(total), "page": page, "page_size": page_size}
    )


@router.get("/usage", response_model=APIResponse[dict])
async def admin_usage(
    days: int = Query(default=7, ge=1, le=90),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    require_admin(user)
    since = datetime.utcnow() - timedelta(days=days)
    conditions = [ApiCallLog.created_at >= since]

    requests, tokens, cost, ok, latency = (
        await db.execute(
            select(
                func.count(ApiCallLog.id),
                func.coalesce(func.sum(ApiCallLog.input_tokens + ApiCallLog.output_tokens), 0),
                func.coalesce(func.sum(ApiCallLog.cost_credits), 0),
                func.coalesce(func.sum(case((ApiCallLog.status_code < 400, 1), else_=0)), 0),
                func.coalesce(func.avg(ApiCallLog.latency_ms), 0),
            ).where(*conditions)
        )
    ).one()

    top_users = (
        await db.execute(
            select(
                ApiCallLog.user_id,
                User.username,
                func.count(ApiCallLog.id),
                func.coalesce(func.sum(ApiCallLog.cost_credits), 0),
            )
            .join(User, User.id == ApiCallLog.user_id)
            .where(*conditions)
            .group_by(ApiCallLog.user_id, User.username)
            .order_by(func.sum(ApiCallLog.cost_credits).desc())
            .limit(10)
        )
    ).all()

    recent = (
        await db.execute(
            select(ApiCallLog)
            .where(ApiCallLog.status_code >= 400)
            .order_by(ApiCallLog.id.desc())
            .limit(20)
        )
    ).scalars().all()

    requests = int(requests or 0)
    return APIResponse(
        data={
            "days": days,
            "requests": requests,
            "tokens": int(tokens or 0),
            "cost_credits": int(cost or 0),
            "success_rate": round(int(ok or 0) / requests * 100, 1) if requests else 0.0,
            "avg_latency_ms": int(latency or 0),
            "top_users": [
                {
                    "user_id": row[0],
                    "username": row[1],
                    "requests": int(row[2]),
                    "cost_credits": int(row[3] or 0),
                }
                for row in top_users
            ],
            "recent_errors": [
                ApiCallLogOut.model_validate(log).model_dump(mode="json") for log in recent
            ],
        }
    )
