from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class WorldPose(BaseModel):
    """Atlas 约定的机位：位置 + 四元数（rub）+ 垂直 FOV。"""

    position: list[float]
    quaternion: list[float]
    fov: float = 58.0

    @field_validator("position")
    @classmethod
    def _pos(cls, v: list[float]) -> list[float]:
        if len(v) != 3:
            raise ValueError("position 需要 3 个分量")
        return [round(float(x), 4) for x in v]

    @field_validator("quaternion")
    @classmethod
    def _quat(cls, v: list[float]) -> list[float]:
        if len(v) != 4:
            raise ValueError("quaternion 需要 4 个分量")
        return [round(float(x), 5) for x in v]


class WorldView(BaseModel):
    id: str
    label: str
    kind: Literal["input", "generated"] = "input"
    pose: WorldPose
    image_url: str | None = None
    enabled: bool = True
    points: int = 0


class WorldKeyframe(BaseModel):
    id: str
    label: str
    pose: WorldPose
    status: Literal["pending", "rendered"] = "pending"
    view_id: str | None = None


class WorldProjectCreate(BaseModel):
    prompt: str = Field(min_length=2, max_length=800)
    name: str | None = Field(default=None, max_length=120)
    quality: Literal["draft", "refined"] = "draft"


class WorldProjectOut(BaseModel):
    id: int
    name: str
    prompt: str
    status: str
    scene_id: str
    scene_url: str | None
    preview_url: str | None
    mesh_url: str | None
    revision: int
    quality: str
    views: list[WorldView]
    keyframes: list[WorldKeyframe]
    credits_spent: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class WorldProjectSummary(BaseModel):
    id: int
    name: str
    prompt: str
    preview_url: str | None
    revision: int
    quality: str
    view_count: int
    credits_spent: int
    updated_at: datetime


class WorldRenderIn(BaseModel):
    """在若干新机位生成画面（对应 atlasGenerate）。"""

    target_cameras: list[WorldPose] = Field(min_length=1, max_length=24)
    return_depth: bool = True


class WorldSplatsIn(BaseModel):
    """高斯重建（对应 posedImages2Splats）。"""

    quality: Literal["draft", "refined"] = "draft"
    frame_ids: list[str] = []


class WorldMeshIn(BaseModel):
    target_faces: int = Field(default=500000, ge=1000, le=3000000)


class WorldStateIn(BaseModel):
    """前端回写：视图启用状态、机位列表。"""

    views: list[WorldView] | None = None
    keyframes: list[WorldKeyframe] | None = None


class WorldActionOut(BaseModel):
    project: WorldProjectOut
    credits: int
    added_views: int = 0
    asset_url: str | None = None


class WorldPricingItem(BaseModel):
    key: str
    label: str
    credits: int
    note: str


class WorldPricingOut(BaseModel):
    items: list[WorldPricingItem]
    credits: int


class WorldDemo(BaseModel):
    """内置示例模型（atlasWeb 真实重建资产），免费，点开即可进入完整链路。"""

    key: str
    name: str
    prompt: str
    quality: str = "draft"
    tags: list[str] = []
    preview_url: str | None = None
    format: str = "PLY"
    source: str = ""
    points: int = 0
    view_count: int = 0
    free: bool = True
