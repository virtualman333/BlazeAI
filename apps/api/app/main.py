from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select

from app.api.openai_api import router as openai_router
from app.api.v1.router import api_router
from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.core.redis import close_redis
from app.gateway.registry import init_upstreams
from app.models.gateway import UpstreamConfig
from app.services.asset_store import ASSET_ROOT
from app.world.scene import WORLD_ROOT


@asynccontextmanager
async def lifespan(app: FastAPI):
    from app.core.startup_check import ensure_production_ready

    ensure_production_ready()
    # 启动时从数据库加载已配置的上游（即梦/OpenAI 等），API 与 worker 各自加载
    try:
        async with AsyncSessionLocal() as db:
            configs = (await db.execute(select(UpstreamConfig))).scalars().all()
            init_upstreams(configs)
    except Exception:
        # 数据库暂不可用时保持 stub 可用，不影响健康检查
        pass
    yield
    await close_redis()


app = FastAPI(
    title=settings.PROJECT_NAME,
    version="0.1.0",
    docs_url="/docs",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_V1_PREFIX)
# OpenAI 兼容入口：/v1/chat/completions、/v1/models、/v1/images/generations
app.include_router(openai_router)

# 世界模型场景资产（点云 PLY / 网格 GLB）：落在容器内 var/ 目录，按 API 前缀直出
WORLD_ROOT.mkdir(parents=True, exist_ok=True)
app.mount(
    f"{settings.API_V1_PREFIX}/static",
    StaticFiles(directory=str(WORLD_ROOT)),
    name="static",
)

# 创作产物：转存上游临时链接后的稳定地址，按用户分目录
ASSET_ROOT.mkdir(parents=True, exist_ok=True)
app.mount(
    f"{settings.API_V1_PREFIX}/files",
    StaticFiles(directory=str(ASSET_ROOT)),
    name="asset-files",
)


@app.get("/", tags=["meta"])
async def root() -> dict[str, str]:
    return {"name": settings.PROJECT_NAME, "docs": "/docs"}
