from datetime import datetime, timezone
import math
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.errors import ApplicationError
from app.models.auth import User
from app.models.evidence import (
    Evidence,
    EvidenceRecord,
    EvidenceType,
    ProcessingStatus,
    SourceType,
    ValidationStatus,
)
from app.repositories.case import CaseRepository
from app.repositories.evidence import EvidenceRepository
from app.schemas.evidence import (
    EvidenceListResponse,
    EvidenceRecordListResponse,
    EvidenceRecordResponse,
    EvidenceResponse,
)
from app.services.case import CaseService
from app.services.normalization import NormalizationEngine
from app.services.parsers import parse_csv_bytes, parse_json_bytes
from app.services.storage import StorageService
from app.services.validation import (
    ValidationEngine,
    detect_source_and_evidence_type,
)


class EvidenceService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._repository = EvidenceRepository(session)
        self._case_repository = CaseRepository(session)
        self._case_service = CaseService(session)
        self._storage = StorageService()

    def upload_evidence(
        self,
        current_user: User,
        case_identifier: str,
        file_bytes: bytes,
        filename: str,
        evidence_type_hint: str | None = None,
        source_type_hint: str | None = None,
    ) -> EvidenceResponse:
        case = self._case_repository.find_by_identifier(case_identifier)
        if case is None:
            raise ApplicationError("CASE_NOT_FOUND", f"Case '{case_identifier}' not found.", 404)

        self._case_service._check_case_access(current_user, case, write=True)

        # 1. Store file securely and hash
        storage_path, file_hash, file_size = self._storage.save_file(case.id, file_bytes, filename)

        # 2. Duplicate Detection (same file_hash in same case)
        existing = self._repository.find_by_case_and_hash(case.id, file_hash)
        if existing is not None:
            # Cleanup stored duplicate file artifact
            self._storage.delete_file(storage_path)
            raise ApplicationError(
                "DUPLICATE_EVIDENCE",
                f"Identical evidence file '{filename}' (hash {file_hash[:10]}...) already exists in this case as '{existing.evidence_id}'.",
                409,
            )

        # Determine file format / parser
        lower_filename = filename.lower()
        if lower_filename.endswith(".csv"):
            parsed_raw = parse_csv_bytes(file_bytes)
        elif lower_filename.endswith(".json"):
            parsed_raw = parse_json_bytes(file_bytes)
        else:
            self._storage.delete_file(storage_path)
            raise ApplicationError(
                "UNSUPPORTED_FILE_TYPE",
                "Only CSV and JSON evidence files are supported.",
                400,
            )

        # 3. Detect Source and Evidence Types if hints not specified
        sample_dict = parsed_raw[0][1] if parsed_raw else {}
        detected_source_type, detected_evidence_type = detect_source_and_evidence_type(sample_dict)

        final_source_type = SourceType.GENERIC
        if source_type_hint and source_type_hint.strip():
            try:
                final_source_type = SourceType(source_type_hint.strip().upper())
            except ValueError:
                final_source_type = detected_source_type
        else:
            final_source_type = detected_source_type

        final_evidence_type = EvidenceType.UNKNOWN
        if evidence_type_hint and evidence_type_hint.strip():
            try:
                final_evidence_type = EvidenceType(evidence_type_hint.strip().upper())
            except ValueError:
                final_evidence_type = detected_evidence_type
        else:
            final_evidence_type = detected_evidence_type

        # 4. Create Evidence DB record
        evidence = Evidence(
            case_id=case.id,
            evidence_id="",
            filename=filename,
            storage_path=storage_path,
            evidence_type=final_evidence_type.value,
            source_type=final_source_type.value,
            file_hash=file_hash,
            file_size=file_size,
            mime_type="text/csv" if lower_filename.endswith(".csv") else "application/json",
            processing_status=ProcessingStatus.UPLOADED.value,
            validation_status=ValidationStatus.PENDING.value,
            record_count=0,
            uploaded_by_id=current_user.id,
        )
        evidence = self._repository.create(evidence)

        # 5. Execute Validation and Processing Pipeline
        self._process_evidence_pipeline(evidence, parsed_raw, final_source_type)

        refreshed = self._repository.find_by_identifier(evidence.id)
        assert refreshed is not None
        return self._to_evidence_response(refreshed)

    def _process_evidence_pipeline(
        self,
        evidence: Evidence,
        parsed_records: list[tuple[int, dict[str, Any]]],
        source_type: SourceType,
    ) -> None:
        try:
            evidence.processing_status = ProcessingStatus.VALIDATING.value
            evidence.processing_started_at = datetime.now(timezone.utc)
            self._repository.save(evidence)

            # Validate
            validation_res = ValidationEngine.validate_records(parsed_records, source_type)
            evidence.validation_summary = validation_res.to_summary_dict()

            if validation_res.valid_records == 0:
                evidence.validation_status = ValidationStatus.FAILED.value
                evidence.processing_status = ProcessingStatus.FAILED.value
                evidence.error_code = "VALIDATION_FAILED"
                evidence.error_message = (
                    f"All {validation_res.total_records} records failed validation checks."
                )
                evidence.processing_completed_at = datetime.now(timezone.utc)
                self._repository.save(evidence)
                return

            evidence.validation_status = ValidationStatus.SUCCESS.value
            evidence.processing_status = ProcessingStatus.PROCESSING.value
            self._repository.save(evidence)

            # Normalize valid records
            canonical_records: list[EvidenceRecord] = []
            for row_num, raw_dict in validation_res.valid_data:
                rec = NormalizationEngine.normalize_record(
                    evidence_id=evidence.id,
                    case_id=evidence.case_id,
                    source_filename=evidence.filename,
                    source_type=source_type,
                    row_num=row_num,
                    raw_dict=raw_dict,
                )
                canonical_records.append(rec)

            # Bulk insert records
            self._repository.bulk_insert_records(canonical_records)

            evidence.record_count = len(canonical_records)
            evidence.processing_status = ProcessingStatus.PROCESSED.value
            evidence.processing_completed_at = datetime.now(timezone.utc)
            self._repository.save(evidence)

        except Exception as exc:
            evidence.processing_status = ProcessingStatus.FAILED.value
            evidence.validation_status = ValidationStatus.FAILED.value
            evidence.error_code = "PROCESSING_FAILED"
            evidence.error_message = f"Evidence pipeline error: {str(exc)}"
            evidence.processing_completed_at = datetime.now(timezone.utc)
            self._repository.save(evidence)

    def list_evidence(
        self,
        current_user: User,
        case_identifier: str,
        *,
        evidence_type: str | None = None,
        processing_status: str | None = None,
        validation_status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> EvidenceListResponse:
        case = self._case_repository.find_by_identifier(case_identifier)
        if case is None:
            raise ApplicationError("CASE_NOT_FOUND", f"Case '{case_identifier}' not found.", 404)

        self._case_service._check_case_access(current_user, case, write=False)

        page = max(1, page)
        page_size = max(1, min(100, page_size))

        items, total = self._repository.list(
            case.id,
            evidence_type=evidence_type,
            processing_status=processing_status,
            validation_status=validation_status,
            page=page,
            page_size=page_size,
        )

        pages = math.ceil(total / page_size) if total > 0 else 0
        responses = [self._to_evidence_response(item) for item in items]

        return EvidenceListResponse(
            items=responses,
            total=total,
            page=page,
            page_size=page_size,
            pages=pages,
        )

    def get_evidence(self, current_user: User, identifier: str) -> EvidenceResponse:
        evidence = self._repository.find_by_identifier(identifier)
        if evidence is None:
            raise ApplicationError("EVIDENCE_NOT_FOUND", f"Evidence '{identifier}' not found.", 404)

        case = self._case_repository.find_by_identifier(evidence.case_id)
        if case is None:
            raise ApplicationError("CASE_NOT_FOUND", "Associated case not found.", 404)

        self._case_service._check_case_access(current_user, case, write=False)
        return self._to_evidence_response(evidence)

    def list_records(
        self, current_user: User, identifier: str, page: int = 1, page_size: int = 50
    ) -> EvidenceRecordListResponse:
        evidence = self._repository.find_by_identifier(identifier)
        if evidence is None:
            raise ApplicationError("EVIDENCE_NOT_FOUND", f"Evidence '{identifier}' not found.", 404)

        case = self._case_repository.find_by_identifier(evidence.case_id)
        if case is None:
            raise ApplicationError("CASE_NOT_FOUND", "Associated case not found.", 404)

        self._case_service._check_case_access(current_user, case, write=False)

        page = max(1, page)
        page_size = max(1, min(100, page_size))

        items, total = self._repository.list_records(evidence.id, page=page, page_size=page_size)
        pages = math.ceil(total / page_size) if total > 0 else 0

        responses = [
            EvidenceRecordResponse(
                id=r.id,
                evidence_id=r.evidence_id,
                case_id=r.case_id,
                source=r.source,
                source_type=r.source_type,
                timestamp=r.timestamp,
                entity=r.entity,
                entity_type=r.entity_type,
                target=r.target,
                target_type=r.target_type,
                relationship=r.relationship,
                confidence=r.confidence,
                metadata_json=r.metadata_json,
                source_row=r.source_row,
                source_record_id=r.source_record_id,
                created_at=r.created_at,
            )
            for r in items
        ]

        return EvidenceRecordListResponse(
            items=responses,
            total=total,
            page=page,
            page_size=page_size,
            pages=pages,
        )

    def archive_evidence(self, current_user: User, identifier: str) -> EvidenceResponse:
        evidence = self._repository.find_by_identifier(identifier)
        if evidence is None:
            raise ApplicationError("EVIDENCE_NOT_FOUND", f"Evidence '{identifier}' not found.", 404)

        case = self._case_repository.find_by_identifier(evidence.case_id)
        if case is None:
            raise ApplicationError("CASE_NOT_FOUND", "Associated case not found.", 404)

        self._case_service._check_case_access(current_user, case, write=True)

        evidence.is_archived = True
        saved = self._repository.save(evidence)
        return self._to_evidence_response(saved)

    @staticmethod
    def _to_evidence_response(evidence: Evidence) -> EvidenceResponse:
        return EvidenceResponse(
            id=evidence.id,
            case_id=evidence.case_id,
            evidence_id=evidence.evidence_id,
            filename=evidence.filename,
            evidence_type=evidence.evidence_type,
            source_type=evidence.source_type,
            file_hash=evidence.file_hash,
            file_size=evidence.file_size,
            mime_type=evidence.mime_type,
            processing_status=evidence.processing_status,
            validation_status=evidence.validation_status,
            validation_summary=evidence.validation_summary,
            record_count=evidence.record_count,
            uploaded_by_id=evidence.uploaded_by_id,
            uploader_username=evidence.uploader.username if evidence.uploader else "unknown",
            is_archived=evidence.is_archived,
            error_code=evidence.error_code,
            error_message=evidence.error_message,
            created_at=evidence.created_at,
            updated_at=evidence.updated_at,
        )
