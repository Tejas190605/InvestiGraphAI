import logging
import time
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.router import api_router
from app.core.config import get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.core.request_id import RequestIdMiddleware
from app.schemas.health import HealthResponse


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    configure_logging(settings.app_log_level)
    logging.getLogger(__name__).info("application_started", extra={"operation": "startup", "status": "ok"})
    yield
    logging.getLogger(__name__).info("application_stopped", extra={"operation": "shutdown", "status": "ok"})


def create_app() -> FastAPI:
    app = FastAPI(title="InvestiGraph AI API", version="0.1.0", lifespan=lifespan)
    settings = get_settings()
    app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_cors_origins, allow_credentials=True, allow_methods=["GET", "POST", "OPTIONS"], allow_headers=["Authorization", "Content-Type", "X-Request-ID"])
    app.add_middleware(RequestIdMiddleware)

    @app.middleware("http")
    async def request_logging(request: Request, call_next: object) -> JSONResponse:
        started = time.perf_counter()
        response = await call_next(request)  # type: ignore[operator]
        logging.getLogger(__name__).info(
            "request_completed",
            extra={
                "operation": f"{request.method} {request.url.path}",
                "duration_ms": round((time.perf_counter() - started) * 1000, 2),
                "status": response.status_code,
            },
        )
        return response

    @app.get("/health", response_model=HealthResponse, tags=["health"])
    def health(request: Request) -> HealthResponse:
        return HealthResponse(status="ok", request_id=getattr(request.state, "request_id", "N/A"))

    @app.get("/health/live", tags=["health"])
    def live(request: Request) -> dict:
        return {"status": "live", "request_id": getattr(request.state, "request_id", "N/A")}

    @app.get("/health/ready", tags=["health"])
    def ready(request: Request) -> dict:
        return {"status": "ready", "request_id": getattr(request.state, "request_id", "N/A")}

    app.include_router(api_router)
    register_exception_handlers(app)
    return app


app = create_app()
