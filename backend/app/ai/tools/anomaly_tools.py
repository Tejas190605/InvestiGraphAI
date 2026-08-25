import uuid
from typing import Any
from sqlalchemy.orm import Session
from app.core.config import Settings
from app.models.auth import User
from app.services.anomaly_detection import AnomalyDetectionService


def get_anomaly_summary(
    db: Session, settings: Settings, case_id: uuid.UUID, user: User
) -> dict[str, Any]:
    """Retrieve Phase 8 ML Anomaly Detection summary and top priority leads."""
    service = AnomalyDetectionService(settings)
    summary = service.get_case_summary(db, case_id, user)
    return summary.model_dump()


def get_anomaly_detail(
    db: Session, settings: Settings, case_id: uuid.UUID, entity_ref: str, user: User
) -> dict[str, Any]:
    """Retrieve Phase 8 ML Anomaly Detection profile, feature deviations, and risk indicators for entity."""
    service = AnomalyDetectionService(settings)
    from sqlalchemy import select
    from app.models.entity import CanonicalEntity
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

    if not ent:
        return {"error": f"Entity '{entity_ref}' not found"}

    detail = service.get_entity_anomaly_detail(db, case_id, ent.id, user)
    return detail.model_dump()
