"""Agent 模式用例：计划拆解与步骤收敛。

LLM 输出不可信（可能给错类型、漏 prompt、写「根据上一步」这类指代），
所以判定必须钉住；LLM 不可用时也必须能退回规则拆解，而不是整个功能不可用。
"""

import pytest

from app.agents.llm import LLMError, parse_json_content
from app.agents.run_planner import (
    STEP_KINDS,
    heuristic_plan,
    normalize_steps,
)


# ---------- JSON 解析 ----------


def test_parse_json_content_handles_code_fence():
    assert parse_json_content('```json\n{"steps": []}\n```') == {"steps": []}
    assert parse_json_content('{"a": 1}') == {"a": 1}


def test_parse_json_content_extracts_object_from_chatter():
    text = '好的，这是方案：\n{"summary": "x", "steps": []}\n希望有帮助。'
    assert parse_json_content(text)["summary"] == "x"


def test_parse_json_content_rejects_non_object():
    with pytest.raises(LLMError):
        parse_json_content("[1, 2, 3]")
    with pytest.raises(LLMError):
        parse_json_content("完全没有 JSON")


# ---------- 步骤收敛 ----------


def test_normalize_steps_accepts_valid_plan():
    steps = normalize_steps(
        [
            {"kind": "image", "title": "概念图", "prompt": "雨后庭院", "use_previous": False},
            {"kind": "video", "title": "镜头推进", "prompt": "镜头缓慢推进", "use_previous": True},
        ]
    )
    assert [s["kind"] for s in steps] == ["image", "video"]
    assert steps[1]["use_previous"] is True


def test_normalize_steps_rejects_bad_kind_and_missing_prompt():
    with pytest.raises(ValueError):
        normalize_steps([{"kind": "audio", "prompt": "x"}])
    with pytest.raises(ValueError):
        normalize_steps([{"kind": "image", "prompt": "  "}])
    with pytest.raises(ValueError):
        normalize_steps([])
    with pytest.raises(ValueError):
        normalize_steps("不是数组")


def test_normalize_steps_first_step_cannot_use_previous():
    steps = normalize_steps([{"kind": "image", "prompt": "x", "use_previous": True}])
    assert steps[0]["use_previous"] is False


def test_normalize_steps_respects_allowed_capabilities():
    steps = normalize_steps(
        [
            {"kind": "image", "prompt": "a"},
            {"kind": "video", "prompt": "b"},
        ],
        capabilities=["image"],
    )
    assert [s["kind"] for s in steps] == ["image"]

    with pytest.raises(ValueError):
        normalize_steps([{"kind": "video", "prompt": "b"}], capabilities=["image"])


def test_normalize_steps_caps_at_six():
    steps = normalize_steps([{"kind": "image", "prompt": f"p{i}"} for i in range(10)])
    assert len(steps) == 6


# ---------- 规则拆解 ----------


def test_heuristic_plan_video_chain():
    plan = heuristic_plan("做一段城市黄昏的短片")
    assert plan["used_llm"] is False
    assert [s["kind"] for s in plan["steps"]] == ["image", "video"]
    assert plan["steps"][1]["use_previous"] is True


def test_heuristic_plan_3d_chain():
    plan = heuristic_plan("把这个角色做成 3D 手办")
    assert [s["kind"] for s in plan["steps"]] == ["image", "image3d"]


def test_heuristic_plan_world_chain():
    plan = heuristic_plan("生成一个可以走进去的森林场景")
    assert [s["kind"] for s in plan["steps"]] == ["image", "world"]


def test_heuristic_plan_defaults_to_image():
    plan = heuristic_plan("一只戴围巾的猫")
    assert [s["kind"] for s in plan["steps"]] == ["image"]
    assert plan["steps"][0]["prompt"] == "一只戴围巾的猫"


def test_heuristic_plan_respects_capabilities():
    plan = heuristic_plan("做一段短片", capabilities=["video"])
    assert [s["kind"] for s in plan["steps"]] == ["video"]


def test_heuristic_steps_are_always_valid():
    for goal in ("短片", "3D 模型", "可漫游场景", "随便画点什么"):
        steps = normalize_steps(heuristic_plan(goal)["steps"])
        assert steps
        for step in steps:
            assert step["kind"] in STEP_KINDS
            assert step["prompt"]
