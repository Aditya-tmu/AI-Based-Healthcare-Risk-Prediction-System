"""Sparkers Health FastAPI application entry point."""

from contextlib import asynccontextmanager
import logging
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routers import account, assessments, extract, feedback, models, predict
from app.services.prediction import get_model_registry
from app.services.retention import start_retention_scheduler, stop_retention_scheduler
from app.services.supabase_client import check_database_health

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("sparkers.api")

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load ML artifacts once at startup and run retention cleanup scheduler."""
    registry = get_model_registry()
    logger.info("Loaded %d ML model artifacts.", len(registry.models))
    start_retention_scheduler()
    try:
        yield
    finally:
        stop_retention_scheduler()


app = FastAPI(
    title="Sparkers Health API",
    version="0.1.0",
    description="Screening-support healthcare risk prediction API (not a diagnostic tool).",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_timing_middleware(request: Request, call_next):
    """Log request ID, path, status, and duration without ever logging lab values or report text."""
    request_id = uuid.uuid4().hex[:12]
    start = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
    logger.info(
        "req_id=%s method=%s path=%s status=%s duration_ms=%s",
        request_id,
        request.method,
        request.url.path,
        response.status_code,
        elapsed_ms,
    )
    response.headers["X-Request-Id"] = request_id
    return response


app.include_router(models.router)
app.include_router(predict.router)
app.include_router(extract.router)
app.include_router(assessments.router)
app.include_router(feedback.router)
app.include_router(account.router)


@app.get("/api/health")
def health_check() -> dict:
    """Check backend service status, loaded models, and Supabase reachability."""
    registry = get_model_registry()
    db_health = check_database_health()
    overall = "ok" if (db_health.get("status") == "ok" and len(registry.models) > 0) else "degraded"
    return {
        "status": overall,
        "service": "sparkers-health",
        "models_loaded": len(registry.models),
        "database": db_health,
    }
