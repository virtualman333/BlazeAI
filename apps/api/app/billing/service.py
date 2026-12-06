import uuid
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.billing import CreditTransaction, ModelPricing, RechargeOrder
from app.models.user import User


class InsufficientCredits(Exception):
    pass


async def get_or_create_pricing(
    db: AsyncSession, model_key: str, kind: str, display_name: str | None = None
) -> ModelPricing:
    result = await db.execute(select(ModelPricing).where(ModelPricing.model_key == model_key))
    pricing = result.scalar_one_or_none()
    if pricing is None:
        pricing = ModelPricing(
            model_key=model_key,
            display_name=display_name or model_key,
            kind=kind,
            credits_per_call=10,
        )
        db.add(pricing)
        await db.flush()
    return pricing


async def reserve_credits(
    db: AsyncSession, user: User, amount: int, ref_type: str, ref_id: str
) -> CreditTransaction:
    """预扣积分：调用上游前调用，余额不足抛异常。

    扣减走**条件更新**（`WHERE credits >= amount`）而不是「读出来比一比再减」：
    后者在两个并发请求里会同时看到同一个余额，双双通过校验、双双扣款，
    余额被扣穿成负数。条件更新的判定与扣减在同一条 SQL 里，数据库保证原子性。
    """
    if amount <= 0:
        raise InsufficientCredits("扣减积分必须大于 0")

    result = await db.execute(
        update(User)
        .where(User.id == user.id, User.credits >= amount)
        .values(credits=User.credits - amount)
    )
    if not result.rowcount:
        await db.refresh(user, ["credits"])
        raise InsufficientCredits(f"需要 {amount} 积分，当前余额 {user.credits}")

    await db.refresh(user, ["credits"])
    txn = CreditTransaction(
        user_id=user.id,
        amount=-amount,
        balance_after=user.credits,
        type="consume",
        ref_type=ref_type,
        ref_id=ref_id,
        description=f"生成任务预扣 {ref_id}",
    )
    db.add(txn)
    await db.flush()
    return txn


async def refund_credits(
    db: AsyncSession, user: User, amount: int, ref_type: str, ref_id: str
) -> CreditTransaction:
    """失败退还积分（原子加回，避免与并发扣费互相覆盖）。"""
    if amount <= 0:
        raise ValueError("退还积分必须大于 0")

    await db.execute(
        update(User).where(User.id == user.id).values(credits=User.credits + amount)
    )
    await db.refresh(user, ["credits"])
    txn = CreditTransaction(
        user_id=user.id,
        amount=amount,
        balance_after=user.credits,
        type="refund",
        ref_type=ref_type,
        ref_id=ref_id,
        description=f"生成失败退还 {ref_id}",
    )
    db.add(txn)
    await db.flush()
    return txn


async def grant_credits(
    db: AsyncSession, user: User, amount: int, ref_type: str, ref_id: str, description: str
) -> CreditTransaction:
    if amount <= 0:
        raise ValueError("充值积分必须大于 0")

    await db.execute(
        update(User).where(User.id == user.id).values(credits=User.credits + amount)
    )
    await db.refresh(user, ["credits"])
    txn = CreditTransaction(
        user_id=user.id,
        amount=amount,
        balance_after=user.credits,
        type=ref_type,
        ref_type=ref_type,
        ref_id=ref_id,
        description=description,
    )
    db.add(txn)
    await db.flush()
    return txn


async def create_order(db: AsyncSession, user_id: int, credits: int, amount_cents: int) -> RechargeOrder:
    order = RechargeOrder(
        order_no=f"RC{uuid.uuid4().hex[:16].upper()}",
        user_id=user_id,
        credits=credits,
        amount_cents=amount_cents,
    )
    db.add(order)
    await db.flush()
    return order


async def mark_order_paid(db: AsyncSession, order_no: str) -> RechargeOrder | None:
    result = await db.execute(select(RechargeOrder).where(RechargeOrder.order_no == order_no))
    order = result.scalar_one_or_none()
    if order is None or order.status != "pending":
        return None

    order.status = "paid"
    order.paid_at = datetime.utcnow()
    user_result = await db.execute(select(User).where(User.id == order.user_id))
    user = user_result.scalar_one()
    await grant_credits(
        db, user, order.credits, "purchase", order_no, f"充值 {order.credits} 积分"
    )
    # 邀请返利挂在这里：订单支付与卡密核销是两个仅有的加钱入口，
    # 返利必须跟着「真实到账」走，而不是跟着下单走（下单可以不付）。
    from app.services.invite import apply_invite_rebate

    await apply_invite_rebate(db, user, order.credits, order_no)
    return order
