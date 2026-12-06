"""agent runs: multi-capability agent (goal -> steps -> assets)

Revision ID: e4b1c7d90a21
Revises: d3a7b95e0c21
Create Date: 2026-12-06 16:05:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e4b1c7d90a21"
down_revision: Union[str, None] = "d3a7b95e0c21"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()

    from app.core.database import Base
    from app.models.agent_run import AgentRun, AgentStep

    Base.metadata.create_all(
        bind=bind,
        tables=[AgentRun.__table__, AgentStep.__table__],
        checkfirst=True,
    )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())
    for table in ("agent_steps", "agent_runs"):
        if table in tables:
            op.drop_table(table)
