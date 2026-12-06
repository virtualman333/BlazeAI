"""任务投递：生产走 Celery；本机单机演示可设 TASK_EXECUTION_MODE=inline 进程内跑。

队列不可用时抛 TaskQueueUnavailable，由调用方把任务标记为失败并返回 503，
避免「已创建任务、已扣费但永远没人执行」的僵尸任务。
"""

import asyncio
from collections.abc import Awaitable, Callable
from typing import Any

from app.core.config import settings

_inline_tasks: set[asyncio.Task] = set()


class TaskQueueUnavailable(RuntimeError):
    pass


async def enqueue(
    celery_task: Any,
    task_id: str,
    coro_factory: Callable[[], Awaitable[Any]],
) -> None:
    if settings.TASK_EXECUTION_MODE.lower() == "inline":
        task = asyncio.create_task(coro_factory())
        _inline_tasks.add(task)
        task.add_done_callback(_inline_tasks.discard)
        return
    try:
        celery_task.delay(task_id)
    except Exception as exc:  # broker 挂了 / 未启动 / 序列化失败
        raise TaskQueueUnavailable(str(exc)) from exc
