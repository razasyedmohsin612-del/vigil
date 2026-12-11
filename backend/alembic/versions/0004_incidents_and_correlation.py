"""Add incidents, incident_alerts, investigation_notes, and containment_actions.incident_id.

Revision ID: 0004_incidents_correlation
Revises: 0003_endpoint_ransomguard
Create Date: 2026-12-11
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0004_incidents_correlation"
down_revision = "0003_endpoint_ransomguard"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "incidents",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("incident_key", sa.String(length=32), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("severity", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("detection_source", sa.String(length=64), nullable=False),
        sa.Column("subject_key", sa.String(length=64), nullable=True),
        sa.Column("device_key", sa.String(length=64), nullable=True),
        sa.Column("correlation_key", sa.String(length=128), nullable=True),
        sa.Column("assigned_to", sa.String(length=254), nullable=True),
        sa.Column("resolution_summary", sa.Text(), nullable=False),
        sa.Column("created_by", sa.String(length=254), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("closed_at", sa.DateTime(), nullable=True),
        sa.UniqueConstraint("incident_key", name="uq_incidents_incident_key"),
        sa.UniqueConstraint("correlation_key", name="uq_incidents_correlation_key"),
    )
    op.create_index("ix_incidents_incident_key", "incidents", ["incident_key"])
    op.create_index("ix_incidents_severity", "incidents", ["severity"])
    op.create_index("ix_incidents_status", "incidents", ["status"])
    op.create_index("ix_incidents_category", "incidents", ["category"])
    op.create_index("ix_incidents_subject_key", "incidents", ["subject_key"])
    op.create_index("ix_incidents_device_key", "incidents", ["device_key"])
    op.create_index("ix_incidents_correlation_key", "incidents", ["correlation_key"])
    op.create_index("ix_incidents_assigned_to", "incidents", ["assigned_to"])
    op.create_index("ix_incidents_created_at", "incidents", ["created_at"])

    op.create_table(
        "incident_alerts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("incident_id", sa.Integer(), sa.ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("alert_id", sa.Integer(), sa.ForeignKey("alerts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("correlation_reason", sa.Text(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("link_status", sa.String(length=24), nullable=False),
        sa.Column("linked_by", sa.String(length=254), nullable=False),
        sa.Column("linked_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("incident_id", "alert_id", name="uq_incident_alert"),
    )
    op.create_index("ix_incident_alerts_incident_id", "incident_alerts", ["incident_id"])
    op.create_index("ix_incident_alerts_alert_id", "incident_alerts", ["alert_id"])
    op.create_index("ix_incident_alerts_link_status", "incident_alerts", ["link_status"])

    op.create_table(
        "investigation_notes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("incident_id", sa.Integer(), sa.ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("author", sa.String(length=254), nullable=False),
        sa.Column("note_type", sa.String(length=32), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_investigation_notes_incident_id", "investigation_notes", ["incident_id"])
    op.create_index("ix_investigation_notes_note_type", "investigation_notes", ["note_type"])
    op.create_index("ix_investigation_notes_created_at", "investigation_notes", ["created_at"])

    op.add_column("containment_actions", sa.Column("incident_id", sa.Integer(), nullable=True))
    op.create_index("ix_containment_actions_incident_id", "containment_actions", ["incident_id"])
    with op.batch_alter_table("containment_actions") as batch_op:
        batch_op.create_foreign_key("fk_containment_incident_id", "incidents", ["incident_id"], ["id"])


def downgrade() -> None:
    with op.batch_alter_table("containment_actions") as batch_op:
        batch_op.drop_constraint("fk_containment_incident_id", type_="foreignkey")
    op.drop_index("ix_containment_actions_incident_id", table_name="containment_actions")
    op.drop_column("containment_actions", "incident_id")
    op.drop_table("investigation_notes")
    op.drop_table("incident_alerts")
    op.drop_table("incidents")
