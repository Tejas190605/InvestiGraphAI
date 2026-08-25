from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.auth import User
from app.schemas.entity import (
    CandidateListResponse,
    CandidateReviewRequest,
    EntityCandidateResponse,
    EntityListResponse,
    EntityMergeRequest,
    EntityResponse,
    ResolutionStatsResponse,
    RunResolutionResponse,
)
from app.services.entity_resolution import EntityResolutionService

router = APIRouter()


@router.post(
    "/cases/{case_id}/entity-resolution/run",
    response_model=RunResolutionResponse,
    status_code=status.HTTP_200_OK,
)
def run_entity_resolution(
    case_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> RunResolutionResponse:
    res = EntityResolutionService(session).run_resolution(current_user, case_id)
    return RunResolutionResponse(**res)


@router.get("/cases/{case_id}/entities", response_model=EntityListResponse)
def list_case_entities(
    case_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
    entity_type: Annotated[str | None, Query(description="Filter by entity type")] = None,
    status_filter: Annotated[str | None, Query(alias="status", description="Filter by status")] = None,
    search: Annotated[str | None, Query(description="Search entity ID or canonical name")] = None,
    min_confidence: Annotated[float | None, Query(ge=0.0, le=1.0, description="Minimum confidence score")] = None,
    page: Annotated[int, Query(ge=1, description="Page number")] = 1,
    page_size: Annotated[int, Query(ge=1, le=100, description="Items per page")] = 20,
) -> EntityListResponse:
    res = EntityResolutionService(session).list_entities(
        current_user,
        case_id,
        entity_type=entity_type,
        status=status_filter,
        search=search,
        min_confidence=min_confidence,
        page=page,
        page_size=page_size,
    )
    return EntityListResponse(**res)


@router.get("/cases/{case_id}/entities/stats", response_model=ResolutionStatsResponse)
def get_resolution_stats(
    case_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> ResolutionStatsResponse:
    stats = EntityResolutionService(session).get_stats(current_user, case_id)
    return ResolutionStatsResponse(**stats)


@router.get("/cases/{case_id}/entities/{entity_id}", response_model=EntityResponse)
def get_entity_detail(
    case_id: str,
    entity_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> EntityResponse:
    res = EntityResolutionService(session).get_entity(current_user, case_id, entity_id)
    return EntityResponse(**res)


@router.get("/cases/{case_id}/entity-candidates", response_model=CandidateListResponse)
def list_entity_candidates(
    case_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
    status_filter: Annotated[str | None, Query(alias="status", description="Filter by candidate status")] = None,
    page: Annotated[int, Query(ge=1, description="Page number")] = 1,
    page_size: Annotated[int, Query(ge=1, le=100, description="Items per page")] = 20,
) -> CandidateListResponse:
    res = EntityResolutionService(session).list_candidates(
        current_user,
        case_id,
        status=status_filter,
        page=page,
        page_size=page_size,
    )
    return CandidateListResponse(**res)


@router.get("/entity-candidates/{candidate_id}", response_model=EntityCandidateResponse)
def get_candidate_detail(
    candidate_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> EntityCandidateResponse:
    res = EntityResolutionService(session).get_candidate(current_user, candidate_id)
    return EntityCandidateResponse(**res)


@router.patch("/entity-candidates/{candidate_id}", response_model=EntityCandidateResponse)
def review_entity_candidate(
    candidate_id: str,
    payload: CandidateReviewRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> EntityCandidateResponse:
    res = EntityResolutionService(session).review_candidate(
        current_user, candidate_id, payload.status
    )
    return EntityCandidateResponse(**res)


@router.post("/cases/{case_id}/entities/{entity_id}/merge", response_model=EntityResponse)
def merge_entities(
    case_id: str,
    entity_id: str,
    payload: EntityMergeRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> EntityResponse:
    res = EntityResolutionService(session).merge_entities(
        current_user, case_id, entity_id, str(payload.secondary_entity_id)
    )
    return EntityResponse(**res)
