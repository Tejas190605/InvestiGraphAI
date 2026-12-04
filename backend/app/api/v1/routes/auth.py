from typing import Annotated
import secrets

from fastapi import APIRouter, Cookie, Depends, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_role
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.models.auth import Role, RoleName, User
from app.models.case import Case, CaseMember, CaseMemberRole, CasePriority, CaseStatus
from app.models.entity import CanonicalEntity, EntityStatus
from app.schemas.auth import AuthenticatedUser, LoginRequest, MessageResponse, SessionResponse
from app.services.authentication import AuthenticationService, to_authenticated_user
from app.services.passwords import hash_password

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


@router.post("/demo-session", response_model=SessionResponse)
def demo_session(response: Response, session: Annotated[Session, Depends(get_db)], settings: Annotated[Settings, Depends(get_settings)]) -> SessionResponse:
    """Create or resume a restricted non-admin Analyst demo session with synthetic CASE-0042."""
    analyst_role = session.scalar(select(Role).where(Role.name == RoleName.ANALYST.value))
    if analyst_role is None:
        analyst_role = Role(name=RoleName.ANALYST.value)
        session.add(analyst_role)
        session.flush()

    demo_email = "demo_analyst@example.local"
    demo_user = session.scalar(select(User).where(User.email == demo_email))
    if demo_user is None:
        demo_user = User(
            username="demo_analyst",
            email=demo_email,
            password_hash=hash_password(secrets.token_urlsafe(32)),
            roles=[analyst_role],
        )
        session.add(demo_user)
        session.flush()

    demo_case = session.scalar(select(Case).where(Case.case_id == "CASE-0042"))
    if demo_case is None:
        demo_case = Case(
            case_id="CASE-0042",
            name="Operation ShadowLink",
            description="Synthetic financial-transfer and entity-linkage demonstration case.",
            investigation_type="FINANCIAL_CRIME",
            priority=CasePriority.HIGH.value,
            status=CaseStatus.ACTIVE.value,
            created_by_id=demo_user.id,
        )
        session.add(demo_case)
        session.flush()
        session.add(CaseMember(case_id=demo_case.id, user_id=demo_user.id, role=CaseMemberRole.LEAD.value))

    if session.scalar(select(CanonicalEntity).where(CanonicalEntity.case_id == demo_case.id)) is None:
        session.add_all([
            CanonicalEntity(
                case_id=demo_case.id,
                entity_id="ENT-042-01",
                entity_type="PERSON",
                canonical_name="Vikram Mehta (Synthetic)",
                status=EntityStatus.CONFIRMED.value,
                confidence=0.96,
                metadata_json={"relationships": [
                    {"target": "ENT-042-02", "type": "OWNS"},
                    {"target": "ENT-042-03", "type": "TRANSFERRED_TO"},
                ]},
            ),
            CanonicalEntity(
                case_id=demo_case.id,
                entity_id="ENT-042-02",
                entity_type="ORGANIZATION",
                canonical_name="ShadowLink Holdings Ltd (Synthetic)",
                status=EntityStatus.CONFIRMED.value,
                confidence=0.94,
                metadata_json={"relationships": [{"target": "ENT-042-04", "type": "USES"}]},
            ),
            CanonicalEntity(
                case_id=demo_case.id,
                entity_id="ENT-042-03",
                entity_type="ACCOUNT",
                canonical_name="ACC-9941-SYNTH",
                status=EntityStatus.RESOLVED.value,
                confidence=0.91,
                metadata_json={"relationships": [{"target": "ENT-042-02", "type": "ASSOCIATED_WITH"}]},
            ),
            CanonicalEntity(
                case_id=demo_case.id,
                entity_id="ENT-042-04",
                entity_type="DOMAIN",
                canonical_name="shadowlink-demo.example",
                status=EntityStatus.RESOLVED.value,
                confidence=0.89,
                metadata_json={},
            ),
        ])

    session.commit()
    from app.services.demo_seed import ensure_demo_cases
    ensure_demo_cases(session, demo_user)
    result, refresh_token = AuthenticationService(session, settings)._new_session(demo_user)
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
