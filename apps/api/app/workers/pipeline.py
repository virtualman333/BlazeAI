import asyncio
from functools import partial

from sqlalchemy import select

from app.billing.service import get_or_create_pricing, refund_credits, reserve_credits
from app.services.asset_store import persist_asset
from app.core.database import make_worker_session
from app.core.redis import publish_progress
from app.gateway.registry import init_upstreams
from app.gateway.service import dispatch
from app.models.asset import Asset
from app.models.gateway import UpstreamConfig
from app.models.task import GenerationTask
from app.models.user import User


def _publish(task_id: str, status: str, progress: int, message: str = "") -> None:
    publish_progress(task_id, status, progress, message)


async def _publish_async(task_id: str, status: str, progress: int, message: str = "") -> None:
    loop = asyncio.get_running_loop()
    await loop.run_in_executor(None, partial(_publish, task_id, status, progress, message))


async def run_pipeline(task_id: str) -> dict:
    SessionLocal, worker_engine = make_worker_session()
    try:
        async with SessionLocal() as db:
            # worker 与 api 是独立进程，每次任务确保上游配置已加载
            configs = (await db.execute(select(UpstreamConfig))).scalars().all()
            init_upstreams(configs)

            result = await db.execute(select(GenerationTask).where(GenerationTask.task_id == task_id))
            task = result.scalar_one_or_none()
            if task is None:
                return {"task_id": task_id, "status": "failed", "error": "task not found"}

            user_result = await db.execute(select(User).where(User.id == task.user_id))
            user = user_result.scalar_one()
            payload = task.payload
            kind = task.kind
            model = payload.get("model")

            pricing = await get_or_create_pricing(db, model or "stub-v1", kind)
            cost = pricing.credits_per_call

            task.status = "running"
            task.cost_credits = cost
            await db.flush()
            await _publish_async(task_id, "running", 10, "预扣积分")
            await reserve_credits(db, user, cost, "generation", task_id)
            await db.commit()

            try:
                await _publish_async(task_id, "running", 20, "调用模型网关")
                response = await dispatch(
                    db,
                    task_id,
                    user.id,
                    kind,
                    payload.get("prompt", ""),
                    payload.get("params", {}),
                    model=model,
                    progress_callback=lambda p, m: _publish_async(task_id, "running", 20 + p // 2, m),
                )
                stored_assets = []
                for asset in response["assets"]:
                    await _publish_async(task_id, "running", 85, "转存产物")
                    url, extra_meta = await persist_asset(
                        asset["url"],
                        user_id=user.id,
                        task_id=task_id,
                        mime_type=asset.get("mime_type"),
                    )
                    meta = {**(asset.get("meta") or {}), **extra_meta}
                    stored = {**asset, "url": url, "meta": meta}
                    stored_assets.append(stored)
                    db.add(
                        Asset(
                            user_id=user.id,
                            task_id=task_id,
                            kind=kind,
                            name=asset["name"],
                            url=url,
                            mime_type=asset.get("mime_type"),
                            meta=meta,
                        )
                    )
                task.status = "succeeded"
                task.progress = 100
                task.result = {
                    "assets": stored_assets,
                    "provider": response["provider"],
                    "model": response["model"],
                }
                await db.commit()
                await _publish_async(task_id, "succeeded", 100, "完成")
                return {"task_id": task_id, "status": "succeeded"}

            except Exception as exc:
                await db.rollback()
                task.status = "failed"
                task.error = str(exc)[:1000]
                await db.flush()
                await refund_credits(db, user, cost, "generation", task_id)
                await db.commit()
                await _publish_async(task_id, "failed", 0, str(exc)[:200])
                return {"task_id": task_id, "status": "failed", "error": str(exc)}
    finally:
        await worker_engine.dispose()
