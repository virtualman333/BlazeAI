"""世界模型：程序化场景、位姿约定与接口鉴权。"""

import json
import math
import struct

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.world import scene as ws

client = TestClient(app)


def test_build_points_density():
    draft = ws.build_points("安静的陶艺工作室，午后侧光", 1, "draft")
    refined = ws.build_points("安静的陶艺工作室，午后侧光", 1, "refined")
    assert 150000 <= len(draft) <= 320000
    assert len(refined) >= len(draft) * 2


def test_ply_is_binary_little_endian():
    points = ws.build_points("world", 1, "draft")
    data = ws._ply(points)
    assert data.startswith(b"ply\nformat binary_little_endian 1.0\n")
    assert f"element vertex {len(points)}".encode() in data
    header_end = data.index(b"end_header\n") + len(b"end_header\n")
    assert len(data) - header_end == len(points) * 15  # 3×float + 3×uchar

    x, y, z, r, g, b = struct.unpack("<fffBBB", data[header_end : header_end + 15])
    for got, want in zip((x, y, z), points[0][:3]):
        assert math.isclose(got, want, rel_tol=1e-6, abs_tol=1e-6)
    assert (r, g, b) == points[0][3:]


def test_build_points_are_deterministic():
    a = ws.build_points("同一个提示词", 1, "draft")
    b = ws.build_points("同一个提示词", 1, "draft")
    assert a == b
    c = ws.build_points("同一个提示词", 2, "draft")
    assert a != c


def test_pose_look_at_axes():
    # 从原点看向 -Z：单位四元数
    pose = ws.pose_look_at((0.0, 0.0, 0.0), (0.0, 0.0, -2.0))
    assert pose["quaternion"][3] == 1.0

    # 看向 +X：绕 Y 转 -90°，四元数 (0, -0.7071, 0, 0.7071)
    pose = ws.pose_look_at((0.0, 0.0, 0.0), (2.0, 0.0, 0.0))
    _, qy, _, qw = pose["quaternion"]
    assert math.isclose(qy, -math.sqrt(0.5), rel_tol=1e-3)
    assert math.isclose(qw, math.sqrt(0.5), rel_tol=1e-3)


def test_walk_poses_are_normalized():
    poses = ws.walk_poses()
    assert len(poses) == 4
    for pose in poses:
        q = pose["quaternion"]
        assert math.isclose(sum(v * v for v in q), 1.0, rel_tol=1e-3)
        assert 0.5 < pose["position"][1] < 2.0


def test_glb_is_valid_container():
    url = ws.write_mesh("ws_test_glb", "测试场景", 1)
    assert url.startswith("/api/v1/static/world/")
    raw = ws.scene_path("ws_test_glb-v1.glb").read_bytes()
    magic, version, length = struct.unpack("<III", raw[:12])
    assert magic == 0x46546C67 and version == 2 and length == len(raw)

    json_len, json_type = struct.unpack("<II", raw[12:20])
    assert json_type == 0x4E4F534A
    gltf = json.loads(raw[20 : 20 + json_len].decode("utf-8").rstrip())
    assert gltf["asset"]["version"] == "2.0"
    assert "POSITION" in gltf["meshes"][0]["primitives"][0]["attributes"]


def test_world_endpoints_require_auth():
    assert client.get("/api/v1/world/pricing").status_code == 401
    assert client.get("/api/v1/world/projects").status_code == 401
    assert client.post("/api/v1/world/projects", json={"prompt": "test"}).status_code == 401
    assert client.get("/api/v1/world/demos").status_code == 401


def test_demo_scene_is_cached():
    from app.world import demos as wd

    assert wd.find("teahouse") is not None
    assert wd.find("nope") is None
    with pytest.raises(KeyError):
        wd.ensure("nope")

    scene_id, scene_url, preview_url = wd.ensure("teahouse")
    assert scene_id == "demo_teahouse"
    assert scene_url.endswith("demo_teahouse-v1.ply")
    assert preview_url.endswith("demo_teahouse.svg")

    ply = wd.scene_file("teahouse")
    assert ply is not None and ply.exists()
    first = ply.stat().st_mtime_ns
    # 第二次直接命中缓存，不再重写十万点的文件
    wd.ensure("teahouse")
    assert ply.stat().st_mtime_ns == first
    assert ply.read_bytes()[:3] == b"ply"
