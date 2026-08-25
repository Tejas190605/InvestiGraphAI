"""create evidence schema

Revision ID: 0003_evidence_schema
Revises: 0002_cases_schema
Create Date: 2026-08-24
"""
from alembic import op
import sqlalchemy as sa

revision = "0003_evidence_schema"
down_revision = "0002_cases_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "evidence",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("evidence_id", sa.String(length=32), nullable=False),
        sa.Column("filename", sa.String(length=256), nullable=False),
        sa.Column("storage_path", sa.String(length=512), nullable=False),
        sa.Column("evidence_type", sa.String(length=64), nullable=False, server_default="UNKNOWN"),
        sa.Column("source_type", sa.String(length=64), nullable=False, server_default="GENERIC"),
        sa.Column("file_hash", sa.String(length=64), nullable=False),
        sa.Column("file_size", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("mime_type", sa.String(length=128), nullable=False, server_default="application/octet-stream"),
        sa.Column("processing_status", sa.String(length=32), nullable=False, server_default="UPLOADED"),
        sa.Column("validation_status", sa.String(length=32), nullable=False, server_default="PENDING"),
        sa.Column("validation_summary", sa.JSON(), nullable=True),
        sa.Column("record_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("uploaded_by_id", sa.Uuid(), nullable=False),
        sa.Column("is_archived", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("processing_started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("processing_completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_code", sa.String(length=64), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["case_id"], ["cases.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["uploaded_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("evidence_id"),
    )
    op.create_index("ix_evidence_case_id", "evidence", ["case_id"])
    op.create_index("ix_evidence_evidence_id", "evidence", ["evidence_id"])
    op.create_index("ix_evidence_file_hash", "evidence", ["file_hash"])
    op.create_index("ix_evidence_evidence_type", "evidence", ["evidence_type"])
    op.create_index("ix_evidence_source_type", "evidence", ["source_type"])
    op.create_index("ix_evidence_processing_status", "evidence", ["processing_status"])
    op.create_index("ix_evidence_validation_status", "evidence", ["validation_status"])
    op.create_index("ix_evidence_is_archived", "evidence", ["is_archived"])
    op.create_index("ix_evidence_created_at", "evidence", ["created_at"])
    op.create_index("idx_evidence_case_hash", "evidence", ["case_id", "file_hash"])

    op.create_table(
        "evidence_records",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("evidence_id", sa.Uuid(), nullable=False),
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("source", sa.String(length=256), nullable=False),
        sa.Column("source_type", sa.String(length=64), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=True),
        sa.Column("entity", sa.String(length=256), nullable=False),
        sa.Column("entity_type", sa.String(length=64), nullable=False),
        sa.Column("target", sa.String(length=256), nullable=False),
        sa.Column("target_type", sa.String(length=64), nullable=False),
        sa.Column("relationship", sa.String(length=64), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="1.0"),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.Column("source_row", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("source_record_id", sa.String(length=256), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["case_id"], ["cases.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["evidence_id"], ["evidence.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_evidence_records_evidence_id", "evidence_records", ["evidence_id"])
    op.create_index("ix_evidence_records_case_id", "evidence_records", ["case_id"])
    op.create_index("ix_evidence_records_source_type", "evidence_records", ["source_type"])
    op.create_index("ix_evidence_records_timestamp", "evidence_records", ["timestamp"])
    op.create_index("ix_evidence_records_entity", "evidence_records", ["entity"])
    op.create_index("ix_evidence_records_entity_type", "evidence_records", ["entity_type"])
    op.create_index("ix_evidence_records_target", "evidence_records", ["target"])
    op.create_index("ix_evidence_records_target_type", "evidence_records", ["target_type"])
    op.create_index("ix_evidence_records_relationship", "evidence_records", ["relationship"])


def downgrade() -> None:
    op.drop_table("evidence_records")
    op.drop_table("evidence")
