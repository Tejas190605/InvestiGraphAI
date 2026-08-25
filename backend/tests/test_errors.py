from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.errors import ApplicationError
from app.main import create_app


def test_validation_errors_use_the_public_error_contract() -> None:
    app = create_app()

    @app.get("/test-validation/{value}")
    def test_validation(value: int) -> dict[str, int]:
        return {"value": value}

    with TestClient(app) as client:
        response = client.get("/test-validation/not-an-int")

    body = response.json()
    assert response.status_code == 422
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["request_id"] == response.headers["X-Request-ID"]


def test_application_errors_do_not_expose_internal_details() -> None:
    app: FastAPI = create_app()

    @app.get("/test-error")
    def test_error() -> None:
        raise ApplicationError("TEST_ERROR", "A safe public message")

    with TestClient(app) as client:
        response = client.get("/test-error")

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "TEST_ERROR"
    assert response.json()["error"]["message"] == "A safe public message"
