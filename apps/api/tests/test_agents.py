import asyncio

import pytest

from app.agents.planner import plan_scene
from app.main import app


def test_agent_routes_registered():
    paths = [r.path for r in app.routes]
    assert "/api/v1/agents/scenes" in paths
    assert "/api/v1/agents/assets" in paths
    assert "/api/v1/agents/llm-configs" in paths


def test_rule_planner_reuses_asset_and_generates_missing():
    """无 LLM 时：已有资产复用，提示词中未匹配的走生成。"""
    plan = asyncio.run(
        plan_scene(
            prompt="桌子, 一把科幻椅子",
            images=[],
            models=[],
            assets=[{"id": 7, "name": "桌子", "url": "https://x/desk.glb", "description": "木桌"}],
            llm=None,
        )
    )
    objects = plan["objects"]
    assert len(objects) == 2
    reused = [o for o in objects if o["source"] == "asset"]
    generated = [o for o in objects if o["source"] == "generated"]
    assert len(reused) == 1 and reused[0]["asset_id"] == 7
    assert len(generated) == 1 and "科幻椅子" in generated[0]["name"]


def test_rule_planner_includes_input_models():
    plan = asyncio.run(
        plan_scene(
            prompt="把它们放在房间里",
            images=[],
            models=["https://x/robot.glb"],
            assets=[],
            llm=None,
        )
    )
    objects = plan["objects"]
    assert any(o["source"] == "input_model" and o["url"] == "https://x/robot.glb" for o in objects)
    assert any(o["source"] == "generated" for o in objects)


def test_rule_planner_positions_are_distinct():
    plan = asyncio.run(
        plan_scene(prompt="沙发, 茶几, 台灯", images=[], models=[], assets=[], llm=None)
    )
    positions = [tuple(o["position"]) for o in plan["objects"]]
    assert len(set(positions)) == len(positions)
