import uuid
from typing import Any
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.case import Case
from app.models.entity import CanonicalEntity
from app.repositories.evidence import EvidenceRepository


def get_case_overview(db: Session, case_id: uuid.UUID) -> dict[str, Any]:
    """Retrieve case metadata, member count, evidence count, and entity count."""
    case = db.scalars(select(Case).where(Case.id == case_id)).first()
    if not case:
        return {"error": f"Case {case_id} not found"}

    evd_repo = EvidenceRepository(db)
    evidence_list = evd_repo.get_by_case(db, case_id)
    entities = list(db.scalars(select(CanonicalEntity).where(CanonicalEntity.case_id == case_id)).all())

    return {
        "case_id": str(case.id),
        "case_number": case.case_id,
        "name": case.name,
        "description": case.description,
        "status": case.status,
        "priority": case.priority,
        "total_evidence_files": len(evidence_list),
        "total_entities": len(entities),
        "created_at": case.created_at.isoformat() if case.created_at else None,
    }
