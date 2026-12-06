"""新视角出图：把场景点云按目标机位投影成 PNG。

上游 Atlas 未接入前的本地实现——生成的是真实可下载图像（不是占位符），
接入真实上游时只需替换 render_view_image 的实现，调用方无需改动。
不依赖 numpy / Pillow，纯标准库。
"""

import math
import struct
import zlib
from pathlib import Path

from app.world.scene import STATIC_PREFIX, WORLD_ROOT, build_points

RENDER_DIR = WORLD_ROOT / "world" / "renders"
WIDTH = 640
HEIGHT = 360


def _png(width: int, height: int, rgb: bytearray) -> bytes:
    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)
        raw.extend(rgb[y * stride : (y + 1) * stride])
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
        + chunk(b"IEND", b"")
    )


def _conjugate(q) -> tuple[float, float, float, float]:
    x, y, z, w = (float(v) for v in (q[0], q[1], q[2], q[3]))
    return -x, -y, -z, w


def _rotate(v: tuple[float, float, float], q: tuple[float, float, float, float]) -> tuple[float, float, float]:
    """用四元数旋转向量（标准 q*v*q^-1）。"""
    x, y, z, w = q
    vx, vy, vz = v
    # t = 2 * cross(q.xyz, v)
    tx = 2 * (y * vz - z * vy)
    ty = 2 * (z * vx - x * vz)
    tz = 2 * (x * vy - y * vx)
    return (
        vx + w * tx + (y * tz - z * ty),
        vy + w * ty + (z * tx - x * tz),
        vz + w * tz + (x * ty - y * tx),
    )


def render_view_image(
    *,
    scene_id: str,
    view_id: str,
    prompt: str,
    revision: int,
    quality: str,
    pose,
) -> tuple[str, int]:
    """渲染一张新视角图，返回 (站内 URL, 参与渲染的点数)。"""
    points = build_points(prompt, revision, quality)
    position = [float(v) for v in pose.position]
    quaternion = _conjugate(pose.quaternion)
    fov = float(getattr(pose, "fov", 58) or 58)
    focal = (HEIGHT / 2) / math.tan(math.radians(fov) / 2)

    # 深色渐变背景，避免空像素是纯黑
    buffer = bytearray(WIDTH * HEIGHT * 3)
    for y in range(HEIGHT):
        base = (12 + y * 9 // HEIGHT, 16 + y * 11 // HEIGHT, 23 + y * 13 // HEIGHT)
        row = bytes(base) * WIDTH
        buffer[y * WIDTH * 3 : (y + 1) * WIDTH * 3] = row

    depth = [float("inf")] * (WIDTH * HEIGHT)
    drawn = 0
    for px, py, pz, r, g, b in points:
        rel = (px - position[0], py - position[1], pz - position[2])
        cx, cy, cz = _rotate(rel, quaternion)
        if cz >= -0.05:  # 相机背后
            continue
        sx = int(WIDTH / 2 + focal * cx / -cz)
        sy = int(HEIGHT / 2 - focal * cy / -cz)
        if sx < 1 or sx >= WIDTH - 1 or sy < 1 or sy >= HEIGHT - 1:
            continue
        dist = -cz
        color = (r & 255, g & 255, b & 255)
        for oy in (-1, 0, 1):
            for ox in (-1, 0, 1):
                idx = (sy + oy) * WIDTH + (sx + ox)
                if dist >= depth[idx]:
                    continue
                depth[idx] = dist
                off = idx * 3
                buffer[off], buffer[off + 1], buffer[off + 2] = color
                drawn += 1

    folder = RENDER_DIR / str(scene_id) / f"r{revision}"
    folder.mkdir(parents=True, exist_ok=True)
    filename = f"{view_id}.png"
    (folder / filename).write_bytes(_png(WIDTH, HEIGHT, buffer))
    return f"{STATIC_PREFIX}/renders/{scene_id}/r{revision}/{filename}", drawn
