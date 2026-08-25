from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_role
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.models.auth import RoleName, User
from app.schemas.auth import AuthenticatedUser, LoginRequest, MessageResponse, SessionResponse
from app.services.authentication import AuthenticationService, to_authenticated_user

router = APIRouter(prefix="/auth")


def set_refresh_cookie(response: Response, refresh_token: str, settings: Settings) -> None:
    response.set_cookie(
        key=settings.auth_cookie_name,
        value=refresh_token,
        httponly=True,
        secure=settings.auth_cookie_secure,
        samesite="lax",
        max_age=settings.refresh_token_days * 24 * 60 * 60,
        path="/api/v1/auth",
    )


@router.post("/login", response_model=SessionResponse)
def login(payload: LoginRequest, response: Response, session: Annotated[Session, Depends(get_db)], settings: Annotated[Settings, Depends(get_settings)]) -> SessionResponse:
    result, refresh_token = AuthenticationService(session, settings).login(payload.identifier, payload.password)
    set_refresh_cookie(response, refresh_token, settings)
    return result


@router.post("/refresh", response_model=SessionResponse)
def refresh(response: Response, session: Annotated[Session, Depends(get_db)], settings: Annotated[Settings, Depends(get_settings)], refresh_token: Annotated[str | None, Cookie(alias="investigraph_refresh")] = None) -> SessionResponse:
    result, new_refresh_token = AuthenticationService(session, settings).refresh(refresh_token or "")
    set_refresh_cookie(response, new_refresh_token, settings)
    return result


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response, session: Annotated[Session, Depends(get_db)], settings: Annotated[Settings, Depends(get_settings)], refresh_token: Annotated[str | None, Cookie(alias="investigraph_refresh")] = None) -> Response:
    AuthenticationService(session, settings).logout(refresh_token)
    response.delete_cookie(settings.auth_cookie_name, path="/api/v1/auth")
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get("/me", response_model=AuthenticatedUser)
def me(user: Annotated[User, Depends(get_current_user)]) -> AuthenticatedUser:
    return to_authenticated_user(user)


@router.get("/test/viewer", response_model=MessageResponse, summary="Development RBAC test endpoint")
def viewer_test(_: Annotated[User, Depends(require_role(RoleName.VIEWER))]) -> MessageResponse:
    return MessageResponse(message="Viewer-level access granted.")


@router.get("/test/analyst", response_model=MessageResponse, summary="Development RBAC test endpoint")
def analyst_test(_: Annotated[User, Depends(require_role(RoleName.ANALYST))]) -> MessageResponse:
    return MessageResponse(message="Analyst-level access granted.")


@router.get("/test/admin", response_model=MessageResponse, summary="Development RBAC test endpoint")
def admin_test(_: Annotated[User, Depends(require_role(RoleName.ADMIN))]) -> MessageResponse:
    return MessageResponse(message="Administrator-level access granted.")
