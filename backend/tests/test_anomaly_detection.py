import datetime
import uuid
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
import pytest
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import ApplicationError
from app.models.anomaly import AnomalyScore, MLRun, MLRunStatus
from app.models.auth import RoleName, User
from app.models.case import Case, CaseMember, CaseMemberRole, CaseStatus
from app.models.entity import CanonicalEntity
from app.models.evidence import Evidence, EvidenceRecord, SourceType
from app.services.anomaly_detection import AnomalyDetectionService
from app.services.ml_features import MLFeatureExtractor


@pytest.fixture(autouse=True)
def setup_db(client: TestClient):
    """Ensure database manager and SQLite in-memory engine are initialized."""
    pass


@pytest.fixture
def test_user(client: TestClient, db: Session) -> User:
    uid = uuid.uuid4().hex[:6]
    user = User(
        id=uuid.uuid4(),
        username=f"analyst_{uid}",
        email=f"analyst_{uid}@example.com",
        password_hash="hashed_pw",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def viewer_user(client: TestClient, db: Session) -> User:
    uid = uuid.uuid4().hex[:6]
    user = User(
        id=uuid.uuid4(),
        username=f"viewer_{uid}",
        email=f"viewer_{uid}@example.com",
        password_hash="hashed_pw",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def test_case(client: TestClient, db: Session, test_user: User) -> Case:
    cid = uuid.uuid4().hex[:4]
    case = Case(
        id=uuid.uuid4(),
        case_id=f"CASE-ML-{cid}",
        name="ML Anomaly Test Case",
        description="Testing ML Anomaly Detection",
        created_by_id=test_user.id,
        status=CaseStatus.ACTIVE.value,
    )
    db.add(case)
    db.commit()

    cm = CaseMember(case_id=case.id, user_id=test_user.id, role=CaseMemberRole.LEAD.value)
    db.add(cm)
    db.commit()
    db.refresh(case)
    return case


@pytest.fixture
def sample_entities(db: Session, test_case: Case) -> list[CanonicalEntity]:
    entities = []
    for i in range(1, 8):
        ent = CanonicalEntity(
            id=uuid.uuid4(),
            case_id=test_case.id,
            entity_id=f"ENT-{i:03d}",
            entity_type="PERSON" if i <= 4 else "WALLET",
            canonical_name=f"Entity {i}",
            confidence=1.0,
            status="RESOLVED",
            created_at=datetime.datetime.now(datetime.timezone.utc),
            updated_at=datetime.datetime.now(datetime.timezone.utc),
        )
        db.add(ent)
        entities.append(ent)
    db.commit()

    # Add evidence records for high activity on Entity 1
    evd = Evidence(
        id=uuid.uuid4(),
        case_id=test_case.id,
        evidence_id="EVD-ML-001",
        filename="tx.csv",
        storage_path="/tmp/tx.csv",
        source_type=SourceType.TRANSACTION.value,
        file_hash="hash123",
        uploaded_by_id=test_case.created_by_id,
        created_at=datetime.datetime.now(datetime.timezone.utc),
        updated_at=datetime.datetime.now(datetime.timezone.utc),
    )
    db.add(evd)
    db.commit()

    # Add 12 transaction records involving Entity 1
    for k in range(12):
        rec = EvidenceRecord(
            id=uuid.uuid4(),
            evidence_id=evd.id,
            case_id=test_case.id,
            source="tx.csv",
            source_type=SourceType.TRANSACTION.value,
            entity="Entity 1",
            entity_type="PERSON",
            target=f"Entity {(k % 6) + 2}",
            target_type="PERSON",
            relationship="TRANSFERRED_TO",
            timestamp=datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=k),
            metadata_json={
                "sender": "Entity 1",
                "receiver": f"Entity {(k % 6) + 2}",
                "amount": 15000.0 if k < 3 else 2500.0,
            },
            created_at=datetime.datetime.now(datetime.timezone.utc),
        )
        db.add(rec)
    db.commit()

    return entities


def test_feature_extraction(client: TestClient, db: Session, test_case: Case, sample_entities: list[CanonicalEntity]):
    settings = Settings(SECRET_KEY="test_secret")
    extractor = MLFeatureExtractor(settings)
    entities, feature_matrix, entity_features, baselines = extractor.extract_case_features(db, test_case.id)

    assert len(entities) == 7
    assert feature_matrix.shape == (7, 15)
    assert len(entity_features) == 7
    assert "transaction_count" in baselines
    assert entity_features[0]["transaction_count"] == 12.0
    assert entity_features[0]["high_value_count"] == 3.0


def test_insufficient_data_handling(client: TestClient, db: Session, test_case: Case, test_user: User):
    # Only 3 entities
    for i in range(3):
        ent = CanonicalEntity(
            id=uuid.uuid4(),
            case_id=test_case.id,
            entity_id=f"ENT-SMALL-{i}",
            entity_type="PERSON",
            canonical_name=f"Small Entity {i}",
            created_at=datetime.datetime.now(datetime.timezone.utc),
            updated_at=datetime.datetime.now(datetime.timezone.utc),
        )
        db.add(ent)
    db.commit()

    settings = Settings(SECRET_KEY="test_secret")
    service = AnomalyDetectionService(settings)
    run, scores = service.run_analysis(db, test_case.id, test_user)

    assert run.status == MLRunStatus.INSUFFICIENT_DATA.value
    assert len(scores) == 0
    assert "below the minimum threshold" in run.error_message


def test_deterministic_isolation_forest_execution(
    client: TestClient, db: Session, test_case: Case, test_user: User, sample_entities: list[CanonicalEntity]
):
    settings = Settings(SECRET_KEY="test_secret")
    service = AnomalyDetectionService(settings)

    run1, scores1 = service.run_analysis(db, test_case.id, test_user)
    assert run1.status == MLRunStatus.COMPLETED.value
    assert len(scores1) == 7

    # Execute second run on identical data
    run2, scores2 = service.run_analysis(db, test_case.id, test_user)
    assert run2.status == MLRunStatus.COMPLETED.value

    # Verify deterministic reproducibility
    scores1_by_ent = {str(s.entity_id): s.anomaly_score for s in scores1}
    scores2_by_ent = {str(s.entity_id): s.anomaly_score for s in scores2}

    for ent_id, sc1 in scores1_by_ent.items():
        assert sc1 == scores2_by_ent[ent_id]


def test_risk_indicators_and_priority_scoring(
    client: TestClient, db: Session, test_case: Case, test_user: User, sample_entities: list[CanonicalEntity]
):
    settings = Settings(SECRET_KEY="test_secret")
    service = AnomalyDetectionService(settings)
    run, scores = service.run_analysis(db, test_case.id, test_user)

    ent1_score = next(s for s in scores if s.entity_id == sample_entities[0].id)
    assert ent1_score.investigation_score > 0.0
    assert len(ent1_score.indicators_json) >= 1
    assert any(ind["code"] == "HIGH_VALUE_ACTIVITY" for ind in ent1_score.indicators_json)
    assert any(ind["code"] == "RAPID_TRANSACTION_BURST" for ind in ent1_score.indicators_json)


def test_case_summary_api_contract(
    client: TestClient, db: Session, test_case: Case, test_user: User, sample_entities: list[CanonicalEntity]
):
    settings = Settings(SECRET_KEY="test_secret")
    service = AnomalyDetectionService(settings)
    service.run_analysis(db, test_case.id, test_user)

    summary = service.get_case_summary(db, test_case.id, test_user)
    assert summary.case_id == test_case.id
    assert summary.total_entities_analyzed == 7
    assert summary.latest_run is not None
    assert len(summary.priority_distribution) > 0
    assert len(summary.top_anomalous_entities) > 0


def test_entity_anomaly_detail(
    client: TestClient, db: Session, test_case: Case, test_user: User, sample_entities: list[CanonicalEntity]
):
    settings = Settings(SECRET_KEY="test_secret")
    service = AnomalyDetectionService(settings)
    service.run_analysis(db, test_case.id, test_user)

    detail = service.get_entity_anomaly_detail(db, test_case.id, sample_entities[0].id, test_user)
    assert detail.entity_id == sample_entities[0].id
    assert len(detail.feature_deviations) > 0
    assert len(detail.explanations) > 0


def test_idor_authorization(
    client: TestClient, db: Session, test_case: Case, sample_entities: list[CanonicalEntity]
):
    other_user = User(
        id=uuid.uuid4(),
        username="other_analyst",
        email="other@example.com",
        password_hash="pw",
        is_active=True,
    )
    db.add(other_user)
    db.commit()

    settings = Settings(SECRET_KEY="test_secret")
    service = AnomalyDetectionService(settings)

    with pytest.raises(ApplicationError) as exc_info:
        service.get_case_summary(db, test_case.id, other_user)
    assert exc_info.value.status_code == 403


def test_historical_ml_runs_retrieval(
    client: TestClient, db: Session, test_case: Case, test_user: User, sample_entities: list[CanonicalEntity]
):
    settings = Settings(SECRET_KEY="test_secret")
    service = AnomalyDetectionService(settings)

    service.run_analysis(db, test_case.id, test_user)
    service.run_analysis(db, test_case.id, test_user)

    runs = service.repo.get_ml_runs_for_case(db, test_case.id)
    assert len(runs) == 2


def test_isolation_forest_score_direction_mathematical_proof(
    client: TestClient, db: Session, test_case: Case, test_user: User, sample_entities: list[CanonicalEntity]
):
    """Prove that lower raw_score (more anomalous) -> higher application anomaly_score."""
    settings = Settings(SECRET_KEY="test_secret")
    service = AnomalyDetectionService(settings)
    run, scores = service.run_analysis(db, test_case.id, test_user)

    # Sort scores by raw_score ascending (most anomalous to most normal)
    sorted_by_raw = sorted(scores, key=lambda s: s.raw_score)
    most_anomalous = sorted_by_raw[0]
    most_normal = sorted_by_raw[-1]

    # Lower raw score must map to HIGHER anomaly score
    assert most_anomalous.raw_score < most_normal.raw_score
    assert most_anomalous.anomaly_score > most_normal.anomaly_score
    assert most_anomalous.anomaly_score == 1.0
    assert most_normal.anomaly_score == 0.0


def test_investigation_priority_formula_and_boundaries():
    """Verify combined score calculation, clamping, and priority boundaries."""
    settings = Settings(SECRET_KEY="test_secret")
    service = AnomalyDetectionService(settings)

    # Boundary tests for priorities
    # LOW: 0.00 to 0.24
    score_low, priority_low = service._compute_investigation_score(0.10, [], {})
    assert priority_low.value == "LOW"
    assert 0.0 <= score_low <= 0.24

    # MODERATE: 0.25 to 0.49
    score_mod, priority_mod = service._compute_investigation_score(0.50, [], {})
    assert priority_mod.value == "MODERATE"
    assert 0.25 <= score_mod <= 0.49

    # HIGH: 0.50 to 0.74
    score_high, priority_high = service._compute_investigation_score(0.80, [], {"pagerank": 0.2, "betweenness": 0.2})
    assert priority_high.value == "HIGH"
    assert 0.50 <= score_high <= 0.74

    # VERY_HIGH: 0.75 to 1.00
    # Create indicators using RiskIndicatorItem schema
    from app.schemas.anomaly import RiskIndicatorItem
    high_inds = [
        RiskIndicatorItem(code="HIGH_VALUE_ACTIVITY", label="High Value", severity="HIGH", explanation="exp", feature="f", value=1, threshold=1),
        RiskIndicatorItem(code="RAPID_TRANSACTION_BURST", label="Burst", severity="CRITICAL", explanation="exp", feature="f", value=1, threshold=1),
    ]
    score_vhigh, priority_vhigh = service._compute_investigation_score(0.95, high_inds, {"pagerank": 0.3, "betweenness": 0.3})
    assert priority_vhigh.value == "VERY_HIGH"
    assert 0.75 <= score_vhigh <= 1.0


def test_viewer_role_read_only_restriction(
    client: TestClient, db: Session, test_case: Case, viewer_user: User
):
    """Verify VIEWER role is forbidden from triggering ML analysis execution."""
    cm = CaseMember(case_id=test_case.id, user_id=viewer_user.id, role=CaseMemberRole.VIEWER.value)
    db.add(cm)
    db.commit()

    from app.api.v1.routes.anomaly import enforce_analysis_run_permission
    with pytest.raises(ApplicationError) as exc_info:
        enforce_analysis_run_permission(db, test_case.id, viewer_user)
    assert exc_info.value.status_code == 403

