from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.auth import User
from app.schemas.evidence import (
    EvidenceListResponse,
    EvidenceRecordListResponse,
    EvidenceResponse,
)
from app.services.evidence import EvidenceService

router = APIRouter()


@router.post(
    "/cases/{case_id}/evidence",
    response_model=EvidenceResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_evidence(
    case_id: str,
    file: Annotated[UploadFile, File(description="CSV or JSON evidence file")],
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
    evidence_type: Annotated[str | None, Form(description="Evidence type hint")] = None,
    source_type: Annotated[str | None, Form(description="Source type hint")] = None,
) -> EvidenceResponse:
    content = await file.read()
    filename = file.filename or "uploaded_evidence.bin"
    return EvidenceService(session).upload_evidence(
        current_user,
        case_id,
        file_bytes=content,
        filename=filename,
        evidence_type_hint=evidence_type,
        source_type_hint=source_type,
    )


@router.get("/cases/{case_id}/evidence", response_model=EvidenceListResponse)
def list_case_evidence(
    case_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
    evidence_type: Annotated[str | None, Query(description="Filter by evidence type")] = None,
    processing_status: Annotated[str | None, Query(description="Filter by processing status")] = None,
    validation_status: Annotated[str | None, Query(description="Filter by validation status")] = None,
    page: Annotated[int, Query(ge=1, description="Page number")] = 1,
    page_size: Annotated[int, Query(ge=1, le=100, description="Items per page")] = 20,
) -> EvidenceListResponse:
    return EvidenceService(session).list_evidence(
        current_user,
        case_id,
        evidence_type=evidence_type,
        processing_status=processing_status,
        validation_status=validation_status,
        page=page,
        page_size=page_size,
    )


@router.get("/evidence/{evidence_id}", response_model=EvidenceResponse)
def get_evidence(
    evidence_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> EvidenceResponse:
    return EvidenceService(session).get_evidence(current_user, evidence_id)


@router.get("/evidence/{evidence_id}/records", response_model=EvidenceRecordListResponse)
def list_evidence_records(
    evidence_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
    page: Annotated[int, Query(ge=1, description="Page number")] = 1,
    page_size: Annotated[int, Query(ge=1, le=100, description="Items per page")] = 50,
) -> EvidenceRecordListResponse:
    return EvidenceService(session).list_records(
        current_user, evidence_id, page=page, page_size=page_size
    )


@router.delete("/evidence/{evidence_id}", response_model=EvidenceResponse)
def archive_evidence(
    evidence_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> EvidenceResponse:
    return EvidenceService(session).archive_evidence(current_user, evidence_id)
