import uuid

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.redis import get_redis
from app.models.task import GenerationTask
from app.models.user import User
from app.schemas.common import APIResponse
from app.schemas.task import GenerationCreate, GenerationOut
from app.workers.tasks import run_generation

router = APIRouter(prefix="/generation", tags=["generation"])


@router.post("", response_model=APIResponse[GenerationOut])
async def create_generation(
    payload: GenerationCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    task_id = str(uuid.uuid4())
    task = GenerationTask(
        task_id=task_id,
        user_id=user.id,
        kind=payload.kind,
        status="pending",
        progress=0,
        payload={"prompt": payload.prompt, "params": payload.params, "model": payload.model},
    )
    db.add(task)
    await db.flush()

    run_generation.delay(task_id)
    return APIResponse(data=GenerationOut.model_validate(task))


@router.get("/{task_id}", response_model=APIResponse[GenerationOut])
async def get_generation(
    task_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from sqlalchemy import select

    result = await db.execute(
        select(GenerationTask).where(
            GenerationTask.task_id == task_id,
            GenerationTask.user_id == user.id,
        )
    )
    task = result.scalar_one_or_none()
    if task is None:
        return APIResponse(code=404, message="Task not found", data=None)
    return APIResponse(data=GenerationOut.model_validate(task))


@router.get("/{task_id}/stream")
async def stream_generation(task_id: str, user: User = Depends(get_current_user)):
    redis = get_redis()

    async def event_stream():
        import asyncio
        import json

        for _ in range(600):
            state = await redis.hgetall(f"task:{task_id}:progress")
            if not state:
                yield f"event: error\ndata: {json.dumps({'message': 'task not found'})}\n\n"
                return
            data = {k: (v.decode() if isinstance(v, bytes) else v) for k, v in state.items()}
            yield f"data: {json.dumps(data)}\n\n"
            if data.get("status") in {"succeeded", "failed"}:
                return
            await asyncio.sleep(1)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
