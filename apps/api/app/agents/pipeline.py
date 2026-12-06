"""Agent 场景生成管线：规划 → 复用资产 / 生成缺失模型 → 组装场景图。"""

import asyncio
from functools import partial

from sqlalchemy import or_, select
from sqlalchemy.orm.attributes import flag_modified

from app.agents.planner import plan_scene
from app.billing.service import get_or_create_pricing, refund_credits, reserve_credits
from app.services.asset_store import persist_asset
from app.core.database import make_worker_session
from app.core.redis import publish_progress
from app.gateway.registry import init_upstreams
from app.gateway.service import dispatch
from app.models.agent import AgentLLMConfig, AgentScene
from app.models.asset import Asset
from app.models.gateway import UpstreamConfig
from app.models.user import User


def _publish(scene_id: str, status: str, progress: int, message: str = "") -> None:
    publish_progress(scene_id, status, progress, message)


async def _publish_async(scene_id: str, status: str, progress: int, message: str = "") -> None:
    loop = asyncio.get_running_loop()
    await loop.run_in_executor(None, partial(_publish, scene_id, status, progress, message))


async def run_scene_pipeline(scene_id: str) -> dict:
    SessionLocal, worker_engine = make_worker_session()
    reserved = 0
    try:
        async with SessionLocal() as db:
            configs = (await db.execute(select(UpstreamConfig))).scalars().all()
            init_upstreams(configs)

            scene = (await db.execute(select(AgentScene).where(AgentScene.id == scene_id))).scalar_one_or_none()
            if scene is None:
                return {"scene_id": scene_id, "status": "failed", "error": "scene not found"}
            user = (await db.execute(select(User).where(User.id == scene.user_id))).scalar_one()

            llm = None
            if scene.llm_config_id:
                lc = (await db.execute(select(AgentLLMConfig).where(AgentLLMConfig.id == scene.llm_config_id))).scalar_one_or_none()
                if lc and lc.enabled:
                    llm = {"base_url": lc.base_url, "api_key": lc.api_key, "model": lc.model}

            # 已有 3D 资产（当前用户 + 公共资产库），供 LLM 优先复用
            asset_rows = (
                await db.execute(
                    select(Asset)
                    .where(
                        Asset.kind == "image3d",
                        or_(Asset.user_id == user.id, Asset.is_public.is_(True)),
                    )
                    .order_by(Asset.id.desc())
                    .limit(50)
                )
            ).scalars().all()
            assets = [
                {
                    "id": a.id,
                    "name": a.name,
                    "url": a.url,
                    "description": (a.meta or {}).get("prompt", ""),
                    "meta": a.meta or {},
                    "is_public": a.is_public,
                    "tags": a.tags or [],
                }
                for a in asset_rows
            ]

            scene.status = "running"
            await db.flush()
            await _publish_async(scene_id, "running", 10, "开始规划场景")

            async def progress(p: int, msg: str) -> None:
                await _publish_async(scene_id, "running", p, msg)

            try:
                plan = await plan_scene(
                    prompt=scene.prompt,
                    images=scene.input_images or [],
                    models=scene.input_models or [],
                    assets=assets,
                    llm=llm,
                    progress=progress,
                )
            except Exception as exc:
                # LLM 不可用时回退到内置规划器，保证场景仍可生成
                await _publish_async(scene_id, "running", 36, f"LLM 失败，回退内置规划器: {str(exc)[:100]}")
                plan = await plan_scene(
                    prompt=scene.prompt,
                    images=scene.input_images or [],
                    models=scene.input_models or [],
                    assets=assets,
                    llm=None,
                    progress=None,
                )

            objects = plan.get("objects") or []
            total = max(1, len(objects))
            to_generate = [o for o in objects if o.get("source") == "generated"]

            await _publish_async(scene_id, "running", 45, f"规划完成：{len(objects)} 个对象，需生成 {len(to_generate)} 个")
            scene.graph = {**plan, "objects": objects}
            await db.flush()

            # 计费：仅对需要生成的对象收费
            if to_generate:
                pricing = await get_or_create_pricing(db, "scene-3d", "image3d", "场景 3D 模型生成")
                reserved = pricing.credits_per_call * len(to_generate)
                await _publish_async(scene_id, "running", 50, f"预扣 {reserved} 积分")
                await reserve_credits(db, user, reserved, "agent_scene", scene_id)
                scene.cost_credits = reserved
                await db.commit()

            for idx, obj in enumerate(objects):
                source = obj.get("source")
                if source == "asset" and obj.get("asset_id"):
                    matched = next((a for a in assets if a["id"] == obj["asset_id"]), None)
                    if matched:
                        obj["url"] = matched["url"]
                        obj["name"] = matched["name"]
                        obj["source"] = "asset"
                    else:
                        source = "generated"
                if source == "input_model":
                    obj["source"] = "input_model"
                elif source == "generated" or obj.get("source") == "generated":
                    obj["source"] = "generated"
                    name = obj.get("name") or f"对象 {idx + 1}"
                    gen_prompt = obj.get("gen_prompt") or obj.get("description") or obj.get("name") or scene.prompt
                    params = {
                        "prompt": gen_prompt,
                        "images": scene.input_images or [],
                        "position": obj.get("position"),
                    }
                    await _publish_async(
                        scene_id,
                        "running",
                        55 + int(40 * idx / total),
                        f"生成模型 {idx + 1}/{total}: {name}",
                    )
                    response = await dispatch(
                        db,
                        scene_id,
                        user.id,
                        "image3d",
                        gen_prompt,
                        params,
                        progress_callback=lambda p, m, i=idx: _publish_async(scene_id, "running", 55 + int(40 * (i + p / 100) / total), m),
                    )
                    gen_asset = response["assets"][0]
                    url, extra_meta = await persist_asset(
                        gen_asset["url"],
                        user_id=user.id,
                        task_id=scene_id,
                        mime_type=gen_asset.get("mime_type"),
                    )
                    meta = {**(gen_asset.get("meta") or {}), **extra_meta, "prompt": gen_prompt, "scene_id": scene_id}
                    db.add(
                        Asset(
                            user_id=user.id,
                            task_id=scene_id,
                            kind="image3d",
                            name=name,
                            url=url,
                            mime_type=gen_asset.get("mime_type"),
                            meta=meta,
                        )
                    )
                    obj["url"] = url
                    await db.flush()

            # 关键：JSON 字段内嵌 list 的原地修改不会被 SQLAlchemy 跟踪，
            # 必须重新赋值并显式 flag_modified，否则 URL 回填丢失。
            scene.graph = {**plan, "objects": list(objects)}
            flag_modified(scene, "graph")
            scene.status = "succeeded"
            scene.progress = 100
            await db.commit()
            await _publish_async(scene_id, "succeeded", 100, "场景生成完成")
            return {"scene_id": scene_id, "status": "succeeded"}

        # except on the outer: handle errors with refund
    except Exception as exc:
        try:
            async with SessionLocal() as db:
                scene = (await db.execute(select(AgentScene).where(AgentScene.id == scene_id))).scalar_one_or_none()
                if scene:
                    user = (await db.execute(select(User).where(User.id == scene.user_id))).scalar_one_or_none()
                    scene.status = "failed"
                    scene.error = str(exc)[:1000]
                    if reserved and user:
                        await refund_credits(db, user, reserved, "agent_scene", scene_id)
                        scene.cost_credits = 0
                    await db.commit()
        finally:
            pass
        await _publish_async(scene_id, "failed", 0, str(exc)[:200])
        return {"scene_id": scene_id, "status": "failed", "error": str(exc)}
    finally:
        await worker_engine.dispose()
