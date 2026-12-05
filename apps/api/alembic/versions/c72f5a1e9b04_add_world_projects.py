"""add world projects

Revision ID: c72f5a1e9b04
Revises: a41c9e7b2d58
Create Date: 2026-12-06 01:10:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c72f5a1e9b04"
down_revision: Union[str, None] = "a41c9e7b2d58"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()

    from app.core.database import Base
    from app.models.world import WorldProject  # noqa: F401

    Base.metadata.create_all(bind=bind, tables=[WorldProject.__table__])

    inspector = sa.inspect(bind)
    indexes = {i["name"] for i in inspector.get_indexes("world_projects")}
    if "ix_world_projects_user_id" not in indexes:
        op.create_index("ix_world_projects_user_id", "world_projects", ["user_id"])


def downgrade() -> None:
    op.drop_table("world_projects")
