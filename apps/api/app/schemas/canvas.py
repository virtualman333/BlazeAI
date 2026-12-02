from datetime import datetime

from pydantic import BaseModel, Field


class CanvasOut(BaseModel):
    id: int
    name: str
    graph: dict
    thumbnail: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CanvasSummary(BaseModel):
    id: int
    name: str
    thumbnail: str | None
    updated_at: datetime

    model_config = {"from_attributes": True}


class CanvasSave(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    graph: dict = Field(default_factory=dict)
    thumbnail: str | None = None
