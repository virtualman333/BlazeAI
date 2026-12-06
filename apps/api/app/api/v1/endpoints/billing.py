from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.billing.payments import get_provider, parse_callback
from app.billing.service import create_order, get_or_create_pricing, grant_credits, mark_order_paid
from app.core.database import get_db
from app.models.billing import CreditTransaction, ModelPricing, RechargeOrder
from app.models.commerce import CardSecret, RechargePlan
from app.models.user import User
from app.schemas.billing import (
    BalanceOut,
    OrderOut,
    PricingIn,
    PricingOut,
    RechargeIn,
    TransactionOut,
)
from app.schemas.commerce import PlanOut, RedeemIn, RedeemOut
from app.schemas.common import APIResponse

router = APIRouter(prefix="/billing", tags=["billing"])


@router.get("/balance", response_model=APIResponse[BalanceOut])
async def balance(user: User = Depends(get_current_user)):
    return APIResponse(data=BalanceOut(credits=user.credits, username=user.username))


@router.get("/transactions", response_model=APIResponse[list[TransactionOut]])
async def transactions(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(CreditTransaction)
        .where(CreditTransaction.user_id == user.id)
        .order_by(CreditTransaction.created_at.desc())
        .limit(100)
    )
    return APIResponse(data=[TransactionOut.model_validate(t) for t in result.scalars()])


@router.get("/pricing", response_model=APIResponse[list[PricingOut]])
async def pricing(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(ModelPricing).where(ModelPricing.enabled.is_(True)))
    return APIResponse(data=[PricingOut.model_validate(p) for p in result.scalars()])


@router.get("/plans", response_model=APIResponse[list[PlanOut]])
async def plans(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(RechargePlan)
        .where(RechargePlan.enabled.is_(True))
        .order_by(RechargePlan.sort_order, RechargePlan.credits)
    )
    return APIResponse(data=[PlanOut.model_validate(p) for p in result.scalars().all()])


@router.get("/orders", response_model=APIResponse[list[OrderOut]])
async def orders(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(RechargeOrder)
        .where(RechargeOrder.user_id == user.id)
        .order_by(RechargeOrder.id.desc())
        .limit(50)
    )
    return APIResponse(data=[OrderOut.model_validate(o) for o in result.scalars().all()])


@router.post("/orders", response_model=APIResponse[OrderOut])
async def order_from_plan(
    payload: dict,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """按套餐下单：credits = 套餐积分 + 赠送，金额取套餐价格。"""
    plan_id = int(payload.get("plan_id") or 0)
    plan = (
        await db.execute(
            select(RechargePlan).where(RechargePlan.id == plan_id, RechargePlan.enabled.is_(True))
        )
    ).scalar_one_or_none()
    if plan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="套餐不存在")

    order = await create_order(
        db, user.id, plan.credits + plan.bonus_credits, plan.price_cents
    )
    return APIResponse(data=OrderOut.model_validate(order))


@router.post("/cards/redeem", response_model=APIResponse[RedeemOut])
async def redeem_card(
    payload: RedeemIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    code = payload.code.strip().upper()
    card = (
        await db.execute(
            select(CardSecret).where(CardSecret.code == code).with_for_update()
        )
    ).scalar_one_or_none()
    if card is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="卡密不存在")
    if card.status != "unused":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该卡密已被使用")

    card.status = "used"
    card.used_by_id = user.id
    card.used_at = datetime.utcnow()
    await grant_credits(
        db, user, card.credits, "card", code, f"卡密充值 {code}（{card.credits} 积分）"
    )
    from app.services.invite import apply_invite_rebate

    await apply_invite_rebate(db, user, card.credits, f"card:{code}")
    await db.flush()
    await db.refresh(user)
    return APIResponse(data=RedeemOut(credits=card.credits, balance=user.credits))


@router.get("/summary", response_model=APIResponse[dict])
async def billing_summary(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    month = today - timedelta(days=30)

    async def spent(since: datetime) -> int:
        value = (
            await db.execute(
                select(func.coalesce(func.sum(-CreditTransaction.amount), 0)).where(
                    CreditTransaction.user_id == user.id,
                    CreditTransaction.type == "consume",
                    CreditTransaction.created_at >= since,
                )
            )
        ).scalar_one()
        return int(value or 0)

    recharged = (
        await db.execute(
            select(func.coalesce(func.sum(CreditTransaction.amount), 0)).where(
                CreditTransaction.user_id == user.id,
                CreditTransaction.type.in_(("purchase", "card", "bonus", "invite")),
            )
        )
    ).scalar_one()

    return APIResponse(
        data={
            "credits": user.credits,
            "today_cost": await spent(today),
            "month_cost": await spent(month),
            "total_recharged": int(recharged or 0),
        }
    )


@router.post("/recharge", response_model=APIResponse[OrderOut])
async def recharge(
    payload: RechargeIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    order = await create_order(db, user.id, payload.credits, payload.amount_cents)
    return APIResponse(data=OrderOut.model_validate(order))


@router.post("/orders/{order_no}/pay", response_model=APIResponse[OrderOut])
async def simulate_pay(
    order_no: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(RechargeOrder).where(
            RechargeOrder.order_no == order_no, RechargeOrder.user_id == user.id
        )
    )
    order = result.scalar_one_or_none()
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")

    from app.billing.service import mark_order_paid

    paid = await mark_order_paid(db, order_no)
    if paid is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Order already paid")
    return APIResponse(data=OrderOut.model_validate(paid))


@router.post("/orders/{order_no}/checkout", response_model=APIResponse[dict])
async def checkout(order_no: str, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """创建支付单：按配置的渠道返回收银台信息，真实渠道接入时无需改前端。"""
    order = (
        await db.execute(
            select(RechargeOrder).where(
                RechargeOrder.order_no == order_no, RechargeOrder.user_id == user.id
            )
        )
    ).scalar_one_or_none()
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="订单不存在")
    if order.status != "pending":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="订单已处理")
    info = get_provider().create_checkout(order)
    return APIResponse(
        data={
            "provider": info.provider,
            "order_no": info.order_no,
            "checkout_url": info.checkout_url,
            "qr_text": info.qr_text,
            "credits": order.credits,
            "amount_cents": order.amount_cents,
        }
    )


@router.post("/payments/callback")
async def payment_callback(request: Request, db: AsyncSession = Depends(get_db)):
    """支付平台回调：HMAC-SHA256 签名校验 + 幂等入账。

    header: X-Payment-Signature: hex(hmac_sha256(body, PAYMENT_WEBHOOK_SECRET))
    body: {"order_no": "...", "transaction_id": "..."}
    """
    body = await request.body()
    signature = request.headers.get("x-payment-signature", "")
    if not get_provider().verify(body, signature):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid signature")
    try:
        payload = parse_callback(body)
    except Exception:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="invalid payload")
    order_no = str(payload.get("order_no") or payload.get("out_trade_no") or "").strip()
    if not order_no:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="missing order_no")
    paid = await mark_order_paid(db, order_no)
    return {"received": True, "paid": paid is not None, "order_no": order_no}


@router.post("/admin/pricing", response_model=APIResponse[PricingOut])
async def upsert_pricing(
    payload: PricingIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not user.is_superuser:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin only")

    result = await db.execute(
        select(ModelPricing).where(ModelPricing.model_key == payload.model_key)
    )
    pricing = result.scalar_one_or_none()
    if pricing is None:
        pricing = ModelPricing(**payload.model_dump())
        db.add(pricing)
    else:
        for key, value in payload.model_dump().items():
            setattr(pricing, key, value)
    await db.flush()
    return APIResponse(data=PricingOut.model_validate(pricing))
