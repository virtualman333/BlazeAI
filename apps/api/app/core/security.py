from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

# argon2 为默认算法；同时兼容 uniTokenHub 旧库的 Django pbkdf2_sha256 哈希，
# 老用户登录成功后会被自动升级为 argon2（见 auth.login）。
pwd_context = CryptContext(schemes=["argon2", "django_pbkdf2_sha256"], deprecated="auto")
ALGORITHM = "HS256"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except (ValueError, TypeError):
        return False


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def password_needs_rehash(hashed_password: str) -> bool:
    """旧格式（Django pbkdf2）需要在登录成功后重算为 argon2。"""
    try:
        return pwd_context.needs_update(hashed_password)
    except (ValueError, TypeError):
        return True


def create_access_token(subject: str, expires_delta: timedelta | None = None) -> str:
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=60 * 24 * 7)
    )
    return jwt.encode(
        {"sub": subject, "exp": expire}, settings.SECRET_KEY, algorithm=ALGORITHM
    )


def decode_access_token(token: str) -> str | None:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None
    return payload.get("sub")
