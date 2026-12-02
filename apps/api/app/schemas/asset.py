from datetime import datetime

from pydantic import BaseModel


class AssetOut(BaseModel):
    id: int
    task_id: str
    kind: str
    name: str
    url: str
    mime_type: str | None
    meta: dict
    created_at: datetime

    model_config = {"from_attributes": True}
