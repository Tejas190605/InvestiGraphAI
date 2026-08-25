import uuid
from typing import Any
from sqlalchemy.orm import Session
from app.core.config import Settings
from app.services.graph import GraphService


def get_entity_neighbors(
    db: Session, settings: Settings, case_id: uuid.UUID, entity_ref: str, depth: int = 1, limit: int = 50
) -> dict[str, Any]:
    """Retrieve 1 to 3 hop graph neighborhood for an entity."""
    graph_service = GraphService(settings)
    return graph_service.get_entity_neighborhood(db, case_id, entity_ref, depth=depth, limit=limit)


def find_shortest_path(
    db: Session, settings: Settings, case_id: uuid.UUID, source_ref: str, target_ref: str, max_depth: int = 5
) -> dict[str, Any]:
    """Calculate shortest graph path connecting source_ref and target_ref."""
    graph_service = GraphService(settings)
    return graph_service.get_shortest_path(db, case_id, source_ref, target_ref, max_depth=max_depth)
