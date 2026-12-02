from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

from app.gateway.capabilities import Capability

ProgressCallback = Callable[[int, str], Awaitable[None]]


@dataclass
class GenerateRequest:
    capability: Capability
    prompt: str
    params: dict[str, Any] = field(default_factory=dict)
    model: str | None = None


@dataclass
class GenerateResult:
    provider: str
    model: str
    assets: list[dict[str, Any]]
    raw: dict[str, Any] = field(default_factory=dict)
    cost_credits: int = 0


class ProviderError(Exception):
    pass


class BaseProvider:
    name: str = "base"
    supported: set[Capability] = set()
    models: list[str] = []

    def supports(self, capability: Capability) -> bool:
        return capability in self.supported

    async def generate(
        self, request: GenerateRequest, progress_callback: ProgressCallback | None = None
    ) -> GenerateResult:
        raise NotImplementedError

    async def health_check(self) -> bool:
        return True
