import datetime
import uuid
from typing import Any
from pydantic import BaseModel, ConfigDict, Field


class CitationItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    citation_type: str = Field(..., description="ENTITY | EVIDENCE | GRAPH | ANALYTICS | ANOMALY | TIMELINE")
    target_id: str = Field(..., description="ID or key of the referenced item")
    label: str = Field(..., description="Human-readable citation title/label")
    source: str | None = Field(default=None, description="Original source file or record")
    row: int | None = Field(default=None, description="Source row number if applicable")
    metadata: dict[str, Any] | None = Field(default=None, description="Additional provenance fields")


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=2000, description="User question about the case")
    conversation_id: uuid.UUID | None = Field(default=None, description="Optional conversation ID for history context")


class AssistantResponse(BaseModel):
    answer: str = Field(..., description="Grounded, evidence-backed answer")
    confidence: str = Field(default="HIGH", description="Retrieved evidence quality (HIGH, MEDIUM, LOW)")
    grounded: bool = Field(default=True, description="Whether answer is strictly grounded in case data")
    citations: list[CitationItem] = Field(default_factory=list, description="Explicit provenance citations")
    retrieval_summary: list[str] = Field(default_factory=list, description="Summary of tools and sources retrieved")
    limitations: list[str] = Field(default_factory=list, description="Analytical limitations or missing data notes")
    intent: str = Field(..., description="Identified question intent category")
    case_id: uuid.UUID = Field(..., description="Case UUID")
    conversation_id: uuid.UUID = Field(..., description="Conversation UUID")
    model: str = Field(..., description="LLM model or provider name")
    status: str = Field(default="COMPLETED", description="COMPLETED or AI_UNAVAILABLE")
    created_at: datetime.datetime = Field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc))


class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    conversation_id: uuid.UUID
    case_id: uuid.UUID
    role: str
    content: str
    intent: str | None = None
    citations: list[CitationItem] = Field(default_factory=list, alias="citations_json")
    model: str | None = None
    created_at: datetime.datetime


class ConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    case_id: uuid.UUID
    user_id: uuid.UUID
    title: str
    created_at: datetime.datetime
    updated_at: datetime.datetime
    messages: list[MessageResponse] = Field(default_factory=list)
