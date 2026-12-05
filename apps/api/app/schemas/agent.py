from datetime import datetime

from pydantic import BaseModel, Field


class SceneCreate(BaseModel):
    prompt: str = Field(min_length=1, max_length=8000)
    name: str | None = Field(default=None, max_length=255)
    input_images: list[str] = Field(default_factory=list)
    input_models: list[str] = Field(default_factory=list)
    llm_config_id: int | None = None


class SceneObject(BaseModel):
    id: str
    name: str
    description: str = ""
    source: str = "generated"  # asset | generated | input_model
    asset_id: int | None = None
    url: str | None = None
    position: list[float] = Field(default_factory=lambda: [0, 0, 0])
    rotation: list[float] = Field(default_factory=lambda: [0, 0, 0])
    scale: list[float] = Field(default_factory=lambda: [1, 1, 1])


class SceneGraph(BaseModel):
    description: str = ""
    objects: list[SceneObject] = Field(default_factory=list)
    environment: str = "studio"


class SceneOut(BaseModel):
    id: str
    name: str
    prompt: str
    status: str
    progress: int
    input_images: list[str]
    input_models: list[str]
    llm_config_id: int | None = None
    graph: dict
    error: str | None
    cost_credits: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class LLMConfigIn(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    base_url: str = Field(min_length=1, max_length=512)
    api_key: str | None = None
    model: str = Field(min_length=1, max_length=128)
    enabled: bool = True


class LLMConfigOut(BaseModel):
    id: int
    name: str
    base_url: str
    model: str
    enabled: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class AvailableAsset(BaseModel):
    id: int
    name: str
    url: str
    mime_type: str | None
    meta: dict
    is_public: bool = False
    tags: list = Field(default_factory=list)
