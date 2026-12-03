"""Regression tests for restricted demo session and PostgreSQL NetworkX graph fallback."""

from fastapi.testclient import TestClient

from app.main import create_app


def test_demo_session_graph_fallback_and_rbac():
    app = create_app()
    with TestClient(app) as client:
        demo_resp = client.post("/api/v1/auth/demo-session")
        assert demo_resp.status_code == 200
        payload = demo_resp.json()
        assert payload["user"]["username"] == "demo_analyst"
        assert "ADMIN" not in payload["user"]["roles"]
        headers = {"Authorization": f"Bearer {payload['access_token']}"}

        # Restricted demo user must NOT access admin endpoints
        admin_resp = client.get("/api/v1/auth/test/admin", headers=headers)
        assert admin_resp.status_code == 403

        # CASE-0042 must be present with seeded entities and NetworkX fallback graph
        cases_resp = client.get("/api/v1/cases", headers=headers)
        assert cases_resp.status_code == 200
        items = cases_resp.json()["items"]
        assert any(c["case_id"] == "CASE-0042" for c in items)
        case_uuid = next(c["id"] for c in items if c["case_id"] == "CASE-0042")

        graph_resp = client.get(f"/api/v1/cases/{case_uuid}/graph", headers=headers)
        assert graph_resp.status_code == 200
        graph = graph_resp.json()
        assert len(graph["nodes"]) >= 4
        assert len(graph["edges"]) >= 4
