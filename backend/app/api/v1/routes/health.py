from typing import Any, Dict
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.diagnostics import DiagnosticService

router = APIRouter(tags=["health"])


@router.get("/health", response_model=Dict[str, Any])
def health_check(request: Request, db: Session = Depends(get_db)) -> Dict[str, Any]:
    diag = DiagnosticService.get_full_diagnostics(db)
    diag["request_id"] = getattr(request.state, "request_id", "N/A")
    return diag


@router.get("/health/live")
def liveness_probe(request: Request) -> Dict[str, str]:
    return {"status": "live", "request_id": getattr(request.state, "request_id", "N/A")}


@router.get("/health/ready")
def readiness_probe(response: Response, request: Request, db: Session = Depends(get_db)) -> Dict[str, Any]:
    pg = DiagnosticService.check_postgresql(db)
    storage = DiagnosticService.check_storage()

    # Core dependencies required for process readiness: DB and storage
    ready = pg["status"] == "healthy" and storage["status"] == "healthy"
    req_id = getattr(request.state, "request_id", "N/A")

    if not ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {
            "status": "not_ready",
            "request_id": req_id,
            "components": {"postgresql": pg, "storage": storage},
        }

    return {
        "status": "ready",
        "request_id": req_id,
        "components": {"postgresql": pg, "storage": storage},
    }


@router.get("/ready")
def legacy_ready(db: Session = Depends(get_db)) -> Dict[str, Any]:
    pg = DiagnosticService.check_postgresql(db)
    neo = DiagnosticService.check_neo4j()
    ollama = DiagnosticService.check_ollama()
    return {
        "status": "ready",
        "services": {
            "postgres": "connected" if pg["status"] == "healthy" else "unavailable",
            "neo4j": "connected" if neo["status"] == "healthy" else "not_configured",
            "ollama": "connected" if ollama["status"] == "healthy" else "not_configured",
        },
    }
