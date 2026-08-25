"""0007_investigation_reports_schema

Revision ID: 0007_investigation_reports_schema
Revises: 0006_ai_assistant_schema
Create Date: 2026-08-25 15:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0007_investigation_reports_schema"
down_revision: Union[str, None] = "0006_ai_assistant_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create investigation_reports table
    op.create_table(
        "investigation_reports",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("case_id", sa.UUID(), nullable=False),
        sa.Column("report_id", sa.String(length=32), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="DRAFT"),
        sa.Column("title", sa.String(length=256), nullable=False),
        sa.Column("generated_by_id", sa.UUID(), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("model_name", sa.String(length=128), nullable=True),
        sa.Column("model_version", sa.String(length=64), nullable=True),
        sa.Column("report_hash", sa.String(length=64), nullable=True),
        sa.Column("methodology_version", sa.String(length=32), nullable=False, server_default="v1.0"),
        sa.Column("data_snapshot", sa.JSON().with_variant(postgresql.JSONB(), "postgresql"), nullable=True),
        sa.Column("configuration_json", sa.JSON().with_variant(postgresql.JSONB(), "postgresql"), nullable=True),
        sa.Column("storage_path", sa.String(length=512), nullable=True),
        sa.Column("file_size", sa.Integer(), nullable=True),
        sa.Column("error_code", sa.String(length=64), nullable=True),
        sa.Column("error_message", sa.String(length=512), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["case_id"], ["cases.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["generated_by_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("report_id"),
    )
    op.create_index(op.f("ix_investigation_reports_case_id"), "investigation_reports", ["case_id"], unique=False)
    op.create_index(op.f("ix_investigation_reports_report_id"), "investigation_reports", ["report_id"], unique=True)
    op.create_index(op.f("ix_investigation_reports_status"), "investigation_reports", ["status"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_investigation_reports_status"), table_name="investigation_reports")
    op.drop_index(op.f("ix_investigation_reports_report_id"), table_name="investigation_reports")
    op.drop_index(op.f("ix_investigation_reports_case_id"), table_name="investigation_reports")
    op.drop_table("investigation_reports")
