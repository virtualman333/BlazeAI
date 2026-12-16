"""可灵 Provider 单元测试：参数构建、响应解析、错误识别（不发真实请求）。"""

import pytest

from app.gateway.base import GenerateRequest
from app.gateway.capabilities import Capability
from app.gateway.providers.kling import KlingProvider

KEY = "api-key-kling-test-not-real"


def provider():
    return KlingProvider(api_key=KEY)


def test_headers_use_bearer_key():
    p = provider()
    assert p._headers()["Authorization"] == f"Bearer {KEY}"


def test_text_image_body():
    p = provider()
    path, body = p._build_body(
        GenerateRequest(capability=Capability.TEXT_TO_IMAGE, prompt="a cat", params={"n": 2, "aspect_ratio": "16:9"})
    )
    assert path == "/v1/images/generations"
    assert body["model_name"] == "kling-v2"
    assert body["n"] == 2 and body["aspect_ratio"] == "16:9"


def test_image_to_video_body():
    p = provider()
    path, body = p._build_body(
        GenerateRequest(
            capability=Capability.IMAGE_TO_VIDEO,
            prompt="move",
            params={"image": "https://example.com/a.jpg", "duration": "10"},
        )
    )
    assert path == "/v1/videos/image2video"
    assert body["image"] == "https://example.com/a.jpg"
    assert body["duration"] == "10"


def test_extract_image_assets():
    data = {"task_result": {"images": [{"index": "0", "url": "https://img/1.png"}]}}
    assets = KlingProvider._extract_assets(data, Capability.TEXT_TO_IMAGE)
    assert assets[0]["url"].endswith(".png")
    assert assets[0]["mime_type"] == "image/png"


def test_extract_video_assets():
    data = {"task_result": {"videos": [{"id": "1", "url": "https://v/1.mp4", "duration": "5"}]}}
    assets = KlingProvider._extract_assets(data, Capability.TEXT_TO_VIDEO)
    assert assets[0]["mime_type"] == "video/mp4"
    assert assets[0]["meta"]["duration"] == "5"


def test_unwrap_business_error():
    with pytest.raises(Exception, match="failed"):
        KlingProvider._unwrap({"code": 1305, "message": "IP allowlist"}, "submit")
