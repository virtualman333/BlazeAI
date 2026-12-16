import asyncio
import json
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_current_user_sse
from app.billing.service import get_or_create_pricing
from app.core.database import get_db
from app.core.redis import get_redis
from app.gateway.capabilities import KIND_TO_CAPABILITY
from app.models.catalog import ModelCatalog
from app.models.task import GenerationTask
from app.models.user import User
from app.schemas.common import APIResponse
from app.schemas.task import GenerationCreate, GenerationOut
from app.workers.dispatch import TaskQueueUnavailable, enqueue
from app.workers.pipeline import run_pipeline
from app.workers.tasks import run_generation

router = APIRouter(prefix="/generation", tags=["generation"])


@router.post("", response_model=APIResponse[GenerationOut])
async def create_generation(
    payload: GenerationCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if payload.kind not in KIND_TO_CAPABILITY:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported kind")

    # 未指定模型时，从模型库按类型自动选第一个已上架模型（不再硬编码测试模型）
    model = payload.model
    if not model:
        auto = (
            await db.execute(
                select(ModelCatalog)
                .where(ModelCatalog.published.is_(True), ModelCatalog.kind == payload.kind)
                .order_by(ModelCatalog.sort_order, ModelCatalog.id)
                .limit(1)
            )
        ).scalar_one_or_none()
        if auto is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"暂无可用的 {payload.kind} 模型，请联系管理员上架",
            )
        model = auto.model_key

    # 模型库校验：已下架的模型禁止提交；类型不匹配同样拒绝
    catalog_item = (
        await db.execute(select(ModelCatalog).where(ModelCatalog.model_key == model))
    ).scalar_one_or_none()
    if catalog_item is not None:
        if not catalog_item.published:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=f"模型 {model} 已下架"
            )
        if catalog_item.kind != payload.kind:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"模型 {model} 仅支持 {catalog_item.kind} 类型",
            )

    pricing = await get_or_create_pricing(
        db, model, payload.kind, catalog_item.display_name if catalog_item else None
    )
    await db.refresh(user, ["credits"])
    if user.credits < pricing.credits_per_call:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=f"需要 {pricing.credits_per_call} 积分，当前余额 {user.credits}",
        )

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

    try:
        await enqueue(run_generation, task_id, lambda: run_pipeline(task_id))
    except TaskQueueUnavailable as exc:
        task.status = "failed"
        task.error = f"任务队列不可用: {exc}"
        await db.commit()
        try:
            await get_redis().hset(
                f"task:{task_id}:progress",
                mapping={"status": "failed", "progress": "0", "message": "任务队列不可用"},
            )
        except Exception:
            pass
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="任务队列暂时不可用，请稍后重试",
        )
    return APIResponse(data=GenerationOut.model_validate(task))


@router.get("", response_model=APIResponse[list[GenerationOut]])
async def list_generations(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(GenerationTask)
        .where(GenerationTask.user_id == user.id)
        .order_by(GenerationTask.created_at.desc())
        .limit(50)
    )
    return APIResponse(data=[GenerationOut.model_validate(t) for t in result.scalars()])


@router.get("/{task_id}", response_model=APIResponse[GenerationOut])
async def get_generation(
    task_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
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
async def stream_generation(task_id: str, user: User = Depends(get_current_user_sse)):
    redis = get_redis()

    async def event_stream():
        for _ in range(600):
            state = await redis.hgetall(f"task:{task_id}:progress")
            if not state:
                yield f"event: error\ndata: {json.dumps({'message': 'task not found'})}\n\n"
                return
            data = {
                (k.decode() if isinstance(k, bytes) else k): (v.decode() if isinstance(v, bytes) else v)
                for k, v in state.items()
            }
            yield f"data: {json.dumps(data)}\n\n"
            if data.get("status") in {"succeeded", "failed"}:
                return
            await asyncio.sleep(1)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
