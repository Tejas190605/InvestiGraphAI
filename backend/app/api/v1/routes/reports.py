import os
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.config import Settings, get_settings
from app.core.errors import ApplicationError
from app.models.auth import RoleName, User
from app.models.case import CaseMember, CaseMemberRole
from app.models.reports import InvestigationReport
from app.repositories.reports import ReportRepository
from app.schemas.reports import (
    ReportCreateRequest,
    ReportListResponse,
    ReportResponse,
    ReportSummaryResponse,
)
from app.services.graph import GraphService
from app.services.report_builder import ReportBuilderService

router = APIRouter()


def _authorize_case_access(
    db: Session, case_id: uuid.UUID, user: User, allowed_roles: set[str] | None = None
) -> None:
    """Validate user case membership and authorization."""
    is_admin = any(r.name == RoleName.ADMIN or getattr(r, "name", None) == "ADMIN" for r in getattr(user, "roles", []))
    if is_admin:
        return

    membership = db.scalars(
        select(CaseMember).where(CaseMember.case_id == case_id, CaseMember.user_id == user.id)
    ).first()
    if not membership:
        raise ApplicationError(
            code="FORBIDDEN",
            message="You do not have access to this case.",
            status_code=status.HTTP_403_FORBIDDEN,
        )

    if allowed_roles and membership.role not in allowed_roles:
        raise ApplicationError(
            code="FORBIDDEN",
            message="Operation not allowed for your case role.",
            status_code=status.HTTP_403_FORBIDDEN,
        )


@router.post("/cases/{case_id}/reports", response_model=ReportResponse, status_code=status.HTTP_201_CREATED)
def create_report(
    case_id: uuid.UUID,
    request: ReportCreateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ReportResponse:
    """Generate a new evidence-grounded PDF report version for a case."""
    _authorize_case_access(
        db, case_id, current_user, allowed_roles={CaseMemberRole.LEAD.value, CaseMemberRole.INVESTIGATOR.value}
    )

    builder = ReportBuilderService(settings)
    report = builder.generate_report(
        db=db,
        case_id=case_id,
        user=current_user,
        title=request.title,
        include_ai_summary=request.include_ai_summary,
        entity_limit=request.entity_limit,
    )
    return ReportResponse.model_validate(report)


@router.get("/cases/{case_id}/reports", response_model=ReportListResponse)
def list_reports(
    case_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
    include_archived: bool = Query(default=False),
) -> ReportListResponse:
    """List historical report versions for a case."""
    _authorize_case_access(db, case_id, current_user)

    repo = ReportRepository(db)
    reports = repo.get_by_case(case_id, include_archived=include_archived)

    graph_service = GraphService(settings)
    try:
        is_stale = graph_service.get_graph_stats(db, case_id, current_user).get("is_stale", False)
    except Exception:
        is_stale = False

    summaries = []
    for r in reports:
        summary = ReportSummaryResponse(
            id=r.id,
            case_id=r.case_id,
            report_id=r.report_id,
            version=r.version,
            status=r.status,
            title=r.title,
            generated_at=r.generated_at,
            completed_at=r.completed_at,
            model_name=r.model_name,
            report_hash=r.report_hash,
            file_size=r.file_size,
            is_stale=is_stale,
        )
        summaries.append(summary)

    return ReportListResponse(reports=summaries, total=len(summaries))


@router.get("/reports/{report_id}", response_model=ReportResponse)
def get_report(
    report_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ReportResponse:
    """Get metadata for a specific report."""
    repo = ReportRepository(db)
    report = repo.get_by_id(report_id)
    if not report:
        raise ApplicationError(code="NOT_FOUND", message=f"Report {report_id} not found", status_code=404)

    _authorize_case_access(db, report.case_id, current_user)
    return ReportResponse.model_validate(report)


@router.get("/reports/{report_id}/download")
def download_report(
    report_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    """Download the generated PDF report file."""
    repo = ReportRepository(db)
    report = repo.get_by_id(report_id)
    if not report:
        raise ApplicationError(code="NOT_FOUND", message=f"Report {report_id} not found", status_code=404)

    _authorize_case_access(db, report.case_id, current_user)

    if not report.storage_path or not os.path.exists(report.storage_path):
        raise ApplicationError(code="NOT_FOUND", message="PDF report file is missing or not generated", status_code=404)

    with open(report.storage_path, "rb") as f:
        pdf_content = f.read()

    filename = f"{report.report_id}_v{report.version}.pdf"
    return Response(
        content=pdf_content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.delete("/reports/{report_id}", response_model=ReportResponse)
def archive_report(
    report_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ReportResponse:
    """Archive a report version (retaining audit history and file artifact)."""
    repo = ReportRepository(db)
    report = repo.get_by_id(report_id)
    if not report:
        raise ApplicationError(code="NOT_FOUND", message=f"Report {report_id} not found", status_code=404)

    _authorize_case_access(
        db, report.case_id, current_user, allowed_roles={CaseMemberRole.LEAD.value, CaseMemberRole.INVESTIGATOR.value}
    )

    archived = repo.archive(report_id)
    return ReportResponse.model_validate(archived)
