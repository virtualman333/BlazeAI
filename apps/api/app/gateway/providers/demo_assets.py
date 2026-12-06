"""Stub provider 的演示资产：生成真实文件而不是假 URL。

图片 / 3D / 场景 / 文本都落在 var/ 下并通过 /api/v1/static 直出，
前端预览、下载、转存链路都能正常走通；视频暂无本地编码器，保留占位 URL。
"""

import colorsys
import hashlib
import struct
import zlib
from pathlib import Path

from app.world.scene import STATIC_PREFIX, WORLD_ROOT, write_mesh, write_scene

DEMO_DIR = WORLD_ROOT / "world" / "demo-generated"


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


def _rgb(hue: float, light: float, sat: float = 0.35) -> tuple[int, int, int]:
    r, g, b = colorsys.hls_to_rgb(hue % 1.0, max(0.0, min(1.0, light)), sat)
    return int(r * 255), int(g * 255), int(b * 255)


def demo_image(prompt: str, seed: str) -> str:
    """生成一张有辨识度的渐变 PNG（同一提示词稳定复现）。"""
    hue = (int(hashlib.md5(prompt.encode("utf-8")).hexdigest()[:6], 16) % 360) / 360.0
    width, height = 384, 256
    buffer = bytearray(width * height * 3)
    accent = _rgb(hue + 0.12, 0.62, 0.55)
    for y in range(height):
        base = _rgb(hue, 0.20 + 0.32 * y / height)
        row = bytearray(base * width)
        # 中央放一个高亮方块，避免纯渐变看起来像空图
        if height * 0.3 <= y <= height * 0.7:
            x0, x1 = int(width * 0.3), int(width * 0.7)
            for x in range(x0, x1):
                off = (y * width + x) * 3
                row[off : off + 3] = bytes(accent)
        buffer[y * width * 3 : (y + 1) * width * 3] = row
    DEMO_DIR.mkdir(parents=True, exist_ok=True)
    name = f"img_{seed[:12]}.png"
    (DEMO_DIR / name).write_bytes(_png(width, height, buffer))
    return f"{STATIC_PREFIX}/demo-generated/{name}"


def demo_model(prompt: str, scene_id: str) -> str:
    return write_mesh(scene_id, prompt, 1)


def demo_scene(prompt: str, scene_id: str) -> str:
    return write_scene(scene_id, prompt, 1, "draft")


def demo_text(prompt: str, seed: str) -> str:
    """文本演示结果写成 txt，便于资产列表里直接打开。"""
    DEMO_DIR.mkdir(parents=True, exist_ok=True)
    name = f"txt_{seed[:12]}.txt"
    content = f"[BlazeAI 演示模型]\n提示词：{prompt}\n\n这是一段本地生成的演示文本，接入真实上游后会自动替换为模型输出。\n"
    (DEMO_DIR / name).write_text(content, encoding="utf-8")
    return f"{STATIC_PREFIX}/demo-generated/{name}"
