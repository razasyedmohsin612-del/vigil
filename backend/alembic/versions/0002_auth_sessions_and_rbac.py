"""Add user_sessions table and users.subject_id for authentication and RBAC.

Revision ID: 0002_auth_sessions
Revises: 0001_baseline
Create Date: 2026-12-11
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0002_auth_sessions"
down_revision = "0001_baseline"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("subject_id", sa.Integer(), nullable=True))
    op.create_index("ix_users_subject_id", "users", ["subject_id"])
    # SQLite does not support ALTER TABLE ADD CONSTRAINT for foreign keys without batch mode;
    # batch_alter_table handles both PostgreSQL and SQLite cleanly.
    with op.batch_alter_table("users") as batch_op:
        batch_op.create_foreign_key("fk_users_subject_id", "subjects", ["subject_id"], ["id"])

    op.create_table(
        "user_sessions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("revoked_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("user_agent", sa.String(length=255), nullable=False),
        sa.Column("ip_address", sa.String(length=64), nullable=False),
        sa.UniqueConstraint("token_hash", name="uq_user_sessions_token_hash"),
    )
    op.create_index("ix_user_sessions_user_id", "user_sessions", ["user_id"])
    op.create_index("ix_user_sessions_token_hash", "user_sessions", ["token_hash"])
    op.create_index("ix_user_sessions_expires_at", "user_sessions", ["expires_at"])


def downgrade() -> None:
    op.drop_table("user_sessions")
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_constraint("fk_users_subject_id", type_="foreignkey")
    op.drop_index("ix_users_subject_id", table_name="users")
    op.drop_column("users", "subject_id")
