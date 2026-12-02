"""验证网关路由：真实上游优先于 stub，模型筛选生效。"""

from app.gateway.base import BaseProvider
from app.gateway.capabilities import Capability
from app.gateway.registry import ProviderRegistry
from app.gateway.providers import StubProvider


class FakeJimeng(BaseProvider):
    name = "jimeng-test"
    supported = {Capability.TEXT_TO_IMAGE, Capability.TEXT_TO_VIDEO}
    models = ["jimeng-t2i-4.0", "jimeng-ti2v-3.0-pro"]


def test_real_provider_preferred_over_stub():
    registry = ProviderRegistry()
    registry.register(StubProvider())
    registry.register(FakeJimeng())

    provider, model = registry.route(Capability.TEXT_TO_IMAGE)
    assert provider.name == "jimeng-test"
    assert model == "jimeng-t2i-4.0"


def test_model_filter():
    registry = ProviderRegistry()
    registry.register(StubProvider())
    registry.register(FakeJimeng())

    provider, model = registry.route(
        Capability.TEXT_TO_VIDEO, model="jimeng-ti2v-3.0-pro"
    )
    assert provider.name == "jimeng-test"
    assert model == "jimeng-ti2v-3.0-pro"


def test_unknown_model_falls_back_to_stub():
    registry = ProviderRegistry()
    registry.register(StubProvider())
    registry.register(FakeJimeng())

    provider, _ = registry.route(Capability.TEXT_TO_IMAGE, model="unknown-model")
    assert provider.name == "stub"


def test_unsupported_capability_returns_none():
    registry = ProviderRegistry()
    registry.register(StubProvider())

    # stub 支持全部能力，所以总能路由；用一个空 registry 测 None
    empty = ProviderRegistry()
    assert empty.route(Capability.WORLD_GENERATION) is None


def test_registry_can_remove_stale_providers():
    """验证 registry 支持移除失效上游（init_upstreams 依赖此行为）。"""
    registry = ProviderRegistry()
    registry.register(StubProvider())
    registry.register(FakeJimeng())

    assert any(p["name"] == "jimeng-test" for p in registry.list_providers())

    for name in list(registry._providers):
        if name != "stub":
            del registry._providers[name]

    names = [p["name"] for p in registry.list_providers()]
    assert names == ["stub"]
