from unittest.mock import MagicMock, patch
import uuid
import pytest

from app.core.config import Settings
from app.core.errors import ApplicationError
from app.graph.neo4j_client import Neo4jClient
from app.models.auth import RoleName, User
from app.models.case import Case, CaseMember, CaseMemberRole, CasePriority, CaseStatus
from app.repositories.graph import GraphRepository
from app.services.graph import GraphService
from app.services.graph_projection import GraphProjectionService
from tests.test_authentication import bearer
from tests.test_cases import create_test_user, login_user


def test_neo4j_client_connection_unconfigured():
    settings = Settings(neo4j_uri=None, neo4j_username=None, neo4j_password=None)
    client = Neo4jClient(settings)
    assert client.configured is False
    assert client.check_connection() == "not_configured"
    assert client.get_session() is None


def test_neo4j_client_connection_unavailable():
    settings = Settings(
        neo4j_uri="bolt://localhost:7687",
        neo4j_username="neo4j",
        neo4j_password="invalid_password",
    )
    client = Neo4jClient(settings)
    assert client.configured is True
    assert client.check_connection() == "unavailable"


def test_graph_repository_get_session_raises_when_unavailable():
    settings = Settings(neo4j_uri=None)
    repo = GraphRepository(settings)
    with pytest.raises(ApplicationError) as exc:
        repo._get_session()
    assert exc.value.status_code == 503
    assert exc.value.code == "DEPENDENCY_UNAVAILABLE"


def test_graph_repository_param_allowlists():
    from app.repositories.graph import ALLOWED_RELATIONSHIPS, ALLOWED_SUBTYPES
    assert "CONNECTED_TO" in ALLOWED_RELATIONSHIPS
    assert "TRANSFERRED_TO" in ALLOWED_RELATIONSHIPS
    assert "LOGGED_FROM" in ALLOWED_RELATIONSHIPS
    assert "PERSON" in ALLOWED_SUBTYPES
    assert ALLOWED_SUBTYPES["PERSON"] == "Person"


def test_graph_service_idor_isolation(client, db):
    user_a = create_test_user(db, "usera_graph", RoleName.ANALYST)
    user_b = create_test_user(db, "userb_graph", RoleName.ANALYST)
    db.commit()

    case_a = Case(
        id=uuid.uuid4(),
        case_id="CASE-GRAPH-001",
        name="Case A Graph",
        description="Graph Case A",
        status=CaseStatus.ACTIVE.value,
        priority=CasePriority.HIGH.value,
        created_by_id=user_a.id,
    )
    db.add(case_a)
    db.commit()

    member_a = CaseMember(
        case_id=case_a.id,
        user_id=user_a.id,
        role=CaseMemberRole.LEAD.value,
    )
    db.add(member_a)
    db.commit()

    settings = Settings()
    mock_repo = MagicMock(spec=GraphRepository)
    mock_proj = MagicMock(spec=GraphProjectionService)
    service = GraphService(settings, graph_repo=mock_repo, projection_service=mock_proj)

    # User A can query Case A
    service.get_case_graph(db, case_a.id, current_user=user_a)
    assert mock_repo.get_case_graph.called

    # User B cannot query Case A (returns 403 Forbidden)
    with pytest.raises(ApplicationError) as exc:
        service.get_case_graph(db, case_a.id, current_user=user_b)
    assert exc.value.status_code == 403
    assert exc.value.code == "FORBIDDEN"


def test_graph_service_viewer_role_read_only(client, db):
    user_v = create_test_user(db, "viewerg_graph", RoleName.ANALYST)
    db.commit()

    case_a = Case(
        id=uuid.uuid4(),
        case_id="CASE-GRAPH-002",
        name="Case Viewer Graph",
        description="Graph Case Viewer",
        status=CaseStatus.ACTIVE.value,
        priority=CasePriority.LOW.value,
        created_by_id=uuid.uuid4(),
    )
    db.add(case_a)
    db.commit()

    member_v = CaseMember(
        case_id=case_a.id,
        user_id=user_v.id,
        role=CaseMemberRole.VIEWER.value,
    )
    db.add(member_v)
    db.commit()

    settings = Settings()
    mock_repo = MagicMock(spec=GraphRepository)
    mock_proj = MagicMock(spec=GraphProjectionService)
    service = GraphService(settings, graph_repo=mock_repo, projection_service=mock_proj)

    # Viewer can read graph
    service.get_case_graph(db, case_a.id, current_user=user_v)
    assert mock_repo.get_case_graph.called

    # Viewer cannot trigger graph projection (403 Forbidden)
    with pytest.raises(ApplicationError) as exc:
        service.project_graph(db, case_a.id, current_user=user_v)
    assert exc.value.status_code == 403


def test_graph_projection_service_provenance_building(client, db):
    settings = Settings()
    mock_repo = MagicMock(spec=GraphRepository)
    mock_repo.project_nodes.return_value = {"entities_projected": 2, "evidence_projected": 1}
    mock_repo.project_relationships.return_value = 1

    proj_service = GraphProjectionService(settings, graph_repo=mock_repo)
    case_id = uuid.uuid4()

    with patch("app.services.graph_projection.GraphRepository", return_value=mock_repo):
        result = proj_service.project_case_graph(db, case_id)

    assert result["projection_status"] == "SUCCESS"
    assert "duration_ms" in result
    assert mock_repo.init_schema.called
    assert mock_repo.project_nodes.called
    assert mock_repo.project_relationships.called


def test_graph_api_endpoints(client, db):
    user = create_test_user(db, "graph_api_user", RoleName.ANALYST)
    db.commit()
    token = login_user(client, "graph_api_user")

    # Create case
    case_resp = client.post(
        "/api/v1/cases",
        headers=bearer(token),
        json={"name": "Graph API Case", "description": "Test case for Graph endpoints"},
    )
    assert case_resp.status_code == 201
    case_id = case_resp.json()["id"]

    # Test Graph Endpoints with mocked repo
    with patch("app.services.graph.GraphRepository") as MockRepoClass:
        instance = MockRepoClass.return_value
        instance.get_case_graph.return_value = {
            "nodes": [
                {"id": "ENT-0001", "label": "Rahul Sharma", "type": "PERSON", "properties": {}},
                {"id": "ENT-0002", "label": "+919876543210", "type": "PHONE", "properties": {}},
            ],
            "edges": [
                {
                    "id": "ENT-0001-rel-ENT-0002",
                    "source": "ENT-0001",
                    "target": "ENT-0002",
                    "type": "CONNECTED_TO",
                    "properties": {"confidence": 1.0},
                }
            ],
        }
        instance.get_graph_stats.return_value = {
            "node_count": 2,
            "relationship_count": 1,
            "entity_count": 2,
            "evidence_count": 0,
            "relationship_types": ["CONNECTED_TO"],
            "entity_types": ["Person", "Phone"],
        }
        instance.get_neighborhood.return_value = instance.get_case_graph.return_value
        instance.find_shortest_path.return_value = {
            "nodes": instance.get_case_graph.return_value["nodes"],
            "edges": instance.get_case_graph.return_value["edges"],
            "path_length": 1,
        }

        # GET /cases/{case_id}/graph
        graph_resp = client.get(f"/api/v1/cases/{case_id}/graph", headers=bearer(token))
        assert graph_resp.status_code == 200
        assert len(graph_resp.json()["nodes"]) == 2

        # GET /cases/{case_id}/graph/stats
        stats_resp = client.get(f"/api/v1/cases/{case_id}/graph/stats", headers=bearer(token))
        assert stats_resp.status_code == 200
        assert stats_resp.json()["node_count"] == 2

        # GET /cases/{case_id}/graph/neighborhood/ENT-0001
        neigh_resp = client.get(
            f"/api/v1/cases/{case_id}/graph/neighborhood/ENT-0001?depth=2",
            headers=bearer(token),
        )
        assert neigh_resp.status_code == 200

        # GET /cases/{case_id}/graph/path
        path_resp = client.get(
            f"/api/v1/cases/{case_id}/graph/path?source_entity_id=ENT-0001&target_entity_id=ENT-0002",
            headers=bearer(token),
        )
        assert path_resp.status_code == 200
        assert path_resp.json()["path_length"] == 1
