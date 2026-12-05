"""add agent tables

Revision ID: 6796a9264f85
Revises: 7f17e4c91fa8
Create Date: 2026-12-05 21:13:23.604714

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '6796a9264f85'
down_revision: Union[str, None] = '7f17e4c91fa8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    # create_all 幂等：只创建尚不存在的表，不影响已有数据
    from app.models import AgentLLMConfig, AgentScene  # noqa: F401
    from app.core.database import Base

    Base.metadata.create_all(bind=bind, tables=[AgentLLMConfig.__table__, AgentScene.__table__])


def downgrade() -> None:
    op.drop_table("agent_scenes")
    op.drop_table("agent_llm_configs")
