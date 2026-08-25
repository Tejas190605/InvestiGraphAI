import uuid
from unittest.mock import MagicMock
from fastapi.testclient import TestClient
import pytest
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import ApplicationError
from app.main import create_app
from app.models.case import Case, CaseMember, CaseMemberRole, CaseStatus
from app.models.entity import CanonicalEntity
from app.models.auth import RoleName, User
from app.models.case import Case, CaseMember, CaseMemberRole, CaseStatus
from app.models.entity import CanonicalEntity
from app.services.graph_analytics import GraphAnalyticsService


@pytest.fixture(autouse=True)
def setup_db(client: TestClient):
    """Ensure database manager and SQLite in-memory engine are initialized for all tests."""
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
def other_user(client: TestClient, db: Session) -> User:
    uid = uuid.uuid4().hex[:6]
    user = User(
        id=uuid.uuid4(),
        username=f"other_{uid}",
        email=f"other_{uid}@example.com",
        password_hash="hashed_pw",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def test_case(db: Session, test_user: User) -> Case:
    case = Case(
        id=uuid.uuid4(),
        case_id="CASE-9001",
        name="Operation Analytics Test",
        description="Graph analytics testing case",
        status=CaseStatus.ACTIVE.value,
        created_by_id=test_user.id,
    )
    db.add(case)
    db.commit()
    db.refresh(case)

    member = CaseMember(
        case_id=case.id,
        user_id=test_user.id,
        role=CaseMemberRole.INVESTIGATOR.value,
    )
    db.add(member)
    db.commit()
    return case


@pytest.fixture
def sample_entities(db: Session, test_case: Case) -> list[CanonicalEntity]:
    e1 = CanonicalEntity(
        id=uuid.uuid4(),
        entity_id="ENT-0001",
        case_id=test_case.id,
        entity_type="PERSON",
        canonical_name="Target Person A",
    )
    e2 = CanonicalEntity(
        id=uuid.uuid4(),
        entity_id="ENT-0002",
        case_id=test_case.id,
        entity_type="PHONE",
        canonical_name="+15550199",
    )
    e3 = CanonicalEntity(
        id=uuid.uuid4(),
        entity_id="ENT-0003",
        case_id=test_case.id,
        entity_type="WALLET",
        canonical_name="0x71C7...90A2",
    )
    db.add_all([e1, e2, e3])
    db.commit()
    return [e1, e2, e3]


def test_analytics_service_authorization_and_idor(
    db: Session, test_case: Case, test_user: User, other_user: User
):
    settings = Settings()
    mock_repo = MagicMock()
    service = GraphAnalyticsService(settings, mock_repo)

    # Authorized access
    authorized_case = service._authorize_case_access(db, test_case.id, test_user)
    assert authorized_case.id == test_case.id

    # Unauthorized IDOR access
    with pytest.raises(ApplicationError) as exc_info:
        service._authorize_case_access(db, test_case.id, other_user)
    assert exc_info.value.status_code == 403
    assert exc_info.value.code == "FORBIDDEN"


def test_pagerank_networkx_fallback(db: Session, test_case: Case, test_user: User):
    settings = Settings()
    mock_repo = MagicMock()
    mock_repo.fetch_graph_topology.return_value = {
        "nodes": [
            {"id": "ENT-0001", "canonical_name": "Alice", "entity_type": "PERSON"},
            {"id": "ENT-0002", "canonical_name": "Bob", "entity_type": "PERSON"},
            {"id": "ENT-0003", "canonical_name": "Wallet X", "entity_type": "WALLET"},
        ],
        "edges": [
            {"source": "ENT-0001", "target": "ENT-0002", "type": "CONNECTED_TO"},
            {"source": "ENT-0002", "target": "ENT-0003", "type": "TRANSFERRED_TO"},
        ],
    }

    service = GraphAnalyticsService(settings, mock_repo)
    pr_items = service.get_pagerank(db, test_case.id, test_user, top_n=10)

    assert len(pr_items) == 3
    assert pr_items[0].rank == 1
    assert pr_items[0].score > 0.0
    assert "structural importance" in pr_items[0].explanation


def test_degree_centrality(db: Session, test_case: Case, test_user: User):
    settings = Settings()
    mock_repo = MagicMock()
    mock_repo.fetch_graph_topology.return_value = {
        "nodes": [
            {"id": "ENT-0001", "canonical_name": "Hub Node", "entity_type": "PERSON"},
            {"id": "ENT-0002", "canonical_name": "Spoke 1", "entity_type": "PHONE"},
            {"id": "ENT-0003", "canonical_name": "Spoke 2", "entity_type": "EMAIL"},
        ],
        "edges": [
            {"source": "ENT-0002", "target": "ENT-0001", "type": "CONNECTED_TO"},
            {"source": "ENT-0003", "target": "ENT-0001", "type": "CONNECTED_TO"},
        ],
    }

    service = GraphAnalyticsService(settings, mock_repo)
    deg_items = service.get_degree_centrality(db, test_case.id, test_user)

    assert len(deg_items) == 3
    hub_item = deg_items[0]
    assert hub_item.entity_id == "ENT-0001"
    assert hub_item.in_degree == 2
    assert hub_item.out_degree == 0
    assert hub_item.degree == 2
    assert "2 direct relationships" in hub_item.explanation


def test_betweenness_centrality(db: Session, test_case: Case, test_user: User):
    settings = Settings()
    mock_repo = MagicMock()
    mock_repo.fetch_graph_topology.return_value = {
        "nodes": [
            {"id": "A", "canonical_name": "Node A", "entity_type": "PERSON"},
            {"id": "Bridge", "canonical_name": "Bridge Node", "entity_type": "PERSON"},
            {"id": "B", "canonical_name": "Node B", "entity_type": "PERSON"},
        ],
        "edges": [
            {"source": "A", "target": "Bridge", "type": "CONNECTED_TO"},
            {"source": "Bridge", "target": "B", "type": "CONNECTED_TO"},
        ],
    }

    service = GraphAnalyticsService(settings, mock_repo)
    bw_items = service.get_betweenness_centrality(db, test_case.id, test_user)

    assert len(bw_items) == 3
    assert bw_items[0].entity_id == "Bridge"
    assert bw_items[0].score > 0.0


def test_community_detection(db: Session, test_case: Case, test_user: User):
    settings = Settings()
    mock_repo = MagicMock()
    mock_repo.fetch_graph_topology.return_value = {
        "nodes": [
            {"id": "ENT-0001", "canonical_name": "User 1", "entity_type": "PERSON"},
            {"id": "ENT-0002", "canonical_name": "User 2", "entity_type": "PERSON"},
        ],
        "edges": [
            {"source": "ENT-0001", "target": "ENT-0002", "type": "CONNECTED_TO"},
        ],
    }

    service = GraphAnalyticsService(settings, mock_repo)
    communities = service.get_communities(db, test_case.id, test_user)

    assert len(communities) >= 1
    comm = communities[0]
    assert comm.community_id >= 1
    assert comm.member_count >= 1
    assert "Cluster" in comm.explanation or "Community" in comm.explanation


def test_transaction_patterns(db: Session, test_case: Case, test_user: User):
    settings = Settings()
    mock_repo = MagicMock()
    mock_repo.fetch_transaction_records.return_value = [
        {
            "source_entity_id": "WALLET-A",
            "source_name": "Wallet A",
            "target_entity_id": "WALLET-B",
            "target_name": "Wallet B",
            "amount": 25000.0,
            "timestamp": "2026-08-20T10:00:00Z",
            "evidence_id": "EVD-0001",
        },
        {
            "source_entity_id": "WALLET-A",
            "source_name": "Wallet A",
            "target_entity_id": "WALLET-B",
            "target_name": "Wallet B",
            "amount": 15000.0,
            "timestamp": "2026-08-20T11:00:00Z",
            "evidence_id": "EVD-0001",
        },
        {
            "source_entity_id": "WALLET-B",
            "source_name": "Wallet B",
            "target_entity_id": "WALLET-C",
            "target_name": "Wallet C",
            "amount": 14000.0,
            "timestamp": "2026-08-20T12:00:00Z",
            "evidence_id": "EVD-0001",
        },
    ]

    service = GraphAnalyticsService(settings, mock_repo)
    patterns = service.get_transaction_patterns(db, test_case.id, test_user)

    assert len(patterns.high_value_transfers) >= 2
    assert patterns.high_value_transfers[0].amount >= 10000.0

    assert len(patterns.repeated_transfers) == 1
    assert patterns.repeated_transfers[0].transaction_count == 2
    assert patterns.repeated_transfers[0].total_amount == 40000.0

    assert len(patterns.rapid_chains) >= 1
    assert patterns.rapid_chains[0].source_entity_id == "WALLET-A"
    assert patterns.rapid_chains[0].middle_entity_id == "WALLET-B"
    assert patterns.rapid_chains[0].target_entity_id == "WALLET-C"


def test_timeline_analytics(db: Session, test_case: Case, test_user: User):
    settings = Settings()
    mock_repo = MagicMock()
    mock_repo.fetch_relationship_timestamps.return_value = [
        {"timestamp": "2026-08-20T10:00:00Z", "rel_type": "TRANSFERRED_TO"},
        {"timestamp": "2026-08-20T14:30:00Z", "rel_type": "LOGGED_FROM"},
        {"timestamp": "2026-08-21T09:15:00Z", "rel_type": "TRANSFERRED_TO"},
    ]

    service = GraphAnalyticsService(settings, mock_repo)
    timeline = service.get_timeline_analytics(db, test_case.id, test_user)

    assert timeline.total_activity_count == 3
    assert len(timeline.daily_timeline) == 2
    assert timeline.daily_timeline[0].date == "2026-08-20"
    assert timeline.daily_timeline[0].event_count == 2


def test_overview_endpoint(db: Session, test_case: Case, test_user: User):
    settings = Settings()
    mock_repo = MagicMock()
    mock_repo.check_gds_available.return_value = False
    mock_repo.fetch_graph_topology.return_value = {"nodes": [], "edges": []}
    mock_repo.fetch_transaction_records.return_value = []
    mock_repo.fetch_relationship_timestamps.return_value = []

    service = GraphAnalyticsService(settings, mock_repo)
    overview = service.get_analytics_overview(db, test_case.id, test_user)

    assert overview.analytics_engine == "networkx-fallback"
    assert overview.node_count == 0
    assert overview.generated_at is not None


def test_entity_analytics_detail(db: Session, test_case: Case, test_user: User):
    settings = Settings()
    mock_repo = MagicMock()
    mock_repo.fetch_graph_topology.return_value = {
        "nodes": [
            {"id": "ENT-0001", "canonical_name": "Target A", "entity_type": "PERSON"},
            {"id": "ENT-0002", "canonical_name": "Target B", "entity_type": "PERSON"},
        ],
        "edges": [
            {"source": "ENT-0001", "target": "ENT-0002", "type": "CONNECTED_TO"},
        ],
    }

    service = GraphAnalyticsService(settings, mock_repo)
    detail = service.get_entity_analytics_detail(db, test_case.id, "ENT-0001", test_user)

    assert detail.entity_id == "ENT-0001"
    assert detail.canonical_name == "Target A"
    assert detail.degree == 1
    assert detail.neighbor_count == 1


def test_fan_in_fan_out_transaction_patterns(db: Session, test_case: Case, test_user: User):
    settings = Settings()
    mock_repo = MagicMock()
    mock_repo.fetch_transaction_records.return_value = [
        {"source_entity_id": "S1", "source_name": "S1", "target_entity_id": "HUB", "target_name": "HUB", "amount": 100.0},
        {"source_entity_id": "S2", "source_name": "S2", "target_entity_id": "HUB", "target_name": "HUB", "amount": 200.0},
        {"source_entity_id": "S3", "source_name": "S3", "target_entity_id": "HUB", "target_name": "HUB", "amount": 300.0},
    ]

    service = GraphAnalyticsService(settings, mock_repo)
    patterns = service.get_transaction_patterns(db, test_case.id, test_user)

    assert len(patterns.fan_in) == 1
    assert patterns.fan_in[0].hub_entity_id == "HUB"
    assert patterns.fan_in[0].connected_entity_count == 3


def test_timeline_date_range_filter(db: Session, test_case: Case, test_user: User):
    settings = Settings()
    mock_repo = MagicMock()
    mock_repo.fetch_relationship_timestamps.return_value = [
        {"timestamp": "2026-08-01T10:00:00Z", "rel_type": "LOGGED_FROM"},
        {"timestamp": "2026-08-15T10:00:00Z", "rel_type": "LOGGED_FROM"},
        {"timestamp": "2026-08-25T10:00:00Z", "rel_type": "LOGGED_FROM"},
    ]

    service = GraphAnalyticsService(settings, mock_repo)
    filtered = service.get_timeline_analytics(
        db, test_case.id, test_user, start_date="2026-08-10", end_date="2026-08-20"
    )

    assert len(filtered.daily_timeline) == 1
    assert filtered.daily_timeline[0].date == "2026-08-15"

