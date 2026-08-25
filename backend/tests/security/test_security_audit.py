import uuid
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.auth import Role, RoleName, User
from app.models.case import Case, CaseMember, CaseMemberRole, CaseStatus
from app.models.entity import CanonicalEntity
from app.models.evidence import Evidence, SourceType
from app.models.findings import FindingSeverity, FindingStatus, FindingType
from app.repositories.findings import FindingRepository
from app.services.finding_validator import FindingValidator
from app.services.passwords import hash_password
from app.core.errors import ApplicationError
from tests.test_authentication import PASSWORD, bearer

DEFAULT_PASSWORD = PASSWORD


def create_user(db: Session, username: str, role_name: RoleName) -> User:
    role = db.scalar(select(Role).where(Role.name == role_name.value))
    if not role:
        role = Role(name=role_name.value)
        db.add(role)
        db.flush()
    user = User(
        username=username,
        email=f"{username}@example.local",
        password_hash=hash_password(DEFAULT_PASSWORD),
        is_active=True,
        roles=[role],
    )
    db.add(user)
    db.commit()
    return user


def login(client: TestClient, username: str) -> str:
    res = client.post("/api/v1/auth/login", json={"identifier": username, "password": DEFAULT_PASSWORD})
    assert res.status_code == 200
    return res.json()["access_token"]


@pytest.fixture(autouse=True)
def setup_db(client: TestClient):
    pass


@pytest.fixture
def case_a(db: Session) -> Case:
    u = create_user(db, f"lead_a_{uuid.uuid4().hex[:4]}", RoleName.ANALYST)
    c = Case(
        id=uuid.uuid4(),
        case_id=f"CASE-{uuid.uuid4().hex[:4].upper()}",
        name="Case Alpha",
        description="Case Alpha for Security Testing",
        investigation_type="FINANCIAL",
        priority="HIGH",
        status=CaseStatus.ACTIVE.value,
        created_by_id=u.id,
    )
    db.add(c)
    db.commit()
    m = CaseMember(case_id=c.id, user_id=u.id, role=CaseMemberRole.LEAD.value)
    db.add(m)
    db.commit()
    return c


@pytest.fixture
def case_b(db: Session) -> Case:
    u = create_user(db, f"lead_b_{uuid.uuid4().hex[:4]}", RoleName.ANALYST)
    c = Case(
        id=uuid.uuid4(),
        case_id=f"CASE-{uuid.uuid4().hex[:4].upper()}",
        name="Case Beta",
        description="Case Beta for Security Testing",
        investigation_type="CYBER",
        priority="LOW",
        status=CaseStatus.ACTIVE.value,
        created_by_id=u.id,
    )
    db.add(c)
    db.commit()
    m = CaseMember(case_id=c.id, user_id=u.id, role=CaseMemberRole.LEAD.value)
    db.add(m)
    db.commit()
    return c


# 1. Health Diagnostics Secret Masking Audit
def test_health_and_diagnostics_security(client: TestClient):
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    data = res.json()
    text_content = str(data)

    assert "password" not in text_content.lower()
    assert "secret" not in text_content.lower()
    assert "postgres://" not in text_content
    assert "bolt://" not in text_content
    assert "status" in data


# 2. Complete IDOR & Case Isolation Audit
def test_idor_case_isolation_across_all_modules(client: TestClient, db: Session, case_a: Case, case_b: Case):
    user_b = create_user(db, f"user_b_{uuid.uuid4().hex[:4]}", RoleName.ANALYST)
    m = CaseMember(case_id=case_b.id, user_id=user_b.id, role=CaseMemberRole.LEAD.value)
    db.add(m)
    db.commit()

    token_b = login(client, user_b.username)
    headers = bearer(token_b)

    # User B attempting to access Case A resources
    assert client.get(f"/api/v1/cases/{case_a.id}/evidence", headers=headers).status_code == 403
    assert client.get(f"/api/v1/cases/{case_a.id}/entities", headers=headers).status_code == 403
    assert client.get(f"/api/v1/cases/{case_a.id}/graph", headers=headers).status_code == 403
    assert client.get(f"/api/v1/cases/{case_a.id}/analytics/overview", headers=headers).status_code == 403
    assert client.get(f"/api/v1/cases/{case_a.id}/anomalies/summary", headers=headers).status_code == 403
    assert client.get(f"/api/v1/cases/{case_a.id}/findings", headers=headers).status_code == 403
    assert client.get(f"/api/v1/cases/{case_a.id}/reports", headers=headers).status_code == 403


# 3. RBAC Viewer Read-Only Bounds Audit
def test_rbac_viewer_read_only_protection(client: TestClient, db: Session, case_a: Case):
    viewer = create_user(db, f"viewer_{uuid.uuid4().hex[:4]}", RoleName.VIEWER)
    m = CaseMember(case_id=case_a.id, user_id=viewer.id, role=CaseMemberRole.VIEWER.value)
    db.add(m)
    db.commit()

    token = login(client, viewer.username)
    headers = bearer(token)

    # Viewer allowed to read
    assert client.get(f"/api/v1/cases/{case_a.id}/findings", headers=headers).status_code == 200

    # Viewer blocked from mutating actions
    assert client.post(f"/api/v1/cases/{case_a.id}/findings/generate", json={}, headers=headers).status_code == 403
    assert client.post(f"/api/v1/cases/{case_a.id}/reports", json={}, headers=headers).status_code == 403


# 4. Prompt Injection Defense
def test_prompt_injection_defense(db: Session, case_a: Case):
    validator = FindingValidator(db)
    # FindingValidator blocks accusatory and malicious keywords
    with pytest.raises(ApplicationError) as exc:
        validator.validate_finding_data(
            case_a.id,
            FindingType.OTHER.value,
            FindingSeverity.HIGH.value,
            0.9,
            "Adversarial Title",
            "Subject is guilty of criminal fraud confirmed.",
        )
    assert exc.value.code == "ACCUSATORY_LANGUAGE_REJECTED"


# 5. Citation Spoofing & Cross-Case Reference Protection
def test_citation_spoofing_defense(db: Session, case_a: Case, case_b: Case):
    validator = FindingValidator(db)
    ent_b = CanonicalEntity(id=uuid.uuid4(), case_id=case_b.id, entity_id="ENT-B-99", canonical_name="B Entity", entity_type="ACCOUNT")
    db.add(ent_b)
    db.commit()

    # Attempting to cite entity from Case B in a finding for Case A
    with pytest.raises(ApplicationError) as exc:
        validator.validate_finding_data(
            case_a.id,
            FindingType.OTHER.value,
            FindingSeverity.MODERATE.value,
            0.8,
            "Citation Spoof Title",
            "Valid summary text",
            sources=[{"source_type": "ENTITY", "reference_id": "ENT-B-99"}],
        )
    assert exc.value.code == "CROSS_CASE_CITATION_REJECTED"


# 6. Safe Error Response Envelope Audit
def test_unhandled_exception_sanitization(client: TestClient):
    # Triggers validation exception handler
    res = client.post("/api/v1/auth/login", json={"invalid_field": "bad"})
    assert res.status_code == 422
    data = res.json()

    assert "code" in data
    assert data["code"] == "VALIDATION_ERROR"
    assert "request_id" in data
    assert "Traceback" not in str(data)
    assert "SELECT " not in str(data)
