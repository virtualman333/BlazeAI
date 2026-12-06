from datetime import datetime

from typing import Literal

from pydantic import BaseModel


class AssetOut(BaseModel):
    id: int
    user_id: int
    task_id: str
    kind: str
    name: str
    url: str
    mime_type: str | None
    meta: dict
    is_public: bool
    tags: list
    created_at: datetime

    model_config = {"from_attributes": True}


class AssetPatch(BaseModel):
    name: str | None = None
    is_public: bool | None = None
    tags: list[str] | None = None


class AssetBatchPublicIn(BaseModel):
    ids: list[int]
    is_public: bool = True


class AssetBatchIn(BaseModel):
    ids: list[int]
    action: Literal["public", "private", "delete"]


class AssetPage(BaseModel):
    items: list[AssetOut]
    total: int
    page: int
    page_size: int
