from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class EntityIdentifierResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    entity_id: UUID
    case_id: UUID
    identifier_type: str
    normalized_value: str
    original_value: str
    source_evidence_id: UUID
    source_record_id: UUID
    confidence: float
    created_at: datetime


class EntityAliasResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    entity_id: UUID
    case_id: UUID
    alias_name: str
    source_evidence_id: UUID
    source_record_id: UUID
    confidence: float
    created_at: datetime


class EntitySummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    case_id: UUID
    entity_id: str
    entity_type: str
    canonical_name: str
    status: str
    confidence: float


class EntityResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    case_id: UUID
    entity_id: str
    entity_type: str
    canonical_name: str
    status: str
    confidence: float
    metadata_json: dict[str, Any] | None = None
    created_at: datetime
    updated_at: datetime
    identifiers: list[EntityIdentifierResponse] = Field(default_factory=list)
    aliases: list[EntityAliasResponse] = Field(default_factory=list)
    evidence_count: int = 0


class EntityListResponse(BaseModel):
    items: list[EntityResponse]
    total: int
    page: int
    page_size: int
    pages: int


class EntityCandidateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    case_id: UUID
    source_entity_id: UUID
    target_entity_id: UUID
    source_entity: EntitySummaryResponse
    target_entity: EntitySummaryResponse
    match_type: str
    confidence: float
    status: str
    explanation: str
    evidence_count: int
    created_at: datetime
    reviewed_at: datetime | None = None
    reviewed_by_id: UUID | None = None
    reviewer_username: str | None = None


class CandidateListResponse(BaseModel):
    items: list[EntityCandidateResponse]
    total: int
    page: int
    page_size: int
    pages: int


class CandidateReviewRequest(BaseModel):
    status: str = Field(description="CONFIRMED or REJECTED")


class EntityMergeRequest(BaseModel):
    secondary_entity_id: UUID = Field(description="UUID of the secondary entity to merge into primary entity")


class ResolutionStatsResponse(BaseModel):
    total_entities: int
    resolved_entities: int
    unresolved_entities: int
    review_required: int
    high_confidence_matches: int


class RunResolutionResponse(BaseModel):
    entities_created: int
    candidates_created: int
    auto_resolved: int
    message: str
