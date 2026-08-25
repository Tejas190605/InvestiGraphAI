import uuid
from typing import Any
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.entity import CanonicalEntity


def search_entities(
    db: Session, case_id: uuid.UUID, query: str | None = None, entity_type: str | None = None, limit: int = 20
) -> list[dict[str, Any]]:
    """Search canonical entities by name, query, or type within the active case."""
    stmt = select(CanonicalEntity).where(CanonicalEntity.case_id == case_id)
    if entity_type:
        stmt = stmt.where(CanonicalEntity.entity_type == entity_type)

    entities = list(db.scalars(stmt).all())

    results = []
    for ent in entities:
        if query:
            q_lower = query.lower()
            name_match = q_lower in ent.canonical_name.lower()
            id_match = q_lower in ent.entity_id.lower()
            ident_match = any(q_lower in ident.raw_value.lower() for ident in ent.identifiers)
            if not (name_match or id_match or ident_match):
                continue

        results.append({
            "entity_id": ent.entity_id,
            "id": str(ent.id),
            "canonical_name": ent.canonical_name,
            "entity_type": ent.entity_type,
            "confidence": ent.confidence,
            "identifiers": [
                {"type": ident.identifier_type, "value": ident.raw_value}
                for ident in ent.identifiers
            ],
            "aliases": [alias.alias_name for alias in ent.aliases],
        })
        if len(results) >= limit:
            break

    return results


def get_entity_detail(db: Session, case_id: uuid.UUID, entity_ref: str) -> dict[str, Any]:
    """Get full entity profile by entity_id (e.g. ENT-0001) or UUID."""
    ent = None
    try:
        u_id = uuid.UUID(entity_ref)
        ent = db.scalars(select(CanonicalEntity).where(CanonicalEntity.id == u_id)).first()
    except ValueError:
        ent = db.scalars(
            select(CanonicalEntity).where(
                CanonicalEntity.case_id == case_id, CanonicalEntity.entity_id == entity_ref
            )
        ).first()

    if not ent or ent.case_id != case_id:
        return {"error": f"Entity '{entity_ref}' not found in case {case_id}"}

    return {
        "id": str(ent.id),
        "entity_id": ent.entity_id,
        "case_id": str(ent.case_id),
        "canonical_name": ent.canonical_name,
        "entity_type": ent.entity_type,
        "confidence": ent.confidence,
        "identifiers": [
            {"type": ident.identifier_type, "value": ident.raw_value, "normalized": ident.normalized_value}
            for ident in ent.identifiers
        ],
        "aliases": [alias.alias_name for alias in ent.aliases],
        "created_at": ent.created_at.isoformat() if ent.created_at else None,
    }
