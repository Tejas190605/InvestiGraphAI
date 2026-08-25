import logging
import os
import time
from typing import Any, Dict

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.graph.neo4j_client import Neo4jClient

logger = logging.getLogger(__name__)


class DiagnosticService:

    @staticmethod
    def check_postgresql(db: Session) -> Dict[str, Any]:
        start = time.perf_counter()
        try:
            result = db.execute(text("SELECT 1")).scalar()
            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            if result == 1:
                return {"status": "healthy", "latency_ms": duration_ms}
            return {"status": "degraded", "message": "Unexpected ping response"}
        except Exception as e:
            logger.error(f"PostgreSQL health check failed: {e}")
            return {"status": "unavailable", "message": "Database query failed"}

    @staticmethod
    def check_neo4j() -> Dict[str, Any]:
        settings = get_settings()
        client = Neo4jClient(settings)
        conn_status = client.check_connection()
        if conn_status == "connected":
            return {"status": "healthy", "gds_available": True}
        if conn_status == "not_configured":
            return {"status": "unavailable", "message": "Neo4j unconfigured", "gds_available": False}
        return {"status": "degraded", "message": "Neo4j connection offline (NetworkX fallback active)", "gds_available": False}

    @staticmethod
    def check_ollama() -> Dict[str, Any]:
        settings = get_settings()
        if not settings.ollama_base_url:
            return {"status": "unavailable", "message": "Ollama URL not configured"}

        start = time.perf_counter()
        try:
            import urllib.request
            url = f"{settings.ollama_base_url.rstrip('/')}/api/tags"
            req = urllib.request.Request(url, headers={"User-Agent": "InvestiGraphAI/1.0"})
            with urllib.request.urlopen(req, timeout=2.0) as resp:
                duration_ms = round((time.perf_counter() - start) * 1000, 2)
                if resp.status == 200:
                    return {"status": "healthy", "latency_ms": duration_ms, "model": settings.ollama_model}
                return {"status": "degraded", "status_code": resp.status}
        except Exception:
            return {"status": "unavailable", "message": "Ollama endpoint unreachable"}

    @staticmethod
    def check_storage() -> Dict[str, Any]:
        settings = get_settings()
        path = settings.evidence_storage_path
        try:
            if not os.path.exists(path):
                os.makedirs(path, exist_ok=True)
            test_file = os.path.join(path, ".health_check_tmp")
            with open(test_file, "w") as f:
                f.write("health")
            if os.path.exists(test_file):
                os.remove(test_file)
            return {"status": "healthy", "storage_path": path}
        except Exception as e:
            logger.error(f"Storage check failed for {path}: {e}")
            return {"status": "unavailable", "message": "Storage permissions or path error"}

    @classmethod
    def get_full_diagnostics(cls, db: Session) -> Dict[str, Any]:
        pg = cls.check_postgresql(db)
        neo = cls.check_neo4j()
        ollama = cls.check_ollama()
        storage = cls.check_storage()

        statuses = [pg["status"], neo["status"], ollama["status"], storage["status"]]
        if all(s == "healthy" for s in [pg["status"], storage["status"]]):
            if neo["status"] == "healthy" and ollama["status"] == "healthy":
                overall = "healthy"
            else:
                overall = "degraded"
        else:
            overall = "unavailable"

        return {
            "status": overall,
            "version": "1.0.0-phase12",
            "components": {
                "postgresql": pg,
                "neo4j": neo,
                "ollama": ollama,
                "storage": storage,
            },
        }
