"""create ml anomaly schema

Revision ID: 0005_ml_anomaly_schema
Revises: 0004_entity_resolution_schema
Create Date: 2026-08-25
"""
from alembic import op
import sqlalchemy as sa

revision = "0005_ml_anomaly_schema"
down_revision = "0004_entity_resolution_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ml_runs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("model_name", sa.String(length=64), nullable=False, server_default="entity_anomaly_detector"),
        sa.Column("model_version", sa.String(length=32), nullable=False, server_default="1.0"),
        sa.Column("algorithm", sa.String(length=64), nullable=False, server_default="IsolationForest"),
        sa.Column("parameters_json", sa.JSON(), nullable=False),
        sa.Column("feature_names_json", sa.JSON(), nullable=False),
        sa.Column("entity_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="PENDING"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_by_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["case_id"], ["cases.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ml_runs_case_id", "ml_runs", ["case_id"])
    op.create_index("ix_ml_runs_status", "ml_runs", ["status"])
    op.create_index("ix_ml_runs_created_at", "ml_runs", ["created_at"])
    op.create_index("idx_ml_runs_case_status", "ml_runs", ["case_id", "status"])

    op.create_table(
        "anomaly_scores",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("ml_run_id", sa.Uuid(), nullable=False),
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("entity_id", sa.Uuid(), nullable=False),
        sa.Column("anomaly_score", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("investigation_score", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("priority", sa.String(length=32), nullable=False, server_default="LOW"),
        sa.Column("raw_score", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("feature_snapshot_json", sa.JSON(), nullable=False),
        sa.Column("explanations_json", sa.JSON(), nullable=False),
        sa.Column("indicators_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["case_id"], ["cases.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["entity_id"], ["entities.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["ml_run_id"], ["ml_runs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_anomaly_scores_ml_run_id", "anomaly_scores", ["ml_run_id"])
    op.create_index("ix_anomaly_scores_case_id", "anomaly_scores", ["case_id"])
    op.create_index("ix_anomaly_scores_entity_id", "anomaly_scores", ["entity_id"])
    op.create_index("ix_anomaly_scores_priority", "anomaly_scores", ["priority"])
    op.create_index("ix_anomaly_scores_investigation_score", "anomaly_scores", ["investigation_score"])
    op.create_index("idx_anomaly_run_entity", "anomaly_scores", ["ml_run_id", "entity_id"])
    op.create_index("idx_anomaly_case_priority", "anomaly_scores", ["case_id", "priority"])


def downgrade() -> None:
    op.drop_table("anomaly_scores")
    op.drop_table("ml_runs")
