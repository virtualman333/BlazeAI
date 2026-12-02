from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.canvas import Canvas
from app.models.user import User
from app.schemas.canvas import CanvasOut, CanvasSave, CanvasSummary
from app.schemas.common import APIResponse

router = APIRouter(prefix="/canvas", tags=["canvas"])


@router.get("", response_model=APIResponse[list[CanvasSummary]])
async def list_canvases(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Canvas).where(Canvas.user_id == user.id).order_by(Canvas.updated_at.desc())
    )
    return APIResponse(data=[CanvasSummary.model_validate(c) for c in result.scalars()])


@router.post("", response_model=APIResponse[CanvasOut])
async def create_canvas(
    payload: CanvasSave,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    canvas = Canvas(user_id=user.id, **payload.model_dump())
    db.add(canvas)
    await db.flush()
    return APIResponse(data=CanvasOut.model_validate(canvas))


@router.get("/{canvas_id}", response_model=APIResponse[CanvasOut])
async def get_canvas(
    canvas_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Canvas).where(Canvas.id == canvas_id, Canvas.user_id == user.id)
    )
    canvas = result.scalar_one_or_none()
    if canvas is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Canvas not found")
    return APIResponse(data=CanvasOut.model_validate(canvas))


@router.put("/{canvas_id}", response_model=APIResponse[CanvasOut])
async def save_canvas(
    canvas_id: int,
    payload: CanvasSave,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Canvas).where(Canvas.id == canvas_id, Canvas.user_id == user.id)
    )
    canvas = result.scalar_one_or_none()
    if canvas is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Canvas not found")
    for key, value in payload.model_dump().items():
        setattr(canvas, key, value)
    await db.flush()
    return APIResponse(data=CanvasOut.model_validate(canvas))


@router.delete("/{canvas_id}", response_model=APIResponse[dict])
async def delete_canvas(
    canvas_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Canvas).where(Canvas.id == canvas_id, Canvas.user_id == user.id)
    )
    canvas = result.scalar_one_or_none()
    if canvas is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Canvas not found")
    await db.delete(canvas)
    return APIResponse(data={"deleted": canvas_id})
