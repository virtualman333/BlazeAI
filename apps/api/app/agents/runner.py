"""Agent 执行器：按顺序跑完计划里的每一步。

每一步都是一次真实的生成任务（`workers.pipeline.run_pipeline`），所以计费、预扣、
失败退还、资产落库、SSE 进度全部复用既有链路；Agent 只负责「串起来」和
「把上一步的产物传给下一步」。
"""

import asyncio
from functools import partial

from sqlalchemy import select

from app.core.database import make_worker_session
from app.core.redis import get_sync_redis
from app.gateway.registry import init_upstreams
from app.models.agent_run import AgentRun, AgentStep
from app.models.asset import Asset
from app.models.catalog import ModelCatalog
from app.models.gateway import UpstreamConfig
from app.models.task import GenerationTask
from app.workers.pipeline import run_pipeline


def _publish(run_id: str, status: str, progress: int, message: str = "") -> None:
    redis = get_sync_redis()
    redis.hset(
        f"task:{run_id}:progress",
        mapping={"status": status, "progress": str(progress), "message": message},
    )
    redis.expire(f"task:{run_id}:progress", 7200)


async def _publish_async(run_id: str, status: str, progress: int, message: str = "") -> None:
    loop = asyncio.get_running_loop()
    await loop.run_in_executor(None, partial(_publish, run_id, status, progress, message))


async def _pick_model(db, kind: str, preferred: str | None) -> str | None:
    """这一步用哪个模型：优先计划里指定的，其次该类型第一个上架模型。"""
    if preferred:
        row = (
            await db.execute(
                select(ModelCatalog).where(
                    ModelCatalog.model_key == preferred, ModelCatalog.published.is_(True)
                )
            )
        ).scalar_one_or_none()
        if row is not None and row.kind == kind:
            return row.model_key
    row = (
        await db.execute(
            select(ModelCatalog)
            .where(ModelCatalog.kind == kind, ModelCatalog.published.is_(True))
            .order_by(ModelCatalog.sort_order, ModelCatalog.id)
            .limit(1)
        )
    ).scalar_one_or_none()
    return row.model_key if row else None


async def _asset_urls(db, task_id: str) -> list[str]:
    rows = (
        await db.execute(select(Asset).where(Asset.task_id == task_id).order_by(Asset.id))
    ).scalars().all()
    return [asset.url for asset in rows if asset.url]


async def run_agent(run_id: str) -> dict:
    SessionLocal, worker_engine = make_worker_session()
    try:
        async with SessionLocal() as db:
            configs = (await db.execute(select(UpstreamConfig))).scalars().all()
            init_upstreams(configs)

            run = (
                await db.execute(select(AgentRun).where(AgentRun.id == run_id))
            ).scalar_one_or_none()
            if run is None:
                return {"run_id": run_id, "status": "failed", "error": "run not found"}

            steps = (
                await db.execute(
                    select(AgentStep).where(AgentStep.run_id == run_id).order_by(AgentStep.index)
                )
            ).scalars().all()

            run.status = "running"
            run.progress = 2
            run.message = "开始执行"
            await db.commit()
            await _publish_async(run_id, "running", 2, "开始执行")

            previous_urls: list[str] = []
            total = max(len(steps), 1)
            failed = 0

            for position, step in enumerate(steps):
                base_progress = int(position / total * 100)
                step.status = "running"
                step.progress = 5
                run.message = f"第 {position + 1}/{total} 步：{step.title or step.kind}"
                await db.commit()
                await _publish_async(run_id, "running", max(base_progress, 3), run.message)

                model = await _pick_model(db, step.kind, step.model)
                if model is None:
                    step.status = "failed"
                    step.error = f"暂无已上架的 {step.kind} 类型模型，请先在「管理端 · 模型库」上架"
                    failed += 1
                    await db.commit()
                    continue

                params = dict(step.params or {})
                if step.use_previous and previous_urls:
                    params["image_urls"] = previous_urls[:3]

                task = GenerationTask(
                    task_id=f"{run_id}-{step.index}",
                    user_id=run.user_id,
                    kind=step.kind,
                    status="pending",
                    progress=0,
                    payload={"prompt": step.prompt, "params": params, "model": model},
                )
                db.add(task)
                step.task_id = task.task_id
                step.model = model
                await db.commit()

                try:
                    await run_pipeline(task.task_id)
                except Exception as exc:  # 单步失败不拖垮整次运行
                    step.status = "failed"
                    step.error = f"{exc.__class__.__name__}: {exc}"[:500]
                    failed += 1
                    await db.commit()
                    continue

                await db.refresh(task)
                if task.status == "succeeded":
                    urls = await _asset_urls(db, task.task_id)
                    step.status = "succeeded"
                    step.progress = 100
                    step.result = {"urls": urls, "model": model}
                    step.cost_credits = task.cost_credits or 0
                    if urls:
                        previous_urls = urls
                else:
                    step.status = "failed"
                    step.error = (task.error or "生成失败")[:500]
                    failed += 1
                await db.commit()
                await _publish_async(
                    run_id,
                    "running",
                    int((position + 1) / total * 100),
                    f"第 {position + 1}/{total} 步：{step.status}",
                )

            run = (
                await db.execute(select(AgentRun).where(AgentRun.id == run_id))
            ).scalar_one()
            steps = (
                await db.execute(
                    select(AgentStep).where(AgentStep.run_id == run_id).order_by(AgentStep.index)
                )
            ).scalars().all()
            run.cost_credits = sum(step.cost_credits or 0 for step in steps)
            succeeded = sum(1 for step in steps if step.status == "succeeded")
            if succeeded == len(steps) and steps:
                run.status = "succeeded"
                run.message = "全部步骤已完成"
            elif succeeded:
                run.status = "partial"
                run.message = f"{succeeded}/{len(steps)} 步成功"
            else:
                run.status = "failed"
                run.message = "所有步骤都失败了"
                run.error = next((s.error for s in steps if s.error), None)
            run.progress = 100
            await db.commit()
            await _publish_async(run_id, run.status, 100, run.message)
            return {"run_id": run_id, "status": run.status}
    finally:
        await worker_engine.dispose()
