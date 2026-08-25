from datetime import datetime, timezone
from enum import Enum
import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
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
    from app.models.evidence import Evidence, EvidenceRecord


class EntityStatus(str, Enum):
    UNRESOLVED = "UNRESOLVED"
    CANDIDATE = "CANDIDATE"
    RESOLVED = "RESOLVED"
    CONFIRMED = "CONFIRMED"


class CandidateStatus(str, Enum):
    CANDIDATE = "CANDIDATE"
    CONFIRMED = "CONFIRMED"
    REJECTED = "REJECTED"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"


class MatchType(str, Enum):
    EXACT = "EXACT"
    NORMALIZED_EXACT = "NORMALIZED_EXACT"
    FUZZY = "FUZZY"
    CROSS_EVIDENCE = "CROSS_EVIDENCE"
    MANUAL = "MANUAL"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class CanonicalEntity(Base):
    __tablename__ = "entities"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    case_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True
    )
    entity_id: Mapped[str] = mapped_column(
        String(32), unique=True, nullable=False, index=True
    )
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    canonical_name: Mapped[str] = mapped_column(String(256), nullable=False, index=True)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=EntityStatus.UNRESOLVED.value, index=True
    )
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    metadata_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    case: Mapped["Case"] = sa_relationship("Case", backref="canonical_entities")
    identifiers: Mapped[list["EntityIdentifier"]] = sa_relationship(
        "EntityIdentifier", back_populates="entity", cascade="all, delete-orphan"
    )
    aliases: Mapped[list["EntityAlias"]] = sa_relationship(
        "EntityAlias", back_populates="entity", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("idx_entity_case_type", "case_id", "entity_type"),
        Index("idx_entity_case_status", "case_id", "status"),
    )


class EntityIdentifier(Base):
    __tablename__ = "entity_identifiers"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    entity_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("entities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    case_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True
    )
    identifier_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    normalized_value: Mapped[str] = mapped_column(String(512), nullable=False, index=True)
    original_value: Mapped[str] = mapped_column(String(512), nullable=False)
    source_evidence_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("evidence.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_record_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("evidence_records.id", ondelete="CASCADE"), nullable=False, index=True
    )
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    entity: Mapped[CanonicalEntity] = sa_relationship("CanonicalEntity", back_populates="identifiers")
    source_evidence: Mapped["Evidence"] = sa_relationship("Evidence")
    source_record: Mapped["EvidenceRecord"] = sa_relationship("EvidenceRecord")

    __table_args__ = (
        Index("idx_identifier_case_type_norm", "case_id", "identifier_type", "normalized_value"),
    )


class EntityAlias(Base):
    __tablename__ = "entity_aliases"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    entity_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("entities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    case_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True
    )
    alias_name: Mapped[str] = mapped_column(String(256), nullable=False, index=True)
    source_evidence_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("evidence.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_record_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("evidence_records.id", ondelete="CASCADE"), nullable=False, index=True
    )
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    entity: Mapped[CanonicalEntity] = sa_relationship("CanonicalEntity", back_populates="aliases")
    source_evidence: Mapped["Evidence"] = sa_relationship("Evidence")
    source_record: Mapped["EvidenceRecord"] = sa_relationship("EvidenceRecord")


class EntityCandidate(Base):
    __tablename__ = "entity_candidates"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    case_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_entity_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("entities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    target_entity_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("entities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    match_type: Mapped[str] = mapped_column(
        String(64), nullable=False, default=MatchType.EXACT.value, index=True
    )
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=CandidateStatus.CANDIDATE.value, index=True
    )
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, index=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reviewed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True
    )

    source_entity: Mapped[CanonicalEntity] = sa_relationship(
        "CanonicalEntity", foreign_keys=[source_entity_id]
    )
    target_entity: Mapped[CanonicalEntity] = sa_relationship(
        "CanonicalEntity", foreign_keys=[target_entity_id]
    )
    reviewer: Mapped["User | None"] = sa_relationship("User")

    __table_args__ = (
        Index("idx_candidate_case_entities", "case_id", "source_entity_id", "target_entity_id"),
        Index("idx_candidate_case_status", "case_id", "status"),
    )
