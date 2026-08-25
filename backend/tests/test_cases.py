import uuid
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.auth import Role, RoleName, User
from app.services.passwords import hash_password
from tests.test_authentication import PASSWORD, bearer

DEFAULT_PASSWORD = PASSWORD


def create_test_user(session: Session, username: str, role: RoleName, *, active: bool = True) -> User:
    role_record = session.scalar(select(Role).where(Role.name == role.value))
    if role_record is None:
        role_record = Role(name=role.value)
        session.add(role_record)
        session.flush()
    user = User(
        username=username,
        email=f"{username}@example.local",
        password_hash=hash_password(DEFAULT_PASSWORD),
        is_active=active,
        roles=[role_record],
    )
    session.add(user)
    session.commit()
    return user


def login_user(client: TestClient, identifier: str) -> str:
    response = client.post("/api/v1/auth/login", json={"identifier": identifier, "password": DEFAULT_PASSWORD})
    assert response.status_code == 200, f"Login failed for {identifier}: {response.text}"
    return response.json()["access_token"]


def test_analyst_and_admin_can_create_case(client: TestClient, db: Session) -> None:
    user = create_test_user(db, "analyst_1", RoleName.ANALYST)
    analyst_token = login_user(client, user.username)

    response = client.post(
        "/api/v1/cases",
        headers=bearer(analyst_token),
        json={
            "name": "Financial Investigation Alpha",
            "description": "Analyzing suspicious transfers across synthetic accounts.",
            "investigation_type": "FINANCIAL_CRIME",
            "priority": "HIGH",
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Financial Investigation Alpha"
    assert data["case_id"].startswith("CASE-")
    assert data["status"] == "NEW"
    assert data["priority"] == "HIGH"
    assert data["investigation_type"] == "FINANCIAL_CRIME"
    assert len(data["members"]) == 1
    assert data["members"][0]["role"] == "LEAD"

    admin_user = create_test_user(db, "admin_1", RoleName.ADMIN)
    admin_token = login_user(client, admin_user.username)
    admin_resp = client.post(
        "/api/v1/cases",
        headers=bearer(admin_token),
        json={"name": "Admin Case Beta", "priority": "CRITICAL"},
    )
    assert admin_resp.status_code == 201


def test_viewer_cannot_create_update_or_archive_case(client: TestClient, db: Session) -> None:
    analyst = create_test_user(db, "analyst_owner", RoleName.ANALYST)
    analyst_token = login_user(client, analyst.username)
    case_resp = client.post(
        "/api/v1/cases",
        headers=bearer(analyst_token),
        json={"name": "Target Case"},
    )
    case_id = case_resp.json()["case_id"]

    viewer = create_test_user(db, "viewer_user", RoleName.VIEWER)
    viewer_token = login_user(client, viewer.username)

    create_fail = client.post("/api/v1/cases", headers=bearer(viewer_token), json={"name": "Fail"})
    update_fail = client.patch(
        f"/api/v1/cases/{case_id}", headers=bearer(viewer_token), json={"name": "Hacked"}
    )
    archive_fail = client.delete(f"/api/v1/cases/{case_id}", headers=bearer(viewer_token))

    assert create_fail.status_code == 403
    assert update_fail.status_code == 403
    assert archive_fail.status_code == 403


def test_unauthenticated_request_is_rejected(client: TestClient) -> None:
    assert client.get("/api/v1/cases").status_code == 401
    assert client.post("/api/v1/cases", json={"name": "Unauth"}).status_code == 401


def test_idor_unauthorized_user_cannot_access_update_archive_or_manage_another_users_case(
    client: TestClient, db: Session
) -> None:
    analyst_a = create_test_user(db, "analyst_a", RoleName.ANALYST)
    token_a = login_user(client, analyst_a.username)

    analyst_b = create_test_user(db, "analyst_b", RoleName.ANALYST)
    token_b = login_user(client, analyst_b.username)

    case_a = client.post(
        "/api/v1/cases", headers=bearer(token_a), json={"name": "Private Case A"}
    ).json()
    case_id_a = case_a["case_id"]

    # Analyst B attempts unauthorized access to Case A
    get_b = client.get(f"/api/v1/cases/{case_id_a}", headers=bearer(token_b))
    patch_b = client.patch(
        f"/api/v1/cases/{case_id_a}", headers=bearer(token_b), json={"name": "Tampered"}
    )
    delete_b = client.delete(f"/api/v1/cases/{case_id_a}", headers=bearer(token_b))
    add_member_b = client.post(
        f"/api/v1/cases/{case_id_a}/members",
        headers=bearer(token_b),
        json={"user_id": str(analyst_b.id), "role": "INVESTIGATOR"},
    )

    assert get_b.status_code == 403
    assert patch_b.status_code == 403
    assert delete_b.status_code == 403
    assert add_member_b.status_code == 403


def test_case_membership_grant_update_role_and_removal(
    client: TestClient, db: Session
) -> None:
    owner = create_test_user(db, "owner_analyst", RoleName.ANALYST)
    owner_token = login_user(client, owner.username)

    member_user = create_test_user(db, "member_analyst", RoleName.ANALYST)
    member_token = login_user(client, member_user.username)

    case = client.post(
        "/api/v1/cases", headers=bearer(owner_token), json={"name": "Team Case"}
    ).json()
    case_id = case["case_id"]

    # Member initially has no access
    assert client.get(f"/api/v1/cases/{case_id}", headers=bearer(member_token)).status_code == 403

    # Owner adds member as INVESTIGATOR
    add_resp = client.post(
        f"/api/v1/cases/{case_id}/members",
        headers=bearer(owner_token),
        json={"user_id": str(member_user.id), "role": "INVESTIGATOR"},
    )
    assert add_resp.status_code == 201
    assert len(add_resp.json()) == 2

    # Member can now read and update case
    assert client.get(f"/api/v1/cases/{case_id}", headers=bearer(member_token)).status_code == 200
    update_resp = client.patch(
        f"/api/v1/cases/{case_id}", headers=bearer(member_token), json={"description": "Updated by member"}
    )
    assert update_resp.status_code == 200

    # Owner updates member role to VIEWER
    role_resp = client.patch(
        f"/api/v1/cases/{case_id}/members/{member_user.id}",
        headers=bearer(owner_token),
        json={"role": "VIEWER"},
    )
    assert role_resp.status_code == 200

    # Member can read but cannot update as VIEWER
    assert client.get(f"/api/v1/cases/{case_id}", headers=bearer(member_token)).status_code == 200
    assert (
        client.patch(
            f"/api/v1/cases/{case_id}", headers=bearer(member_token), json={"name": "Blocked Edit"}
        ).status_code
        == 403
    )

    # Owner removes member
    remove_resp = client.delete(
        f"/api/v1/cases/{case_id}/members/{member_user.id}", headers=bearer(owner_token)
    )
    assert remove_resp.status_code == 200
    assert len(remove_resp.json()) == 1

    # Member loses access completely
    assert client.get(f"/api/v1/cases/{case_id}", headers=bearer(member_token)).status_code == 403


def test_admin_can_access_and_manage_all_cases_globally(client: TestClient, db: Session) -> None:
    owner = create_test_user(db, "analyst_owner2", RoleName.ANALYST)
    owner_token = login_user(client, owner.username)

    admin = create_test_user(db, "admin_user2", RoleName.ADMIN)
    admin_token = login_user(client, admin.username)

    case = client.post(
        "/api/v1/cases", headers=bearer(owner_token), json={"name": "Analyst Case"}
    ).json()
    case_id = case["case_id"]

    # Admin can get, update, and manage members even without explicit membership
    assert client.get(f"/api/v1/cases/{case_id}", headers=bearer(admin_token)).status_code == 200
    assert (
        client.patch(
            f"/api/v1/cases/{case_id}", headers=bearer(admin_token), json={"priority": "CRITICAL"}
        ).status_code
        == 200
    )


def test_archived_case_attributes_cannot_be_modified_unless_reopened(
    client: TestClient, db: Session
) -> None:
    owner = create_test_user(db, "analyst_archiver", RoleName.ANALYST)
    token = login_user(client, owner.username)

    case = client.post(
        "/api/v1/cases", headers=bearer(token), json={"name": "Case To Archive"}
    ).json()
    case_id = case["case_id"]

    # Archive case
    client.delete(f"/api/v1/cases/{case_id}", headers=bearer(token))

    # Attempting to modify attributes while archived should fail with 400 ARCHIVED_CASE_IMMUTABLE
    update_fail = client.patch(
        f"/api/v1/cases/{case_id}", headers=bearer(token), json={"name": "New Name"}
    )
    assert update_fail.status_code == 400
    assert update_fail.json()["error"]["code"] == "ARCHIVED_CASE_IMMUTABLE"

    # Reopening to ACTIVE succeeds
    reopen_resp = client.patch(
        f"/api/v1/cases/{case_id}", headers=bearer(token), json={"status": "ACTIVE"}
    )
    assert reopen_resp.status_code == 200
    assert reopen_resp.json()["status"] == "ACTIVE"


def test_case_list_scopes_cases_by_membership_for_non_admins(
    client: TestClient, db: Session
) -> None:
    user1 = create_test_user(db, "analyst_list1", RoleName.ANALYST)
    token1 = login_user(client, user1.username)

    user2 = create_test_user(db, "analyst_list2", RoleName.ANALYST)
    token2 = login_user(client, user2.username)

    admin = create_test_user(db, "admin_list", RoleName.ADMIN)
    admin_token = login_user(client, admin.username)

    client.post("/api/v1/cases", headers=bearer(token1), json={"name": "User 1 Case"})
    client.post("/api/v1/cases", headers=bearer(token2), json={"name": "User 2 Case"})

    list1 = client.get("/api/v1/cases", headers=bearer(token1)).json()
    list2 = client.get("/api/v1/cases", headers=bearer(token2)).json()
    list_admin = client.get("/api/v1/cases", headers=bearer(admin_token)).json()

    assert list1["total"] == 1
    assert list1["items"][0]["name"] == "User 1 Case"

    assert list2["total"] == 1
    assert list2["items"][0]["name"] == "User 2 Case"

    assert list_admin["total"] == 2
