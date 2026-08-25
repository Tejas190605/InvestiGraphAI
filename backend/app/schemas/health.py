from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: Literal["ok"]
    request_id: str


class ServiceStatuses(BaseModel):
    postgres: Literal["connected", "unavailable", "not_configured"]
    neo4j: Literal["connected", "unavailable", "not_configured"]
    ollama: Literal["connected", "unavailable", "not_configured"]


class ReadinessResponse(BaseModel):
    status: Literal["ready", "degraded"]
    services: ServiceStatuses
