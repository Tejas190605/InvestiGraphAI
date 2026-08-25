import pytest
import uuid
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.case import Case, CaseStatus
from app.models.auth import User, Role, RoleName
from app.models.findings import FindingType, FindingSeverity, FindingStatus
from app.repositories.findings import FindingRepository
from app.services.finding_engine import FindingEngine
from app.core.config import Settings
from app.services.passwords import hash_password
from fastapi.testclient import TestClient


@pytest.fixture(autouse=True)
def setup_db(client: TestClient):
    pass


def test_golden_findings_eval(db: Session):
    role = db.scalar(select(Role).where(Role.name == RoleName.ANALYST.value))
    if not role:
        role = Role(name=RoleName.ANALYST.value)
        db.add(role)
        db.flush()
    u = User(username=f"eval_analyst_{uuid.uuid4().hex[:4]}", email="eval@test.local", password_hash=hash_password("Pass123!"), is_active=True, roles=[role])
    db.add(u)
    db.commit()

    c = Case(id=uuid.uuid4(), case_id=f"CASE-{uuid.uuid4().hex[:4].upper()}", name="Golden Eval Case", created_by_id=u.id)
    db.add(c)
    db.commit()

    repo = FindingRepository(db)
    fp = repo.calculate_fingerprint(c.id, FindingType.HIGH_CENTRALITY.value, "ENT-GOLDEN-1")

    # Verify initial creation
    f1 = repo.create(c.id, "Golden Finding 1", "Summary 1", FindingType.HIGH_CENTRALITY.value, fingerprint=fp)
    assert f1.finding_type == FindingType.HIGH_CENTRALITY.value

    # Verify deduplication
    f2_dup = repo.find_by_fingerprint(c.id, fp)
    assert f2_dup is not None
    assert f2_dup.id == f1.id
