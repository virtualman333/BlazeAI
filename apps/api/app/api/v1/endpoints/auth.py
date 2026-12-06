import asyncio
import secrets
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.billing.service import grant_credits
from app.core.config import settings
from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limit import hit_limit
from app.core.mailer import EmailNotConfigured, is_configured, send_code_email
from app.core.security import (
    create_access_token,
    get_password_hash,
    password_needs_rehash,
    verify_password,
)
from app.models.user import User
from app.models.verify import EmailVerifyCode
from app.schemas.common import APIResponse
from app.schemas.user import (
    ChangePasswordIn,
    ResetPasswordIn,
    SendCodeIn,
    SendCodeOut,
    TokenOut,
    UserCreate,
    UserLogin,
    UserOut,
)
from app.services.verify_code import code_problem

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
async def register(payload: UserCreate, request: Request, db: AsyncSession = Depends(get_db)):
    ip = request.client.host if request.client else "unknown"
    if await hit_limit(f"auth:register:{ip}:{payload.email}", settings.AUTH_RATE_LIMIT):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="操作过于频繁，请稍后重试")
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
async def login(payload: UserLogin, request: Request, db: AsyncSession = Depends(get_db)):
    ip = request.client.host if request.client else "unknown"
    if await hit_limit(f"auth:login:{ip}:{payload.email}", settings.AUTH_RATE_LIMIT):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="尝试过于频繁，请稍后重试")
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


@router.post("/change-password", response_model=APIResponse[dict])
async def change_password(
    payload: ChangePasswordIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """已登录用户自助修改密码；旧密码错误直接拒绝。"""
    if not verify_password(payload.old_password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="当前密码不正确")
    if payload.old_password == payload.new_password:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="新密码不能与当前密码相同")
    user.hashed_password = get_password_hash(payload.new_password)
    await db.commit()
    return APIResponse(data={"changed": True})


@router.get("/me", response_model=APIResponse[UserOut])
async def me(user: User = Depends(get_current_user)):
    return APIResponse(data=UserOut.model_validate(user))


@router.post("/send-code", response_model=APIResponse[SendCodeOut])
async def send_code(payload: SendCodeIn, db: AsyncSession = Depends(get_db)):
    """发邮箱验证码（未登录可调）。

    刻意**不判断邮箱是否已注册**：返回体恒为同一句话。先查人再发码，
    就等于给了一个「这个邮箱注册过没有」的探测口。
    """
    if payload.purpose != "reset_password":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="不支持的验证码用途")

    email = str(payload.email).strip().lower()

    # 同邮箱 60 秒内只发一次：既是防刷，也避免用户连点五下拿到五个码
    latest = (
        await db.execute(
            select(EmailVerifyCode.created_at)
            .where(
                EmailVerifyCode.email == email,
                EmailVerifyCode.purpose == payload.purpose,
            )
            .order_by(EmailVerifyCode.id.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if latest and (datetime.utcnow() - latest).total_seconds() < settings.VERIFY_CODE_INTERVAL_SECONDS:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"发送过于频繁，请 {settings.VERIFY_CODE_INTERVAL_SECONDS} 秒后再试",
        )

    code = f"{secrets.randbelow(1_000_000):06d}"
    record = EmailVerifyCode(
        email=email,
        code=code,
        purpose=payload.purpose,
        expires_at=datetime.utcnow() + timedelta(minutes=settings.VERIFY_CODE_TTL_MINUTES),
    )
    db.add(record)

    dev_code: str | None = None
    if is_configured():
        try:
            await asyncio.to_thread(send_code_email, email, code, payload.purpose)
        except EmailNotConfigured as exc:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
        except Exception as exc:  # SMTP 认证失败、连接超时等
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY, detail=f"验证码发送失败：{exc}"
            )
    elif settings.VERIFY_CODE_DEV_ECHO:
        # 本地自测：把码带回来，省掉一个必须造假才能测的环节。
        # 刻意不看 DEBUG —— 生产漏配 DEBUG=true 时，这个口子就是账号接管漏洞。
        dev_code = code
    else:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="邮件服务未配置，请联系管理员",
        )

    return APIResponse(data=SendCodeOut(sent=dev_code is None, dev_code=dev_code))


@router.post("/reset-password", response_model=APIResponse[dict])
async def reset_password(payload: ResetPasswordIn, db: AsyncSession = Depends(get_db)):
    """忘记密码：凭邮箱验证码重设密码（未登录可调）。

    顺序是「先验码、再查人」：码有效才说明持有邮箱，此时再暴露
    「这个邮箱没注册」才是安全的。
    """
    email = str(payload.email).strip().lower()
    record = (
        await db.execute(
            select(EmailVerifyCode)
            .where(
                EmailVerifyCode.email == email,
                EmailVerifyCode.purpose == "reset_password",
                EmailVerifyCode.is_used.is_(False),
            )
            .order_by(EmailVerifyCode.id.desc())
            .limit(1)
        )
    ).scalar_one_or_none()

    problem = code_problem(record, payload.email_code)
    if problem:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=problem)

    user = (
        await db.execute(select(User).where(User.email == email))
    ).scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="该邮箱尚未注册")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="账号已被禁用")

    user.hashed_password = get_password_hash(payload.new_password)
    # 一次性：本码与同邮箱其余未用码全部作废，避免一个码重设两次
    await db.execute(
        update(EmailVerifyCode)
        .where(
            EmailVerifyCode.email == email,
            EmailVerifyCode.purpose == "reset_password",
            EmailVerifyCode.is_used.is_(False),
        )
        .values(is_used=True)
    )
    await db.flush()
    return APIResponse(data={"reset": True})
