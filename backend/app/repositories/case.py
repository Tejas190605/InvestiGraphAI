import uuid
from typing import Sequence
from uuid import UUID

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models.case import Case, CaseMember, CaseMemberRole


class CaseRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def generate_next_case_id(self) -> str:
        statement = select(Case.case_id).where(Case.case_id.like("CASE-%"))
        existing_ids = self._session.scalars(statement).all()
        max_num = 0
        for cid in existing_ids:
            parts = cid.split("-")
            if len(parts) == 2 and parts[1].isdigit():
                max_num = max(max_num, int(parts[1]))
        return f"CASE-{(max_num + 1):04d}"

    def create(self, case: Case) -> Case:
        if not case.case_id:
            case.case_id = self.generate_next_case_id()
        self._session.add(case)
        self._session.flush()

        lead_member = CaseMember(
            case_id=case.id,
            user_id=case.created_by_id,
            role=CaseMemberRole.LEAD,
        )
        self._session.add(lead_member)
        self._session.commit()
        self._session.refresh(case)
        return case

    def find_by_identifier(self, identifier: str | UUID) -> Case | None:
        statement: Select[tuple[Case]] = select(Case).options(
            selectinload(Case.creator),
            selectinload(Case.members).selectinload(CaseMember.user),
        )
        if isinstance(identifier, UUID):
            statement = statement.where(Case.id == identifier)
        else:
            try:
                parsed_uuid = UUID(identifier)
                statement = statement.where(or_(Case.id == parsed_uuid, Case.case_id == identifier))
            except ValueError:
                statement = statement.where(Case.case_id == identifier)

        return self._session.scalar(statement)

    def list(
        self,
        *,
        search: str | None = None,
        status: str | None = None,
        priority: str | None = None,
        page: int = 1,
        page_size: int = 20,
        user_id: UUID | None = None,
        is_admin: bool = False,
    ) -> tuple[Sequence[Case], int]:
        base_query = select(Case).options(
            selectinload(Case.creator),
            selectinload(Case.members).selectinload(CaseMember.user),
        )

        conditions = []
        if not is_admin and user_id is not None:
            member_subquery = select(CaseMember.case_id).where(CaseMember.user_id == user_id)
            conditions.append(or_(Case.created_by_id == user_id, Case.id.in_(member_subquery)))

        if status:
            conditions.append(Case.status == status.upper())
        if priority:
            conditions.append(Case.priority == priority.upper())
        if search:
            search_pattern = f"%{search.strip()}%"
            conditions.append(
                or_(
                    Case.name.ilike(search_pattern),
                    Case.case_id.ilike(search_pattern),
                    Case.description.ilike(search_pattern),
                    Case.investigation_type.ilike(search_pattern),
                )
            )

        if conditions:
            base_query = base_query.where(*conditions)

        count_statement = select(func.count()).select_from(base_query.subquery())
        total = self._session.scalar(count_statement) or 0

        offset = (page - 1) * page_size
        statement = base_query.order_by(Case.created_at.desc()).offset(offset).limit(page_size)
        items = self._session.scalars(statement).all()

        return items, total

    def save(self, case: Case) -> Case:
        self._session.add(case)
        self._session.commit()
        self._session.refresh(case)
        return case

    def get_member(self, case_id: UUID, user_id: UUID) -> CaseMember | None:
        statement = (
            select(CaseMember)
            .options(selectinload(CaseMember.user))
            .where(CaseMember.case_id == case_id, CaseMember.user_id == user_id)
        )
        return self._session.scalar(statement)

    def add_member(self, case_id: UUID, user_id: UUID, role: str) -> CaseMember:
        member = CaseMember(case_id=case_id, user_id=user_id, role=role)
        self._session.add(member)
        self._session.commit()
        self._session.refresh(member)
        return member

    def update_member_role(self, member: CaseMember, role: str) -> CaseMember:
        member.role = role
        self._session.commit()
        self._session.refresh(member)
        return member

    def remove_member(self, member: CaseMember) -> None:
        self._session.delete(member)
        self._session.commit()
