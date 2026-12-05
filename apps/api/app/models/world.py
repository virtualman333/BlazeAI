from datetime import datetime

from sqlalchemy import DateTime, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class WorldProject(Base):
    """一个世界模型项目：提示词 → 位姿视图 → 新视角 → 高斯 → 网格。"""

    __tablename__ = "world_projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="ready", nullable=False)
    scene_id: Mapped[str] = mapped_column(String(40), nullable=False)

    # 场景资产（相对 API 源的路径，前端按源拼接）
    scene_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    preview_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    mesh_url: Mapped[str | None] = mapped_column(String(512), nullable=True)

    revision: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    quality: Mapped[str] = mapped_column(String(16), default="none", nullable=False)
    # 视图与机位：由后端追加，前端只在「启用/排除」和新增机位时回写
    views: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    keyframes: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    credits_spent: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )
