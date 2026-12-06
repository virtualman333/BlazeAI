from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.gateway.registry import init_upstreams, registry
from app.models.catalog import ModelCatalog
from app.models.gateway import UpstreamConfig
from app.models.user import User
from app.schemas.common import APIResponse
from app.services.catalog import build_catalog_items, build_registry_items

router = APIRouter(prefix="/models", tags=["models"])


@router.get("", response_model=APIResponse[list[dict]])
async def list_models(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """创作端模型列表：优先返回模型库中已上架的模型。

    模型库为空时回退到网关注册的模型（含 stub），保证未配置模型库时仍可创作。
    """
    upstreams = (await db.execute(select(UpstreamConfig))).scalars().all()
    try:
        init_upstreams(upstreams)
    except Exception:
        pass

    published = (
        await db.execute(
            select(ModelCatalog)
            .where(ModelCatalog.published.is_(True), ModelCatalog.kind != "text")
            .order_by(ModelCatalog.sort_order, ModelCatalog.id)
        )
    ).scalars().all()

    if published:
        return APIResponse(data=build_catalog_items(list(published), list(upstreams)))
    return APIResponse(data=build_registry_items(registry.list_providers()))
