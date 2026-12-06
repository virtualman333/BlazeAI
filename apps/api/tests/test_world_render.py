"""新视角出图：必须是真实 PNG，不是占位字段。"""

import struct

from app.schemas.world import WorldPose
from app.world.render import render_view_image
from app.world.scene import WORLD_ROOT


def test_render_view_image_writes_valid_png():
    pose = WorldPose(position=[3.0, 2.0, 3.0], quaternion=[0.0, 0.0, 0.0, 1.0], fov=58)
    url, points = render_view_image(
        scene_id="test-render",
        view_id="v1",
        prompt="a small room",
        revision=1,
        quality="draft",
        pose=pose,
    )
    assert url.startswith("/api/v1/static/world/renders/test-render/")
    assert points > 0
    path = WORLD_ROOT / url.removeprefix("/api/v1/static/")
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    width, height = struct.unpack(">II", data[16:24])
    assert (width, height) == (640, 360)
