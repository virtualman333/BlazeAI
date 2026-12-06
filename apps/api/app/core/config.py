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

    STORAGE_ENDPOINT: str = "http://localhost:9000"
    STORAGE_BUCKET: str = "blazeai"
    STORAGE_ACCESS_KEY: str = "blazeai"
    STORAGE_SECRET_KEY: str = "blazeai_dev"

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # 邀请奖励（积分）
    INVITE_REWARD_CREDITS: int = 200
    INVITE_WELCOME_CREDITS: int = 100
    # 新用户注册赠送
    SIGNUP_BONUS_CREDITS: int = 0

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
