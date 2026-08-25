import hashlib
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
from jwt import InvalidTokenError

from app.core.config import Settings
from app.core.errors import ApplicationError


@dataclass(frozen=True)
class TokenClaims:
    user_id: UUID
    token_type: str
    jti: str | None


class TokenService:
    algorithm = "HS256"

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def create_access_token(self, user_id: UUID) -> str:
        return self._encode(user_id, "access", self._settings.access_token_minutes)

    def create_refresh_token(self, user_id: UUID) -> str:
        return self._encode(user_id, "refresh", self._settings.refresh_token_days * 24 * 60, secrets.token_urlsafe(32))

    def decode(self, token: str, expected_type: str) -> TokenClaims:
        secret = self._secret()
        try:
            payload = jwt.decode(token, secret, algorithms=[self.algorithm])
            if payload.get("type") != expected_type:
                raise InvalidTokenError("Unexpected token type")
            return TokenClaims(UUID(payload["sub"]), payload["type"], payload.get("jti"))
        except (InvalidTokenError, KeyError, ValueError) as exc:
            raise ApplicationError(
                "INVALID_TOKEN",
                "Authentication credentials are invalid or expired.",
                401,
                {"WWW-Authenticate": "Bearer"},
            ) from exc

    @staticmethod
    def fingerprint(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    def _encode(self, user_id: UUID, token_type: str, lifetime_minutes: int, jti: str | None = None) -> str:
        now = datetime.now(UTC)
        payload: dict[str, object] = {
            "sub": str(user_id),
            "type": token_type,
            "iat": now,
            "exp": now + timedelta(minutes=lifetime_minutes),
        }
        if jti:
            payload["jti"] = jti
        return jwt.encode(payload, self._secret(), algorithm=self.algorithm)

    def _secret(self) -> str:
        if not self._settings.jwt_secret or self._settings.jwt_secret.startswith("replace_"):
            raise ApplicationError("AUTH_CONFIGURATION_ERROR", "Authentication is not configured.", 503)
        return self._settings.jwt_secret
