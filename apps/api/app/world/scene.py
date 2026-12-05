"""世界模型场景生成：程序化房间点云（PLY）与占位网格（GLB）。

上游接入前用这里生成的场景保证链路可跑：点云带真实坐标与颜色，前端可直接
解码、取景、按视锥回投；网格与点云使用同一组盒体，导出后与点云对齐。
真实 Atlas / 世界模型上游接入后，只需把 ``build_scene`` 换成上游返回的
SPZ / PLY，其余流程（位姿、机位、高斯重建、导出）保持不变。
"""

from __future__ import annotations

import colorsys
import hashlib
import json
import math
import os
import random
import struct
from pathlib import Path

WORLD_ROOT = Path(os.getenv("WORLD_ASSET_DIR", "var"))
SCENE_DIR = WORLD_ROOT / "world"
STATIC_PREFIX = "/api/v1/static/world"

ROOM_W = 3.2
ROOM_D = 3.2
ROOM_H = 2.9


def _ensure_dir() -> None:
    SCENE_DIR.mkdir(parents=True, exist_ok=True)


def scene_path(name: str) -> Path:
    _ensure_dir()
    return SCENE_DIR / name


def scene_url(name: str) -> str:
    return f"{STATIC_PREFIX}/{name}"


def _seed(prompt: str, revision: int, quality: str) -> int:
    raw = f"{prompt}|{revision}|{quality}".encode("utf-8")
    return int(hashlib.sha1(raw).hexdigest()[:12], 16)


def _rgb(hue: float, sat: float, light: float) -> tuple[int, int, int]:
    r, g, b = colorsys.hls_to_rgb(hue % 1.0, min(max(light, 0), 1), min(max(sat, 0), 1))
    return int(r * 255), int(g * 255), int(b * 255)


def _palette(prompt: str) -> dict[str, tuple[int, int, int]]:
    """按提示词哈希取一个色相，保证同一提示词每次生成同一套配色。"""
    hue = (int(hashlib.md5(prompt.encode("utf-8")).hexdigest()[:6], 16) % 360) / 360.0
    return {
        "floor": _rgb(hue + 0.55, 0.10, 0.28),
        "ceiling": _rgb(hue + 0.52, 0.06, 0.62),
        "wall": _rgb(hue + 0.5, 0.12, 0.52),
        "accent": _rgb(hue, 0.55, 0.48),
        "soft": _rgb(hue + 0.12, 0.30, 0.62),
    }


def _boxes(prompt: str, rnd: random.Random) -> list[tuple[float, float, float, float, float, float, tuple[int, int, int]]]:
    """房间外壳 + 若干家具盒体。点云与网格共用，保证两者对齐。"""
    pal = _palette(prompt)
    w, d, h = ROOM_W, ROOM_D, ROOM_H
    boxes: list[tuple[float, float, float, float, float, float, tuple[int, int, int]]] = [
        (0.0, -0.06, 0.0, 2 * w, 0.12, 2 * d, pal["floor"]),
        (0.0, h + 0.06, 0.0, 2 * w, 0.12, 2 * d, pal["ceiling"]),
        (0.0, h / 2, -d, 2 * w, h, 0.12, pal["wall"]),
        (0.0, h / 2, d, 2 * w, h, 0.12, pal["wall"]),
        (-w, h / 2, 0.0, 0.12, h, 2 * d, pal["wall"]),
        (w, h / 2, 0.0, 0.12, h, 2 * d, pal["wall"]),
    ]

    # 家具：靠墙或靠角落摆放，避免挡住中心漫游区
    slots = [(-w + 0.75, -d + 0.9), (w - 0.8, -d + 0.8), (w - 0.7, d - 0.9), (-w + 0.9, d - 0.85)]
    rnd.shuffle(slots)
    for i in range(rnd.randint(2, 4)):
        cx, cz = slots[i % len(slots)]
        sx = rnd.uniform(0.7, 1.5)
        sy = rnd.uniform(0.5, 1.1)
        sz = rnd.uniform(0.5, 1.0)
        boxes.append((cx, sy / 2, cz, sx, sy, sz, pal["accent"] if i % 2 == 0 else pal["soft"]))

    # 中庭一张矮台，给机位一个参照物
    boxes.append((0.0, 0.28, 0.0, 1.3, 0.56, 0.7, pal["soft"]))
    return boxes


def _sample_box(
    box: tuple[float, float, float, float, float, float, tuple[int, int, int]],
    count: int,
    rnd: random.Random,
    jitter: float = 0.006,
) -> list[tuple[float, float, float, int, int, int]]:
    """在盒体表面均匀采样（按各面面积加权）。"""
    cx, cy, cz, sx, sy, sz, color = box
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    faces = [
        (sx * sz, "y", -hy, "x", sx, "z", sz),
        (sx * sz, "y", hy, "x", sx, "z", sz),
        (sx * sy, "z", -hz, "x", sx, "y", sy),
        (sx * sy, "z", hz, "x", sx, "y", sy),
        (sy * sz, "x", -hx, "y", sy, "z", sz),
        (sy * sz, "x", hx, "y", sy, "z", sz),
    ]
    total = sum(f[0] for f in faces) or 1.0
    out: list[tuple[float, float, float, int, int, int]] = []
    base_r, base_g, base_b = color
    for area, axis, offset, a1, l1, a2, l2 in faces:
        n = max(0, int(round(count * area / total)))
        for _ in range(n):
            u = rnd.uniform(-0.5, 0.5)
            v = rnd.uniform(-0.5, 0.5)
            p = {"x": cx, "y": cy, "z": cz}
            p[axis] += offset
            p[a1] += u * l1
            p[a2] += v * l2
            shade = rnd.uniform(0.82, 1.08)
            r = min(255, max(0, int(base_r * shade + rnd.uniform(-6, 6))))
            g = min(255, max(0, int(base_g * shade + rnd.uniform(-6, 6))))
            b = min(255, max(0, int(base_b * shade + rnd.uniform(-6, 6))))
            out.append(
                (
                    p["x"] + rnd.gauss(0, jitter),
                    p["y"] + rnd.gauss(0, jitter),
                    p["z"] + rnd.gauss(0, jitter),
                    r,
                    g,
                    b,
                )
            )
    return out


def build_points(prompt: str, revision: int, quality: str) -> list[tuple[float, float, float, int, int, int]]:
    """生成点云：草稿约 11 万点，精修约 32 万点（房间尺度下表面才能连成片）。"""
    budget = {"draft": 110000, "refined": 320000}.get(quality, 110000)
    rnd = random.Random(_seed(prompt, revision, quality))
    boxes = _boxes(prompt, rnd)
    total_area = sum(2 * (b[3] * b[4] + b[4] * b[5] + b[3] * b[5]) for b in boxes) or 1.0
    points: list[tuple[float, float, float, int, int, int]] = []
    for box in boxes:
        area = 2 * (box[3] * box[4] + box[4] * box[5] + box[3] * box[5])
        count = int(round(budget * area / total_area))
        points.extend(_sample_box(box, max(count, 200), rnd))

    # 少量浮尘点：真实重建里常见，用来检验取景对飞点的鲁棒性
    pal = _palette(prompt)
    for _ in range(budget // 120):
        points.append(
            (
                rnd.uniform(-ROOM_W, ROOM_W),
                rnd.uniform(0.1, ROOM_H),
                rnd.uniform(-ROOM_D, ROOM_D),
                *pal["soft"],
            )
        )
    return points


def _ply(points: list[tuple[float, float, float, int, int, int]]) -> bytes:
    header = (
        "ply\n"
        "format binary_little_endian 1.0\n"
        f"element vertex {len(points)}\n"
        "property float x\nproperty float y\nproperty float z\n"
        "property uchar red\nproperty uchar green\nproperty uchar blue\n"
        "end_header\n"
    ).encode("ascii")
    body = bytearray(header)
    pack = struct.Struct("<fffBBB").pack
    for p in points:
        body += pack(*p)
    return bytes(body)


def write_scene(scene_id: str, prompt: str, revision: int, quality: str) -> str:
    """写出一个点云文件，返回相对 URL（前端按 API 源拼接）。"""
    points = build_points(prompt, revision, quality)
    name = f"{scene_id}-v{revision}.ply"
    scene_path(name).write_bytes(_ply(points))
    return scene_url(name)


def write_preview(scene_id: str, prompt: str) -> str:
    """缩略图：不依赖 Pillow，直接写 SVG，供项目列表展示。"""
    pal = _palette(prompt)
    name = f"{scene_id}.svg"
    fill = "#%02x%02x%02x" % pal["floor"]
    accent = "#%02x%02x%02x" % pal["accent"]
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="480" height="270" viewBox="0 0 480 270">'
        f'<rect width="480" height="270" fill="{fill}"/>'
        f'<path d="M0 270 L240 110 L480 270 Z" fill="{accent}" opacity="0.45"/>'
        f'<path d="M70 30 L410 30 L480 270 L0 270 Z" fill="none" stroke="#ffffff" stroke-opacity="0.18"/>'
        "</svg>"
    )
    scene_path(name).write_text(svg, encoding="utf-8")
    return scene_url(name)


# --------------------------------------------------------------------------- GLB


def _glb(boxes: list[tuple[float, float, float, float, float, float, tuple[int, int, int]]]) -> bytes:
    """最小可用 GLB：盒体网格 + 顶点色，供「网格导出」使用。"""
    verts: list[float] = []
    cols: list[int] = []
    idx: list[int] = []
    faces = [
        (0, 1, 2),
        (0, 2, 3),
        (4, 6, 5),
        (4, 7, 6),
        (0, 4, 5),
        (0, 5, 1),
        (1, 5, 6),
        (1, 6, 2),
        (2, 6, 7),
        (2, 7, 3),
        (3, 7, 4),
        (3, 4, 0),
    ]
    for cx, cy, cz, sx, sy, sz, color in boxes:
        base = len(verts) // 3
        hx, hy, hz = sx / 2, sy / 2, sz / 2
        corners = [
            (cx - hx, cy - hy, cz - hz),
            (cx + hx, cy - hy, cz - hz),
            (cx + hx, cy + hy, cz - hz),
            (cx - hx, cy + hy, cz - hz),
            (cx - hx, cy - hy, cz + hz),
            (cx + hx, cy - hy, cz + hz),
            (cx + hx, cy + hy, cz + hz),
            (cx - hx, cy + hy, cz + hz),
        ]
        for c in corners:
            verts.extend([round(v, 4) for v in c])
            cols.extend([color[0], color[1], color[2], 255])
        for f in faces:
            idx.extend([base + i for i in f])

    pos = struct.pack(f"<{len(verts)}f", *verts)
    col = bytes(cols)
    ind = struct.pack(f"<{len(idx)}I", *idx)

    vcount = len(verts) // 3
    xs = verts[0::3]
    ys = verts[1::3]
    zs = verts[2::3]
    gltf = {
        "asset": {"version": "2.0", "generator": "BlazeAI world stub"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": "world"}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "COLOR_0": 1}, "indices": 2, "material": 0}]}],
        "materials": [
            {
                "name": "world",
                "pbrMetallicRoughness": {
                    "baseColorFactor": [1, 1, 1, 1],
                    "metallicFactor": 0.0,
                    "roughnessFactor": 0.92,
                },
                "doubleSided": True,
            }
        ],
        "buffers": [{"byteLength": len(pos) + len(col) + len(ind)}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": 0, "byteLength": len(pos), "target": 34962},
            {"buffer": 0, "byteOffset": len(pos), "byteLength": len(col), "target": 34962},
            {"buffer": 0, "byteOffset": len(pos) + len(col), "byteLength": len(ind), "target": 34963},
        ],
        "accessors": [
            {
                "bufferView": 0,
                "componentType": 5126,
                "count": vcount,
                "type": "VEC3",
                "min": [min(xs), min(ys), min(zs)],
                "max": [max(xs), max(ys), max(zs)],
            },
            {"bufferView": 1, "componentType": 5121, "normalized": True, "count": vcount, "type": "VEC4"},
            {"bufferView": 2, "componentType": 5125, "count": len(idx), "type": "SCALAR"},
        ],
    }

    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    json_bytes += b" " * ((4 - len(json_bytes) % 4) % 4)
    bin_bytes = pos + col + ind
    bin_bytes += b"\x00" * ((4 - len(bin_bytes) % 4) % 4)

    total = 12 + 8 + len(json_bytes) + 8 + len(bin_bytes)
    out = bytearray()
    out += struct.pack("<III", 0x46546C67, 2, total)
    out += struct.pack("<II", len(json_bytes), 0x4E4F534A) + json_bytes
    out += struct.pack("<II", len(bin_bytes), 0x004E4942) + bin_bytes
    return bytes(out)


def write_mesh(scene_id: str, prompt: str, revision: int) -> str:
    rnd = random.Random(_seed(prompt, revision, "mesh"))
    name = f"{scene_id}-v{revision}.glb"
    scene_path(name).write_bytes(_glb(_boxes(prompt, rnd)))
    return scene_url(name)


# ------------------------------------------------------------------ 初始机位


def walk_poses() -> list[dict]:
    """初始输入机位：房间四角向中心看，覆盖前后左右四个方向。"""
    r = 2.2
    targets = [
        (0.0, 1.35, 0.0),
        (0.0, 1.35, 0.0),
        (0.0, 1.25, 0.0),
        (0.0, 1.30, 0.0),
    ]
    angles = [math.radians(a) for a in (35, 145, 215, 325)]
    poses = []
    for (target, ang) in zip(targets, angles):
        pos = (math.sin(ang) * r, 1.62, math.cos(ang) * r)
        poses.append(pose_look_at(pos, target, 58.0))
    return poses


def pose_look_at(
    position: tuple[float, float, float],
    target: tuple[float, float, float],
    fov: float = 58.0,
) -> dict:
    """把「机位 → 注视点」转成 Atlas 约定的 rub 位姿（Three.js 坐标系）。"""
    dx = target[0] - position[0]
    dy = target[1] - position[1]
    dz = target[2] - position[2]
    length = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
    dx, dy, dz = dx / length, dy / length, dz / length
    pitch = math.asin(max(-1.0, min(1.0, dy)))
    yaw = math.atan2(-dx, -dz)
    cy, sy = math.cos(yaw / 2), math.sin(yaw / 2)
    cp, sp = math.cos(pitch / 2), math.sin(pitch / 2)
    quat = (cy * sp, sy * cp, -sy * sp, cy * cp)
    r = lambda v: round(v, 4)
    return {
        "position": [r(position[0]), r(position[1]), r(position[2])],
        "quaternion": [r(quat[0]), r(quat[1]), r(quat[2]), r(quat[3])],
        "fov": fov,
    }


def orbit_poses(center: tuple[float, float, float], radius: float, count: int, fov: float = 58.0) -> list[dict]:
    """绕当前场景中心生成一组环绕机位（前端「环绕 ×6」用）。"""
    poses = []
    for i in range(count):
        ang = 2 * math.pi * i / count
        pos = (center[0] + math.sin(ang) * radius, center[1] + 0.45, center[2] + math.cos(ang) * radius)
        poses.append(pose_look_at(pos, center, fov))
    return poses
