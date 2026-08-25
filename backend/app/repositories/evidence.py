from typing import Sequence
from uuid import UUID

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models.evidence import Evidence, EvidenceRecord


class EvidenceRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def generate_next_evidence_id(self) -> str:
        statement = select(Evidence.evidence_id).where(Evidence.evidence_id.like("EVD-%"))
        existing_ids = self._session.scalars(statement).all()
        max_num = 0
        for eid in existing_ids:
            parts = eid.split("-")
            if len(parts) == 2 and parts[1].isdigit():
                max_num = max(max_num, int(parts[1]))
        return f"EVD-{(max_num + 1):04d}"

    def create(self, evidence: Evidence) -> Evidence:
        if not evidence.evidence_id:
            evidence.evidence_id = self.generate_next_evidence_id()
        self._session.add(evidence)
        self._session.commit()
        self._session.refresh(evidence)
        return evidence

    def find_by_identifier(self, identifier: str | UUID) -> Evidence | None:
        statement: Select[tuple[Evidence]] = select(Evidence).options(
            selectinload(Evidence.case),
            selectinload(Evidence.uploader),
        )
        if isinstance(identifier, UUID):
            statement = statement.where(Evidence.id == identifier)
        else:
            try:
                parsed_uuid = UUID(identifier)
                statement = statement.where(or_(Evidence.id == parsed_uuid, Evidence.evidence_id == identifier))
            except ValueError:
                statement = statement.where(Evidence.evidence_id == identifier)

        return self._session.scalar(statement)

    def find_by_case_and_hash(self, case_id: UUID, file_hash: str) -> Evidence | None:
        statement = select(Evidence).where(
            Evidence.case_id == case_id,
            Evidence.file_hash == file_hash,
            Evidence.is_archived.is_(False),
        )
        return self._session.scalar(statement)

    def list(
        self,
        case_id: UUID,
        *,
        evidence_type: str | None = None,
        processing_status: str | None = None,
        validation_status: str | None = None,
        include_archived: bool = False,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[Sequence[Evidence], int]:
        base_query = select(Evidence).options(
            selectinload(Evidence.uploader)
        ).where(Evidence.case_id == case_id)

        if not include_archived:
            base_query = base_query.where(Evidence.is_archived.is_(False))

        if evidence_type:
            base_query = base_query.where(Evidence.evidence_type == evidence_type.upper())
        if processing_status:
            base_query = base_query.where(Evidence.processing_status == processing_status.upper())
        if validation_status:
            base_query = base_query.where(Evidence.validation_status == validation_status.upper())

        count_statement = select(func.count()).select_from(base_query.subquery())
        total = self._session.scalar(count_statement) or 0

        offset = (page - 1) * page_size
        statement = base_query.order_by(Evidence.created_at.desc()).offset(offset).limit(page_size)
        items = self._session.scalars(statement).all()

        return items, total

    def list_records(
        self,
        evidence_id: UUID,
        *,
        page: int = 1,
        page_size: int = 50,
    ) -> tuple[Sequence[EvidenceRecord], int]:
        base_query = select(EvidenceRecord).where(EvidenceRecord.evidence_id == evidence_id)

        count_statement = select(func.count()).select_from(base_query.subquery())
        total = self._session.scalar(count_statement) or 0

        offset = (page - 1) * page_size
        statement = base_query.order_by(EvidenceRecord.source_row.asc()).offset(offset).limit(page_size)
        items = self._session.scalars(statement).all()

        return items, total

    def save(self, evidence: Evidence) -> Evidence:
        self._session.add(evidence)
        self._session.commit()
        self._session.refresh(evidence)
        return evidence

    def bulk_insert_records(self, records: Sequence[EvidenceRecord]) -> None:
        if not records:
            return
        self._session.add_all(records)
        self._session.commit()
