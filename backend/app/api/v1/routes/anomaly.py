import uuid
from typing import Any

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session as SQLAlchemySession

from app.api.deps import get_current_user, get_db
from app.core.config import Settings, get_settings
from app.core.errors import ApplicationError
from app.models.case import CaseMember, CaseMemberRole
from app.schemas.anomaly import (
    AnomalyScoreItem,
    AnomalySummaryResponse,
    EntityAnomalyDetailResponse,
    MLRunCreateRequest,
    MLRunResponse,
)
from app.services.anomaly_detection import AnomalyDetectionService

router = APIRouter(prefix="/cases")


def get_anomaly_service(settings: Settings = Depends(get_settings)) -> AnomalyDetectionService:
    return AnomalyDetectionService(settings)


def enforce_analysis_run_permission(db: SQLAlchemySession, case_id: uuid.UUID, current_user: Any) -> None:
    user_role = getattr(current_user, "role", "ANALYST")
    if user_role == "ADMIN":
        return

    membership = (
        db.query(CaseMember)
        .filter(CaseMember.case_id == case_id, CaseMember.user_id == current_user.id)
        .first()
    )
    if not membership or membership.role == CaseMemberRole.VIEWER:
        raise ApplicationError("FORBIDDEN", "Viewer role does not have permission to execute ML analysis runs.", 403)


@router.post(
    "/{case_id}/anomalies/run",
    response_model=MLRunResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Execute ML Anomaly Detection Analysis",
)
def run_anomaly_analysis(
    case_id: uuid.UUID,
    payload: MLRunCreateRequest = MLRunCreateRequest(),
    db: SQLAlchemySession = Depends(get_db),
    current_user: Any = Depends(get_current_user),
    service: AnomalyDetectionService = Depends(get_anomaly_service),
) -> MLRunResponse:
    enforce_analysis_run_permission(db, case_id, current_user)
    ml_run, _ = service.run_analysis(
        db=db,
        case_id=case_id,
        current_user=current_user,
        n_estimators=payload.n_estimators,
        contamination=payload.contamination,
    )
    return service._map_ml_run_response(ml_run)


@router.get(
    "/{case_id}/anomalies/summary",
    response_model=AnomalySummaryResponse,
    summary="Get Case Anomaly Detection Dashboard Summary",
)
def get_case_anomaly_summary(
    case_id: uuid.UUID,
    db: SQLAlchemySession = Depends(get_db),
    current_user: Any = Depends(get_current_user),
    service: AnomalyDetectionService = Depends(get_anomaly_service),
) -> AnomalySummaryResponse:
    return service.get_case_summary(db=db, case_id=case_id, current_user=current_user)


@router.get(
    "/{case_id}/anomalies/latest",
    response_model=MLRunResponse | None,
    summary="Get Latest ML Run Status for Case",
)
def get_latest_ml_run(
    case_id: uuid.UUID,
    db: SQLAlchemySession = Depends(get_db),
    current_user: Any = Depends(get_current_user),
    service: AnomalyDetectionService = Depends(get_anomaly_service),
) -> MLRunResponse | None:
    service._authorize_case_access(db, case_id, current_user)
    run = service.repo.get_latest_ml_run(db, case_id)
    return service._map_ml_run_response(run) if run else None


@router.get(
    "/{case_id}/anomalies/runs",
    response_model=list[MLRunResponse],
    summary="List Historical ML Runs for Case",
)
def list_ml_runs(
    case_id: uuid.UUID,
    db: SQLAlchemySession = Depends(get_db),
    current_user: Any = Depends(get_current_user),
    service: AnomalyDetectionService = Depends(get_anomaly_service),
) -> list[MLRunResponse]:
    service._authorize_case_access(db, case_id, current_user)
    runs = service.repo.get_ml_runs_for_case(db, case_id)
    return [service._map_ml_run_response(r) for r in runs]


@router.get(
    "/{case_id}/anomalies",
    response_model=list[AnomalyScoreItem],
    summary="List Anomaly Scores for Latest Case Run",
)
def list_anomaly_scores(
    case_id: uuid.UUID,
    min_priority: str | None = Query(default=None, description="Filter by minimum priority: LOW, MODERATE, HIGH, VERY_HIGH"),
    top_n: int = Query(default=50, ge=1, le=100, description="Limit top results (1-100)"),
    db: SQLAlchemySession = Depends(get_db),
    current_user: Any = Depends(get_current_user),
    service: AnomalyDetectionService = Depends(get_anomaly_service),
) -> list[AnomalyScoreItem]:
    return service.get_anomaly_scores(
        db=db, case_id=case_id, current_user=current_user, min_priority=min_priority, top_n=top_n
    )


@router.get(
    "/{case_id}/anomalies/{entity_id}",
    response_model=EntityAnomalyDetailResponse,
    summary="Get Detailed Entity Anomaly Intelligence Profile",
)
def get_entity_anomaly_detail(
    case_id: uuid.UUID,
    entity_id: uuid.UUID,
    db: SQLAlchemySession = Depends(get_db),
    current_user: Any = Depends(get_current_user),
    service: AnomalyDetectionService = Depends(get_anomaly_service),
) -> EntityAnomalyDetailResponse:
    return service.get_entity_anomaly_detail(
        db=db, case_id=case_id, entity_id=entity_id, current_user=current_user
    )
