from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    PROJECT_NAME: str = "BlazeAI"
    API_V1_PREFIX: str = "/api/v1"
    DEBUG: bool = True
    SECRET_KEY: str = "dev-only-change-me"

    DATABASE_URL: str = "postgresql+asyncpg://blazeai:blazeai_dev@localhost:5432/blazeai"
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"
    # celery（生产默认）或 inline（本机单机演示：不依赖 broker，任务在 API 进程内跑）
    TASK_EXECUTION_MODE: str = "celery"
    # 支付渠道：sandbox（演示）/ webhook（真实渠道签名回调）
    PAYMENT_PROVIDER: str = "sandbox"
    PAYMENT_WEBHOOK_SECRET: str = ""
    # 登录 / 注册：同一 IP + 账号每分钟最多尝试次数
    AUTH_RATE_LIMIT: int = 20

    STORAGE_ENDPOINT: str = "http://localhost:9000"
    STORAGE_BUCKET: str = "blazeai"
    STORAGE_ACCESS_KEY: str = "blazeai"
    STORAGE_SECRET_KEY: str = "blazeai_dev"

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # 邀请奖励（积分）。uniTokenHub 后续提交已移除注册即送，改为「被邀请人充值后返利」，
    # 这里默认关闭注册赠送，只保留充值返利（INVITE_REBATE_RATIO）。
    INVITE_REWARD_CREDITS: int = 0
    INVITE_WELCOME_CREDITS: int = 0
    # 被邀请人首次充值，按到账积分比例返给邀请人（0 表示关闭）
    INVITE_REBATE_RATIO: float = 0.1
    # 新用户注册赠送
    SIGNUP_BONUS_CREDITS: int = 0

    # 邮件验证码（忘记密码）：未配置 SMTP 时该链路返回「邮件服务未配置」
    SMTP_HOST: str = ""
    SMTP_PORT: int = 465
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""
    SMTP_SSL: bool = True
    # 验证码有效期与发码间隔（秒）
    VERIFY_CODE_TTL_MINUTES: int = 10
    VERIFY_CODE_INTERVAL_SECONDS: int = 60
    #: 本地自测用：未配 SMTP 时把验证码放进响应。**默认关闭** —— 打开它等于
    #: 把「凭邮箱重设密码」变成「任何人凭邮箱重设密码」。
    VERIFY_CODE_DEV_ECHO: bool = False

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
