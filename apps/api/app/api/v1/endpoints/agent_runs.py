"""Agent 模式（多能力）：目标 → LLM 拆解 → 逐步生成图片/视频/3D/场景。

与 `/agents/scenes`（3D 场景编排）并存：这里是通用 Agent，用户选一个平台文本模型
当大脑，把目标拆成多步并依次执行，每步都是一次真实生成任务。
"""

import asyncio
import json
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.llm import list_llm_models
from app.agents.run_planner import STEP_KINDS, plan_run
from app.agents.runner import run_agent
from app.api.deps import get_current_user, get_current_user_sse
from app.core.database import get_db
from app.core.redis import get_redis
from app.models.agent_run import AgentRun, AgentStep
from app.models.user import User
from app.schemas.agent_run import (
    AgentLLMModelOut,
    AgentPlanIn,
    AgentRunCreate,
    AgentRunOut,
    AgentStepIn,
    AgentStepOut,
)
from app.schemas.common import APIResponse

router = APIRouter(prefix="/agents", tags=["agents"])

#: 正在执行的运行：避免重复启动，也避免把长任务丢进 celery 单并发队列里堵住生成任务
_ACTIVE: set[str] = set()


def _to_out(run: AgentRun, steps: list[AgentStep]) -> AgentRunOut:
    return AgentRunOut(
        id=run.id,
        goal=run.goal,
        llm_model=run.llm_model,
        summary=run.summary,
        status=run.status,
        progress=run.progress,
        message=run.message,
        error=run.error,
        cost_credits=run.cost_credits,
        created_at=run.created_at,
        steps=[AgentStepOut.model_validate(step) for step in steps],
    )


async def _load(db: AsyncSession, run_id: str, user: User) -> tuple[AgentRun, list[AgentStep]]:
    run = (
        await db.execute(select(AgentRun).where(AgentRun.id == run_id))
    ).scalar_one_or_none()
    if run is None or (run.user_id != user.id and not user.is_superuser):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="运行不存在")
    steps = (
        await db.execute(
            select(AgentStep).where(AgentStep.run_id == run_id).order_by(AgentStep.index)
        )
    ).scalars().all()
    return run, list(steps)


@router.get("/llm-models", response_model=APIResponse[list[AgentLLMModelOut]])
async def llm_models(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    """可用来驱动 Agent 的模型：模型库里已上架的文本模型。"""
    return APIResponse(data=[AgentLLMModelOut(**item) for item in await list_llm_models(db)])


@router.post("/plan", response_model=APIResponse[dict])
async def plan(
    payload: AgentPlanIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """把目标拆成步骤（不执行、不扣费），前端确认后再提交运行。"""
    capabilities = [c for c in payload.capabilities if c in STEP_KINDS] or list(STEP_KINDS)
    try:
        data = await plan_run(db, payload.goal, payload.llm_model, capabilities)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return APIResponse(data=data)


@router.post("/runs", response_model=APIResponse[AgentRunOut])
async def create_run(
    payload: AgentRunCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    steps = payload.steps
    summary = payload.summary
    if not steps:
        try:
            plan = await plan_run(db, payload.goal, payload.llm_model)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
        steps = [AgentStepIn(**step) for step in plan["steps"]]
        summary = plan["summary"]

    run_id = uuid.uuid4().hex
    run = AgentRun(
        id=run_id,
        user_id=user.id,
        goal=payload.goal.strip(),
        llm_model=payload.llm_model,
        summary=summary or "",
        status="pending",
        progress=0,
        message="已排队",
    )
    db.add(run)
    for index, step in enumerate(steps):
        db.add(
            AgentStep(
                run_id=run_id,
                index=index,
                kind=step.kind,
                title=(step.title or "")[:128],
                prompt=step.prompt,
                params=step.params or {},
                use_previous=bool(step.use_previous),
                model=step.model,
            )
        )
    await db.commit()

    _ACTIVE.add(run_id)
    asyncio.create_task(_run_in_background(run_id))

    run, steps_rows = await _load(db, run_id, user)
    return APIResponse(data=_to_out(run, steps_rows))


async def _run_in_background(run_id: str) -> None:
    try:
        await run_agent(run_id)
    except Exception as exc:
        # 兜底：执行器自身崩了也要把运行标成失败，否则前端永远等不到终态
        import logging

        logging.getLogger(__name__).exception("agent run %s crashed", run_id)
        from app.core.database import make_worker_session

        SessionLocal, engine = make_worker_session()
        try:
            async with SessionLocal() as db:
                run = (
                    await db.execute(select(AgentRun).where(AgentRun.id == run_id))
                ).scalar_one_or_none()
                if run and run.status in {"pending", "running"}:
                    run.status = "failed"
                    run.error = f"执行器异常退出: {exc}"[:1000]
                    run.message = run.error
                    run.progress = 100
                    await db.commit()
        finally:
            await engine.dispose()
    finally:
        _ACTIVE.discard(run_id)


@router.get("/runs", response_model=APIResponse[list[AgentRunOut]])
async def list_runs(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    runs = (
        await db.execute(
            select(AgentRun)
            .where(AgentRun.user_id == user.id)
            .order_by(AgentRun.created_at.desc())
            .limit(20)
        )
    ).scalars().all()
    out: list[AgentRunOut] = []
    for run in runs:
        steps = (
            await db.execute(
                select(AgentStep).where(AgentStep.run_id == run.id).order_by(AgentStep.index)
            )
        ).scalars().all()
        out.append(_to_out(run, list(steps)))
    return APIResponse(data=out)


@router.get("/runs/{run_id}", response_model=APIResponse[AgentRunOut])
async def get_run(
    run_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    run, steps = await _load(db, run_id, user)
    return APIResponse(data=_to_out(run, steps))


@router.get("/runs/{run_id}/stream")
async def stream_run(run_id: str, user: User = Depends(get_current_user_sse)):
    """SSE：推送整体进度；步骤明细由前端按 `/runs/{id}` 轮询。"""
    redis = get_redis()

    async def event_stream():
        for _ in range(1800):
            state = await redis.hgetall(f"task:{run_id}:progress")
            if not state:
                yield f"event: error\ndata: {json.dumps({'message': 'run not found'})}\n\n"
                return
            data = {
                (k.decode() if isinstance(k, bytes) else k): (
                    v.decode() if isinstance(v, bytes) else v
                )
                for k, v in state.items()
            }
            yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"
            if data.get("status") in {"succeeded", "failed", "partial"}:
                return
            await asyncio.sleep(1)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
