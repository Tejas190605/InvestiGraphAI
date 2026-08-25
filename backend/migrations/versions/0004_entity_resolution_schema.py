"""create entity resolution schema

Revision ID: 0004_entity_resolution_schema
Revises: 0003_evidence_schema
Create Date: 2026-08-24
"""
from alembic import op
import sqlalchemy as sa

revision = "0004_entity_resolution_schema"
down_revision = "0003_evidence_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "entities",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("entity_id", sa.String(length=32), nullable=False),
        sa.Column("entity_type", sa.String(length=64), nullable=False),
        sa.Column("canonical_name", sa.String(length=256), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="UNRESOLVED"),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="1.0"),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["case_id"], ["cases.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("entity_id"),
    )
    op.create_index("ix_entities_case_id", "entities", ["case_id"])
    op.create_index("ix_entities_entity_id", "entities", ["entity_id"])
    op.create_index("ix_entities_entity_type", "entities", ["entity_type"])
    op.create_index("ix_entities_canonical_name", "entities", ["canonical_name"])
    op.create_index("ix_entities_status", "entities", ["status"])
    op.create_index("ix_entities_created_at", "entities", ["created_at"])
    op.create_index("idx_entity_case_type", "entities", ["case_id", "entity_type"])
    op.create_index("idx_entity_case_status", "entities", ["case_id", "status"])

    op.create_table(
        "entity_identifiers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("entity_id", sa.Uuid(), nullable=False),
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("identifier_type", sa.String(length=64), nullable=False),
        sa.Column("normalized_value", sa.String(length=512), nullable=False),
        sa.Column("original_value", sa.String(length=512), nullable=False),
        sa.Column("source_evidence_id", sa.Uuid(), nullable=False),
        sa.Column("source_record_id", sa.Uuid(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="1.0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["case_id"], ["cases.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["entity_id"], ["entities.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["source_evidence_id"], ["evidence.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["source_record_id"], ["evidence_records.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_entity_identifiers_entity_id", "entity_identifiers", ["entity_id"])
    op.create_index("ix_entity_identifiers_case_id", "entity_identifiers", ["case_id"])
    op.create_index("ix_entity_identifiers_identifier_type", "entity_identifiers", ["identifier_type"])
    op.create_index("ix_entity_identifiers_normalized_value", "entity_identifiers", ["normalized_value"])
    op.create_index("ix_entity_identifiers_source_evidence_id", "entity_identifiers", ["source_evidence_id"])
    op.create_index("ix_entity_identifiers_source_record_id", "entity_identifiers", ["source_record_id"])
    op.create_index("idx_identifier_case_type_norm", "entity_identifiers", ["case_id", "identifier_type", "normalized_value"])

    op.create_table(
        "entity_aliases",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("entity_id", sa.Uuid(), nullable=False),
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("alias_name", sa.String(length=256), nullable=False),
        sa.Column("source_evidence_id", sa.Uuid(), nullable=False),
        sa.Column("source_record_id", sa.Uuid(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="1.0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["case_id"], ["cases.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["entity_id"], ["entities.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["source_evidence_id"], ["evidence.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["source_record_id"], ["evidence_records.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_entity_aliases_entity_id", "entity_aliases", ["entity_id"])
    op.create_index("ix_entity_aliases_case_id", "entity_aliases", ["case_id"])
    op.create_index("ix_entity_aliases_alias_name", "entity_aliases", ["alias_name"])

    op.create_table(
        "entity_candidates",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("source_entity_id", sa.Uuid(), nullable=False),
        sa.Column("target_entity_id", sa.Uuid(), nullable=False),
        sa.Column("match_type", sa.String(length=64), nullable=False, server_default="EXACT"),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="1.0"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="CANDIDATE"),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("evidence_count", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reviewed_by_id", sa.Uuid(), nullable=True),
        sa.ForeignKeyConstraint(["case_id"], ["cases.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["reviewed_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["source_entity_id"], ["entities.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["target_entity_id"], ["entities.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_entity_candidates_case_id", "entity_candidates", ["case_id"])
    op.create_index("ix_entity_candidates_source_entity_id", "entity_candidates", ["source_entity_id"])
    op.create_index("ix_entity_candidates_target_entity_id", "entity_candidates", ["target_entity_id"])
    op.create_index("ix_entity_candidates_match_type", "entity_candidates", ["match_type"])
    op.create_index("ix_entity_candidates_status", "entity_candidates", ["status"])
    op.create_index("ix_entity_candidates_created_at", "entity_candidates", ["created_at"])
    op.create_index("idx_candidate_case_entities", "entity_candidates", ["case_id", "source_entity_id", "target_entity_id"])
    op.create_index("idx_candidate_case_status", "entity_candidates", ["case_id", "status"])


def downgrade() -> None:
    op.drop_table("entity_candidates")
    op.drop_table("entity_aliases")
    op.drop_table("entity_identifiers")
    op.drop_table("entities")
