from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.apikey import ApiKey
from app.models.user import User
from app.schemas.apikey import ApiKeyCreated, ApiKeyIn, ApiKeyOut, ApiKeyPatch
from app.schemas.common import APIResponse
from app.services.apikey import generate_api_key, mask_key

router = APIRouter(prefix="/keys", tags=["keys"])


def to_out(key: ApiKey) -> ApiKeyOut:
    return ApiKeyOut(
        id=key.id,
        name=key.name,
        key_prefix=key.key_prefix,
        masked=mask_key(key),
        is_active=key.is_active,
        expires_at=key.expires_at,
        allow_ips=key.allow_ips or "",
        rate_limit=key.rate_limit,
        remaining_calls=key.remaining_calls,
        total_calls=key.total_calls,
        total_tokens=key.total_tokens,
        last_used_at=key.last_used_at,
        created_at=key.created_at,
    )


@router.get("", response_model=APIResponse[list[ApiKeyOut]])
async def list_keys(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(ApiKey).where(ApiKey.user_id == user.id).order_by(ApiKey.created_at.desc())
    )
    return APIResponse(data=[to_out(k) for k in result.scalars().all()])


@router.post("", response_model=APIResponse[ApiKeyCreated])
async def create_key(
    payload: ApiKeyIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    active_count = (
        await db.execute(
            select(ApiKey).where(ApiKey.user_id == user.id, ApiKey.is_active.is_(True))
        )
    ).scalars().all()
    if len(active_count) >= 20:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="单个账号最多创建 20 个有效密钥"
        )

    raw, prefix, digest = generate_api_key()
    key = ApiKey(
        user_id=user.id,
        name=payload.name.strip(),
        key_prefix=prefix,
        key_hash=digest,
        expires_at=payload.expires_at,
        allow_ips=payload.allow_ips or "",
        rate_limit=payload.rate_limit,
        remaining_calls=payload.remaining_calls,
    )
    db.add(key)
    await db.flush()
    await db.refresh(key)
    data = ApiKeyCreated(**to_out(key).model_dump(), key=raw)
    return APIResponse(data=data)


@router.patch("/{key_id}", response_model=APIResponse[ApiKeyOut])
async def update_key(
    key_id: int,
    payload: ApiKeyPatch,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    key = (
        await db.execute(
            select(ApiKey).where(ApiKey.id == key_id, ApiKey.user_id == user.id)
        )
    ).scalar_one_or_none()
    if key is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Key not found")

    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(key, field, value)
    await db.flush()
    await db.refresh(key)
    return APIResponse(data=to_out(key))


@router.post("/{key_id}/rotate", response_model=APIResponse[ApiKeyCreated])
async def rotate_key(
    key_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    key = (
        await db.execute(
            select(ApiKey).where(ApiKey.id == key_id, ApiKey.user_id == user.id)
        )
    ).scalar_one_or_none()
    if key is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Key not found")

    raw, prefix, digest = generate_api_key()
    key.key_prefix = prefix
    key.key_hash = digest
    key.is_active = True
    await db.flush()
    await db.refresh(key)
    return APIResponse(data=ApiKeyCreated(**to_out(key).model_dump(), key=raw))


@router.delete("/{key_id}", response_model=APIResponse[dict])
async def delete_key(
    key_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    key = (
        await db.execute(
            select(ApiKey).where(ApiKey.id == key_id, ApiKey.user_id == user.id)
        )
    ).scalar_one_or_none()
    if key is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Key not found")
    key.is_active = False
    await db.flush()
    return APIResponse(data={"id": key_id, "is_active": False})
