from datetime import datetime

from pydantic import BaseModel, Field


class ApiKeyIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    expires_at: datetime | None = None
    allow_ips: str = ""
    rate_limit: int = Field(default=60, ge=0, le=100000)
    remaining_calls: int | None = Field(default=None, ge=0)


class ApiKeyPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    is_active: bool | None = None
    expires_at: datetime | None = None
    allow_ips: str | None = None
    rate_limit: int | None = Field(default=None, ge=0, le=100000)
    remaining_calls: int | None = Field(default=None, ge=0)


class ApiKeyOut(BaseModel):
    id: int
    name: str
    key_prefix: str
    masked: str
    is_active: bool
    expires_at: datetime | None
    allow_ips: str
    rate_limit: int
    remaining_calls: int | None
    total_calls: int
    total_tokens: int
    last_used_at: datetime | None
    created_at: datetime


class ApiKeyCreated(ApiKeyOut):
    """创建/轮换时的完整密钥，仅返回一次。"""

    key: str


class ApiCallLogOut(BaseModel):
    id: int
    api_key_id: int | None
    endpoint: str
    model: str
    upstream: str
    status_code: int
    latency_ms: int
    stream: bool
    input_tokens: int
    output_tokens: int
    cached_tokens: int
    cost_credits: int
    ip: str | None
    error: str | None
    created_at: datetime
    username: str | None = None

    model_config = {"from_attributes": True}


class ApiCallPage(BaseModel):
    items: list[ApiCallLogOut]
    total: int
    page: int
    page_size: int


class ModelUsage(BaseModel):
    model: str
    requests: int
    tokens: int
    cost_credits: int


class UsageSummary(BaseModel):
    days: int
    requests: int
    tokens: int
    cost_credits: int
    success_rate: float
    avg_latency_ms: int
    by_model: list[ModelUsage]
