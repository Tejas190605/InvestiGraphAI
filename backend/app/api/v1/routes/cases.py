from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.auth import User
from app.schemas.case import (
    CaseCreate,
    CaseListResponse,
    CaseMemberAddRequest,
    CaseMemberResponse,
    CaseMemberRoleUpdateRequest,
    CaseResponse,
    CaseUpdate,
)
from app.services.case import CaseService

router = APIRouter(prefix="/cases")


@router.get("", response_model=CaseListResponse)
def list_cases(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
    search: Annotated[str | None, Query(description="Search by name, ID, or description")] = None,
    status: Annotated[str | None, Query(description="Filter by case status")] = None,
    priority: Annotated[str | None, Query(description="Filter by priority")] = None,
    page: Annotated[int, Query(ge=1, description="Page number")] = 1,
    page_size: Annotated[int, Query(ge=1, le=100, description="Items per page")] = 20,
) -> CaseListResponse:
    return CaseService(session).list_cases(
        current_user,
        search=search,
        status=status,
        priority=priority,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=CaseResponse, status_code=status.HTTP_201_CREATED)
def create_case(
    payload: CaseCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> CaseResponse:
    return CaseService(session).create_case(current_user, payload)


@router.get("/{case_id}", response_model=CaseResponse)
def get_case(
    case_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> CaseResponse:
    return CaseService(session).get_case(current_user, case_id)


@router.patch("/{case_id}", response_model=CaseResponse)
def update_case(
    case_id: str,
    payload: CaseUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> CaseResponse:
    return CaseService(session).update_case(current_user, case_id, payload)


@router.delete("/{case_id}", response_model=CaseResponse)
def archive_case(
    case_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> CaseResponse:
    return CaseService(session).archive_case(current_user, case_id)


# --- Case Member Management Routes ---


@router.get("/{case_id}/members", response_model=list[CaseMemberResponse])
def list_members(
    case_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> list[CaseMemberResponse]:
    return CaseService(session).list_members(current_user, case_id)


@router.post(
    "/{case_id}/members",
    response_model=list[CaseMemberResponse],
    status_code=status.HTTP_201_CREATED,
)
def add_member(
    case_id: str,
    payload: CaseMemberAddRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> list[CaseMemberResponse]:
    return CaseService(session).add_member(current_user, case_id, payload)


@router.patch("/{case_id}/members/{target_user_id}", response_model=list[CaseMemberResponse])
def update_member_role(
    case_id: str,
    target_user_id: UUID,
    payload: CaseMemberRoleUpdateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> list[CaseMemberResponse]:
    return CaseService(session).update_member_role(
        current_user, case_id, target_user_id, payload
    )


@router.delete("/{case_id}/members/{target_user_id}", response_model=list[CaseMemberResponse])
def remove_member(
    case_id: str,
    target_user_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> list[CaseMemberResponse]:
    return CaseService(session).remove_member(current_user, case_id, target_user_id)
