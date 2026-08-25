import datetime
import uuid
from typing import Any
from pydantic import BaseModel, ConfigDict, Field


class ReportCreateRequest(BaseModel):
    title: str = Field(default="Investigation Intelligence Report", max_length=256)
    include_ai_summary: bool = Field(default=True)
    entity_limit: int = Field(default=50, ge=5, le=200)


class ReportResponse(BaseModel):
    id: uuid.UUID
    case_id: uuid.UUID
    report_id: str
    version: int
    status: str
    title: str
    generated_by_id: uuid.UUID
    generated_at: datetime.datetime
    completed_at: datetime.datetime | None = None
    model_name: str | None = None
    model_version: str | None = None
    report_hash: str | None = None
    methodology_version: str = "v1.0"
    data_snapshot: dict[str, Any] | None = None
    configuration_json: dict[str, Any] | None = None
    storage_path: str | None = None
    file_size: int | None = None
    error_code: str | None = None
    error_message: str | None = None
    created_at: datetime.datetime
    updated_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


class ReportSummaryResponse(BaseModel):
    id: uuid.UUID
    case_id: uuid.UUID
    report_id: str
    version: int
    status: str
    title: str
    generated_at: datetime.datetime
    completed_at: datetime.datetime | None = None
    model_name: str | None = None
    report_hash: str | None = None
    file_size: int | None = None
    is_stale: bool = False

    model_config = ConfigDict(from_attributes=True)


class ReportListResponse(BaseModel):
    reports: list[ReportSummaryResponse]
    total: int
