import asyncio
import json
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_current_user_sse
from app.core.database import get_db
from app.core.redis import get_redis
from app.models.agent import AgentLLMConfig, AgentScene
from app.models.asset import Asset
from app.models.user import User
from app.schemas.agent import (
    AvailableAsset,
    LLMConfigIn,
    LLMConfigOut,
    SceneCreate,
    SceneOut,
)
from app.schemas.common import APIResponse
from app.workers.dispatch import TaskQueueUnavailable, enqueue
from app.workers.tasks import run_agent_scene

router = APIRouter(prefix="/agents", tags=["agents"])


@router.post("/scenes", response_model=APIResponse[SceneOut])
async def create_scene(
    payload: SceneCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    scene_id = uuid.uuid4().hex
    scene = AgentScene(
        id=scene_id,
        user_id=user.id,
        name=payload.name or payload.prompt[:40],
        prompt=payload.prompt,
        status="pending",
        progress=0,
        input_images=payload.input_images,
        input_models=payload.input_models,
        llm_config_id=payload.llm_config_id,
        graph={},
    )
    db.add(scene)
    await db.flush()
    from app.agents.pipeline import run_scene_pipeline

    try:
        await enqueue(run_agent_scene, scene_id, lambda: run_scene_pipeline(scene_id))
    except TaskQueueUnavailable as exc:
        scene.status = "failed"
        scene.progress = 0
        await db.commit()
        try:
            await get_redis().hset(
                f"task:{scene_id}:progress",
                mapping={"status": "failed", "progress": "0", "message": "任务队列不可用"},
            )
        except Exception:
            pass
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="任务队列暂时不可用，请稍后重试",
        )
    return APIResponse(data=SceneOut.model_validate(scene))


@router.get("/scenes", response_model=APIResponse[list[SceneOut]])
async def list_scenes(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.execute(
            select(AgentScene).where(AgentScene.user_id == user.id).order_by(AgentScene.created_at.desc()).limit(50)
        )
    ).scalars().all()
    return APIResponse(data=[SceneOut.model_validate(r) for r in rows])


@router.get("/scenes/{scene_id}", response_model=APIResponse[SceneOut])
async def get_scene(
    scene_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    scene = (
        await db.execute(select(AgentScene).where(AgentScene.id == scene_id, AgentScene.user_id == user.id))
    ).scalar_one_or_none()
    if scene is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scene not found")
    return APIResponse(data=SceneOut.model_validate(scene))


@router.delete("/scenes/{scene_id}", response_model=APIResponse[dict])
async def delete_scene(
    scene_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    scene = (
        await db.execute(select(AgentScene).where(AgentScene.id == scene_id, AgentScene.user_id == user.id))
    ).scalar_one_or_none()
    if scene is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scene not found")
    await db.delete(scene)
    await db.flush()
    return APIResponse(data={"deleted": True})


@router.get("/scenes/{scene_id}/stream")
async def stream_scene(scene_id: str, user: User = Depends(get_current_user_sse)):
    redis = get_redis()

    async def event_stream():
        for _ in range(600):
            state = await redis.hgetall(f"task:{scene_id}:progress")
            if not state:
                yield f"event: error\ndata: {json.dumps({'message': 'scene not found'})}\n\n"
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


@router.get("/assets", response_model=APIResponse[list[AvailableAsset]])
async def list_3d_assets(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows = (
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
    return APIResponse(
        data=[
            AvailableAsset(
                id=r.id,
                name=r.name,
                url=r.url,
                mime_type=r.mime_type,
                meta=r.meta or {},
                is_public=r.is_public,
                tags=r.tags or [],
            )
            for r in rows
        ]
    )


@router.get("/llm-configs", response_model=APIResponse[list[LLMConfigOut]])
async def list_llm_configs(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows = (await db.execute(select(AgentLLMConfig).where(AgentLLMConfig.enabled.is_(True)))).scalars().all()
    return APIResponse(data=[LLMConfigOut.model_validate(r) for r in rows])


@router.post("/llm-configs", response_model=APIResponse[LLMConfigOut])
async def upsert_llm_config(
    payload: LLMConfigIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not user.is_superuser:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin only")
    row = (
        await db.execute(select(AgentLLMConfig).where(AgentLLMConfig.name == payload.name))
    ).scalar_one_or_none()
    if row is None:
        row = AgentLLMConfig(
            name=payload.name,
            base_url=payload.base_url.rstrip("/"),
            api_key=payload.api_key,
            model=payload.model,
            enabled=payload.enabled,
        )
        db.add(row)
    else:
        row.base_url = payload.base_url.rstrip("/")
        if payload.api_key:
            row.api_key = payload.api_key
        row.model = payload.model
        row.enabled = payload.enabled
    await db.flush()
    return APIResponse(data=LLMConfigOut.model_validate(row))
