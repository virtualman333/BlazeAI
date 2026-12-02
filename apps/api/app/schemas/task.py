from datetime import datetime

from pydantic import BaseModel, Field


class GenerationCreate(BaseModel):
    kind: str = Field(description="image | video | image3d | agent | world")
    prompt: str = Field(min_length=1, max_length=4000)
    params: dict = Field(default_factory=dict)
    model: str | None = Field(default=None, description="指定上游模型，留空由网关路由")


class GenerationOut(BaseModel):
    task_id: str
    kind: str
    status: str
    progress: int
    result: dict | None = None
    error: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
