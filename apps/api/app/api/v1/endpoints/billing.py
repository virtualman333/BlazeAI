from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.billing.service import create_order, get_or_create_pricing
from app.core.database import get_db
from app.models.billing import CreditTransaction, ModelPricing, RechargeOrder
from app.models.user import User
from app.schemas.billing import (
    BalanceOut,
    OrderOut,
    PricingIn,
    PricingOut,
    RechargeIn,
    TransactionOut,
)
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
