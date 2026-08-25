import uuid
from typing import Any
from sqlalchemy import select, or_
from sqlalchemy.orm import Session
from app.models.evidence import EvidenceRecord


def get_entity_evidence(
    db: Session, case_id: uuid.UUID, entity_ref: str, limit: int = 50
) -> list[dict[str, Any]]:
    """Retrieve normalized evidence records associated with an entity name or identifier."""
    stmt = (
        select(EvidenceRecord)
        .where(
            EvidenceRecord.case_id == case_id,
            or_(
                EvidenceRecord.entity.ilike(f"%{entity_ref}%"),
                EvidenceRecord.target.ilike(f"%{entity_ref}%"),
            ),
        )
        .limit(limit)
    )
    records = list(db.scalars(stmt).all())

    results = []
    for rec in records:
        results.append({
            "record_id": str(rec.id),
            "evidence_id": str(rec.evidence_id),
            "source": rec.source,
            "source_type": rec.source_type,
            "entity": rec.entity,
            "target": rec.target,
            "relationship": rec.relationship,
            "timestamp": rec.timestamp.isoformat() if rec.timestamp else None,
            "metadata": rec.metadata_json or {},
        })
    return results


def search_case_evidence(
    db: Session, case_id: uuid.UUID, query: str | None = None, limit: int = 50
) -> list[dict[str, Any]]:
    """Search evidence records in active case matching text query."""
    stmt = select(EvidenceRecord).where(EvidenceRecord.case_id == case_id).limit(limit * 2)
    records = list(db.scalars(stmt).all())

    results = []
    for rec in records:
        if query:
            q_lower = query.lower()
            in_entity = q_lower in rec.entity.lower()
            in_target = rec.target and q_lower in rec.target.lower()
            in_rel = rec.relationship and q_lower in rec.relationship.lower()
            in_source = rec.source and q_lower in rec.source.lower()
            if not (in_entity or in_target or in_rel or in_source):
                continue

        results.append({
            "record_id": str(rec.id),
            "evidence_id": str(rec.evidence_id),
            "source": rec.source,
            "source_type": rec.source_type,
            "entity": rec.entity,
            "target": rec.target,
            "relationship": rec.relationship,
            "timestamp": rec.timestamp.isoformat() if rec.timestamp else None,
        })
        if len(results) >= limit:
            break

    return results
