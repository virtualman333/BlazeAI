"""platform: api keys, api call logs, recharge plans, cards, tickets

Revision ID: b7c3d9e21f40
Revises: c72f5a1e9b04
Create Date: 2026-12-06 11:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b7c3d9e21f40"
down_revision: Union[str, None] = "c72f5a1e9b04"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

NEW_TABLES = ("api_keys", "api_call_logs", "recharge_plans", "card_secrets", "tickets", "ticket_replies")

USER_COLUMNS = (
    ("phone", sa.String(length=20), True),
    ("invite_code", sa.String(length=16), True),
    ("invited_by_id", sa.Integer(), True),
)

CATALOG_COLUMNS = (
    ("upstream_model", sa.String(length=128), True),
    ("input_credits_per_mtok", sa.Integer(), False),
    ("output_credits_per_mtok", sa.Integer(), False),
    ("cached_credits_per_mtok", sa.Integer(), False),
    ("cost_input_credits_per_mtok", sa.Integer(), False),
    ("cost_output_credits_per_mtok", sa.Integer(), False),
)


def upgrade() -> None:
    bind = op.get_bind()

    from app.core.database import Base
    from app.models.apikey import ApiCallLog, ApiKey
    from app.models.commerce import CardSecret, RechargePlan, Ticket, TicketReply

    Base.metadata.create_all(
        bind=bind,
        tables=[
            ApiKey.__table__,
            ApiCallLog.__table__,
            RechargePlan.__table__,
            CardSecret.__table__,
            Ticket.__table__,
            TicketReply.__table__,
        ],
    )

    inspector = sa.inspect(bind)

    user_cols = {c["name"] for c in inspector.get_columns("users")}
    for name, type_, nullable in USER_COLUMNS:
        if name not in user_cols:
            op.add_column("users", sa.Column(name, type_, nullable=nullable))
    user_indexes = {i["name"] for i in inspector.get_indexes("users")}
    if "ix_users_invite_code" not in user_indexes:
        op.create_index("ix_users_invite_code", "users", ["invite_code"], unique=True)
    if "ix_users_invited_by_id" not in user_indexes:
        op.create_index("ix_users_invited_by_id", "users", ["invited_by_id"])

    catalog_cols = {c["name"] for c in inspector.get_columns("model_catalogs")}
    for name, type_, nullable in CATALOG_COLUMNS:
        if name not in catalog_cols:
            op.add_column(
                "model_catalogs",
                sa.Column(name, type_, nullable=nullable, server_default="0" if not nullable else None),
            )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    catalog_cols = {c["name"] for c in inspector.get_columns("model_catalogs")}
    for name, _, _ in CATALOG_COLUMNS:
        if name in catalog_cols:
            op.drop_column("model_catalogs", name)

    user_indexes = {i["name"] for i in inspector.get_indexes("users")}
    if "ix_users_invite_code" in user_indexes:
        op.drop_index("ix_users_invite_code", table_name="users")
    if "ix_users_invited_by_id" in user_indexes:
        op.drop_index("ix_users_invited_by_id", table_name="users")
    user_cols = {c["name"] for c in inspector.get_columns("users")}
    for name, _, _ in USER_COLUMNS:
        if name in user_cols:
            op.drop_column("users", name)

    for table in reversed(NEW_TABLES):
        op.drop_table(table)
