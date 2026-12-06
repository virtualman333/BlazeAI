"""platform: email verify codes, ticket attachments

Revision ID: d3a7b95e0c21
Revises: b7c3d9e21f40
Create Date: 2026-12-06 11:15:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d3a7b95e0c21"
down_revision: Union[str, None] = "b7c3d9e21f40"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ATTACHMENT_TABLES = ("tickets", "ticket_replies")


def upgrade() -> None:
    bind = op.get_bind()

    from app.core.database import Base
    from app.models.verify import EmailVerifyCode

    Base.metadata.create_all(bind=bind, tables=[EmailVerifyCode.__table__], checkfirst=True)

    inspector = sa.inspect(bind)
    existing_tables = set(inspector.get_table_names())
    for table in ATTACHMENT_TABLES:
        if table not in existing_tables:
            continue
        columns = {column["name"] for column in inspector.get_columns(table)}
        if "attachments" not in columns:
            op.add_column(
                table,
                sa.Column(
                    "attachments",
                    sa.JSON(),
                    nullable=False,
                    server_default=sa.text("'[]'"),
                ),
            )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = set(inspector.get_table_names())

    for table in ATTACHMENT_TABLES:
        if table not in existing_tables:
            continue
        columns = {column["name"] for column in inspector.get_columns(table)}
        if "attachments" in columns:
            op.drop_column(table, "attachments")

    if "email_verify_codes" in existing_tables:
        op.drop_table("email_verify_codes")
