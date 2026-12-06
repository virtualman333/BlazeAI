from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class ModelCatalog(Base):
    """模型库：管理端维护并上架的模型，创作端只看到 published=True 的条目。"""

    __tablename__ = "model_catalogs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    model_key: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(128), nullable=False)
    provider_type: Mapped[str] = mapped_column(String(32), default="openai_compatible", nullable=False)
    upstream_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    upstream_model: Mapped[str | None] = mapped_column(String(128), nullable=True)
    kind: Mapped[str] = mapped_column(String(32), default="image", nullable=False)
    capabilities: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    credits_per_call: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    # API 转发计价：积分 / 百万 tokens（1 积分 = 0.01 元）
    input_credits_per_mtok: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    output_credits_per_mtok: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    cached_credits_per_mtok: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    # 上游成本，用于毛利统计
    cost_input_credits_per_mtok: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    cost_output_credits_per_mtok: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    cover_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    tags: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    form_schema: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )
