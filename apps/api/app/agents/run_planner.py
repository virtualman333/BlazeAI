"""Agent 计划：把一个目标拆成多步可执行的生成任务。

LLM 负责拆解与写提示词；LLM 不可用或输出不合法时退回规则拆解 —— Agent 模式
不能因为「没配模型」就整个不能用，只是退化成按关键词猜意图。
"""

import re

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.llm import LLMError, chat_json_via_catalog

#: 步骤允许的类型（与生成任务 kind 一致）
STEP_KINDS = ("image", "video", "image3d", "world")

KIND_LABEL = {"image": "图片", "video": "视频", "image3d": "3D 模型", "world": "可漫游场景"}

SYSTEM_PROMPT = """你是 BlazeAI 的创作 Agent 编排器。用户给你一个创作目标，你要把它拆成 2-6 个可以依次执行的生成步骤。

严格只输出一个 JSON 对象，不要输出任何解释文字：
{
  "summary": "一句话说明你的整体方案",
  "steps": [
    {
      "kind": "image | video | image3d | world",
      "title": "这一步做什么（中文，10 字以内）",
      "prompt": "直接喂给生成模型的提示词，具体、可执行",
      "use_previous": true 或 false
    }
  ]
}

规则：
1. kind 只能取 image（图片）、video（视频）、image3d（3D 模型）、world（可漫游 3D 场景）四种。
2. 步骤要有依赖顺序：需要前一步产物时把 use_previous 设为 true（例如先出概念图再生视频或 3D）。
3. 提示词要写清主体、风格、光线、镜头，不要写「根据上一步」这类指代。
4. 最后一步应该是最终交付物；不要为了凑数加无意义的步骤。
5. 只能使用用户允许的能力类型；用户没限制时按目标自行判断。
"""

USER_TEMPLATE = """创作目标：{goal}

允许的能力类型：{capabilities}
"""


def _clean_prompt(goal: str) -> str:
    return re.sub(r"\s+", " ", goal).strip()[:600]


def heuristic_plan(goal: str, capabilities: list[str] | None = None) -> dict:
    """规则拆解：按关键词猜意图，保证没有 LLM 时也能跑。"""
    text = goal.lower()
    allowed = set(capabilities or STEP_KINDS)
    wants_video = any(k in text for k in ("视频", "短片", "动画", "镜头", "video", "clip"))
    wants_3d = any(k in text for k in ("3d", "模型", "手办", "雕像", "白模", "glb"))
    wants_world = any(k in text for k in ("场景", "世界", "房间", "可漫游", "走进", "scene", "world"))
    prompt = _clean_prompt(goal)

    steps: list[dict] = []
    if wants_world and "world" in allowed:
        # 场景一般先出一张概念图定调，再生成可漫游场景
        if "image" in allowed:
            steps.append(
                {
                    "kind": "image",
                    "title": "概念图定调",
                    "prompt": f"{prompt}，电影感概念设定图，广角，氛围光线",
                    "use_previous": False,
                }
            )
        steps.append(
            {
                "kind": "world",
                "title": "生成可漫游场景",
                "prompt": f"{prompt}，可漫游的 3D 场景，空间层次清晰",
                "use_previous": bool(steps),
            }
        )
    elif wants_3d and "image3d" in allowed:
        if "image" in allowed:
            steps.append(
                {
                    "kind": "image",
                    "title": "先出参考图",
                    "prompt": f"{prompt}，单体主体，纯色背景，正面光照，适合建模参考",
                    "use_previous": False,
                }
            )
        steps.append(
            {
                "kind": "image3d",
                "title": "生成 3D 模型",
                "prompt": f"{prompt}，完整单体，结构清晰",
                "use_previous": bool(steps),
            }
        )
    elif wants_video and "video" in allowed:
        if "image" in allowed:
            steps.append(
                {
                    "kind": "image",
                    "title": "先出关键帧",
                    "prompt": f"{prompt}，电影感关键帧，构图稳定",
                    "use_previous": False,
                }
            )
        steps.append(
            {
                "kind": "video",
                "title": "生成视频",
                "prompt": f"{prompt}，镜头缓慢推进，运动自然流畅",
                "use_previous": bool(steps),
            }
        )
    else:
        steps.append(
            {
                "kind": "image" if "image" in allowed else sorted(allowed)[0],
                "title": "生成图片",
                "prompt": prompt,
                "use_previous": False,
            }
        )

    return {
        "summary": "按目标关键词拆解（未使用 LLM）",
        "steps": steps,
        "used_llm": False,
        "note": "没有可用的 LLM，已按规则拆解；选择模型后可得到更贴合意图的方案",
    }


def normalize_steps(raw_steps, capabilities: list[str] | None = None) -> list[dict]:
    """把 LLM 输出收敛成可信的步骤列表；不合法就抛 ValueError 交给上层回退。"""
    if not isinstance(raw_steps, list) or not raw_steps:
        raise ValueError("steps 必须是非空数组")
    allowed = set(capabilities or STEP_KINDS)

    steps: list[dict] = []
    for item in raw_steps[:6]:
        if not isinstance(item, dict):
            raise ValueError("步骤必须是对象")
        kind = str(item.get("kind") or "").strip()
        if kind not in STEP_KINDS:
            raise ValueError(f"不支持的步骤类型：{kind!r}")
        if kind not in allowed:
            continue
        prompt = str(item.get("prompt") or "").strip()
        if not prompt:
            raise ValueError("步骤缺少 prompt")
        steps.append(
            {
                "kind": kind,
                "title": (str(item.get("title") or KIND_LABEL[kind]).strip() or KIND_LABEL[kind])[:32],
                "prompt": prompt[:2000],
                "use_previous": bool(item.get("use_previous")) and bool(steps),
            }
        )

    if not steps:
        raise ValueError("没有可执行的步骤")
    return steps


async def plan_run(
    db: AsyncSession,
    goal: str,
    llm_model: str | None,
    capabilities: list[str] | None = None,
) -> dict:
    """返回 {summary, steps, used_llm, note}。LLM 失败时自动退回规则拆解。"""
    goal = (goal or "").strip()
    if not goal:
        raise ValueError("目标不能为空")

    if llm_model:
        try:
            data = await chat_json_via_catalog(
                db,
                llm_model,
                SYSTEM_PROMPT,
                USER_TEMPLATE.format(
                    goal=goal[:2000],
                    capabilities="、".join(capabilities or STEP_KINDS),
                ),
            )
            steps = normalize_steps(data.get("steps"), capabilities)
            return {
                "summary": str(data.get("summary") or "已按目标拆解为多步")[:300],
                "steps": steps,
                "used_llm": True,
                "note": "",
            }
        except (LLMError, ValueError) as exc:
            fallback = heuristic_plan(goal, capabilities)
            fallback["note"] = f"LLM 未能给出可用方案（{exc}），已按规则拆解"
            return fallback

    return heuristic_plan(goal, capabilities)
