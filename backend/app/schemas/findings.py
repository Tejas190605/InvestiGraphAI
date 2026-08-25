import datetime
import uuid
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class FindingSourceCreate(BaseModel):
    source_type: str
    reference_id: str
    source_metadata: dict[str, Any] | None = None


class FindingSourceSchema(BaseModel):
    id: uuid.UUID
    source_type: str
    reference_id: str
    source_metadata: dict[str, Any] | None = None
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


class FindingReviewSchema(BaseModel):
    id: uuid.UUID
    reviewer_id: uuid.UUID
    reviewer_username: str | None = None
    action: str
    notes: str | None = None
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


class FindingStatusHistorySchema(BaseModel):
    id: uuid.UUID
    from_status: str
    to_status: str
    changed_by_id: uuid.UUID | None = None
    changed_by_username: str | None = None
    reason: str | None = None
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


class FindingResponse(BaseModel):
    id: uuid.UUID
    case_id: uuid.UUID
    finding_id: str
    title: str
    summary: str
    finding_type: str
    severity: str
    confidence: float
    status: str
    fingerprint: str | None = None
    analytical_basis: dict[str, Any] | None = None
    recommended_review: str | None = None
    is_ai_generated: bool = False
    created_by_id: uuid.UUID | None = None
    reviewed_by_id: uuid.UUID | None = None
    reviewed_at: datetime.datetime | None = None
    created_at: datetime.datetime
    updated_at: datetime.datetime
    sources: list[FindingSourceSchema] = []
    reviews: list[FindingReviewSchema] = []
    status_history: list[FindingStatusHistorySchema] = []

    model_config = ConfigDict(from_attributes=True)


class FindingSummaryResponse(BaseModel):
    id: uuid.UUID
    case_id: uuid.UUID
    finding_id: str
    title: str
    summary: str
    finding_type: str
    severity: str
    confidence: float
    status: str
    is_ai_generated: bool = False
    created_at: datetime.datetime
    source_count: int = 0

    model_config = ConfigDict(from_attributes=True)


class FindingListResponse(BaseModel):
    findings: list[FindingSummaryResponse]
    total: int
    total_pending: int = 0
    total_confirmed: int = 0
    total_rejected: int = 0
    total_high_severity: int = 0


class FindingGenerateRequest(BaseModel):
    include_ai_drafts: bool = Field(default=True)
    max_findings: int = Field(default=50, ge=1, le=100)


class FindingUpdateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=256)
    summary: str | None = None
    recommended_review: str | None = None
    severity: str | None = None


class FindingReviewRequest(BaseModel):
    action: str = Field(..., description="CONFIRM or REJECT or SUBMIT_FOR_REVIEW")
    notes: str | None = None
