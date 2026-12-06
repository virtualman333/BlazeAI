from datetime import datetime

from pydantic import BaseModel, Field


class PlanIn(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    credits: int = Field(ge=1)
    bonus_credits: int = Field(default=0, ge=0)
    price_cents: int = Field(ge=1)
    description: str | None = None
    badge: str | None = None
    sort_order: int = 100
    enabled: bool = True


class PlanOut(BaseModel):
    id: int
    name: str
    credits: int
    bonus_credits: int
    price_cents: int
    description: str | None
    badge: str | None
    sort_order: int
    enabled: bool

    model_config = {"from_attributes": True}


class CardIn(BaseModel):
    credits: int = Field(ge=1)
    count: int = Field(default=1, ge=1, le=1000)
    batch_no: str = ""
    remark: str = ""


class CardOut(BaseModel):
    id: int
    code: str
    credits: int
    status: str
    batch_no: str
    used_by_id: int | None
    used_by_name: str | None = None
    used_at: datetime | None
    remark: str
    created_at: datetime

    model_config = {"from_attributes": True}


class CardPage(BaseModel):
    items: list[CardOut]
    total: int
    page: int
    page_size: int
    unused: int


class RedeemIn(BaseModel):
    code: str = Field(min_length=4, max_length=32)


class RedeemOut(BaseModel):
    credits: int
    balance: int


class TicketIn(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    content: str = Field(min_length=2, max_length=5000)
    category: str = "other"
    priority: str = "medium"


class TicketReplyIn(BaseModel):
    content: str = Field(min_length=1, max_length=5000)


class TicketReplyOut(BaseModel):
    id: int
    user_id: int
    username: str | None = None
    content: str
    is_staff: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TicketOut(BaseModel):
    id: int
    user_id: int
    username: str | None = None
    category: str
    title: str
    content: str
    status: str
    priority: str
    resolved_at: datetime | None
    created_at: datetime
    updated_at: datetime
    replies: list[TicketReplyOut] = []

    model_config = {"from_attributes": True}


class TicketPage(BaseModel):
    items: list[TicketOut]
    total: int
    page: int
    page_size: int


class TicketPatch(BaseModel):
    status: str | None = None
    priority: str | None = None
    assigned_to_id: int | None = None


class InviteOut(BaseModel):
    code: str
    invited_count: int
    reward_credits: int
    total_reward: int
    invitees: list[dict] = []
