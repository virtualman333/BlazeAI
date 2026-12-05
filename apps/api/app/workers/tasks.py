import asyncio

from app.agents.pipeline import run_scene_pipeline
from app.core.celery_app import celery_app
from app.workers.pipeline import run_pipeline


@celery_app.task(bind=True, name="generation.run", max_retries=3)
def run_generation(self, task_id: str) -> dict:
    """生成任务入口：Celery 同步 worker 内驱动异步网关管线。"""
    try:
        return asyncio.run(run_pipeline(task_id))
    except Exception as exc:
        raise self.retry(exc=exc, countdown=5)


@celery_app.task(bind=True, name="agents.build_scene", max_retries=3)
def run_agent_scene(self, scene_id: str) -> dict:
    """Agent 场景生成入口。"""
    try:
        return asyncio.run(run_scene_pipeline(scene_id))
    except Exception as exc:
        raise self.retry(exc=exc, countdown=5)
