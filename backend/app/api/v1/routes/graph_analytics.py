from typing import Any
import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db, get_settings
from app.core.config import Settings
from app.schemas.graph_analytics import (
    AnalyticsOverviewResponse,
    CommunityItem,
    DegreeCentralityItem,
    EntityAnalyticsDetailResponse,
    EntityMetricItem,
    TimelineAnalyticsResponse,
    TransactionPatternsResponse,
)
from app.services.graph_analytics import GraphAnalyticsService

router = APIRouter()


def get_analytics_service(settings: Settings = Depends(get_settings)) -> GraphAnalyticsService:
    return GraphAnalyticsService(settings)


@router.get(
    "/cases/{case_id}/analytics/overview",
    response_model=AnalyticsOverviewResponse,
    summary="Get case graph analytics overview dashboard metrics",
)
def get_analytics_overview(
    case_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: Any = Depends(get_current_user),
    service: GraphAnalyticsService = Depends(get_analytics_service),
) -> AnalyticsOverviewResponse:
    return service.get_analytics_overview(db, case_id, current_user)


@router.get(
    "/cases/{case_id}/analytics/pagerank",
    response_model=list[EntityMetricItem],
    summary="Get PageRank structural importance scores for case entities",
)
def get_pagerank(
    case_id: uuid.UUID,
    top_n: int = Query(default=10, ge=1, le=100),
    min_score: float = Query(default=0.0, ge=0.0),
    entity_type: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: Any = Depends(get_current_user),
    service: GraphAnalyticsService = Depends(get_analytics_service),
) -> list[EntityMetricItem]:
    return service.get_pagerank(
        db, case_id, current_user, top_n=top_n, min_score=min_score, entity_type=entity_type
    )


@router.get(
    "/cases/{case_id}/analytics/centrality",
    response_model=dict[str, Any],
    summary="Get degree and betweenness centrality metrics for case entities",
)
def get_centrality(
    case_id: uuid.UUID,
    top_n: int = Query(default=10, ge=1, le=100),
    entity_type: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: Any = Depends(get_current_user),
    service: GraphAnalyticsService = Depends(get_analytics_service),
) -> dict[str, Any]:
    degree_items = service.get_degree_centrality(
        db, case_id, current_user, top_n=top_n, entity_type=entity_type
    )
    betweenness_items = service.get_betweenness_centrality(
        db, case_id, current_user, top_n=top_n, entity_type=entity_type
    )
    return {
        "degree_centrality": degree_items,
        "betweenness_centrality": betweenness_items,
    }


@router.get(
    "/cases/{case_id}/analytics/communities",
    response_model=list[CommunityItem],
    summary="Get detected community clusters within the case graph",
)
def get_communities(
    case_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: Any = Depends(get_current_user),
    service: GraphAnalyticsService = Depends(get_analytics_service),
) -> list[CommunityItem]:
    return service.get_communities(db, case_id, current_user)


@router.get(
    "/cases/{case_id}/analytics/transactions",
    response_model=TransactionPatternsResponse,
    summary="Get transaction pattern analysis (high value, repeated, rapid chains, fan-in, fan-out)",
)
def get_transaction_patterns(
    case_id: uuid.UUID,
    high_value_threshold: float = Query(default=10000.0, ge=0.0),
    chain_window_hours: float = Query(default=24.0, ge=1.0, le=168.0),
    db: Session = Depends(get_db),
    current_user: Any = Depends(get_current_user),
    service: GraphAnalyticsService = Depends(get_analytics_service),
) -> TransactionPatternsResponse:
    return service.get_transaction_patterns(
        db,
        case_id,
        current_user,
        high_value_threshold=high_value_threshold,
        chain_window_hours=chain_window_hours,
    )


@router.get(
    "/cases/{case_id}/analytics/timeline",
    response_model=TimelineAnalyticsResponse,
    summary="Get temporal relationship activity timeline suitable for Recharts",
)
def get_timeline_analytics(
    case_id: uuid.UUID,
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: Any = Depends(get_current_user),
    service: GraphAnalyticsService = Depends(get_analytics_service),
) -> TimelineAnalyticsResponse:
    return service.get_timeline_analytics(
        db, case_id, current_user, start_date=start_date, end_date=end_date
    )


@router.get(
    "/cases/{case_id}/analytics/entities/{entity_id}",
    response_model=EntityAnalyticsDetailResponse,
    summary="Get complete analytics metrics profile for a specific entity",
)
def get_entity_analytics_detail(
    case_id: uuid.UUID,
    entity_id: str,
    db: Session = Depends(get_db),
    current_user: Any = Depends(get_current_user),
    service: GraphAnalyticsService = Depends(get_analytics_service),
) -> EntityAnalyticsDetailResponse:
    return service.get_entity_analytics_detail(db, case_id, entity_id, current_user)
