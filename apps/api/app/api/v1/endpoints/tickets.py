from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.commerce import Ticket, TicketReply
from app.models.user import User
from app.schemas.commerce import (
    TicketIn,
    TicketOut,
    TicketPage,
    TicketReplyIn,
    TicketReplyOut,
)
from app.schemas.common import APIResponse
from app.services.ticket_files import parse_attachments, save_image
from datetime import datetime

router = APIRouter(prefix="/tickets", tags=["tickets"])

CATEGORIES = [
    {"code": "api", "name": "API 调用"},
    {"code": "billing", "name": "充值与账单"},
    {"code": "account", "name": "账号问题"},
    {"code": "other", "name": "其他"},
]


async def _usernames(db: AsyncSession, ids: set[int]) -> dict[int, str]:
    if not ids:
        return {}
    rows = (
        await db.execute(select(User.id, User.username).where(User.id.in_(ids)))
    ).all()
    return {row[0]: row[1] for row in rows}


async def _to_out(db: AsyncSession, ticket: Ticket, with_replies: bool = False) -> TicketOut:
    replies: list[TicketReplyOut] = []
    names = await _usernames(db, {ticket.user_id})
    if with_replies:
        rows = (
            await db.execute(
                select(TicketReply)
                .where(TicketReply.ticket_id == ticket.id)
                .order_by(TicketReply.id)
            )
        ).scalars().all()
        names.update(await _usernames(db, {r.user_id for r in rows}))
        replies = [
            TicketReplyOut(
                id=r.id,
                user_id=r.user_id,
                username=names.get(r.user_id),
                content=r.content,
                is_staff=r.is_staff,
                attachments=list(r.attachments or []),
                created_at=r.created_at,
            )
            for r in rows
        ]

    return TicketOut(
        id=ticket.id,
        user_id=ticket.user_id,
        username=names.get(ticket.user_id),
        category=ticket.category,
        title=ticket.title,
        content=ticket.content,
        status=ticket.status,
        priority=ticket.priority,
        attachments=list(ticket.attachments or []),
        resolved_at=ticket.resolved_at,
        created_at=ticket.created_at,
        updated_at=ticket.updated_at,
        replies=replies,
    )


@router.post("/attachments", response_model=APIResponse[dict])
async def upload_attachment(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
):
    """上传工单图片。

    类型与大小都按白名单校验后再落盘：`filename` 与 `content_type` 由客户端给，
    不能当判据；真正的判据是白名单 MIME 加读出来的字节数。
    """
    data = await file.read()
    try:
        url = save_image(file.filename, file.content_type, data)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return APIResponse(data={"url": url})


@router.get("/categories", response_model=APIResponse[list[dict]])
async def categories():
    return APIResponse(data=CATEGORIES)


@router.get("", response_model=APIResponse[TicketPage])
async def list_tickets(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    total = (
        await db.execute(
            select(func.count(Ticket.id)).where(Ticket.user_id == user.id)
        )
    ).scalar_one()
    rows = (
        await db.execute(
            select(Ticket)
            .where(Ticket.user_id == user.id)
            .order_by(Ticket.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).scalars().all()
    return APIResponse(
        data=TicketPage(
            items=[await _to_out(db, t) for t in rows],
            total=int(total),
            page=page,
            page_size=page_size,
        )
    )


@router.post("", response_model=APIResponse[TicketOut])
async def create_ticket(
    payload: TicketIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # 校验在写库之前：先落库再回 400，用户会拿到一条并不存在的工单
    attachments, problem = parse_attachments(payload.attachments)
    if problem:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=problem)

    ticket = Ticket(
        user_id=user.id,
        category=payload.category,
        title=payload.title.strip(),
        content=payload.content.strip(),
        priority=payload.priority,
        attachments=attachments,
    )
    db.add(ticket)
    await db.flush()
    await db.refresh(ticket)
    return APIResponse(data=await _to_out(db, ticket, with_replies=True))


async def _load_visible(db: AsyncSession, ticket_id: int, user: User) -> Ticket | None:
    conditions = [Ticket.id == ticket_id]
    if not user.is_superuser:
        conditions.append(Ticket.user_id == user.id)
    return (await db.execute(select(Ticket).where(*conditions))).scalar_one_or_none()


@router.get("/{ticket_id}", response_model=APIResponse[TicketOut])
async def ticket_detail(
    ticket_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ticket = await _load_visible(db, ticket_id, user)
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="工单不存在")
    return APIResponse(data=await _to_out(db, ticket, with_replies=True))


@router.post("/{ticket_id}/replies", response_model=APIResponse[TicketOut])
async def reply_ticket(
    ticket_id: int,
    payload: TicketReplyIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ticket = await _load_visible(db, ticket_id, user)
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="工单不存在")
    if ticket.status == "resolved":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="工单已关闭")

    attachments, problem = parse_attachments(payload.attachments)
    if problem:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=problem)

    db.add(
        TicketReply(
            ticket_id=ticket.id,
            user_id=user.id,
            content=payload.content.strip(),
            is_staff=user.is_superuser,
            attachments=attachments,
        )
    )
    ticket.status = "processing" if user.is_superuser else "pending"
    ticket.updated_at = datetime.utcnow()
    await db.flush()
    await db.refresh(ticket)
    return APIResponse(data=await _to_out(db, ticket, with_replies=True))
