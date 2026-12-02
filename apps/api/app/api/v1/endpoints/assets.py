from fastapi import APIRouter, Depends
from sqlalchemy import select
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
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Asset)
        .where(Asset.user_id == user.id)
        .order_by(Asset.created_at.desc())
        .limit(100)
    )
    return APIResponse(data=[AssetOut.model_validate(a) for a in result.scalars()])
