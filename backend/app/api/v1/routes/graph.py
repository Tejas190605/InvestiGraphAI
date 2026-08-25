import uuid
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.models.auth import User
from app.schemas.graph import (
    GraphProjectionResponse,
    GraphResponse,
    GraphStatsResponse,
    PathResponse,
)
from app.services.graph import GraphService

router = APIRouter(prefix="/cases/{case_id}", tags=["graph"])


def get_graph_service() -> GraphService:
    settings = get_settings()
    return GraphService(settings)


@router.post(
    "/graph/project",
    response_model=GraphProjectionResponse,
    status_code=status.HTTP_200_OK,
    summary="Project PostgreSQL case entities and evidence records into Neo4j graph",
)
def project_case_graph(
    case_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: GraphService = Depends(get_graph_service),
):
    """Trigger idempotent graph projection from PostgreSQL to Neo4j."""
    return service.project_graph(db, case_id, current_user)


@router.get(
    "/graph",
    response_model=GraphResponse,
    status_code=status.HTTP_200_OK,
    summary="Fetch case-scoped investigation graph nodes and edges",
)
def get_case_graph(
    case_id: uuid.UUID,
    limit: int = Query(default=200, ge=1, le=1000, description="Max nodes to return"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: GraphService = Depends(get_graph_service),
):
    """Retrieve graph nodes and edges for the specified case."""
    return service.get_case_graph(db, case_id, current_user, limit=limit)


@router.get(
    "/graph/entities/{entity_id}",
    response_model=GraphResponse,
    status_code=status.HTTP_200_OK,
    summary="Fetch entity node and its direct relationships in graph",
)
def get_entity_node(
    case_id: uuid.UUID,
    entity_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: GraphService = Depends(get_graph_service),
):
    """Retrieve node details and direct edges for a specific entity."""
    return service.get_entity_node(db, case_id, entity_id, current_user)


@router.get(
    "/graph/neighborhood/{entity_id}",
    response_model=GraphResponse,
    status_code=status.HTTP_200_OK,
    summary="Fetch neighborhood graph around an entity up to depth 3",
)
def get_neighborhood(
    case_id: uuid.UUID,
    entity_id: str,
    depth: int = Query(default=1, ge=1, le=3, description="Traversal depth limit (1 to 3)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: GraphService = Depends(get_graph_service),
):
    """Retrieve neighborhood graph around target entity bounded by depth."""
    return service.get_neighborhood(db, case_id, entity_id, current_user, depth=depth)


@router.get(
    "/graph/path",
    response_model=PathResponse,
    status_code=status.HTTP_200_OK,
    summary="Find shortest investigation path between two entities",
)
def find_shortest_path(
    case_id: uuid.UUID,
    source_entity_id: str = Query(..., description="Source entity ID (e.g. ENT-0001)"),
    target_entity_id: str = Query(..., description="Target entity ID (e.g. ENT-0002)"),
    max_depth: int = Query(default=5, ge=1, le=5, description="Maximum path length limit (1 to 5)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: GraphService = Depends(get_graph_service),
):
    """Find shortest path connecting source and target entity."""
    return service.find_shortest_path(
        db, case_id, source_entity_id, target_entity_id, current_user, max_depth=max_depth
    )


@router.get(
    "/graph/stats",
    response_model=GraphStatsResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve Neo4j graph statistics for a case",
)
def get_graph_stats(
    case_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: GraphService = Depends(get_graph_service),
):
    """Retrieve node, relationship, and type statistics for case graph."""
    return service.get_graph_stats(db, case_id, current_user)
