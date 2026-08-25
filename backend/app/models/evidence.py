from datetime import datetime, timezone
from enum import Enum
import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship as sa_relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.auth import User
    from app.models.case import Case


class EvidenceType(str, Enum):
    PERSON = "PERSON"
    PHONE = "PHONE"
    EMAIL = "EMAIL"
    DEVICE = "DEVICE"
    IP = "IP"
    SOCIAL_ACCOUNT = "SOCIAL_ACCOUNT"
    WALLET = "WALLET"
    TRANSACTION = "TRANSACTION"
    LOCATION = "LOCATION"
    EVENT = "EVENT"
    UNKNOWN = "UNKNOWN"


class SourceType(str, Enum):
    CDR = "CDR"
    IP_LOG = "IP_LOG"
    TRANSACTION = "TRANSACTION"
    SOCIAL_MEDIA = "SOCIAL_MEDIA"
    DEVICE = "DEVICE"
    LOCATION = "LOCATION"
    GENERIC = "GENERIC"


class ProcessingStatus(str, Enum):
    UPLOADED = "UPLOADED"
    VALIDATING = "VALIDATING"
    PROCESSING = "PROCESSING"
    PROCESSED = "PROCESSED"
    FAILED = "FAILED"


class ValidationStatus(str, Enum):
    PENDING = "PENDING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Evidence(Base):
    __tablename__ = "evidence"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    case_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True
    )
    evidence_id: Mapped[str] = mapped_column(
        String(32), unique=True, nullable=False, index=True
    )
    filename: Mapped[str] = mapped_column(String(256), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(512), nullable=False)
    evidence_type: Mapped[str] = mapped_column(
        String(64), nullable=False, default=EvidenceType.UNKNOWN.value, index=True
    )
    source_type: Mapped[str] = mapped_column(
        String(64), nullable=False, default=SourceType.GENERIC.value, index=True
    )
    file_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    mime_type: Mapped[str] = mapped_column(String(128), nullable=False, default="application/octet-stream")
    processing_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=ProcessingStatus.UPLOADED.value, index=True
    )
    validation_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=ValidationStatus.PENDING.value, index=True
    )
    validation_summary: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    record_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    uploaded_by_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    processing_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    processing_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    case: Mapped["Case"] = sa_relationship("Case", backref="evidence_items")
    uploader: Mapped["User"] = sa_relationship("User")
    records: Mapped[list["EvidenceRecord"]] = sa_relationship(
        "EvidenceRecord", back_populates="evidence", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("idx_evidence_case_hash", "case_id", "file_hash"),
    )


class EvidenceRecord(Base):
    __tablename__ = "evidence_records"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    evidence_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("evidence.id", ondelete="CASCADE"), nullable=False, index=True
    )
    case_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source: Mapped[str] = mapped_column(String(256), nullable=False)
    source_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    timestamp: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    entity: Mapped[str] = mapped_column(String(256), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    target: Mapped[str] = mapped_column(String(256), nullable=False, index=True)
    target_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    relationship: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    metadata_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    source_row: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    source_record_id: Mapped[str | None] = mapped_column(String(256), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    evidence: Mapped[Evidence] = sa_relationship("Evidence", back_populates="records")
