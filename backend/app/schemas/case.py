from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.case import CaseMemberRole, CasePriority, CaseStatus


class CaseCreate(BaseModel):
    name: str = Field(min_length=1, max_length=256)
    description: str | None = Field(default=None, max_length=2048)
    investigation_type: str = Field(default="GENERAL", min_length=1, max_length=64)
    priority: CasePriority = CasePriority.MEDIUM
    status: CaseStatus = CaseStatus.NEW
    case_id: str | None = Field(default=None, min_length=1, max_length=32)


class CaseUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=256)
    description: str | None = Field(default=None, max_length=2048)
    investigation_type: str | None = Field(default=None, min_length=1, max_length=64)
    priority: CasePriority | None = None
    status: CaseStatus | None = None


class CaseMemberAddRequest(BaseModel):
    user_id: UUID
    role: CaseMemberRole = CaseMemberRole.INVESTIGATOR


class CaseMemberRoleUpdateRequest(BaseModel):
    role: CaseMemberRole


class CaseMemberResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: UUID
    username: str
    email: str
    role: str
    joined_at: datetime


class CaseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    case_id: str
    name: str
    description: str | None
    investigation_type: str
    priority: str
    status: str
    created_by_id: UUID
    creator_username: str
    creator_email: str
    created_at: datetime
    updated_at: datetime
    members: list[CaseMemberResponse]


class CaseListResponse(BaseModel):
    items: list[CaseResponse]
    total: int
    page: int
    page_size: int
    pages: int
