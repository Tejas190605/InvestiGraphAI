import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.config import Settings, get_settings
from app.core.errors import ApplicationError
from app.models.auth import RoleName, User
from app.models.case import CaseMember, CaseMemberRole
from app.models.findings import InvestigationFinding
from app.repositories.findings import FindingRepository
from app.schemas.findings import (
    FindingGenerateRequest,
    FindingListResponse,
    FindingResponse,
    FindingReviewRequest,
    FindingReviewSchema,
    FindingSourceSchema,
    FindingStatusHistorySchema,
    FindingSummaryResponse,
    FindingUpdateRequest,
)
from app.services.ai_finding_generator import AIFindingGenerator
from app.services.finding_engine import FindingEngine
from app.services.finding_validator import FindingValidator

router = APIRouter()


def _authorize_case_access(
    db: Session, case_id: uuid.UUID, user: User, allowed_roles: set[str] | None = None
) -> None:
    """Validate user case membership and authorization (IDOR and RBAC enforcement)."""
    user_roles = {r.name if hasattr(r, "name") else str(r) for r in getattr(user, "roles", [])}
    if RoleName.ADMIN.value in user_roles or "ADMIN" in user_roles:
        return

    membership = db.scalars(
        select(CaseMember).where(CaseMember.case_id == case_id, CaseMember.user_id == user.id)
    ).first()
    if not membership:
        raise ApplicationError(
            code="FORBIDDEN",
            message="You do not have access to this case.",
            status_code=status.HTTP_403_FORBIDDEN,
        )

    if allowed_roles and membership.role not in allowed_roles:
        raise ApplicationError(
            code="FORBIDDEN",
            message="Operation not allowed for your case role.",
            status_code=status.HTTP_403_FORBIDDEN,
        )


def _serialize_finding(finding: InvestigationFinding) -> FindingResponse:
    """Convert SQLAlchemy model to response schema with nested relationships."""
    sources = [
        FindingSourceSchema(
            id=s.id,
            source_type=s.source_type,
            reference_id=s.reference_id,
            source_metadata=s.source_metadata,
            created_at=s.created_at,
        )
        for s in (finding.sources or [])
    ]
    reviews = [
        FindingReviewSchema(
            id=rev.id,
            reviewer_id=rev.reviewer_id,
            reviewer_username=rev.reviewer.username if getattr(rev, "reviewer", None) else None,
            action=rev.action,
            notes=rev.notes,
            created_at=rev.created_at,
        )
        for rev in (finding.reviews or [])
    ]
    history = [
        FindingStatusHistorySchema(
            id=h.id,
            from_status=h.from_status,
            to_status=h.to_status,
            changed_by_id=h.changed_by_id,
            changed_by_username=h.changed_by.username if getattr(h, "changed_by", None) else None,
            reason=h.reason,
            created_at=h.created_at,
        )
        for h in (finding.status_history or [])
    ]

    return FindingResponse(
        id=finding.id,
        case_id=finding.case_id,
        finding_id=finding.finding_id,
        title=finding.title,
        summary=finding.summary,
        finding_type=finding.finding_type,
        severity=finding.severity,
        confidence=finding.confidence,
        status=finding.status,
        fingerprint=finding.fingerprint,
        analytical_basis=finding.analytical_basis,
        recommended_review=finding.recommended_review,
        is_ai_generated=finding.is_ai_generated,
        created_by_id=finding.created_by_id,
        reviewed_by_id=finding.reviewed_by_id,
        reviewed_at=finding.reviewed_at,
        created_at=finding.created_at,
        updated_at=finding.updated_at,
        sources=sources,
        reviews=reviews,
        status_history=history,
    )


@router.post(
    "/cases/{case_id}/findings/generate",
    response_model=FindingListResponse,
    status_code=status.HTTP_201_CREATED,
)
def generate_case_findings(
    case_id: uuid.UUID,
    request: FindingGenerateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> FindingListResponse:
    """Generate evidence-grounded findings deterministically and via AI drafts."""
    _authorize_case_access(
        db,
        case_id,
        current_user,
        allowed_roles={CaseMemberRole.LEAD.value, CaseMemberRole.INVESTIGATOR.value},
    )

    engine = FindingEngine(settings)
    deterministic_findings = engine.generate_case_findings(
        db=db, case_id=case_id, user=current_user, max_findings=request.max_findings
    )

    if request.include_ai_drafts:
        ai_generator = AIFindingGenerator(settings)
        ai_generator.generate_ai_draft_findings(db=db, case_id=case_id, user=current_user)

    repo = FindingRepository(db)
    findings, total = repo.get_by_case(case_id, limit=request.max_findings)
    counts = repo.get_case_finding_counts(case_id)

    summaries = [
        FindingSummaryResponse(
            id=f.id,
            case_id=f.case_id,
            finding_id=f.finding_id,
            title=f.title,
            summary=f.summary,
            finding_type=f.finding_type,
            severity=f.severity,
            confidence=f.confidence,
            status=f.status,
            is_ai_generated=f.is_ai_generated,
            created_at=f.created_at,
            source_count=len(f.sources or []),
        )
        for f in findings
    ]

    return FindingListResponse(
        findings=summaries,
        total=total,
        total_pending=counts["total_pending"],
        total_confirmed=counts["total_confirmed"],
        total_rejected=counts["total_rejected"],
        total_high_severity=counts["total_high_severity"],
    )


@router.get("/cases/{case_id}/findings", response_model=FindingListResponse)
def list_findings(
    case_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    finding_type: str | None = Query(default=None),
    severity: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None),
    min_confidence: float | None = Query(default=None, ge=0.0, le=1.0),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=50, ge=1, le=200),
) -> FindingListResponse:
    """List findings for a case with filtering and search."""
    _authorize_case_access(db, case_id, current_user)

    repo = FindingRepository(db)
    findings, total = repo.get_by_case(
        case_id=case_id,
        finding_type=finding_type,
        severity=severity,
        status=status_filter,
        search=search,
        min_confidence=min_confidence,
        page=page,
        limit=limit,
    )
    counts = repo.get_case_finding_counts(case_id)

    summaries = [
        FindingSummaryResponse(
            id=f.id,
            case_id=f.case_id,
            finding_id=f.finding_id,
            title=f.title,
            summary=f.summary,
            finding_type=f.finding_type,
            severity=f.severity,
            confidence=f.confidence,
            status=f.status,
            is_ai_generated=f.is_ai_generated,
            created_at=f.created_at,
            source_count=len(f.sources or []),
        )
        for f in findings
    ]

    return FindingListResponse(
        findings=summaries,
        total=total,
        total_pending=counts["total_pending"],
        total_confirmed=counts["total_confirmed"],
        total_rejected=counts["total_rejected"],
        total_high_severity=counts["total_high_severity"],
    )


@router.get("/cases/{case_id}/findings/{finding_id}", response_model=FindingResponse)
def get_finding_detail(
    case_id: uuid.UUID,
    finding_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> FindingResponse:
    """Retrieve detailed finding information, sources, review logs, and audit history."""
    _authorize_case_access(db, case_id, current_user)

    repo = FindingRepository(db)
    finding = repo.get_by_id(finding_id)

    if not finding or finding.case_id != case_id:
        raise ApplicationError(
            code="FINDING_NOT_FOUND",
            message=f"Finding '{finding_id}' not found in case {case_id}.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    return _serialize_finding(finding)


@router.patch("/cases/{case_id}/findings/{finding_id}", response_model=FindingResponse)
def update_finding(
    case_id: uuid.UUID,
    finding_id: str,
    request: FindingUpdateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> FindingResponse:
    """Update title, summary, recommendations, or severity of a finding."""
    _authorize_case_access(
        db,
        case_id,
        current_user,
        allowed_roles={CaseMemberRole.LEAD.value, CaseMemberRole.INVESTIGATOR.value},
    )

    repo = FindingRepository(db)
    finding = repo.get_by_id(finding_id)

    if not finding or finding.case_id != case_id:
        raise ApplicationError(
            code="FINDING_NOT_FOUND",
            message=f"Finding '{finding_id}' not found in case {case_id}.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    validator = FindingValidator(db)
    new_title = request.title if request.title is not None else finding.title
    new_summary = request.summary if request.summary is not None else finding.summary
    new_rec = request.recommended_review if request.recommended_review is not None else finding.recommended_review
    new_sev = request.severity if request.severity is not None else finding.severity

    validator.validate_finding_data(
        case_id=case_id,
        finding_type=finding.finding_type,
        severity=new_sev,
        confidence=finding.confidence,
        title=new_title,
        summary=new_summary,
        recommended_review=new_rec,
    )

    updated = repo.update_finding(
        finding_id=finding.id,
        title=request.title,
        summary=request.summary,
        recommended_review=request.recommended_review,
        severity=request.severity,
        user_id=current_user.id,
    )

    return _serialize_finding(updated)


@router.post("/cases/{case_id}/findings/{finding_id}/review", response_model=FindingResponse)
def review_finding(
    case_id: uuid.UUID,
    finding_id: str,
    request: FindingReviewRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> FindingResponse:
    """Submit human review action (CONFIRM, REJECT, SUBMIT_FOR_REVIEW) for a finding."""
    _authorize_case_access(
        db,
        case_id,
        current_user,
        allowed_roles={CaseMemberRole.LEAD.value, CaseMemberRole.INVESTIGATOR.value},
    )

    repo = FindingRepository(db)
    finding = repo.get_by_id(finding_id)

    if not finding or finding.case_id != case_id:
        raise ApplicationError(
            code="FINDING_NOT_FOUND",
            message=f"Finding '{finding_id}' not found in case {case_id}.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    updated = repo.review_finding(
        finding_id=finding.id,
        reviewer_id=current_user.id,
        action=request.action,
        notes=request.notes,
    )

    return _serialize_finding(updated)


@router.delete("/cases/{case_id}/findings/{finding_id}", response_model=FindingResponse)
def archive_finding(
    case_id: uuid.UUID,
    finding_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> FindingResponse:
    """Soft-delete/archive a finding."""
    _authorize_case_access(
        db,
        case_id,
        current_user,
        allowed_roles={CaseMemberRole.LEAD.value, CaseMemberRole.INVESTIGATOR.value},
    )

    repo = FindingRepository(db)
    finding = repo.get_by_id(finding_id)

    if not finding or finding.case_id != case_id:
        raise ApplicationError(
            code="FINDING_NOT_FOUND",
            message=f"Finding '{finding_id}' not found in case {case_id}.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    archived = repo.archive_finding(
        finding_id=finding.id, user_id=current_user.id, reason="Archived via API"
    )

    return _serialize_finding(archived)
