from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import ApplicationError
from app.models.auth import RefreshToken, User
from app.repositories.auth import AuthRepository
from app.schemas.auth import AuthenticatedUser, SessionResponse
from app.services.passwords import verify_password
from app.services.tokens import TokenService


class AuthenticationService:
    def __init__(self, session: Session, settings: Settings) -> None:
        self._repository = AuthRepository(session)
        self._tokens = TokenService(settings)
        self._settings = settings

    def login(self, identifier: str, password: str) -> tuple[SessionResponse, str]:
        user = self._repository.find_user_by_identifier(identifier)
        if user is None or not user.is_active or not verify_password(password, user.password_hash):
            raise ApplicationError(
                "INVALID_CREDENTIALS", "Invalid username/email or password.", 401, {"WWW-Authenticate": "Bearer"}
            )
        self._repository.update_last_login(user)
        return self._new_session(user)

    def refresh(self, refresh_token: str) -> tuple[SessionResponse, str]:
        claims = self._tokens.decode(refresh_token, "refresh")
        token_record = self._repository.find_refresh_token(self._tokens.fingerprint(refresh_token))
        if (
            token_record is None
            or token_record.revoked_at is not None
            or _as_utc(token_record.expires_at) < datetime.now(UTC)
            or token_record.jti != claims.jti
        ):
            raise ApplicationError("INVALID_TOKEN", "Authentication credentials are invalid or expired.", 401)
        user = self._repository.find_user_by_id(claims.user_id)
        if user is None or not user.is_active:
            raise ApplicationError("INVALID_TOKEN", "Authentication credentials are invalid or expired.", 401)
        return self._new_session(user)

    def logout(self, refresh_token: str | None) -> None:
        if not refresh_token:
            return
        try:
            self._tokens.decode(refresh_token, "refresh")
        except ApplicationError:
            return
        token_record = self._repository.find_refresh_token(self._tokens.fingerprint(refresh_token))
        if token_record is not None and token_record.revoked_at is None:
            self._repository.revoke_refresh_token(token_record)

    def current_user(self, access_token: str) -> User:
        claims = self._tokens.decode(access_token, "access")
        user = self._repository.find_user_by_id(claims.user_id)
        if user is None or not user.is_active:
            raise ApplicationError("INVALID_TOKEN", "Authentication credentials are invalid or expired.", 401)
        return user

    def _new_session(self, user: User) -> tuple[SessionResponse, str]:
        refresh_token = self._tokens.create_refresh_token(user.id)
        refresh_claims = self._tokens.decode(refresh_token, "refresh")
        self._repository.save_refresh_token(
            RefreshToken(
                user_id=user.id,
                token_hash=self._tokens.fingerprint(refresh_token),
                jti=refresh_claims.jti or "",
                expires_at=datetime.now(UTC) + timedelta(days=self._settings.refresh_token_days),
            )
        )
        return (
            SessionResponse(
                access_token=self._tokens.create_access_token(user.id),
                expires_in=self._settings.access_token_minutes * 60,
                user=to_authenticated_user(user),
            ),
            refresh_token,
        )


def to_authenticated_user(user: User) -> AuthenticatedUser:
    return AuthenticatedUser(
        id=user.id,
        username=user.username,
        email=user.email,
        roles=sorted(role.name for role in user.roles),
        is_active=user.is_active,
        last_login_at=user.last_login_at,
    )


def _as_utc(value: datetime) -> datetime:
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)
