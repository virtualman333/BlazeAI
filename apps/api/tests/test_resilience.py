"""回归测试：队列不可用 / 进度推送失败不能拖垮创作流程。"""

import asyncio

import pytest

from app.api.openai_api import _demo_reply
from app.core import redis as redis_module
from app.core.config import settings
from app.core.redis import publish_progress
from app.workers.dispatch import TaskQueueUnavailable, enqueue


def test_demo_reply_contains_user_message():
    reply = _demo_reply([{"role": "system", "content": "x"}, {"role": "user", "content": "你好"}])
    assert "你好" in reply
    assert "演示模型" in reply


def test_publish_progress_ignores_redis_outage(monkeypatch):
    class BrokenRedis:
        def hset(self, *args, **kwargs):
            raise RuntimeError("redis down")

        def expire(self, *args, **kwargs):
            raise RuntimeError("redis down")

    monkeypatch.setattr(redis_module, "get_sync_redis", lambda: BrokenRedis())
    # 进度推送失败是"尽力而为"，绝不能让生成任务失败
    publish_progress("task-1", "running", 30, "test")


@pytest.mark.asyncio
async def test_inline_enqueue_runs_coroutine(monkeypatch):
    monkeypatch.setattr(settings, "TASK_EXECUTION_MODE", "inline")
    done = []

    async def work():
        done.append("ok")

    await enqueue(None, "task-1", work)
    await asyncio.sleep(0)
    assert done == ["ok"]


@pytest.mark.asyncio
async def test_enqueue_reports_broker_failure(monkeypatch):
    monkeypatch.setattr(settings, "TASK_EXECUTION_MODE", "celery")

    class BrokenTask:
        def delay(self, task_id):
            raise RuntimeError("broker down")

    with pytest.raises(TaskQueueUnavailable):
        await enqueue(BrokenTask(), "task-1", asyncio.sleep)
