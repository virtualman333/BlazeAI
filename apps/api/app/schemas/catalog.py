from datetime import datetime

from pydantic import BaseModel, Field

# 创作类型（与 KIND_TO_CAPABILITY 对应）
CATALOG_KINDS = {"image", "video", "image3d", "agent", "world", "text"}


class ModelCatalogIn(BaseModel):
    model_key: str = Field(min_length=1, max_length=128)
    display_name: str = Field(min_length=1, max_length=128)
    provider_type: str = "openai_compatible"
    upstream_name: str | None = None
    upstream_model: str | None = None
    kind: str = "image"
    capabilities: list[str] | None = None
    credits_per_call: int = Field(default=10, ge=0)
    input_credits_per_mtok: int = Field(default=0, ge=0)
    output_credits_per_mtok: int = Field(default=0, ge=0)
    cached_credits_per_mtok: int = Field(default=0, ge=0)
    cost_input_credits_per_mtok: int = Field(default=0, ge=0)
    cost_output_credits_per_mtok: int = Field(default=0, ge=0)
    description: str | None = None
    cover_url: str | None = None
    tags: list[str] = []
    form_schema: list[dict] = []
    published: bool = False
    sort_order: int = 100


class ModelCatalogPatch(BaseModel):
    display_name: str | None = None
    provider_type: str | None = None
    upstream_name: str | None = None
    upstream_model: str | None = None
    kind: str | None = None
    capabilities: list[str] | None = None
    credits_per_call: int | None = Field(default=None, ge=0)
    input_credits_per_mtok: int | None = Field(default=None, ge=0)
    output_credits_per_mtok: int | None = Field(default=None, ge=0)
    cached_credits_per_mtok: int | None = Field(default=None, ge=0)
    cost_input_credits_per_mtok: int | None = Field(default=None, ge=0)
    cost_output_credits_per_mtok: int | None = Field(default=None, ge=0)
    description: str | None = None
    cover_url: str | None = None
    tags: list[str] | None = None
    form_schema: list[dict] | None = None
    published: bool | None = None
    sort_order: int | None = None


class PublishIn(BaseModel):
    published: bool = True


class ModelCatalogOut(BaseModel):
    id: int
    model_key: str
    display_name: str
    provider_type: str
    upstream_name: str | None
    upstream_model: str | None
    kind: str
    capabilities: list
    credits_per_call: int
    input_credits_per_mtok: int
    output_credits_per_mtok: int
    cached_credits_per_mtok: int
    cost_input_credits_per_mtok: int
    cost_output_credits_per_mtok: int
    description: str | None
    cover_url: str | None
    tags: list
    form_schema: list
    published: bool
    sort_order: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DiscoveredModel(BaseModel):
    provider: str
    model: str
    capabilities: list[str]
    enabled: bool
    in_catalog: bool
    catalog_id: int | None = None


class CatalogImportIn(BaseModel):
    """从上游导入模型到模型库（草稿，默认未上架）。"""

    items: list[dict] = Field(default_factory=list, description="[{provider, model, kind?}]")
