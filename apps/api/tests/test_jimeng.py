"""即梦 Provider 单元测试：验证请求构造、响应解析与错误码处理（不依赖真实 API Key）。"""

import asyncio

import pytest

from app.gateway.base import GenerateRequest, ProviderError
from app.gateway.capabilities import Capability
from app.gateway.providers import JimengProvider


def make_provider() -> JimengProvider:
    return JimengProvider(api_key="test-key", poll_interval=0.01)


class FakeResponse:
    def __init__(self, payload: dict, status_code: int = 200):
        self._payload = payload
        self.status_code = status_code
        self.text = str(payload)

    def json(self) -> dict:
        return self._payload


class FakeAsyncClient:
    """每次实例化独立记录调用，按预设队列返回响应。"""

    queue: list[FakeResponse] = []
    all_calls: list[tuple[str, dict]] = []

    def __init__(self, *args, **kwargs):
        self.calls: list[tuple[str, dict]] = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def post(self, url: str, headers: dict, json: dict):
        self.calls.append((url, json))
        FakeAsyncClient.all_calls.append((url, json))
        return FakeAsyncClient.queue.pop(0)


def setup_fake(monkeypatch, responses: list[FakeResponse]) -> None:
    FakeAsyncClient.queue = list(responses)
    FakeAsyncClient.all_calls = []
    monkeypatch.setattr("app.gateway.providers.jimeng.httpx.AsyncClient", FakeAsyncClient)


def test_submit_builds_correct_body(monkeypatch):
    setup_fake(monkeypatch, [FakeResponse({"code": 10000, "data": {"task_id": "123"}})])

    provider = make_provider()
    task_id = asyncio.run(
        provider.submit("jimeng_t2i_v40", {"prompt": "一只猫", "scale": 0.5})
    )

    assert task_id == "123"
    url, body = FakeAsyncClient.all_calls[0]
    assert url.endswith("/api/common/v3/submit_task_v2")
    assert body == {"req_key": "jimeng_t2i_v40", "prompt": "一只猫", "scale": 0.5}


def test_submit_raises_on_business_error(monkeypatch):
    setup_fake(
        monkeypatch,
        [FakeResponse({"code": 50412, "message": "Text Risk Not Pass", "request_id": "req-1"})],
    )

    provider = make_provider()
    with pytest.raises(ProviderError, match="50412"):
        asyncio.run(provider.submit("jimeng_t2i_v40", {"prompt": "敏感词"}))


def test_generate_image_polls_and_returns_assets(monkeypatch):
    setup_fake(
        monkeypatch,
        [
            FakeResponse({"code": 10000, "data": {"task_id": "task-1"}}),
            FakeResponse({"code": 10000, "data": {"status": "in_queue"}}),
            FakeResponse(
                {"code": 10000, "data": {"status": "done", "image_urls": ["https://example.com/a.png"]}}
            ),
        ],
    )

    provider = make_provider()
    progress: list[tuple[int, str]] = []

    async def on_progress(p: int, msg: str) -> None:
        progress.append((p, msg))

    result = asyncio.run(
        provider.generate(
            GenerateRequest(capability=Capability.TEXT_TO_IMAGE, prompt="一只猫"),
            progress_callback=on_progress,
        )
    )

    assert result.provider == "jimeng"
    assert result.model == "jimeng-t2i-4.0"
    assert len(result.assets) == 1
    assert result.assets[0]["url"] == "https://example.com/a.png"
    assert result.assets[0]["meta"]["expires_hours"] == 24
    assert any(p == 30 for p, _ in progress)
    assert any(p == 10 for p, _ in progress)

    # 最后一次调用是查询，应携带 return_url
    _, query_body = FakeAsyncClient.all_calls[-1]
    assert query_body["req_key"] == "jimeng_t2i_v40"
    assert query_body["task_id"] == "task-1"
    assert "return_url" in query_body["req_json"]


def test_generate_video_returns_video_url(monkeypatch):
    setup_fake(
        monkeypatch,
        [
            FakeResponse({"code": 10000, "data": {"task_id": "task-2"}}),
            FakeResponse(
                {"code": 10000, "data": {"status": "done", "video_url": "https://example.com/v.mp4"}}
            ),
        ],
    )

    provider = make_provider()
    result = asyncio.run(
        provider.generate(
            GenerateRequest(
                capability=Capability.TEXT_TO_VIDEO,
                prompt="奔跑的马",
                params={"frames": 121, "aspect_ratio": "16:9"},
            )
        )
    )

    assert result.assets[0]["mime_type"] == "video/mp4"
    assert result.assets[0]["meta"]["expires_hours"] == 1
    _, submit_body = FakeAsyncClient.all_calls[0]
    assert submit_body["frames"] == 121
    assert submit_body["aspect_ratio"] == "16:9"


def test_unsupported_capability_raises():
    provider = make_provider()
    with pytest.raises(ProviderError, match="does not support"):
        asyncio.run(
            provider.generate(
                GenerateRequest(capability=Capability.TEXT_GENERATION, prompt="hello")
            )
        )
