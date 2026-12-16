from app.gateway.base import BaseProvider
from app.gateway.capabilities import Capability
from app.gateway.providers import (
    AnthropicProvider,
    JimengProvider,
    KlingProvider,
    OpenAICompatibleProvider,
    StubProvider,
)


class ProviderRegistry:
    def __init__(self) -> None:
        self._providers: dict[str, BaseProvider] = {}

    def register(self, provider: BaseProvider) -> None:
        self._providers[provider.name] = provider

    def get(self, name: str) -> BaseProvider | None:
        return self._providers.get(name)

    def route(
        self, capability: Capability, model: str | None = None
    ) -> tuple[BaseProvider, str] | None:
        candidates = []
        for name, provider in self._providers.items():
            if not provider.supports(capability):
                continue
            if model and model not in provider.models and not provider.name == "stub":
                continue
            candidates.append((name, provider))

        if not candidates:
            return None

        # stub 永远排最后，真实上游优先
        real = [c for c in candidates if c[1].name != "stub"]
        chosen_name, chosen = (real or candidates)[0]
        chosen_model = model or (chosen.models[0] if chosen.models else "default")
        return chosen, chosen_model

    def list_providers(self) -> list[dict]:
        return [
            {
                "name": name,
                "capabilities": [c.value for c in provider.supported],
                "models": provider.models,
            }
            for name, provider in self._providers.items()
        ]


registry = ProviderRegistry()
registry.register(StubProvider())


def init_upstreams(upstreams: list) -> None:
    """从数据库配置重新加载真实上游（启动时 / 配置变更时调用）。

    先移除所有非 stub 的旧注册，避免删除或禁用上游后残留失效 provider。
    """
    for name in list(registry._providers):
        if name != "stub":
            del registry._providers[name]

    for cfg in upstreams:
        if not cfg.enabled:
            continue
        try:
            if cfg.provider_type == "openai_compatible":
                provider = OpenAICompatibleProvider(
                    api_key=cfg.api_key_encrypted or "",
                    base_url=cfg.base_url or "https://api.openai.com/v1",
                )
            elif cfg.provider_type == "jimeng":
                provider = JimengProvider(
                    api_key=cfg.api_key_encrypted or "",
                    base_url=cfg.base_url or "https://openapi.cv.volces.com",
                )
            elif cfg.provider_type == "kling":
                provider = KlingProvider(
                    api_key=cfg.api_key_encrypted or "",
                    base_url=cfg.base_url,
                    region=(getattr(cfg, "region", None) or "cn"),
                )
            elif cfg.provider_type == "anthropic":
                provider = AnthropicProvider(
                    api_key=cfg.api_key_encrypted or "",
                    base_url=cfg.base_url or "https://api.anthropic.com/v1",
                )
            else:
                continue
        except Exception:
            # 配置不完整（如缺少 API Key）时跳过，不影响其他上游
            continue

        provider.name = cfg.name
        provider.supported = {Capability(c) for c in cfg.capabilities}
        provider.models = cfg.models or provider.models
        registry.register(provider)
