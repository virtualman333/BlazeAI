import json
import time

from app.core.celery_app import celery_app
from app.core.redis import get_sync_redis


def _publish_progress(task_id: str, status: str, progress: int, **extra) -> None:
    redis = get_sync_redis()
    data = {"status": status, "progress": str(progress), **extra}
    redis.hset(f"task:{task_id}:progress", mapping=data)
    redis.expire(f"task:{task_id}:progress", 3600)


@celery_app.task(bind=True, name="generation.run")
def run_generation(self, task_id: str) -> dict:
    """生成任务骨架：真实上游调用由网关服务替换。"""
    _publish_progress(task_id, "running", 5)

    for progress in range(10, 101, 10):
        time.sleep(0.5)
        _publish_progress(task_id, "running", progress)

    result = {
        "provider": "stub",
        "assets": [],
        "note": "Replace with unified model gateway call",
    }
    _publish_progress(task_id, "succeeded", 100, result=json.dumps(result))
    return {"task_id": task_id, "status": "succeeded", "result": result}
