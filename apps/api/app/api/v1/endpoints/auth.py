import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.billing.service import grant_credits
from app.core.config import settings
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    get_password_hash,
    password_needs_rehash,
    verify_password,
)
from app.models.user import User
from app.schemas.common import APIResponse
from app.schemas.user import TokenOut, UserCreate, UserLogin, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


async def _unique_invite_code(db: AsyncSession) -> str:
    for _ in range(5):
        code = secrets.token_hex(4).upper()
        exists = (
            await db.execute(select(User.id).where(User.invite_code == code))
        ).scalar_one_or_none()
        if exists is None:
            return code
    return secrets.token_hex(6).upper()


@router.post("/register", response_model=APIResponse[UserOut])
async def register(payload: UserCreate, db: AsyncSession = Depends(get_db)):
    exists = await db.execute(
        select(User).where((User.email == payload.email) | (User.username == payload.username))
    )
    if exists.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User already exists")

    inviter: User | None = None
    if payload.invite_code:
        code = payload.invite_code.strip().upper()
        inviter = (
            await db.execute(select(User).where(User.invite_code == code))
        ).scalar_one_or_none()
        if inviter is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="邀请码无效")

    user = User(
        email=payload.email,
        username=payload.username,
        hashed_password=get_password_hash(payload.password),
        invite_code=await _unique_invite_code(db),
        invited_by_id=inviter.id if inviter else None,
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)

    if settings.SIGNUP_BONUS_CREDITS > 0:
        await grant_credits(
            db, user, settings.SIGNUP_BONUS_CREDITS, "bonus", "signup", "注册赠送积分"
        )
    if inviter is not None:
        if settings.INVITE_WELCOME_CREDITS > 0:
            await grant_credits(
                db,
                user,
                settings.INVITE_WELCOME_CREDITS,
                "invite",
                f"by:{inviter.id}",
                f"使用邀请码 {inviter.invite_code} 注册",
            )
        if settings.INVITE_REWARD_CREDITS > 0:
            await grant_credits(
                db,
                inviter,
                settings.INVITE_REWARD_CREDITS,
                "invite",
                f"user:{user.id}",
                f"邀请 {user.username} 注册",
            )

    await db.refresh(user)
    return APIResponse(data=UserOut.model_validate(user))


@router.post("/login", response_model=APIResponse[TokenOut])
async def login(payload: UserLogin, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == payload.email))
    user = result.scalar_one_or_none()
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="账号已被禁用")

    # 旧库迁移过来的 pbkdf2 哈希，登录成功后透明升级为 argon2
    if password_needs_rehash(user.hashed_password):
        user.hashed_password = get_password_hash(payload.password)
        await db.flush()

    token = create_access_token(str(user.id))
    return APIResponse(data=TokenOut(access_token=token))


@router.get("/me", response_model=APIResponse[UserOut])
async def me(user: User = Depends(get_current_user)):
    return APIResponse(data=UserOut.model_validate(user))
