from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    email: EmailStr
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=8, max_length=128)
    invite_code: str | None = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class ChangePasswordIn(BaseModel):
    old_password: str = Field(min_length=1)
    new_password: str = Field(min_length=8, max_length=128)


class UserOut(BaseModel):
    id: int
    email: str
    username: str
    credits: int
    is_active: bool
    is_superuser: bool
    invite_code: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class SendCodeIn(BaseModel):
    """发码请求。用途目前只有忘记密码，注册仍是即填即用（不要求邮箱验证）。"""

    email: EmailStr
    purpose: str = "reset_password"


class SendCodeOut(BaseModel):
    sent: bool
    #: 仅 VERIFY_CODE_DEV_ECHO=true 且 SMTP 未配置时返回，方便本地自测；生产恒为 None
    dev_code: str | None = None
    message: str = "如果该邮箱已注册，验证码将发送到你的邮箱"


class ResetPasswordIn(BaseModel):
    email: EmailStr
    email_code: str = Field(min_length=1, max_length=8)
    new_password: str = Field(min_length=8, max_length=128)
