"""Stub provider 必须产出真实文件，前端预览才不会出现裂图。"""

import pytest

from app.gateway.base import GenerateRequest
from app.gateway.capabilities import Capability
from app.gateway.providers.stub import StubProvider
from app.world.scene import WORLD_ROOT


@pytest.mark.asyncio
async def test_stub_image_is_real_png():
    result = await StubProvider().generate(
        GenerateRequest(capability=Capability.TEXT_TO_IMAGE, prompt="a cat")
    )
    url = result.assets[0]["url"]
    assert url.startswith("/api/v1/static/world/demo-generated/")
    path = WORLD_ROOT / url.removeprefix("/api/v1/static/")
    assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


@pytest.mark.asyncio
async def test_stub_3d_is_real_glb():
    result = await StubProvider().generate(
        GenerateRequest(capability=Capability.TEXT_TO_3D, prompt="a cat figurine")
    )
    url = result.assets[0]["url"]
    assert url.endswith(".glb")
    path = WORLD_ROOT / url.removeprefix("/api/v1/static/")
    assert path.exists()
    assert path.read_bytes()[:4] == b"glTF"
