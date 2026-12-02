from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import NullPool

from app.core.config import settings

engine = create_async_engine(settings.DATABASE_URL, echo=settings.DEBUG, pool_pre_ping=True)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)


def make_worker_session():
    """Celery worker 每次 asyncio.run 都创建新事件循环，用 NullPool 独立 engine 避免跨循环复用连接。"""
    worker_engine = create_async_engine(
        settings.DATABASE_URL, echo=False, poolclass=NullPool, pool_pre_ping=True
    )
    return async_sessionmaker(worker_engine, expire_on_commit=False, autoflush=False), worker_engine


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
