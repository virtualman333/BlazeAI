from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.core.database import AsyncSessionLocal
from app.gateway.registry import registry
from app.models.gateway import UpstreamConfig
from app.models.user import User
from app.schemas.common import APIResponse

router = APIRouter(prefix="/models", tags=["models"])


@router.get("", response_model=APIResponse[list[dict]])
async def list_models(user: User = Depends(get_current_user)):
    """返回当前可用的上游模型（登录用户可见，含 stub 回退）。"""
    try:
        # 与 worker 一致：确保已加载数据库中的上游配置
        from sqlalchemy import select

        async with AsyncSessionLocal() as db:
            configs = (await db.execute(select(UpstreamConfig))).scalars().all()
            from app.gateway.registry import init_upstreams

            init_upstreams(configs)
    except Exception:
        pass

    result = []
    for provider in registry.list_providers():
        for model in provider["models"]:
            result.append(
                {
                    "provider": provider["name"],
                    "model": model,
                    "capabilities": provider["capabilities"],
                }
            )
    return APIResponse(data=result)
