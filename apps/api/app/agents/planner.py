"""场景规划：LLM 输出场景图；无 LLM 时按规则拆解提示词。"""

import uuid

from app.agents.llm import chat_json

SYSTEM_PROMPT = """你是一个 3D 场景编排 Agent。根据用户描述、参考图片与已有资产库，输出一个 JSON 场景图。

严格输出以下结构（不要输出其他文字）：
{
  "description": "场景整体描述",
  "environment": "studio | outdoor | night | minimal | custom",
  "objects": [
    {
      "name": "对象名称（中文简短）",
      "description": "对象外观描述，用于生成模型",
      "source": "asset | generated | input_model",
      "asset_id": 仅 source=asset 时填写资产库中的 id，其他为 null,
      "gen_prompt": 仅 source=generated 时填写给 3D 生成模型的详细提示词,
      "position": [x, y, z],
      "rotation": [0, 0, 0],
      "scale": [1, 1, 1]
    }
  ]
}

规则：
1. 优先复用「已有资产库」中语义匹配的 3D 模型，source 用 asset 并填 asset_id，不要重复生成。
2. 用户上传的 3D 模型（input_models）必须作为 source=input_model 纳入场景，url 填对应 URL。
3. 资产库与输入模型中没有的、场景需要的新对象，source=generated，写清 gen_prompt。
4. position 用合理坐标让对象错落分布（地面 y=0），避免全部堆在原点。
5. 对象数量控制在 2-8 个，不要输出空场景。
"""

USER_TEMPLATE = """用户需求：{prompt}

参考图片 URL：{images}
用户提供的 3D 模型：{models}

已有资产库（id / 名称 / 描述 / URL）：
{assets}
"""


def _default_position(index: int) -> list[float]:
    angle = index * 2.399  # 黄金角散布
    radius = 0 if index == 0 else 1.2 + index * 0.45
    return [round(radius * __import__("math").cos(angle), 2), 0, round(radius * __import__("math").sin(angle), 2)]


def _obj(name: str, description: str, source: str, index: int, **extra) -> dict:
    return {
        "id": uuid.uuid4().hex[:12],
        "name": name,
        "description": description,
        "source": source,
        "asset_id": None,
        "url": None,
        "gen_prompt": description,
        "position": _default_position(index),
        "rotation": [0, 0, 0],
        "scale": [1, 1, 1],
        **extra,
    }


async def plan_scene(
    prompt: str,
    images: list[str],
    models: list[str],
    assets: list[dict],
    llm: dict | None,
    progress=None,
) -> dict:
    """返回 {description, environment, objects:[...]}。"""
    if progress:
        await progress(25, "分析场景需求")

    if llm:
        if progress:
            await progress(35, f"调用 LLM {llm['model']} 规划场景")
        assets_text = "\n".join(
            f"- {a['id']} / {a['name']} / {a.get('description') or a.get('meta', {}).get('prompt', '')} / {a['url']}"
            for a in assets
        ) or "（空）"
        raw = await chat_json(
            base_url=llm["base_url"],
            api_key=llm.get("api_key"),
            model=llm["model"],
            system=SYSTEM_PROMPT,
            user=USER_TEMPLATE.format(
                prompt=prompt,
                images="\n".join(images) or "（无）",
                models="\n".join(models) or "（无）",
                assets=assets_text,
            ),
        )
        objects = []
        for i, item in enumerate(raw.get("objects") or []):
            if not isinstance(item, dict):
                continue
            source = item.get("source", "generated")
            obj = _obj(
                str(item.get("name") or f"对象{i + 1}"),
                str(item.get("description") or item.get("gen_prompt") or ""),
                source,
                i,
            )
            obj["gen_prompt"] = str(item.get("gen_prompt") or obj["description"])
            if source == "asset" and item.get("asset_id") is not None:
                obj["asset_id"] = int(item["asset_id"])
            if source == "input_model":
                idx = int(item.get("input_index") or 0)
                if idx < len(models):
                    obj["url"] = models[idx]
            for key in ("position", "rotation", "scale"):
                val = item.get(key)
                if isinstance(val, list) and len(val) >= 3:
                    obj[key] = [float(v) for v in val[:3]]
            objects.append(obj)
        return {
            "description": str(raw.get("description") or prompt),
            "environment": str(raw.get("environment") or "studio"),
            "objects": objects,
        }

    # 规则回退：无 LLM 配置也能用。输入模型直接纳入，其余按提示词拆解。
    if progress:
        await progress(35, "使用内置规划器（未配置 LLM）")
    objects: list[dict] = []
    for i, url in enumerate(models):
        objects.append(_obj(f"输入模型 {i + 1}", "用户提供的 3D 模型", "input_model", i, url=url))

    parts = [p.strip() for p in __import__("re").split(r"[,，、;；\n]+", prompt) if p.strip()]
    if not parts:
        parts = [prompt]
    for part in parts[: max(1, 6 - len(objects))]:
        matched = None
        for asset in assets:
            name = asset.get("name", "")
            if name and (name in part or part in name):
                matched = asset
                break
        if matched:
            objects.append(
                _obj(matched["name"], matched.get("description") or "复用已有资产", "asset", len(objects), asset_id=matched["id"], url=matched["url"])
            )
        else:
            objects.append(_obj(part[:24], part, "generated", len(objects), gen_prompt=f"{part}，3D 模型，细节丰富，适合实时渲染"))

    if not objects:
        objects.append(_obj("主体", prompt, "generated", 0, gen_prompt=f"{prompt}，3D 模型"))
    return {"description": prompt, "environment": "studio", "objects": objects}
