"""生产启动前的配置自检：避免把演示密钥带到线上。"""

from app.core.config import settings


def ensure_production_ready() -> None:
    """本地开发（DEBUG=true）不拦截；正式部署必须替换演示默认值。"""
    if settings.DEBUG:
        return
    problems: list[str] = []
    if settings.SECRET_KEY == "dev-only-change-me":
        problems.append("SECRET_KEY 仍是演示默认值")
    if settings.PAYMENT_PROVIDER == "webhook" and not settings.PAYMENT_WEBHOOK_SECRET:
        problems.append("webhook 支付渠道未配置 PAYMENT_WEBHOOK_SECRET")
    if problems:
        raise RuntimeError("生产配置不完整：" + "；".join(problems))
