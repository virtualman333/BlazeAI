from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.asset import Asset
from app.models.user import User
from app.services.asset_store import remove_persisted_asset
from app.schemas.asset import AssetBatchIn, AssetOut, AssetPatch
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

async def _owned_asset(asset_id: int, user: User, db: AsyncSession) -> Asset:
    asset = await db.get(Asset, asset_id)
    if asset is None or asset.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="资产不存在")
    return asset


@router.patch("/{asset_id}", response_model=APIResponse[AssetOut])
async def update_asset(
    asset_id: int,
    payload: AssetPatch,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """用户管理自己的资产：改名、设置是否进入公共资产库、打标签。"""
    asset = await _owned_asset(asset_id, user, db)
    if payload.name is not None and payload.name.strip():
        asset.name = payload.name.strip()[:255]
    if payload.is_public is not None:
        asset.is_public = payload.is_public
    if payload.tags is not None:
        asset.tags = [str(t).strip()[:32] for t in payload.tags[:20] if str(t).strip()]
    await db.commit()
    await db.refresh(asset)
    return APIResponse(data=AssetOut.model_validate(asset))


@router.delete("/{asset_id}", response_model=APIResponse[dict])
async def delete_asset(
    asset_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    asset = await _owned_asset(asset_id, user, db)
    await db.delete(asset)
    await db.commit()
    remove_persisted_asset(asset.url)
    return APIResponse(data={"deleted": asset_id})

@router.post("/batch", response_model=APIResponse[dict])
async def batch_assets(
    payload: AssetBatchIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """批量公开 / 转私有 / 删除，只作用于当前用户的资产。"""
    if not payload.ids or len(payload.ids) > 100:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="每次最多处理 100 个资产")
    rows = (
        await db.execute(
            select(Asset).where(Asset.user_id == user.id, Asset.id.in_(payload.ids))
        )
    ).scalars().all()
    removed_urls: list[str] = []
    for asset in rows:
        if payload.action == "delete":
            await db.delete(asset)
            removed_urls.append(asset.url)
        else:
            asset.is_public = payload.action == "public"
    await db.commit()
    for url in removed_urls:
        remove_persisted_asset(url)
    return APIResponse(data={"affected": len(rows)})


