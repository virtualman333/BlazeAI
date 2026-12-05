"""世界模型示例（DEMO）—— 直接使用 atlasWeb 的真实重建资产。

资产不入库：默认放在 ``var/world/demo/``（生产由 compose 挂载只读目录），
仓库里只有这份清单 ``demo_assets.json``。资产缺失时自动退回程序化场景，
保证本地/新环境也能跑通链路。

清单结构::

    {
      "atlas-case": {
        "name": ..., "prompt": ..., "asset": "atlas-case/splats/01-splats-1.spz",
        "preview": "atlas-case/01-view.png", "quality": "refined", "tags": [...],
        "views": [{ "label": ..., "image": ..., "pose": {position, quaternion, fov} }]
      }
    }
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.world import scene as ws

DEMO_DIR = Path(os.getenv("WORLD_DEMO_DIR", str(ws.WORLD_ROOT / "world" / "demo")))
STATIC_PREFIX = f"{ws.STATIC_PREFIX}/demo"
MANIFEST = Path(__file__).with_name("demo_assets.json")

FALLBACK_PROMPT = "示例场景占位：未找到真实重建资产，已生成程序化房间"


def _load() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


DEMOS: dict = _load()
ORDER = list(DEMOS.keys())


def find(key: str) -> dict | None:
    return DEMOS.get(key)


def asset_url(rel: str) -> str:
    return f"{STATIC_PREFIX}/{rel}"


def format_label(key: str) -> str:
    demo = DEMOS.get(key)
    if not demo:
        return "PLY"
    return "PLY" if demo["asset"].lower().endswith(".ply") else "SPZ"


def points_hint(key: str) -> int:
    """按文件大小粗估点数（本项目轻量 PLY 为 15B/点：xyz float + rgb uchar）。"""
    demo = DEMOS.get(key)
    if not demo:
        return 0
    path = DEMO_DIR / demo["asset"]
    if not path.exists():
        return 0
    size = path.stat().st_size
    per = 15 if demo["asset"].lower().endswith(".ply") else 25
    return max(0, size // per)


def preview(key: str) -> str | None:
    demo = DEMOS.get(key)
    if not demo or not demo.get("preview"):
        return None
    if not (DEMO_DIR / demo["preview"]).exists():
        return None
    return asset_url(demo["preview"])


def views(key: str) -> list[dict]:
    """案例自带的真实输入机位（含原图）。对象类示例没有机位，由前端环绕补齐。"""
    demo = DEMOS.get(key)
    if not demo:
        return []
    out: list[dict] = []
    for i, item in enumerate(demo.get("views") or [], start=1):
        image = item.get("image")
        out.append(
            {
                "id": f"dv_{key}_{i:02d}",
                "label": item.get("label") or f"View {i:02d}",
                "kind": "input",
                "pose": item["pose"],
                "image_url": asset_url(image) if image and (DEMO_DIR / image).exists() else None,
                "enabled": True,
                "points": 0,
            }
        )
    return out


def ensure(key: str) -> str:
    """保证示例场景文件可访问，返回相对 URL。"""
    demo = DEMOS.get(key)
    if demo is None:
        raise KeyError(key)

    DEMO_DIR.mkdir(parents=True, exist_ok=True)
    path = DEMO_DIR / demo["asset"]
    if path.exists():
        return asset_url(demo["asset"])

    # 资产没同步过来：生成一个同尺寸的程序化房间兜底，接口与前端逻辑保持不变
    name = f"fallback-{key}.ply"
    target = DEMO_DIR / name
    if not target.exists():
        ws.write_scene(f"fallback-{key}", FALLBACK_PROMPT, 1, demo.get("quality", "draft"))
        ws.scene_path(f"fallback-{key}-v1.ply").replace(target)
    return asset_url(name)
