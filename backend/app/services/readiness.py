from app.ai.ollama import OllamaClient
from app.core.config import get_settings
from app.graph.neo4j_client import Neo4jClient
from app.repositories.database import DatabaseSessionManager
from app.schemas.health import ReadinessResponse, ServiceStatuses


class ReadinessService:
    """Reports dependency state without failing process startup."""

    def __init__(self) -> None:
        settings = get_settings()
        self._database = DatabaseSessionManager(settings)
        self._neo4j = Neo4jClient(settings)
        self._ollama = OllamaClient(settings)

    def check(self) -> ReadinessResponse:
        services = ServiceStatuses(
            postgres=self._database.check_connection(),
            neo4j=self._neo4j.check_connection(),
            ollama=self._ollama.check_connection(),
        )
        status = "ready" if services.postgres == "connected" else "degraded"
        return ReadinessResponse(status=status, services=services)
