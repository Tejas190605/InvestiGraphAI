import uuid
from typing import Annotated
from fastapi import APIRouter, Depends, Path, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.config import Settings, get_settings
from app.core.errors import ApplicationError
from sqlalchemy import select
from app.models.auth import RoleName, User
from app.models.case import CaseMember, CaseMemberRole
from app.schemas.assistant import (
    AssistantResponse,
    ChatRequest,
    ConversationResponse,
)
from app.ai.assistant import AIAssistantService

router = APIRouter()


def _authorize_case_access(
    db: Session, case_id: uuid.UUID, user: User, allowed_roles: set[str] | None = None
) -> None:
    """Validate user case membership and authorization."""
    is_admin = any(r.name == RoleName.ADMIN or getattr(r, "name", None) == "ADMIN" for r in getattr(user, "roles", []))
    if is_admin:
        return

    membership = db.scalars(
        select(CaseMember).where(CaseMember.case_id == case_id, CaseMember.user_id == user.id)
    ).first()
    if not membership:
        raise ApplicationError(
            code="FORBIDDEN",
            message="You do not have access to this case.",
            status_code=status.HTTP_403_FORBIDDEN,
        )

    if allowed_roles and membership.role not in allowed_roles:
        raise ApplicationError(
            code="FORBIDDEN",
            message="Operation not allowed for your case role.",
            status_code=status.HTTP_403_FORBIDDEN,
        )


@router.post("/chat", response_model=AssistantResponse)
def chat_with_assistant(
    request_data: ChatRequest,
    case_id: Annotated[uuid.UUID, Path(description="Case UUID")],
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AssistantResponse:
    """Send a question to the AI Investigation Assistant for the active case."""
    _authorize_case_access(db, case_id, user)
    service = AIAssistantService(settings)
    return service.process_chat(
        db=db,
        case_id=case_id,
        user=user,
        question=request_data.question,
        conversation_id=request_data.conversation_id,
    )


@router.get("/conversations", response_model=list[ConversationResponse])
def list_conversations(
    case_id: Annotated[uuid.UUID, Path(description="Case UUID")],
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> list[ConversationResponse]:
    """List assistant chat conversations for the current case."""
    _authorize_case_access(db, case_id, user)
    service = AIAssistantService(settings)
    conversations = service.repo.get_conversations_for_case(db, case_id, user.id)
    return conversations


@router.get("/conversations/{conversation_id}", response_model=ConversationResponse)
def get_conversation_history(
    case_id: Annotated[uuid.UUID, Path(description="Case UUID")],
    conversation_id: Annotated[uuid.UUID, Path(description="Conversation UUID")],
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ConversationResponse:
    """Get complete message history for a conversation session."""
    _authorize_case_access(db, case_id, user)
    service = AIAssistantService(settings)
    conv = service.repo.get_conversation(db, conversation_id)
    if not conv or conv.case_id != case_id or conv.user_id != user.id:
        raise ApplicationError(
            "Conversation session not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            code="NOT_FOUND",
        )
    return conv


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    case_id: Annotated[uuid.UUID, Path(description="Case UUID")],
    conversation_id: Annotated[uuid.UUID, Path(description="Conversation UUID")],
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> None:
    """Delete a conversation session."""
    _authorize_case_access(db, case_id, user)
    service = AIAssistantService(settings)
    conv = service.repo.get_conversation(db, conversation_id)
    if not conv or conv.case_id != case_id or conv.user_id != user.id:
        raise ApplicationError(
            "Conversation session not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            code="NOT_FOUND",
        )
    service.repo.delete_conversation(db, conversation_id)
