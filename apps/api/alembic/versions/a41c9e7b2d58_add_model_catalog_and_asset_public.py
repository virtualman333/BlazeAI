"""add model catalog and asset public fields

Revision ID: a41c9e7b2d58
Revises: 6796a9264f85
Create Date: 2026-12-06 00:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a41c9e7b2d58"
down_revision: Union[str, None] = "6796a9264f85"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()

    # 模型库表：create_all 幂等，只创建尚不存在的表
    from app.core.database import Base
    from app.models.catalog import ModelCatalog  # noqa: F401

    Base.metadata.create_all(bind=bind, tables=[ModelCatalog.__table__])

    # 资产表新增公共库字段
    inspector = sa.inspect(bind)
    columns = {c["name"] for c in inspector.get_columns("assets")}
    if "is_public" not in columns:
        op.add_column(
            "assets",
            sa.Column("is_public", sa.Boolean(), nullable=False, server_default=sa.false()),
        )
        op.create_index("ix_assets_is_public", "assets", ["is_public"])
    if "tags" not in columns:
        op.add_column(
            "assets",
            sa.Column("tags", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
        )


def downgrade() -> None:
    op.drop_column("assets", "tags")
    op.drop_column("assets", "is_public")
    op.drop_table("model_catalogs")
