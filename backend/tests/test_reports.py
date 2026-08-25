import datetime
import hashlib
import uuid
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.auth import Role, RoleName, User
from app.models.case import Case, CaseMember, CaseMemberRole, CaseStatus
from app.models.entity import CanonicalEntity
from app.models.evidence import Evidence, EvidenceRecord, SourceType
from app.models.reports import InvestigationReport, ReportStatus
from app.repositories.reports import ReportRepository
from app.services.passwords import hash_password
from app.services.pdf_generator import PDFReportGenerator
from app.services.report_builder import ReportBuilderService
from tests.test_authentication import PASSWORD, bearer

DEFAULT_PASSWORD = PASSWORD


def create_report_test_user(session: Session, username: str, role: RoleName = RoleName.ANALYST) -> User:
    role_record = session.scalar(select(Role).where(Role.name == role.value))
    if role_record is None:
        role_record = Role(name=role.value)
        session.add(role_record)
        session.flush()
    user = User(
        username=username,
        email=f"{username}@example.local",
        password_hash=hash_password(DEFAULT_PASSWORD),
        is_active=True,
        roles=[role_record],
    )
    session.add(user)
    session.commit()
    return user


def login_user(client: TestClient, identifier: str) -> str:
    response = client.post("/api/v1/auth/login", json={"identifier": identifier, "password": DEFAULT_PASSWORD})
    assert response.status_code == 200, f"Login failed for {identifier}: {response.text}"
    return response.json()["access_token"]


@pytest.fixture(autouse=True)
def setup_db(client: TestClient):
    pass


@pytest.fixture
def test_user(db: Session) -> User:
    uid = uuid.uuid4().hex[:6]
    return create_report_test_user(db, f"analyst_{uid}", RoleName.ANALYST)


@pytest.fixture
def viewer_user(db: Session) -> User:
    uid = uuid.uuid4().hex[:6]
    return create_report_test_user(db, f"viewer_{uid}", RoleName.VIEWER)


@pytest.fixture
def test_case(db: Session, test_user: User) -> Case:
    c = Case(
        id=uuid.uuid4(),
        case_id=f"CASE-{uuid.uuid4().hex[:4].upper()}",
        name="Operation ShadowLink Report Test",
        description="Testing Phase 10 investigation report pipeline",
        investigation_type="FINANCIAL",
        priority="HIGH",
        status=CaseStatus.ACTIVE.value,
        created_by_id=test_user.id,
    )
    db.add(c)
    db.commit()

    member = CaseMember(
        case_id=c.id,
        user_id=test_user.id,
        role=CaseMemberRole.LEAD.value,
    )
    db.add(member)
    db.commit()
    db.refresh(c)
    return c


@pytest.fixture
def sample_evidence(db: Session, test_case: Case, test_user: User):
    evd = Evidence(
        id=uuid.uuid4(),
        case_id=test_case.id,
        evidence_id="EVD-0001",
        filename="transactions_sample.csv",
        storage_path="/tmp/transactions_sample.csv",
        source_type=SourceType.TRANSACTION.value,
        evidence_type="CSV",
        record_count=2,
        file_hash="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        processing_status="PROCESSED",
        uploaded_by_id=test_user.id,
    )
    db.add(evd)
    db.commit()

    rec1 = EvidenceRecord(
        id=uuid.uuid4(),
        evidence_id=evd.id,
        case_id=test_case.id,
        source="transactions_sample.csv",
        source_type=SourceType.TRANSACTION.value,
        entity="ENT-0001",
        entity_type="ACCOUNT",
        target="ENT-0002",
        target_type="ACCOUNT",
        relationship="TRANSFERRED_TO",
        timestamp=datetime.datetime.now(datetime.timezone.utc),
        created_at=datetime.datetime.now(datetime.timezone.utc),
    )
    db.add(rec1)

    ent1 = CanonicalEntity(
        id=uuid.uuid4(),
        case_id=test_case.id,
        entity_id="ENT-0001",
        canonical_name="ACCOUNT-9901",
        entity_type="ACCOUNT",
        confidence=1.0,
    )
    db.add(ent1)
    db.commit()


def test_pdf_report_generator(test_case: Case):
    snapshot = {
        "report_meta": {
            "report_id": "RPT-0001",
            "version": 1,
            "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "generated_by": "analyst_test",
        },
        "case_overview": {
            "case_number": test_case.case_id,
            "name": test_case.name,
            "priority": "HIGH",
            "status": "ACTIVE",
            "investigation_type": "FINANCIAL",
            "created_at": "2026-08-25T12:00:00Z",
        },
        "evidence_count": 1,
        "evidence_inventory": [
            {
                "evidence_id": "EVD-0001",
                "filename": "transactions_sample.csv",
                "source_type": "TRANSACTION",
                "records_count": 2,
                "status": "PROCESSED",
                "sha256_hash": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            }
        ],
        "entity_count": 1,
        "entity_resolution_stats": {"total_entities": 1, "total_candidates": 0},
        "top_entities": [{"entity_id": "ENT-0001", "name": "ACCOUNT-9901", "type": "ACCOUNT", "confidence": 1.0}],
        "graph_overview": {"node_count": 1, "relationship_count": 1, "is_stale": False},
        "graph_analytics": {"engine": "networkx-fallback"},
        "anomaly_overview": {"total_scored": 1, "run_id": "ML-0001"},
        "top_anomalies": [{"entity_id": "ENT-0001", "name": "ACCOUNT-9901", "anomaly_score": 0.85, "investigation_priority": "HIGH", "risk_indicators": ["HIGH_VALUE_ACTIVITY"]}],
        "provenance_records": [{"record_id": "REC-001", "source": "tx.csv", "source_row": 1, "entity": "ENT-0001", "relationship": "TRANSFERRED_TO", "target": "ENT-0002"}],
        "ai_summary": {"available": True, "text": "Structured analytical summary for test case."},
        "ai_analysis_details": {"observations": ["Key entity ENT-0001 observed."]},
    }

    generator = PDFReportGenerator()
    pdf_bytes, report_hash = generator.generate_pdf(snapshot)

    assert isinstance(pdf_bytes, bytes)
    assert len(pdf_bytes) > 0
    assert len(report_hash) == 64
    assert hashlib.sha256(pdf_bytes).hexdigest() == report_hash


def test_report_builder_service(db: Session, test_case: Case, test_user: User, sample_evidence):
    settings = Settings(SECRET_KEY="test_secret")
    builder = ReportBuilderService(settings)

    report = builder.generate_report(
        db=db,
        case_id=test_case.id,
        user=test_user,
        title="Test Report",
        include_ai_summary=False,
    )

    assert report.status == ReportStatus.COMPLETED.value
    assert report.report_id.startswith("RPT-")
    assert report.version == 1
    assert report.report_hash is not None
    assert len(report.report_hash) == 64
    assert report.file_size > 0


def test_report_versioning(db: Session, test_case: Case, test_user: User):
    settings = Settings(SECRET_KEY="test_secret")
    builder = ReportBuilderService(settings)

    r1 = builder.generate_report(db, test_case.id, test_user, title="Report V1", include_ai_summary=False)
    r2 = builder.generate_report(db, test_case.id, test_user, title="Report V2", include_ai_summary=False)

    assert r1.version == 1
    assert r2.version == 2
    assert r1.report_id != r2.report_id


def test_report_repository_crud(db: Session, test_case: Case, test_user: User):
    repo = ReportRepository(db)
    r = InvestigationReport(
        id=uuid.uuid4(),
        case_id=test_case.id,
        report_id=repo.generate_next_report_id(),
        version=1,
        status=ReportStatus.COMPLETED.value,
        title="Repo Test Report",
        generated_by_id=test_user.id,
        generated_at=datetime.datetime.now(datetime.timezone.utc),
    )
    created = repo.create(r)
    assert created.id == r.id

    fetched = repo.get_by_id(r.id)
    assert fetched is not None
    assert fetched.title == "Repo Test Report"

    archived = repo.archive(r.id)
    assert archived.status == ReportStatus.ARCHIVED.value

    active_reports = repo.get_by_case(test_case.id, include_archived=False)
    assert len(active_reports) == 0


def test_report_api_routes(client: TestClient, db: Session, test_case: Case, test_user: User):
    token = login_user(client, test_user.username)
    headers = bearer(token)

    # 1. Create Report via API
    create_res = client.post(
        f"/api/v1/cases/{test_case.id}/reports",
        json={"title": "API Test Report", "include_ai_summary": False},
        headers=headers,
    )
    assert create_res.status_code == 201
    data = create_res.json()
    report_id = data["id"]
    report_human_id = data["report_id"]
    assert data["status"] == "COMPLETED"

    # 2. List Reports
    list_res = client.get(f"/api/v1/cases/{test_case.id}/reports", headers=headers)
    assert list_res.status_code == 200
    assert list_res.json()["total"] >= 1

    # 3. Get Report Detail
    detail_res = client.get(f"/api/v1/reports/{report_id}", headers=headers)
    assert detail_res.status_code == 200
    assert detail_res.json()["report_id"] == report_human_id

    # 4. Download PDF Report
    dl_res = client.get(f"/api/v1/reports/{report_id}/download", headers=headers)
    assert dl_res.status_code == 200
    assert dl_res.headers["content-type"] == "application/pdf"
    assert len(dl_res.content) > 0

    # 5. Archive Report
    arc_res = client.delete(f"/api/v1/reports/{report_id}", headers=headers)
    assert arc_res.status_code == 200
    assert arc_res.json()["status"] == "ARCHIVED"


def test_viewer_permission_restriction(client: TestClient, db: Session, test_case: Case, viewer_user: User):
    member = CaseMember(case_id=test_case.id, user_id=viewer_user.id, role=CaseMemberRole.VIEWER.value)
    db.add(member)
    db.commit()

    token = login_user(client, viewer_user.username)
    headers = bearer(token)

    # VIEWER cannot create report
    create_res = client.post(
        f"/api/v1/cases/{test_case.id}/reports",
        json={"title": "Viewer Report"},
        headers=headers,
    )
    assert create_res.status_code == 403


def test_idor_case_isolation(client: TestClient, db: Session, test_case: Case):
    other_user = create_report_test_user(db, f"unauth_{uuid.uuid4().hex[:4]}")
    token = login_user(client, other_user.username)
    headers = bearer(token)

    # Non-member cannot access case reports
    list_res = client.get(f"/api/v1/cases/{test_case.id}/reports", headers=headers)
    assert list_res.status_code == 403
