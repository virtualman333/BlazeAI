import uuid
from datetime import datetime

from sqlalchemy import select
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
    """预扣积分：调用上游前调用，余额不足抛异常。"""
    await db.refresh(user, ["credits"])
    if user.credits < amount:
        raise InsufficientCredits(f"需要 {amount} 积分，当前余额 {user.credits}")

    user.credits -= amount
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
    """失败退还积分。"""
    user.credits += amount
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
    user.credits += amount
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
    return order
