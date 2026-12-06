import secrets

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.models.billing import CreditTransaction
from app.models.user import User
from app.schemas.commerce import InviteOut
from app.schemas.common import APIResponse

router = APIRouter(prefix="/invite", tags=["invite"])


def new_invite_code() -> str:
    return secrets.token_hex(4).upper()


@router.get("", response_model=APIResponse[InviteOut])
async def my_invite(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    if not user.invite_code:
        user.invite_code = new_invite_code()
        await db.flush()

    invitees = (
        await db.execute(
            select(User.id, User.username, User.created_at)
            .where(User.invited_by_id == user.id)
            .order_by(User.id.desc())
            .limit(50)
        )
    ).all()

    rewarded = (
        await db.execute(
            select(func.coalesce(func.sum(CreditTransaction.amount), 0)).where(
                CreditTransaction.user_id == user.id,
                CreditTransaction.type.in_(("invite", "invite_rebate")),
            )
        )
    ).scalar_one()

    return APIResponse(
        data=InviteOut(
            code=user.invite_code,
            invited_count=len(invitees),
            reward_credits=settings.INVITE_REWARD_CREDITS,
            rebate_ratio=settings.INVITE_REBATE_RATIO,
            total_reward=int(rewarded or 0),
            invitees=[
                {"username": row[1], "created_at": row[2].isoformat()} for row in invitees
            ],
        )
    )
