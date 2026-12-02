"""full schema

Revision ID: 7f17e4c91fa8
Revises:
Create Date: 2026-12-02 23:00:29.181195

"""
from typing import Sequence, Union

from alembic import op
from app.models import *  # noqa: F401, F403
from app.core.database import Base

revision: str = '7f17e4c91fa8'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
