"""世界模型示例场景（DEMO 模型）。

不接上游、不扣积分，点一下就能进入完整链路：输入机位 → 新视角 → 高斯重建 → GLB。
场景按 key 落盘缓存，首次访问生成、之后复用，避免每次点都重算十万点。
"""

from __future__ import annotations

from pathlib import Path

from app.world import scene as ws

DEMOS: list[dict] = [
    {
        "key": "teahouse",
        "name": "黄昏茶室",
        "prompt": "黄昏的日式茶室，木格栅、榻榻米与低矮茶台，暖光从纸窗透进来",
        "quality": "draft",
        "tags": ["室内", "暖光"],
    },
    {
        "key": "gallery",
        "name": "白色画廊",
        "prompt": "极简白色画廊，水磨石地面、拱形门洞与一束顶光",
        "quality": "draft",
        "tags": ["室内", "极简"],
    },
    {
        "key": "study",
        "name": "深夜书房",
        "prompt": "深夜书房，深色胡桃木书架围合，一盏台灯照亮书桌",
        "quality": "draft",
        "tags": ["室内", "夜景"],
    },
    {
        "key": "courtyard",
        "name": "雨后庭院",
        "prompt": "雨后的小庭院，青砖地面、竹篱与矮松，天空刚放晴",
        "quality": "refined",
        "tags": ["室外", "自然"],
    },
]


def find(key: str) -> dict | None:
    return next((d for d in DEMOS if d["key"] == key), None)


def preview(key: str) -> str:
    """列表页只需要缩略图：SVG 是常量级写入，点云等真正打开项目时再算。"""
    demo = find(key)
    if demo is None:
        raise KeyError(key)
    scene_id = f"demo_{key}"
    svg_name = f"{scene_id}.svg"
    if not ws.scene_path(svg_name).exists():
        ws.write_preview(scene_id, demo["prompt"])
    return ws.scene_url(svg_name)


def ensure(key: str) -> tuple[str, str, str]:
    """确保示例场景资产存在，返回 (scene_id, scene_url, preview_url)。"""
    demo = find(key)
    if demo is None:
        raise KeyError(key)

    scene_id = f"demo_{key}"
    revision = 1
    ply_name = f"{scene_id}-v{revision}.ply"

    if not ws.scene_path(ply_name).exists():
        ws.write_scene(scene_id, demo["prompt"], revision, demo["quality"])

    return scene_id, ws.scene_url(ply_name), preview(key)


def scene_file(key: str) -> Path | None:
    demo = find(key)
    if demo is None:
        return None
    return ws.scene_path(f"demo_{key}-v1.ply")
