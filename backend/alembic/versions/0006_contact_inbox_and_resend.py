"""Add read/unread and Resend email notification tracking to contact_messages.

Revision ID: 0006_contact_inbox_resend
Revises: 0005_rag_copilot_pqc
Create Date: 2026-12-12
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0006_contact_inbox_resend"
down_revision = "0005_rag_copilot_pqc"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "contact_messages",
        sa.Column("is_read", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column("contact_messages", sa.Column("read_at", sa.DateTime(), nullable=True))
    op.add_column(
        "contact_messages",
        sa.Column("email_status", sa.String(length=24), nullable=False, server_default="pending"),
    )
    op.add_column("contact_messages", sa.Column("email_provider_id", sa.String(length=120), nullable=True))
    op.add_column(
        "contact_messages",
        sa.Column("email_error", sa.Text(), nullable=False, server_default=""),
    )
    op.add_column("contact_messages", sa.Column("email_sent_at", sa.DateTime(), nullable=True))
    op.add_column("contact_messages", sa.Column("updated_at", sa.DateTime(), nullable=True))

    op.create_index("ix_contact_messages_at", "contact_messages", ["at"])
    op.create_index("ix_contact_messages_is_read", "contact_messages", ["is_read"])
    op.create_index("ix_contact_messages_email_status", "contact_messages", ["email_status"])


def downgrade() -> None:
    op.drop_index("ix_contact_messages_email_status", table_name="contact_messages")
    op.drop_index("ix_contact_messages_is_read", table_name="contact_messages")
    op.drop_index("ix_contact_messages_at", table_name="contact_messages")
    op.drop_column("contact_messages", "updated_at")
    op.drop_column("contact_messages", "email_sent_at")
    op.drop_column("contact_messages", "email_error")
    op.drop_column("contact_messages", "email_provider_id")
    op.drop_column("contact_messages", "email_status")
    op.drop_column("contact_messages", "read_at")
    op.drop_column("contact_messages", "is_read")
