"""模型库纯函数：能力推导、上游可用性判定、对外模型列表组装。

保持无数据库依赖，便于单测。
"""

from app.gateway.capabilities import KIND_TO_CAPABILITY

# 创作类型 → 默认能力集合（模型库未显式配置 capabilities 时使用）
KIND_CAPABILITIES: dict[str, list[str]] = {
    "image": ["text_to_image", "image_to_image"],
    "video": ["text_to_video", "image_to_video"],
    "image3d": ["text_to_3d", "image_to_3d"],
    "agent": ["text_generation"],
    "world": ["world_generation"],
    "text": ["text_generation"],
}


def capabilities_for_kind(kind: str) -> list[str]:
    if kind in KIND_CAPABILITIES:
        return list(KIND_CAPABILITIES[kind])
    cap = KIND_TO_CAPABILITY.get(kind)
    return [cap.value] if cap else []


def infer_kind(capabilities: list[str]) -> str:
    """从上游能力推断创作类型。"""
    caps = set(capabilities or [])
    if caps & {"text_to_video", "image_to_video"}:
        return "video"
    if caps & {"text_to_3d", "image_to_3d"}:
        return "image3d"
    if caps & {"world_generation"}:
        return "world"
    if caps & {"text_generation"}:
        return "agent"
    return "image"


def upstream_model_index(upstreams: list) -> dict[tuple[str, str], bool]:
    """(upstream_name, model) → enabled。upstreams 为 UpstreamConfig 列表。"""
    index: dict[tuple[str, str], bool] = {}
    for cfg in upstreams:
        for model in cfg.models or []:
            index[(cfg.name, model)] = bool(cfg.enabled)
    return index


def is_model_available(entry, upstreams: list) -> bool:
    """模型库条目是否可真正调用：绑定了上游则要求上游启用且包含该模型。

    未绑定上游（upstream_name 为空）时，只要存在任一启用的上游提供该 model_key 即视为可用；
    stub 模型始终可用。
    """
    if entry.model_key.startswith("stub"):
        return True
    index = upstream_model_index(upstreams)
    if entry.upstream_name:
        return index.get((entry.upstream_name, entry.model_key), False)
    return any(model == entry.model_key and enabled for (_, model), enabled in index.items())


def build_catalog_items(entries: list, upstreams: list) -> list[dict]:
    """把已上架的模型库条目转成创作端可消费的模型列表。"""
    items: list[dict] = []
    for e in sorted(entries, key=lambda x: (x.sort_order, x.id)):
        items.append(
            {
                "provider": e.upstream_name or e.provider_type,
                "model": e.model_key,
                "capabilities": e.capabilities or capabilities_for_kind(e.kind),
                "kind": e.kind,
                "label": e.display_name,
                "description": e.description or "",
                "credits_per_call": e.credits_per_call,
                "tags": e.tags or [],
                "form_schema": e.form_schema or [],
                "cover_url": e.cover_url,
                "available": is_model_available(e, upstreams),
                "source": "catalog",
            }
        )
    return items


def build_registry_items(providers: list[dict]) -> list[dict]:
    """模型库为空时的回退：直接暴露网关注册的模型（保持旧行为）。"""
    items: list[dict] = []
    seen: set[str] = set()
    for provider in providers:
        for model in provider["models"]:
            if model in seen:
                continue
            seen.add(model)
            caps = provider["capabilities"]
            items.append(
                {
                    "provider": provider["name"],
                    "model": model,
                    "capabilities": caps,
                    "kind": infer_kind(caps),
                    "label": model,
                    "description": f"{provider['name']} · {', '.join(caps)}",
                    "credits_per_call": None,
                    "tags": [],
                    "form_schema": [],
                    "cover_url": None,
                    "available": True,
                    "source": "registry",
                }
            )
    return items


def discover_models(upstreams: list, catalog: list) -> list[dict]:
    """管理端「上游模型发现」：列出上游配置的模型及是否已在模型库中。"""
    by_key = {c.model_key: c for c in catalog}
    found: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for cfg in upstreams:
        for model in cfg.models or []:
            if (cfg.name, model) in seen:
                continue
            seen.add((cfg.name, model))
            entry = by_key.get(model)
            found.append(
                {
                    "provider": cfg.name,
                    "model": model,
                    "capabilities": list(cfg.capabilities or []),
                    "enabled": bool(cfg.enabled),
                    "in_catalog": entry is not None,
                    "catalog_id": entry.id if entry else None,
                }
            )
    # stub 始终可发现
    if ("stub", "stub-v1") not in seen:
        entry = by_key.get("stub-v1")
        found.append(
            {
                "provider": "stub",
                "model": "stub-v1",
                "capabilities": [c.value for c in KIND_TO_CAPABILITY.values()],
                "enabled": True,
                "in_catalog": entry is not None,
                "catalog_id": entry.id if entry else None,
            }
        )
    return found
