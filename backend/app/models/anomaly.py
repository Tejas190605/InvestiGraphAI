import datetime
from enum import Enum
from typing import Any
import uuid

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class MLRunStatus(str, Enum):
    PENDING = "PENDING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"


class InvestigationPriority(str, Enum):
    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"
    VERY_HIGH = "VERY_HIGH"


class MLRun(Base):
    __tablename__ = "ml_runs"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    case_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True
    )
    model_name: Mapped[str] = mapped_column(
        String(64), nullable=False, default="entity_anomaly_detector"
    )
    model_version: Mapped[str] = mapped_column(
        String(32), nullable=False, default="1.0"
    )
    algorithm: Mapped[str] = mapped_column(
        String(64), nullable=False, default="IsolationForest"
    )
    parameters_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    feature_names_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    entity_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=MLRunStatus.PENDING.value, index=True
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.datetime.now(datetime.timezone.utc),
        index=True,
    )
    completed_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    case: Mapped["Case"] = relationship("Case")
    created_by: Mapped["User"] = relationship("User")
    anomaly_scores: Mapped[list["AnomalyScore"]] = relationship(
        "AnomalyScore", back_populates="ml_run", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("idx_ml_runs_case_status", "case_id", "status"),
    )


class AnomalyScore(Base):
    __tablename__ = "anomaly_scores"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    ml_run_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("ml_runs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    case_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True
    )
    entity_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("entities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    anomaly_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    investigation_score: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.0, index=True
    )
    priority: Mapped[str] = mapped_column(
        String(32), nullable=False, default=InvestigationPriority.LOW.value, index=True
    )
    raw_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    feature_snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    explanations_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    indicators_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.datetime.now(datetime.timezone.utc),
    )

    ml_run: Mapped["MLRun"] = relationship("MLRun", back_populates="anomaly_scores")
    case: Mapped["Case"] = relationship("Case")
    entity: Mapped["CanonicalEntity"] = relationship("CanonicalEntity")

    __table_args__ = (
        Index("idx_anomaly_run_entity", "ml_run_id", "entity_id"),
        Index("idx_anomaly_case_priority", "case_id", "priority"),
    )
