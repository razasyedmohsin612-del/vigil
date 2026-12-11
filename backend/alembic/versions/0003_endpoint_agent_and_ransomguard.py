"""Add event provenance/idempotency columns, protected_folders, and containment_actions.

Revision ID: 0003_endpoint_ransomguard
Revises: 0002_auth_sessions
Create Date: 2026-12-11
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0003_endpoint_ransomguard"
down_revision = "0002_auth_sessions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("events", sa.Column("origin", sa.String(length=32), nullable=False, server_default="simulated"))
    op.add_column("events", sa.Column("external_event_id", sa.String(length=128), nullable=True))
    op.create_index("ix_events_origin", "events", ["origin"])
    op.create_index("ix_events_external_event_id", "events", ["external_event_id"], unique=True)

    op.create_table(
        "protected_folders",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("device_id", sa.Integer(), sa.ForeignKey("devices.id"), nullable=True),
        sa.Column("path", sa.String(length=512), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_by", sa.String(length=254), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("device_id", "path", name="uq_protected_folder_device_path"),
    )
    op.create_index("ix_protected_folders_organization_id", "protected_folders", ["organization_id"])
    op.create_index("ix_protected_folders_device_id", "protected_folders", ["device_id"])
    op.create_index("ix_protected_folders_is_active", "protected_folders", ["is_active"])

    op.create_table(
        "containment_actions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("alert_id", sa.Integer(), sa.ForeignKey("alerts.id"), nullable=False),
        sa.Column("device_id", sa.Integer(), sa.ForeignKey("devices.id"), nullable=True),
        sa.Column("action_type", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("requested_by", sa.String(length=254), nullable=False),
        sa.Column("decided_by", sa.String(length=254), nullable=True),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("decided_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_containment_actions_alert_id", "containment_actions", ["alert_id"])
    op.create_index("ix_containment_actions_device_id", "containment_actions", ["device_id"])
    op.create_index("ix_containment_actions_status", "containment_actions", ["status"])


def downgrade() -> None:
    op.drop_table("containment_actions")
    op.drop_table("protected_folders")
    op.drop_index("ix_events_external_event_id", table_name="events")
    op.drop_index("ix_events_origin", table_name="events")
    op.drop_column("events", "external_event_id")
    op.drop_column("events", "origin")
