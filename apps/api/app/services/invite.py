"""邀请返利：被邀请人首次充值，按比例返给邀请人。

与 uniTokenHub 的差异
--------------------
那边是「充值额 × 比例（元）」，这里统一到积分：返利积分 = 到账积分 × 比例，
向下取整。判定与金额都是纯算术，落库时对邀请人行加锁后再查重，
保证同一被邀请人只返一次、且并发充值不会重复到账。
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.billing.service import grant_credits
from app.core.config import settings
from app.models.billing import CreditTransaction
from app.models.user import User

#: 返利流水的类型，`billing/summary` 与邀请页按它聚合
REBATE_TYPE = "invite_rebate"


def rebate_amount(credits: int, ratio: float) -> int:
    """返利积分：低于 1 积分不发，避免账面上出现零元记录。"""
    if credits <= 0 or ratio <= 0:
        return 0
    return int(credits * ratio)


async def apply_invite_rebate(
    db: AsyncSession, user: User, credits: int, source: str
) -> CreditTransaction | None:
    """给 `user` 的邀请人发一次返利；不满足条件时返回 None。

    顺序刻意是「先锁邀请人 → 再查重 → 再发钱」：查重放在锁外，
    两个并发请求会同时读到「还没返过」，各发一次。
    """
    if not user.invited_by_id:
        return None
    amount = rebate_amount(credits, settings.INVITE_REBATE_RATIO)
    if amount <= 0:
        return None

    inviter = (
        await db.execute(
            select(User).where(User.id == user.invited_by_id).with_for_update()
        )
    ).scalar_one_or_none()
    if inviter is None or not inviter.is_active:
        return None

    already = (
        await db.execute(
            select(CreditTransaction.id).where(
                CreditTransaction.user_id == inviter.id,
                CreditTransaction.type == REBATE_TYPE,
                CreditTransaction.ref_id == str(user.id),
            )
        )
    ).first()
    if already:
        return None

    return await grant_credits(
        db,
        inviter,
        amount,
        REBATE_TYPE,
        str(user.id),
        f"邀请返利：{user.username} 充值 {credits} 积分（{source}）",
    )
