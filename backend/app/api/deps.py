from collections.abc import Callable
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import ApplicationError
from app.models.auth import RoleName, User
from app.services.authentication import AuthenticationService

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    session: Annotated[Session, Depends(get_db)],
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise ApplicationError("AUTHENTICATION_REQUIRED", "Authentication is required.", 401, {"WWW-Authenticate": "Bearer"})
    return AuthenticationService(session, get_settings()).current_user(credentials.credentials)


def has_role_access(user: User, required_role: RoleName) -> bool:
    assigned = {RoleName(role.name) for role in user.roles}
    if RoleName.ADMIN in assigned:
        return True
    if required_role == RoleName.VIEWER:
        return bool(assigned & {RoleName.VIEWER, RoleName.ANALYST})
    return required_role in assigned


def require_role(required_role: RoleName) -> Callable[..., User]:
    def dependency(user: Annotated[User, Depends(get_current_user)]) -> User:
        if not has_role_access(user, required_role):
            raise ApplicationError("INSUFFICIENT_PERMISSIONS", "You do not have permission to perform this action.", 403)
        return user

    return dependency
