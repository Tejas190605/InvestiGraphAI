from fastapi.testclient import TestClient


def test_process_health_is_alive_and_includes_request_id(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["request_id"] == response.headers["X-Request-ID"]


def test_versioned_health_accepts_a_safe_client_request_id(client: TestClient) -> None:
    response = client.get("/api/v1/health", headers={"X-Request-ID": "phase1-check_01"})

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "phase1-check_01"


def test_invalid_client_request_id_is_replaced(client: TestClient) -> None:
    response = client.get("/health", headers={"X-Request-ID": "bad request id"})

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] != "bad request id"


def test_readiness_reports_database_and_optional_dependency_states(client: TestClient) -> None:
    response = client.get("/api/v1/ready")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "services": {"postgres": "connected", "neo4j": "not_configured", "ollama": "not_configured"},
    }
