from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.gateway.registry import init_upstreams, registry
from app.models.gateway import GatewayCall, UpstreamConfig
from app.models.user import User
from app.schemas.common import APIResponse
from app.schemas.gateway import PROVIDER_TYPES, GatewayCallOut, UpstreamIn, UpstreamOut

router = APIRouter(prefix="/admin", tags=["admin"])


def require_admin(user: User) -> None:
    if not user.is_superuser:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin only")


@router.get("/providers", response_model=APIResponse[list[dict]])
async def providers(user: User = Depends(get_current_user)):
    require_admin(user)
    return APIResponse(data=registry.list_providers())


@router.get("/upstreams", response_model=APIResponse[list[UpstreamOut]])
async def upstreams(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    require_admin(user)
    result = await db.execute(select(UpstreamConfig).order_by(UpstreamConfig.priority))
    return APIResponse(data=[UpstreamOut.model_validate(u) for u in result.scalars()])


@router.post("/upstreams", response_model=APIResponse[UpstreamOut])
async def upsert_upstream(
    payload: UpstreamIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    require_admin(user)
    if payload.provider_type not in PROVIDER_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"provider_type must be one of {sorted(PROVIDER_TYPES)}",
        )
    if payload.provider_type == "jimeng" and not payload.api_key:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Jimeng requires api_key (火山引擎 API Key Secret)",
        )
    result = await db.execute(select(UpstreamConfig).where(UpstreamConfig.name == payload.name))
    cfg = result.scalar_one_or_none()
    if cfg is None:
        cfg = UpstreamConfig(
            name=payload.name,
            provider_type=payload.provider_type,
            base_url=payload.base_url,
            api_key_encrypted=payload.api_key,
            capabilities=payload.capabilities,
            models=payload.models,
            priority=payload.priority,
            enabled=payload.enabled,
        )
        db.add(cfg)
    else:
        cfg.provider_type = payload.provider_type
        cfg.base_url = payload.base_url
        if payload.api_key:
            cfg.api_key_encrypted = payload.api_key
        cfg.capabilities = payload.capabilities
        cfg.models = payload.models
        cfg.priority = payload.priority
        cfg.enabled = payload.enabled
    await db.flush()

    all_configs = (await db.execute(select(UpstreamConfig))).scalars().all()
    init_upstreams(all_configs)
    return APIResponse(data=UpstreamOut.model_validate(cfg))


@router.get("/calls", response_model=APIResponse[list[GatewayCallOut]])
async def calls(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    require_admin(user)
    result = await db.execute(
        select(GatewayCall).order_by(GatewayCall.created_at.desc()).limit(200)
    )
    return APIResponse(data=[GatewayCallOut.model_validate(c) for c in result.scalars()])
