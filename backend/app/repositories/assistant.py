import uuid
from typing import Any
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.assistant import AssistantConversation, AssistantMessage


class AssistantRepository:
    """Repository for managing assistant conversations and messages."""

    def create_conversation(
        self, db: Session, case_id: uuid.UUID, user_id: uuid.UUID, title: str = "New Investigation Session"
    ) -> AssistantConversation:
        conv = AssistantConversation(case_id=case_id, user_id=user_id, title=title)
        db.add(conv)
        db.commit()
        db.refresh(conv)
        return conv

    def get_conversation(self, db: Session, conversation_id: uuid.UUID) -> AssistantConversation | None:
        stmt = select(AssistantConversation).where(AssistantConversation.id == conversation_id)
        return db.scalars(stmt).first()

    def get_conversations_for_case(
        self, db: Session, case_id: uuid.UUID, user_id: uuid.UUID
    ) -> list[AssistantConversation]:
        stmt = (
            select(AssistantConversation)
            .where(
                AssistantConversation.case_id == case_id,
                AssistantConversation.user_id == user_id,
            )
            .order_by(AssistantConversation.updated_at.desc())
        )
        return list(db.scalars(stmt).all())

    def delete_conversation(self, db: Session, conversation_id: uuid.UUID) -> bool:
        conv = self.get_conversation(db, conversation_id)
        if not conv:
            return False
        db.delete(conv)
        db.commit()
        return True

    def add_message(
        self,
        db: Session,
        conversation_id: uuid.UUID,
        case_id: uuid.UUID,
        role: str,
        content: str,
        intent: str | None = None,
        citations_json: list[dict[str, Any]] | None = None,
        model: str | None = None,
    ) -> AssistantMessage:
        msg = AssistantMessage(
            conversation_id=conversation_id,
            case_id=case_id,
            role=role,
            content=content,
            intent=intent,
            citations_json=citations_json or [],
            model=model,
        )
        db.add(msg)
        db.commit()
        db.refresh(msg)
        return msg
