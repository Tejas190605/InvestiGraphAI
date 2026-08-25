"""0008_investigation_findings_schema

Revision ID: 0008_investigation_findings_schema
Revises: 0007_investigation_reports_schema
Create Date: 2026-08-25 18:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0008_investigation_findings_schema"
down_revision: Union[str, None] = "0007_investigation_reports_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create investigation_findings table
    op.create_table(
        "investigation_findings",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("case_id", sa.UUID(), nullable=False),
        sa.Column("finding_id", sa.String(length=32), nullable=False),
        sa.Column("title", sa.String(length=256), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("finding_type", sa.String(length=64), nullable=False, server_default="OTHER"),
        sa.Column("severity", sa.String(length=32), nullable=False, server_default="INFO"),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="1.0"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="DRAFT"),
        sa.Column("fingerprint", sa.String(length=64), nullable=True),
        sa.Column("analytical_basis", sa.JSON().with_variant(postgresql.JSONB(), "postgresql"), nullable=True),
        sa.Column("recommended_review", sa.Text(), nullable=True),
        sa.Column("is_ai_generated", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("created_by_id", sa.UUID(), nullable=True),
        sa.Column("reviewed_by_id", sa.UUID(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["case_id"], ["cases.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["reviewed_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_investigation_findings_case_id"), "investigation_findings", ["case_id"], unique=False)
    op.create_index(op.f("ix_investigation_findings_finding_id"), "investigation_findings", ["finding_id"], unique=False)
    op.create_index(op.f("ix_investigation_findings_finding_type"), "investigation_findings", ["finding_type"], unique=False)
    op.create_index(op.f("ix_investigation_findings_severity"), "investigation_findings", ["severity"], unique=False)
    op.create_index(op.f("ix_investigation_findings_status"), "investigation_findings", ["status"], unique=False)
    op.create_index(op.f("ix_investigation_findings_fingerprint"), "investigation_findings", ["fingerprint"], unique=False)
    op.create_index("idx_findings_case_type", "investigation_findings", ["case_id", "finding_type"], unique=False)
    op.create_index("idx_findings_case_status", "investigation_findings", ["case_id", "status"], unique=False)

    # 2. Create finding_sources table
    op.create_table(
        "finding_sources",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("finding_id", sa.UUID(), nullable=False),
        sa.Column("source_type", sa.String(length=64), nullable=False),
        sa.Column("reference_id", sa.String(length=256), nullable=False),
        sa.Column("source_metadata", sa.JSON().with_variant(postgresql.JSONB(), "postgresql"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["finding_id"], ["investigation_findings.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_finding_sources_finding_id"), "finding_sources", ["finding_id"], unique=False)
    op.create_index(op.f("ix_finding_sources_source_type"), "finding_sources", ["source_type"], unique=False)
    op.create_index(op.f("ix_finding_sources_reference_id"), "finding_sources", ["reference_id"], unique=False)

    # 3. Create finding_reviews table
    op.create_table(
        "finding_reviews",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("finding_id", sa.UUID(), nullable=False),
        sa.Column("reviewer_id", sa.UUID(), nullable=False),
        sa.Column("action", sa.String(length=32), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["finding_id"], ["investigation_findings.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["reviewer_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_finding_reviews_finding_id"), "finding_reviews", ["finding_id"], unique=False)

    # 4. Create finding_status_history table
    op.create_table(
        "finding_status_history",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("finding_id", sa.UUID(), nullable=False),
        sa.Column("from_status", sa.String(length=32), nullable=False),
        sa.Column("to_status", sa.String(length=32), nullable=False),
        sa.Column("changed_by_id", sa.UUID(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["finding_id"], ["investigation_findings.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["changed_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_finding_status_history_finding_id"), "finding_status_history", ["finding_id"], unique=False)


def downgrade() -> None:
    op.drop_table("finding_status_history")
    op.drop_table("finding_reviews")
    op.drop_table("finding_sources")
    op.drop_table("investigation_findings")
