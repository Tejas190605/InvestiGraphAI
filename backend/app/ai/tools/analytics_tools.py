import uuid
from typing import Any
from sqlalchemy.orm import Session
from app.core.config import Settings
from app.models.auth import User
from app.services.graph_analytics import GraphAnalyticsService


def get_entity_analytics(
    db: Session, settings: Settings, case_id: uuid.UUID, user: User, top_n: int = 10
) -> dict[str, Any]:
    """Retrieve Phase 7 Graph Analytics overview including top PageRank, Centrality, and Communities."""
    service = GraphAnalyticsService(settings)
    return service.get_analytics_overview(db, case_id, user)


def get_transaction_patterns(
    db: Session, settings: Settings, case_id: uuid.UUID, user: User
) -> dict[str, Any]:
    """Retrieve Phase 7 detected transaction patterns (high-value, rapid bursts 24h, fan-in, fan-out)."""
    service = GraphAnalyticsService(settings)
    return service.get_transaction_patterns(db, case_id, user)


def get_timeline(
    db: Session, settings: Settings, case_id: uuid.UUID, user: User
) -> dict[str, Any]:
    """Retrieve Phase 7 aggregated activity timeline."""
    service = GraphAnalyticsService(settings)
    return service.get_timeline_analytics(db, case_id, user)
