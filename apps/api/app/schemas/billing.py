from datetime import datetime

from pydantic import BaseModel, Field


class TransactionOut(BaseModel):
    id: int
    amount: int
    balance_after: int
    type: str
    ref_type: str | None
    ref_id: str | None
    description: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class BalanceOut(BaseModel):
    credits: int
    username: str


class PricingOut(BaseModel):
    model_key: str
    display_name: str
    kind: str
    credits_per_call: int
    enabled: bool

    model_config = {"from_attributes": True}


class PricingIn(BaseModel):
    model_key: str
    display_name: str
    kind: str
    credits_per_call: int = Field(gt=0)
    enabled: bool = True


class RechargeIn(BaseModel):
    credits: int = Field(gt=0)
    amount_cents: int = Field(gt=0)


class OrderOut(BaseModel):
    order_no: str
    credits: int
    amount_cents: int
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}
