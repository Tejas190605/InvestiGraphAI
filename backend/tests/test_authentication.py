from datetime import UTC, datetime, timedelta

import jwt
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.auth import RefreshToken, Role, RoleName, User
from app.services.passwords import hash_password, verify_password

PASSWORD = "Safe local test password 123!"


def create_user(session: Session, role: RoleName, *, active: bool = True) -> User:
    role_record = session.scalar(select(Role).where(Role.name == role.value))
    if role_record is None:
        role_record = Role(name=role.value)
        session.add(role_record)
        session.flush()
    user = User(
        username=role.value.lower(),
        email=f"{role.value.lower()}@example.local",
        password_hash=hash_password(PASSWORD),
        is_active=active,
        roles=[role_record],
    )
    session.add(user)
    session.commit()
    return user


def login(client: TestClient, role: RoleName) -> str:
    response = client.post("/api/v1/auth/login", json={"identifier": role.value.lower(), "password": PASSWORD})
    assert response.status_code == 200
    return response.json()["access_token"]


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_password_hashes_are_non_reversible_and_verify() -> None:
    password_hash = hash_password(PASSWORD)

    assert password_hash != PASSWORD
    assert verify_password(PASSWORD, password_hash)
    assert not verify_password("incorrect", password_hash)


def test_valid_login_sets_http_only_refresh_cookie_and_updates_user(client: TestClient, db: Session) -> None:
    user = create_user(db, RoleName.ANALYST)

    response = client.post("/api/v1/auth/login", json={"identifier": user.email, "password": PASSWORD})

    assert response.status_code == 200
    assert response.json()["user"]["email"] == user.email
    assert "HttpOnly" in response.headers["set-cookie"]
    db.expire_all()
    assert db.scalar(select(User).where(User.id == user.id)).last_login_at is not None
    assert db.scalar(select(RefreshToken).where(RefreshToken.user_id == user.id)).token_hash not in response.text


def test_invalid_credentials_and_inactive_users_receive_generic_failure(client: TestClient, db: Session) -> None:
    create_user(db, RoleName.VIEWER)
    invalid_username = client.post("/api/v1/auth/login", json={"identifier": "missing", "password": PASSWORD})
    invalid_password = client.post("/api/v1/auth/login", json={"identifier": "viewer", "password": "incorrect"})
    inactive = create_user(db, RoleName.ANALYST, active=False)
    inactive_response = client.post("/api/v1/auth/login", json={"identifier": inactive.username, "password": PASSWORD})

    assert invalid_username.status_code == invalid_password.status_code == inactive_response.status_code == 401
    assert invalid_username.json()["error"]["code"] == "INVALID_CREDENTIALS"
    assert invalid_username.json()["error"]["message"] == invalid_password.json()["error"]["message"] == inactive_response.json()["error"]["message"]


def test_me_rejects_missing_malformed_and_expired_tokens(client: TestClient, db: Session) -> None:
    user = create_user(db, RoleName.VIEWER)
    settings = get_settings()
    expired = jwt.encode({"sub": str(user.id), "type": "access", "iat": datetime.now(UTC) - timedelta(minutes=30), "exp": datetime.now(UTC) - timedelta(minutes=1)}, settings.jwt_secret, algorithm="HS256")

    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/auth/me", headers=bearer("not-a-token")).status_code == 401
    assert client.get("/api/v1/auth/me", headers=bearer(expired)).status_code == 401


def test_me_returns_authenticated_user(client: TestClient, db: Session) -> None:
    user = create_user(db, RoleName.VIEWER)
    response = client.get("/api/v1/auth/me", headers=bearer(login(client, RoleName.VIEWER)))

    assert response.status_code == 200
    assert response.json()["id"] == str(user.id)
    assert response.json()["roles"] == ["VIEWER"]


def test_role_hierarchy_is_enforced_at_the_api(client: TestClient, db: Session) -> None:
    for role in RoleName:
        create_user(db, role)
    expectations = {
        RoleName.ADMIN: [200, 200, 200],
        RoleName.ANALYST: [200, 200, 403],
        RoleName.VIEWER: [200, 403, 403],
    }

    for role, statuses in expectations.items():
        token = login(client, role)
        responses = [client.get(path, headers=bearer(token)).status_code for path in ["/api/v1/auth/test/viewer", "/api/v1/auth/test/analyst", "/api/v1/auth/test/admin"]]
        assert responses == statuses


def test_refresh_and_logout_revoke_the_server_side_refresh_token(client: TestClient, db: Session) -> None:
    create_user(db, RoleName.ANALYST)
    login(client, RoleName.ANALYST)
    refreshed = client.post("/api/v1/auth/refresh")
    assert refreshed.status_code == 200

    logout_response = client.post("/api/v1/auth/logout")
    assert logout_response.status_code == 204
    assert client.post("/api/v1/auth/refresh").status_code == 401


def test_expired_refresh_token_is_rejected(client: TestClient, db: Session) -> None:
    user = create_user(db, RoleName.VIEWER)
    settings = get_settings()
    expired = jwt.encode({"sub": str(user.id), "type": "refresh", "jti": "expired-test-token", "iat": datetime.now(UTC) - timedelta(days=9), "exp": datetime.now(UTC) - timedelta(days=1)}, settings.jwt_secret, algorithm="HS256")
    client.cookies.set(settings.auth_cookie_name, expired, path="/api/v1/auth")

    assert client.post("/api/v1/auth/refresh").status_code == 401
