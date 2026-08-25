import datetime
import enum
import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, JSON, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.auth import User
    from app.models.case import Case


class FindingType(str, enum.Enum):
    ENTITY_CLUSTER = "ENTITY_CLUSTER"
    HIGH_CENTRALITY = "HIGH_CENTRALITY"
    TRANSACTION_PATTERN = "TRANSACTION_PATTERN"
    RAPID_TRANSACTION_CHAIN = "RAPID_TRANSACTION_CHAIN"
    HIGH_VALUE_ACTIVITY = "HIGH_VALUE_ACTIVITY"
    UNUSUAL_ACTIVITY_PATTERN = "UNUSUAL_ACTIVITY_PATTERN"
    ENTITY_RESOLUTION = "ENTITY_RESOLUTION"
    SHARED_IDENTIFIER = "SHARED_IDENTIFIER"
    TIMELINE_CONCENTRATION = "TIMELINE_CONCENTRATION"
    GRAPH_BRIDGE = "GRAPH_BRIDGE"
    ANOMALY_SIGNAL = "ANOMALY_SIGNAL"
    EVIDENCE_GAP = "EVIDENCE_GAP"
    DATA_QUALITY = "DATA_QUALITY"
    OTHER = "OTHER"


class FindingSeverity(str, enum.Enum):
    INFO = "INFO"
    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"


class FindingStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    PENDING_REVIEW = "PENDING_REVIEW"
    CONFIRMED = "CONFIRMED"
    REJECTED = "REJECTED"
    ARCHIVED = "ARCHIVED"


class FindingSourceType(str, enum.Enum):
    EVIDENCE = "EVIDENCE"
    ENTITY = "ENTITY"
    RELATIONSHIP = "RELATIONSHIP"
    ANALYTICS = "ANALYTICS"
    ANOMALY = "ANOMALY"
    TIMELINE = "TIMELINE"
    AI_ANALYSIS = "AI_ANALYSIS"


class FindingReviewAction(str, enum.Enum):
    SUBMIT_FOR_REVIEW = "SUBMIT_FOR_REVIEW"
    CONFIRM = "CONFIRM"
    REJECT = "REJECT"
    EDIT = "EDIT"
    ARCHIVE = "ARCHIVE"


class InvestigationFinding(Base):
    __tablename__ = "investigation_findings"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    case_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True
    )
    finding_id: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    finding_type: Mapped[str] = mapped_column(
        String(64), nullable=False, default=FindingType.OTHER.value, index=True
    )
    severity: Mapped[str] = mapped_column(
        String(32), nullable=False, default=FindingSeverity.INFO.value, index=True
    )
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=FindingStatus.DRAFT.value, index=True
    )
    fingerprint: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    analytical_basis: Mapped[dict[str, Any] | None] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"), nullable=True
    )
    recommended_review: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_ai_generated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.datetime.now(datetime.timezone.utc),
        nullable=False,
        index=True,
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.datetime.now(datetime.timezone.utc),
        onupdate=lambda: datetime.datetime.now(datetime.timezone.utc),
        nullable=False,
    )

    case: Mapped["Case"] = relationship("Case", backref="investigation_findings")
    created_by: Mapped["User | None"] = relationship(
        "User", foreign_keys=[created_by_id], backref="created_findings"
    )
    reviewed_by: Mapped["User | None"] = relationship(
        "User", foreign_keys=[reviewed_by_id], backref="reviewed_findings"
    )
    sources: Mapped[list["FindingSource"]] = relationship(
        "FindingSource", back_populates="finding", cascade="all, delete-orphan"
    )
    reviews: Mapped[list["FindingReview"]] = relationship(
        "FindingReview", back_populates="finding", cascade="all, delete-orphan"
    )
    status_history: Mapped[list["FindingStatusHistory"]] = relationship(
        "FindingStatusHistory", back_populates="finding", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("idx_findings_case_type", "case_id", "finding_type"),
        Index("idx_findings_case_status", "case_id", "status"),
        Index("idx_findings_case_fingerprint", "case_id", "fingerprint"),
    )


class FindingSource(Base):
    __tablename__ = "finding_sources"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    finding_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("investigation_findings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    reference_id: Mapped[str] = mapped_column(String(256), nullable=False, index=True)
    source_metadata: Mapped[dict[str, Any] | None] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"), nullable=True
    )
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.datetime.now(datetime.timezone.utc),
        nullable=False,
    )

    finding: Mapped["InvestigationFinding"] = relationship("InvestigationFinding", back_populates="sources")


class FindingReview(Base):
    __tablename__ = "finding_reviews"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    finding_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("investigation_findings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    reviewer_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.datetime.now(datetime.timezone.utc),
        nullable=False,
    )

    finding: Mapped["InvestigationFinding"] = relationship("InvestigationFinding", back_populates="reviews")
    reviewer: Mapped["User"] = relationship("User")


class FindingStatusHistory(Base):
    __tablename__ = "finding_status_history"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    finding_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("investigation_findings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    from_status: Mapped[str] = mapped_column(String(32), nullable=False)
    to_status: Mapped[str] = mapped_column(String(32), nullable=False)
    changed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.datetime.now(datetime.timezone.utc),
        nullable=False,
    )

    finding: Mapped["InvestigationFinding"] = relationship("InvestigationFinding", back_populates="status_history")
    changed_by: Mapped["User | None"] = relationship("User")
