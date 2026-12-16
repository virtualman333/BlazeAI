from datetime import datetime

from pydantic import BaseModel, Field

PROVIDER_TYPES = {"jimeng", "kling", "openai_compatible", "anthropic"}


class UpstreamIn(BaseModel):
    name: str
    provider_type: str = Field(description="jimeng | kling | openai_compatible | anthropic")
    base_url: str | None = None
    api_key: str | None = None
    capabilities: list[str]
    models: list[str] = []
    priority: int = 100
    enabled: bool = True


class UpstreamOut(BaseModel):
    name: str
    provider_type: str
    base_url: str | None
    capabilities: list
    models: list
    priority: int
    enabled: bool

    model_config = {"from_attributes": True}


class GatewayCallOut(BaseModel):
    task_id: str
    provider: str
    model: str | None
    capability: str
    status: str
    latency_ms: int
    cost_credits: int
    error: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
