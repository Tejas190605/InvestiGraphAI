from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import Select, select
from sqlalchemy.orm import Session, selectinload

from app.models.auth import RefreshToken, User


class AuthRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def find_user_by_identifier(self, identifier: str) -> User | None:
        statement: Select[tuple[User]] = (
            select(User)
            .options(selectinload(User.roles))
            .where((User.username == identifier) | (User.email == identifier.lower()))
        )
        return self._session.scalar(statement)

    def find_user_by_id(self, user_id: UUID) -> User | None:
        return self._session.scalar(select(User).options(selectinload(User.roles)).where(User.id == user_id))

    def save_refresh_token(self, token: RefreshToken) -> None:
        self._session.add(token)
        self._session.commit()

    def find_refresh_token(self, token_hash: str) -> RefreshToken | None:
        return self._session.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))

    def revoke_refresh_token(self, token: RefreshToken) -> None:
        token.revoked_at = datetime.now(UTC)
        self._session.commit()

    def update_last_login(self, user: User) -> None:
        user.last_login_at = datetime.now(UTC)
        self._session.commit()
