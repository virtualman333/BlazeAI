"""邮箱验证码：忘记密码的唯一凭据。

只存「这次要验证哪个邮箱、什么用途、码是什么、什么时候过期」。
一次性：用过即置 `is_used`，同一个码不能重设两次密码。
"""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class EmailVerifyCode(Base):
    __tablename__ = "email_verify_codes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    code: Mapped[str] = mapped_column(String(8), nullable=False)
    purpose: Mapped[str] = mapped_column(
        String(32), default="reset_password", index=True, nullable=False
    )
    is_used: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, index=True, nullable=False
    )

    @property
    def is_expired(self) -> bool:
        return datetime.utcnow() >= self.expires_at
