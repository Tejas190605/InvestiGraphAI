import uuid
from typing import Any
from sqlalchemy.orm import Session

from app.repositories.findings import FindingRepository


def search_findings(
    db: Session,
    case_id: uuid.UUID,
    search: str | None = None,
    finding_type: str | None = None,
    status: str | None = None,
    severity: str | None = None,
) -> dict[str, Any]:
    """Search and retrieve case findings for AI assistant context."""
    repo = FindingRepository(db)
    findings, total = repo.get_by_case(
        case_id=case_id,
        finding_type=finding_type,
        severity=severity,
        status=status,
        search=search,
        limit=20,
    )
    return {
        "total": total,
        "findings": [
            {
                "finding_id": f.finding_id,
                "title": f.title,
                "summary": f.summary,
                "finding_type": f.finding_type,
                "severity": f.severity,
                "confidence": f.confidence,
                "status": f.status,
                "recommended_review": f.recommended_review,
                "sources_count": len(f.sources or []),
            }
            for f in findings
        ],
    }


def get_finding_detail(db: Session, case_id: uuid.UUID, finding_id: str) -> dict[str, Any]:
    """Retrieve detailed information and supporting sources for a specific finding."""
    repo = FindingRepository(db)
    finding = repo.get_by_id(finding_id)
    if not finding or finding.case_id != case_id:
        return {"error": f"Finding '{finding_id}' not found in case {case_id}."}

    return {
        "finding_id": finding.finding_id,
        "title": finding.title,
        "summary": finding.summary,
        "finding_type": finding.finding_type,
        "severity": finding.severity,
        "confidence": finding.confidence,
        "status": finding.status,
        "analytical_basis": finding.analytical_basis,
        "recommended_review": finding.recommended_review,
        "is_ai_generated": finding.is_ai_generated,
        "created_at": finding.created_at.isoformat() if finding.created_at else "",
        "sources": [
            {
                "source_type": s.source_type,
                "reference_id": s.reference_id,
                "metadata": s.source_metadata,
            }
            for s in (finding.sources or [])
        ],
        "reviews": [
            {
                "reviewer_id": str(r.reviewer_id),
                "action": r.action,
                "notes": r.notes,
                "created_at": r.created_at.isoformat() if r.created_at else "",
            }
            for r in (finding.reviews or [])
        ],
    }


def get_confirmed_findings(db: Session, case_id: uuid.UUID) -> dict[str, Any]:
    """Retrieve human-confirmed investigation findings for a case."""
    return search_findings(db, case_id, status="CONFIRMED")


def get_pending_findings(db: Session, case_id: uuid.UUID) -> dict[str, Any]:
    """Retrieve findings pending investigator review for a case."""
    return search_findings(db, case_id, status="PENDING_REVIEW")
