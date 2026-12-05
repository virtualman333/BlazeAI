from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.asset import Asset
from app.models.user import User
from app.schemas.asset import AssetOut
from app.schemas.common import APIResponse

router = APIRouter(prefix="/assets", tags=["assets"])


@router.get("", response_model=APIResponse[list[AssetOut]])
async def list_assets(
    kind: str | None = Query(default=None),
    scope: str = Query(default="mine", description="mine | public | all"),
    keyword: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """资产列表：默认只看自己的；public 为公共资产库；all 为两者合集。"""
    stmt = select(Asset)
    if scope == "public":
        stmt = stmt.where(Asset.is_public.is_(True))
    elif scope == "all":
        stmt = stmt.where(or_(Asset.user_id == user.id, Asset.is_public.is_(True)))
    else:
        stmt = stmt.where(Asset.user_id == user.id)

    if kind:
        stmt = stmt.where(Asset.kind == kind)
    if keyword:
        stmt = stmt.where(Asset.name.ilike(f"%{keyword.strip()}%"))

    result = await db.execute(stmt.order_by(Asset.created_at.desc(), Asset.id.desc()).limit(limit))
    return APIResponse(data=[AssetOut.model_validate(a) for a in result.scalars()])
