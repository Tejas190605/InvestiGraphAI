import pytest
from pathlib import Path
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_database_manager
from app.main import create_app
from app.models.base import Base
import app.models  # noqa: F401


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> TestClient:
    monkeypatch.setenv("DATABASE_URL", "sqlite+pysqlite:///:memory:")
    monkeypatch.setenv("JWT_SECRET", "test-only-jwt-secret-not-for-production")
    monkeypatch.setenv("EVIDENCE_STORAGE_PATH", str(tmp_path / "evidence"))
    monkeypatch.delenv("NEO4J_URI", raising=False)
    monkeypatch.delenv("NEO4J_USERNAME", raising=False)
    monkeypatch.delenv("NEO4J_PASSWORD", raising=False)
    monkeypatch.delenv("OLLAMA_BASE_URL", raising=False)
    get_settings.cache_clear()
    get_database_manager.cache_clear()
    manager = get_database_manager()
    Base.metadata.create_all(manager.engine())
    with TestClient(create_app()) as test_client:
        yield test_client
    Base.metadata.drop_all(manager.engine())
    get_database_manager.cache_clear()
    get_settings.cache_clear()


@pytest.fixture
def db() -> Session:
    generator = get_database_manager().session()
    session = next(generator)
    try:
        yield session
    finally:
        generator.close()
