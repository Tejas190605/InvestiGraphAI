import datetime
import hashlib
import uuid
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.core.errors import ApplicationError
from app.models.findings import (
    FindingReview,
    FindingReviewAction,
    FindingSeverity,
    FindingSource,
    FindingStatus,
    FindingStatusHistory,
    FindingType,
    InvestigationFinding,
)


class FindingRepository:
    """Repository for managing InvestigationFinding persistence, review workflows, status transitions, and audit logs."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def generate_next_finding_id(self, case_id: uuid.UUID) -> str:
        """Generate human-readable sequential identifier for a case (e.g., FND-0001)."""
        count = (
            self.db.scalar(
                select(func.count(InvestigationFinding.id)).where(InvestigationFinding.case_id == case_id)
            )
            or 0
        )
        return f"FND-{(count + 1):04d}"

    def calculate_fingerprint(self, case_id: uuid.UUID, finding_type: str, primary_ref: str) -> str:
        """Compute deterministic SHA-256 fingerprint for finding deduplication."""
        raw = f"{case_id}:{finding_type}:{primary_ref}".lower().strip()
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def find_by_fingerprint(self, case_id: uuid.UUID, fingerprint: str) -> InvestigationFinding | None:
        """Retrieve existing active finding by fingerprint."""
        return self.db.scalars(
            select(InvestigationFinding).where(
                InvestigationFinding.case_id == case_id,
                InvestigationFinding.fingerprint == fingerprint,
                InvestigationFinding.status != FindingStatus.ARCHIVED.value,
            )
        ).first()

    def create(
        self,
        case_id: uuid.UUID,
        title: str,
        summary: str,
        finding_type: str,
        severity: str = FindingSeverity.INFO.value,
        confidence: float = 1.0,
        status: str = FindingStatus.PENDING_REVIEW.value,
        fingerprint: str | None = None,
        analytical_basis: dict[str, Any] | None = None,
        recommended_review: str | None = None,
        is_ai_generated: bool = False,
        created_by_id: uuid.UUID | None = None,
        sources: list[dict[str, Any]] | None = None,
    ) -> InvestigationFinding:
        """Create a new investigation finding record with associated source references."""
        finding_human_id = self.generate_next_finding_id(case_id)

        finding = InvestigationFinding(
            id=uuid.uuid4(),
            case_id=case_id,
            finding_id=finding_human_id,
            title=title,
            summary=summary,
            finding_type=finding_type,
            severity=severity,
            confidence=confidence,
            status=status,
            fingerprint=fingerprint,
            analytical_basis=analytical_basis or {},
            recommended_review=recommended_review,
            is_ai_generated=is_ai_generated,
            created_by_id=created_by_id,
            created_at=datetime.datetime.now(datetime.timezone.utc),
            updated_at=datetime.datetime.now(datetime.timezone.utc),
        )
        self.db.add(finding)
        self.db.flush()

        # Add source references
        if sources:
            for src in sources:
                source_record = FindingSource(
                    id=uuid.uuid4(),
                    finding_id=finding.id,
                    source_type=src.get("source_type", "EVIDENCE"),
                    reference_id=str(src.get("reference_id", "")),
                    source_metadata=src.get("source_metadata", {}),
                    created_at=datetime.datetime.now(datetime.timezone.utc),
                )
                self.db.add(source_record)

        # Log initial status history
        history = FindingStatusHistory(
            id=uuid.uuid4(),
            finding_id=finding.id,
            from_status="NONE",
            to_status=status,
            changed_by_id=created_by_id,
            reason="Initial finding generation",
            created_at=datetime.datetime.now(datetime.timezone.utc),
        )
        self.db.add(history)
        self.db.commit()
        self.db.refresh(finding)
        return finding

    def get_by_id(self, finding_identifier: str | uuid.UUID) -> InvestigationFinding | None:
        """Fetch finding by UUID or human-readable FND-XXXX identifier with relations loaded."""
        stmt = (
            select(InvestigationFinding)
            .options(
                joinedload(InvestigationFinding.sources),
                joinedload(InvestigationFinding.reviews),
                joinedload(InvestigationFinding.status_history),
            )
        )

        if isinstance(finding_identifier, uuid.UUID):
            stmt = stmt.where(InvestigationFinding.id == finding_identifier)
        else:
            try:
                parsed_uuid = uuid.UUID(finding_identifier)
                stmt = stmt.where(InvestigationFinding.id == parsed_uuid)
            except ValueError:
                stmt = stmt.where(InvestigationFinding.finding_id == finding_identifier)

        return self.db.scalars(stmt).first()

    def get_by_case(
        self,
        case_id: uuid.UUID,
        finding_type: str | None = None,
        severity: str | None = None,
        status: str | None = None,
        search: str | None = None,
        min_confidence: float | None = None,
        page: int = 1,
        limit: int = 50,
    ) -> tuple[list[InvestigationFinding], int]:
        """Fetch filtered, paginated findings for a case."""
        stmt = (
            select(InvestigationFinding)
            .options(joinedload(InvestigationFinding.sources))
            .where(InvestigationFinding.case_id == case_id)
        )

        if finding_type:
            stmt = stmt.where(InvestigationFinding.finding_type == finding_type)
        if severity:
            stmt = stmt.where(InvestigationFinding.severity == severity)
        if status:
            stmt = stmt.where(InvestigationFinding.status == status)
        elif status is None:
            # By default exclude archived unless specifically requested
            stmt = stmt.where(InvestigationFinding.status != FindingStatus.ARCHIVED.value)

        if min_confidence is not None:
            stmt = stmt.where(InvestigationFinding.confidence >= min_confidence)

        if search:
            search_pattern = f"%{search}%"
            stmt = stmt.where(
                or_(
                    InvestigationFinding.finding_id.ilike(search_pattern),
                    InvestigationFinding.title.ilike(search_pattern),
                    InvestigationFinding.summary.ilike(search_pattern),
                )
            )

        # Count total
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = self.db.scalar(count_stmt) or 0

        # Apply ordering & pagination
        stmt = stmt.order_by(InvestigationFinding.created_at.desc())
        offset = (page - 1) * limit
        stmt = stmt.offset(offset).limit(limit)

        findings = list(self.db.scalars(stmt).unique().all())
        return findings, total

    def get_case_finding_counts(self, case_id: uuid.UUID) -> dict[str, int]:
        """Retrieve aggregated finding status and severity counts for a case."""
        active_stmt = select(InvestigationFinding).where(
            InvestigationFinding.case_id == case_id,
            InvestigationFinding.status != FindingStatus.ARCHIVED.value,
        )
        active_findings = list(self.db.scalars(active_stmt).all())

        return {
            "total": len(active_findings),
            "total_pending": sum(1 for f in active_findings if f.status == FindingStatus.PENDING_REVIEW.value),
            "total_confirmed": sum(1 for f in active_findings if f.status == FindingStatus.CONFIRMED.value),
            "total_rejected": sum(1 for f in active_findings if f.status == FindingStatus.REJECTED.value),
            "total_high_severity": sum(1 for f in active_findings if f.severity == FindingSeverity.HIGH.value),
        }

    def update_finding(
        self,
        finding_id: uuid.UUID,
        title: str | None = None,
        summary: str | None = None,
        recommended_review: str | None = None,
        severity: str | None = None,
        user_id: uuid.UUID | None = None,
    ) -> InvestigationFinding:
        """Update finding content or severity."""
        finding = self.get_by_id(finding_id)
        if not finding:
            raise ApplicationError("FINDING_NOT_FOUND", f"Finding {finding_id} not found.", 404)

        if title is not None:
            finding.title = title
        if summary is not None:
            finding.summary = summary
        if recommended_review is not None:
            finding.recommended_review = recommended_review
        if severity is not None:
            finding.severity = severity

        finding.updated_at = datetime.datetime.now(datetime.timezone.utc)
        self.db.commit()
        self.db.refresh(finding)
        return finding

    def review_finding(
        self,
        finding_id: uuid.UUID,
        reviewer_id: uuid.UUID,
        action: str,
        notes: str | None = None,
    ) -> InvestigationFinding:
        """Execute a human review action (CONFIRM, REJECT, SUBMIT_FOR_REVIEW) and log audit history."""
        finding = self.get_by_id(finding_id)
        if not finding:
            raise ApplicationError("FINDING_NOT_FOUND", f"Finding {finding_id} not found.", 404)

        current_status = finding.status
        action_upper = action.upper()

        if action_upper == FindingReviewAction.CONFIRM.value:
            target_status = FindingStatus.CONFIRMED.value
        elif action_upper == FindingReviewAction.REJECT.value:
            target_status = FindingStatus.REJECTED.value
        elif action_upper == FindingReviewAction.SUBMIT_FOR_REVIEW.value:
            target_status = FindingStatus.PENDING_REVIEW.value
        else:
            raise ApplicationError(
                "INVALID_REVIEW_ACTION",
                f"Review action '{action}' is invalid. Must be CONFIRM, REJECT, or SUBMIT_FOR_REVIEW.",
                400,
            )

        # Update finding fields
        finding.status = target_status
        finding.reviewed_by_id = reviewer_id
        finding.reviewed_at = datetime.datetime.now(datetime.timezone.utc)
        finding.updated_at = datetime.datetime.now(datetime.timezone.utc)

        # Add FindingReview audit record
        review = FindingReview(
            id=uuid.uuid4(),
            finding_id=finding.id,
            reviewer_id=reviewer_id,
            action=action_upper,
            notes=notes,
            created_at=datetime.datetime.now(datetime.timezone.utc),
        )
        self.db.add(review)

        # Add FindingStatusHistory transition log
        history = FindingStatusHistory(
            id=uuid.uuid4(),
            finding_id=finding.id,
            from_status=current_status,
            to_status=target_status,
            changed_by_id=reviewer_id,
            reason=notes or f"Human review action: {action_upper}",
            created_at=datetime.datetime.now(datetime.timezone.utc),
        )
        self.db.add(history)
        self.db.commit()
        self.db.refresh(finding)
        return finding

    def archive_finding(
        self, finding_id: uuid.UUID, user_id: uuid.UUID | None = None, reason: str | None = None
    ) -> InvestigationFinding:
        """Soft-delete/archive a finding."""
        finding = self.get_by_id(finding_id)
        if not finding:
            raise ApplicationError("FINDING_NOT_FOUND", f"Finding {finding_id} not found.", 404)

        prev_status = finding.status
        finding.status = FindingStatus.ARCHIVED.value
        finding.updated_at = datetime.datetime.now(datetime.timezone.utc)

        history = FindingStatusHistory(
            id=uuid.uuid4(),
            finding_id=finding.id,
            from_status=prev_status,
            to_status=FindingStatus.ARCHIVED.value,
            changed_by_id=user_id,
            reason=reason or "Archived by user",
            created_at=datetime.datetime.now(datetime.timezone.utc),
        )
        self.db.add(history)
        self.db.commit()
        self.db.refresh(finding)
        return finding
