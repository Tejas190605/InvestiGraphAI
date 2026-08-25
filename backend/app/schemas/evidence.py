from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class EvidenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    case_id: UUID
    evidence_id: str
    filename: str
    evidence_type: str
    source_type: str
    file_hash: str
    file_size: int
    mime_type: str
    processing_status: str
    validation_status: str
    validation_summary: dict[str, Any] | None
    record_count: int
    uploaded_by_id: UUID
    uploader_username: str
    is_archived: bool
    error_code: str | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime


class EvidenceListResponse(BaseModel):
    items: list[EvidenceResponse]
    total: int
    page: int
    page_size: int
    pages: int


class EvidenceRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    evidence_id: UUID
    case_id: UUID
    source: str
    source_type: str
    timestamp: datetime | None
    entity: str
    entity_type: str
    target: str
    target_type: str
    relationship: str
    confidence: float
    metadata_json: dict[str, Any] | None
    source_row: int
    source_record_id: str | None
    created_at: datetime


class EvidenceRecordListResponse(BaseModel):
    items: list[EvidenceRecordResponse]
    total: int
    page: int
    page_size: int
    pages: int
