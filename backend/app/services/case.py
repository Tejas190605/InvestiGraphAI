import math
from uuid import UUID

from sqlalchemy.orm import Session

from app.api.deps import has_role_access
from app.core.errors import ApplicationError
from app.models.auth import RoleName, User
from app.models.case import Case, CaseMemberRole, CasePriority, CaseStatus
from app.repositories.auth import AuthRepository
from app.repositories.case import CaseRepository
from app.schemas.case import (
    CaseCreate,
    CaseListResponse,
    CaseMemberAddRequest,
    CaseMemberResponse,
    CaseMemberRoleUpdateRequest,
    CaseResponse,
    CaseUpdate,
)


ALLOWED_TRANSITIONS: dict[CaseStatus, set[CaseStatus]] = {
    CaseStatus.NEW: {CaseStatus.ACTIVE, CaseStatus.ARCHIVED},
    CaseStatus.ACTIVE: {CaseStatus.UNDER_REVIEW, CaseStatus.COMPLETED, CaseStatus.ARCHIVED},
    CaseStatus.UNDER_REVIEW: {CaseStatus.ACTIVE, CaseStatus.COMPLETED, CaseStatus.ARCHIVED},
    CaseStatus.COMPLETED: {CaseStatus.ACTIVE, CaseStatus.ARCHIVED},
    CaseStatus.ARCHIVED: {CaseStatus.ACTIVE, CaseStatus.NEW},
}


class CaseService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._repository = CaseRepository(session)
        self._auth_repository = AuthRepository(session)

    def create_case(self, current_user: User, payload: CaseCreate) -> CaseResponse:
        if not has_role_access(current_user, RoleName.ANALYST):
            raise ApplicationError(
                "INSUFFICIENT_PERMISSIONS",
                "Only Analysts and Administrators can create investigation cases.",
                403,
            )

        case = Case(
            case_id=payload.case_id or "",
            name=payload.name.strip(),
            description=payload.description.strip() if payload.description else None,
            investigation_type=payload.investigation_type.strip().upper(),
            priority=payload.priority.value,
            status=payload.status.value,
            created_by_id=current_user.id,
        )
        created = self._repository.create(case)
        return self._to_case_response(created)

    def get_case(self, current_user: User, identifier: str) -> CaseResponse:
        case = self._repository.find_by_identifier(identifier)
        if case is None:
            raise ApplicationError("CASE_NOT_FOUND", f"Case '{identifier}' was not found.", 404)

        self._check_case_access(current_user, case, write=False)
        return self._to_case_response(case)

    def list_cases(
        self,
        current_user: User,
        *,
        search: str | None = None,
        status: str | None = None,
        priority: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> CaseListResponse:
        page = max(1, page)
        page_size = max(1, min(100, page_size))

        is_admin = RoleName.ADMIN in {RoleName(r.name) for r in current_user.roles}

        items, total = self._repository.list(
            search=search,
            status=status,
            priority=priority,
            page=page,
            page_size=page_size,
            user_id=current_user.id,
            is_admin=is_admin,
        )

        pages = math.ceil(total / page_size) if total > 0 else 0
        responses = [self._to_case_response(c) for c in items]

        return CaseListResponse(
            items=responses,
            total=total,
            page=page,
            page_size=page_size,
            pages=pages,
        )

    def update_case(
        self, current_user: User, identifier: str, payload: CaseUpdate
    ) -> CaseResponse:
        case = self._repository.find_by_identifier(identifier)
        if case is None:
            raise ApplicationError("CASE_NOT_FOUND", f"Case '{identifier}' was not found.", 404)

        self._check_case_access(current_user, case, write=True)

        if case.status == CaseStatus.ARCHIVED.value:
            if payload.status is None or payload.status not in {CaseStatus.ACTIVE, CaseStatus.NEW}:
                raise ApplicationError(
                    "ARCHIVED_CASE_IMMUTABLE",
                    "Archived cases cannot be modified. Reopen the case first.",
                    400,
                )

        if payload.name is not None:
            case.name = payload.name.strip()
        if payload.description is not None:
            case.description = payload.description.strip() if payload.description else None
        if payload.investigation_type is not None:
            case.investigation_type = payload.investigation_type.strip().upper()
        if payload.priority is not None:
            case.priority = payload.priority.value

        if payload.status is not None and payload.status.value != case.status:
            current_status = CaseStatus(case.status)
            target_status = payload.status
            allowed = ALLOWED_TRANSITIONS.get(current_status, set())
            if target_status not in allowed:
                raise ApplicationError(
                    "INVALID_STATUS_TRANSITION",
                    f"Cannot transition case status from '{current_status.value}' to '{target_status.value}'.",
                    400,
                )
            case.status = target_status.value

        updated = self._repository.save(case)
        return self._to_case_response(updated)

    def archive_case(self, current_user: User, identifier: str) -> CaseResponse:
        case = self._repository.find_by_identifier(identifier)
        if case is None:
            raise ApplicationError("CASE_NOT_FOUND", f"Case '{identifier}' was not found.", 404)

        self._check_case_access(current_user, case, write=True)

        if case.status != CaseStatus.ARCHIVED.value:
            case.status = CaseStatus.ARCHIVED.value
            case = self._repository.save(case)

        return self._to_case_response(case)

    # --- Case Membership Operations ---

    def list_members(self, current_user: User, identifier: str) -> list[CaseMemberResponse]:
        case = self._repository.find_by_identifier(identifier)
        if case is None:
            raise ApplicationError("CASE_NOT_FOUND", f"Case '{identifier}' was not found.", 404)

        self._check_case_access(current_user, case, write=False)
        return self._to_case_response(case).members

    def add_member(
        self, current_user: User, identifier: str, payload: CaseMemberAddRequest
    ) -> list[CaseMemberResponse]:
        case = self._repository.find_by_identifier(identifier)
        if case is None:
            raise ApplicationError("CASE_NOT_FOUND", f"Case '{identifier}' was not found.", 404)

        self._check_member_management_access(current_user, case)

        target_user = self._auth_repository.find_user_by_id(payload.user_id)
        if target_user is None:
            raise ApplicationError("USER_NOT_FOUND", f"User '{payload.user_id}' not found.", 404)

        existing = self._repository.get_member(case.id, payload.user_id)
        if existing is not None:
            raise ApplicationError(
                "MEMBER_ALREADY_EXISTS", "User is already a member of this case.", 400
            )

        self._repository.add_member(case.id, payload.user_id, payload.role.value)
        refreshed_case = self._repository.find_by_identifier(case.id)
        assert refreshed_case is not None
        return self._to_case_response(refreshed_case).members

    def update_member_role(
        self,
        current_user: User,
        identifier: str,
        target_user_id: UUID,
        payload: CaseMemberRoleUpdateRequest,
    ) -> list[CaseMemberResponse]:
        case = self._repository.find_by_identifier(identifier)
        if case is None:
            raise ApplicationError("CASE_NOT_FOUND", f"Case '{identifier}' was not found.", 404)

        self._check_member_management_access(current_user, case)

        member = self._repository.get_member(case.id, target_user_id)
        if member is None:
            raise ApplicationError("MEMBER_NOT_FOUND", "Member not found in this case.", 404)

        self._repository.update_member_role(member, payload.role.value)
        refreshed_case = self._repository.find_by_identifier(case.id)
        assert refreshed_case is not None
        return self._to_case_response(refreshed_case).members

    def remove_member(
        self, current_user: User, identifier: str, target_user_id: UUID
    ) -> list[CaseMemberResponse]:
        case = self._repository.find_by_identifier(identifier)
        if case is None:
            raise ApplicationError("CASE_NOT_FOUND", f"Case '{identifier}' was not found.", 404)

        self._check_member_management_access(current_user, case)

        if target_user_id == case.created_by_id:
            raise ApplicationError(
                "CANNOT_REMOVE_CREATOR", "The creator of the case cannot be removed.", 400
            )

        member = self._repository.get_member(case.id, target_user_id)
        if member is None:
            raise ApplicationError("MEMBER_NOT_FOUND", "Member not found in this case.", 404)

        self._repository.remove_member(member)
        refreshed_case = self._repository.find_by_identifier(case.id)
        assert refreshed_case is not None
        return self._to_case_response(refreshed_case).members

    # --- Authorization Helpers ---

    def _check_case_access(self, user: User, case: Case, write: bool = False) -> None:
        user_roles = {RoleName(r.name) for r in user.roles}
        if RoleName.ADMIN in user_roles:
            return

        if not write and not user_roles & {RoleName.ANALYST, RoleName.VIEWER}:
            raise ApplicationError(
                "INSUFFICIENT_PERMISSIONS", "You do not have access to this case.", 403
            )

        if write and RoleName.ANALYST not in user_roles:
            raise ApplicationError(
                "INSUFFICIENT_PERMISSIONS", "You do not have permission to modify this case.", 403
            )

        is_creator = case.created_by_id == user.id
        member = next((m for m in case.members if m.user_id == user.id), None)

        if not is_creator and member is None:
            raise ApplicationError(
                "INSUFFICIENT_PERMISSIONS", "You do not have access to this case.", 403
            )

        if write and member is not None and not is_creator:
            if member.role == CaseMemberRole.VIEWER.value:
                raise ApplicationError(
                    "INSUFFICIENT_PERMISSIONS",
                    "Case-level Viewers cannot modify case records.",
                    403,
                )

    def _check_member_management_access(self, user: User, case: Case) -> None:
        user_roles = {RoleName(r.name) for r in user.roles}
        if RoleName.ADMIN in user_roles:
            return

        if case.created_by_id == user.id:
            return

        member = next((m for m in case.members if m.user_id == user.id), None)
        if member is not None and member.role == CaseMemberRole.LEAD.value:
            return

        raise ApplicationError(
            "INSUFFICIENT_PERMISSIONS",
            "Only case Leads or Administrators can manage case membership.",
            403,
        )

    @staticmethod
    def _to_case_response(case: Case) -> CaseResponse:
        members = [
            CaseMemberResponse(
                user_id=m.user.id,
                username=m.user.username,
                email=m.user.email,
                role=m.role,
                joined_at=m.joined_at,
            )
            for m in case.members
            if m.user is not None
        ]
        return CaseResponse(
            id=case.id,
            case_id=case.case_id,
            name=case.name,
            description=case.description,
            investigation_type=case.investigation_type,
            priority=case.priority,
            status=case.status,
            created_by_id=case.created_by_id,
            creator_username=case.creator.username if case.creator else "unknown",
            creator_email=case.creator.email if case.creator else "unknown@example.local",
            created_at=case.created_at,
            updated_at=case.updated_at,
            members=members,
        )
