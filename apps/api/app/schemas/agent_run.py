from datetime import datetime

from pydantic import BaseModel, Field


class AgentPlanIn(BaseModel):
    goal: str = Field(min_length=2, max_length=2000)
    llm_model: str | None = None
    capabilities: list[str] = Field(default_factory=list)


class AgentStepIn(BaseModel):
    kind: str
    title: str = ""
    prompt: str = Field(min_length=1, max_length=2000)
    use_previous: bool = False
    model: str | None = None
    params: dict = Field(default_factory=dict)


class AgentRunCreate(BaseModel):
    goal: str = Field(min_length=2, max_length=2000)
    llm_model: str | None = None
    #: 前端确认过的计划；为空时由后端现场拆解
    steps: list[AgentStepIn] = Field(default_factory=list)
    summary: str = ""


class AgentStepOut(BaseModel):
    id: int
    index: int
    kind: str
    title: str
    prompt: str
    model: str | None = None
    use_previous: bool = False
    status: str
    progress: int
    task_id: str | None = None
    result: dict = Field(default_factory=dict)
    error: str | None = None
    cost_credits: int = 0

    model_config = {"from_attributes": True}


class AgentRunOut(BaseModel):
    id: str
    goal: str
    llm_model: str | None = None
    summary: str
    status: str
    progress: int
    message: str
    error: str | None = None
    cost_credits: int
    created_at: datetime
    steps: list[AgentStepOut] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class AgentLLMModelOut(BaseModel):
    model: str
    label: str
    upstream: str | None = None
    description: str | None = None
