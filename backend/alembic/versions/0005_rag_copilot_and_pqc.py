"""Add knowledge_documents, knowledge_chunks, ai_investigations, pqc_keys, pqc_operations.

Revision ID: 0005_rag_copilot_pqc
Revises: 0004_incidents_correlation
Create Date: 2026-12-11
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0005_rag_copilot_pqc"
down_revision = "0004_incidents_correlation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "knowledge_documents",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("content_type", sa.String(length=64), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("chunk_count", sa.Integer(), nullable=False),
        sa.Column("uploaded_by", sa.String(length=254), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_knowledge_documents_organization_id", "knowledge_documents", ["organization_id"])
    op.create_index("ix_knowledge_documents_category", "knowledge_documents", ["category"])
    op.create_index("ix_knowledge_documents_sha256", "knowledge_documents", ["sha256"])

    op.create_table(
        "knowledge_chunks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("document_id", sa.Integer(), sa.ForeignKey("knowledge_documents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("page_number", sa.Integer(), nullable=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("embedding", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_knowledge_chunks_document_id", "knowledge_chunks", ["document_id"])

    op.create_table(
        "ai_investigations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("incident_id", sa.Integer(), sa.ForeignKey("incidents.id", ondelete="SET NULL"), nullable=True),
        sa.Column("analyst_email", sa.String(length=254), nullable=False),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("request_hash", sa.String(length=64), nullable=False),
        sa.Column("model_used", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("response_json", sa.JSON(), nullable=False),
        sa.Column("evidence_refs", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_ai_investigations_incident_id", "ai_investigations", ["incident_id"])
    op.create_index("ix_ai_investigations_analyst_email", "ai_investigations", ["analyst_email"])
    op.create_index("ix_ai_investigations_request_hash", "ai_investigations", ["request_hash"])
    op.create_index("ix_ai_investigations_status", "ai_investigations", ["status"])
    op.create_index("ix_ai_investigations_created_at", "ai_investigations", ["created_at"])

    op.create_table(
        "pqc_keys",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("algorithm", sa.String(length=32), nullable=False),
        sa.Column("label", sa.String(length=120), nullable=False),
        sa.Column("public_key_b64", sa.Text(), nullable=False),
        sa.Column("private_key_b64", sa.Text(), nullable=False),
        sa.Column("fingerprint", sa.String(length=64), nullable=False),
        sa.Column("created_by", sa.String(length=254), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("fingerprint", name="uq_pqc_keys_fingerprint"),
    )
    op.create_index("ix_pqc_keys_organization_id", "pqc_keys", ["organization_id"])
    op.create_index("ix_pqc_keys_algorithm", "pqc_keys", ["algorithm"])
    op.create_index("ix_pqc_keys_fingerprint", "pqc_keys", ["fingerprint"])

    op.create_table(
        "pqc_operations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("key_id", sa.Integer(), sa.ForeignKey("pqc_keys.id", ondelete="CASCADE"), nullable=False),
        sa.Column("algorithm", sa.String(length=32), nullable=False),
        sa.Column("operation", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("actor", sa.String(length=254), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_pqc_operations_key_id", "pqc_operations", ["key_id"])
    op.create_index("ix_pqc_operations_operation", "pqc_operations", ["operation"])
    op.create_index("ix_pqc_operations_created_at", "pqc_operations", ["created_at"])


def downgrade() -> None:
    op.drop_table("pqc_operations")
    op.drop_table("pqc_keys")
    op.drop_table("ai_investigations")
    op.drop_table("knowledge_chunks")
    op.drop_table("knowledge_documents")
