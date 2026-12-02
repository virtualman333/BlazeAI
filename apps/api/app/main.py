from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.core.redis import close_redis
from app.gateway.registry import init_upstreams
from app.models.gateway import UpstreamConfig


@asynccontextmanager
async def lifespan(app: FastAPI):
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


@app.get("/", tags=["meta"])
async def root() -> dict[str, str]:
    return {"name": settings.PROJECT_NAME, "docs": "/docs"}
