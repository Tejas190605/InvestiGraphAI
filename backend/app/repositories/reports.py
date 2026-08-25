import uuid
from typing import Sequence
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models.reports import InvestigationReport, ReportStatus


class ReportRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def generate_next_report_id(self) -> str:
        statement = select(InvestigationReport.report_id).where(InvestigationReport.report_id.like("RPT-%"))
        existing_ids = self._session.scalars(statement).all()
        max_num = 0
        for rid in existing_ids:
            parts = rid.split("-")
            if len(parts) == 2 and parts[1].isdigit():
                max_num = max(max_num, int(parts[1]))
        return f"RPT-{(max_num + 1):04d}"

    def get_next_version(self, case_id: uuid.UUID) -> int:
        statement = select(func.max(InvestigationReport.version)).where(InvestigationReport.case_id == case_id)
        max_v = self._session.scalar(statement)
        return (max_v or 0) + 1

    def create(self, report: InvestigationReport) -> InvestigationReport:
        if not report.report_id:
            report.report_id = self.generate_next_report_id()
        if not report.version or report.version == 1:
            report.version = self.get_next_version(report.case_id)
        self._session.add(report)
        self._session.commit()
        self._session.refresh(report)
        return report

    def get_by_id(self, report_id: uuid.UUID) -> InvestigationReport | None:
        return self._session.get(InvestigationReport, report_id)

    def get_by_human_id(self, report_human_id: str) -> InvestigationReport | None:
        statement = select(InvestigationReport).where(InvestigationReport.report_id == report_human_id)
        return self._session.scalars(statement).first()

    def get_by_case(self, case_id: uuid.UUID, include_archived: bool = False) -> Sequence[InvestigationReport]:
        stmt = select(InvestigationReport).where(InvestigationReport.case_id == case_id)
        if not include_archived:
            stmt = stmt.where(InvestigationReport.status != ReportStatus.ARCHIVED.value)
        stmt = stmt.order_by(InvestigationReport.version.desc(), InvestigationReport.created_at.desc())
        return self._session.scalars(stmt).all()

    def update(self, report: InvestigationReport) -> InvestigationReport:
        self._session.add(report)
        self._session.commit()
        self._session.refresh(report)
        return report

    def archive(self, report_id: uuid.UUID) -> InvestigationReport | None:
        report = self.get_by_id(report_id)
        if report:
            report.status = ReportStatus.ARCHIVED.value
            self._session.commit()
            self._session.refresh(report)
        return report
