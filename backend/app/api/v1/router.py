from fastapi import APIRouter

from app.api.v1.routes.anomaly import router as anomaly_router
from app.api.v1.routes.assistant import router as assistant_router
from app.api.v1.routes.auth import router as auth_router
from app.api.v1.routes.cases import router as cases_router
from app.api.v1.routes.entities import router as entities_router
from app.api.v1.routes.evidence import router as evidence_router
from app.api.v1.routes.graph import router as graph_router
from app.api.v1.routes.graph_analytics import router as graph_analytics_router
from app.api.v1.routes.findings import router as findings_router
from app.api.v1.routes.health import router as health_router
from app.api.v1.routes.reports import router as reports_router

router = APIRouter()
router.include_router(health_router, tags=["health"])
router.include_router(auth_router, tags=["authentication"])
router.include_router(cases_router, tags=["cases"])
router.include_router(evidence_router, tags=["evidence"])
router.include_router(entities_router, tags=["entities"])
router.include_router(graph_router, tags=["graph"])
router.include_router(graph_analytics_router, tags=["graph-analytics"])
router.include_router(anomaly_router, tags=["anomalies"])
router.include_router(assistant_router, prefix="/cases/{case_id}/assistant", tags=["assistant"])
router.include_router(reports_router, tags=["reports"])
router.include_router(findings_router, tags=["findings"])


