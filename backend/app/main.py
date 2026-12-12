"""FastAPI application entrypoint for NEXAURA Enterprise IT Support Copilot."""

from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from pymongo.errors import PyMongoError

from app.api import admin, approvals, auth, conversations, documents, notifications, tickets
from app.auth.seed import (
    ensure_startup_super_admin,
    rotate_unconfigured_demo_accounts_in_production,
    seed_demo_users,
)
from app.core.config import get_settings
from app.core.database import check_mongo_health, ensure_indexes
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.rag.store import get_chroma_health, reconcile_chroma_from_storage, seed_sample_knowledge_base
from app.tickets.sla import check_and_escalate_overdue_tickets

logger = get_logger(__name__)


class HealthResponse(BaseModel):
    status: str
    service: str
    environment: str
    mongodb: str
    database: str
    vector_store: str
    llm_mode: str
    timestamp: str


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    try:
        settings.resolved_chroma_path.mkdir(parents=True, exist_ok=True)
        settings.resolved_upload_path.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        logger.warning("Unable to prepare local storage directories", extra={"extra_data": {"error": str(exc)}})
    if check_mongo_health():
        try:
            ensure_indexes()
            super_admin_created = ensure_startup_super_admin()
            rotated_demo = rotate_unconfigured_demo_accounts_in_production()
            users_seeded = seed_demo_users() if settings.should_seed_demo_users else 0
            kb_seeded = seed_sample_knowledge_base() if settings.seed_sample_kb else 0
            reconciled_docs = reconcile_chroma_from_storage()
            overdue_escalated = check_and_escalate_overdue_tickets()
            logger.info(
                "NEXAURA backend initialized",
                extra={
                    "extra_data": {
                        "environment": settings.app_env,
                        "database": settings.mongodb_db_name,
                        "super_admin_created": super_admin_created,
                        "rotated_demo": rotated_demo,
                        "users_seeded": users_seeded,
                        "kb_seeded": kb_seeded,
                        "reconciled_docs": reconciled_docs,
                        "overdue_escalated": overdue_escalated,
                    }
                },
            )
        except PyMongoError as exc:
            logger.error(
                "NEXAURA backend startup initialization failed due to MongoDB error",
                extra={"extra_data": {"error": str(exc)}},
            )
    else:
        logger.warning("NEXAURA backend started while MongoDB is unavailable.")
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    settings.validate_production_settings()
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="Enterprise IT Support Copilot with LangGraph multi-agent orchestration, RAG, and simulated IT tools.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_exception_handlers(app)

    app.include_router(auth.router)
    app.include_router(conversations.router)
    app.include_router(documents.router)
    app.include_router(approvals.router)
    app.include_router(tickets.router)
    app.include_router(notifications.router)
    app.include_router(admin.router)

    @app.get("/api/health", response_model=HealthResponse, tags=["system"])
    async def health_check() -> HealthResponse:
        mongo_ok = check_mongo_health()
        vector_status, _ = get_chroma_health()
        provider, _, _, _ = settings.resolve_llm_config()
        return HealthResponse(
            status="ok" if mongo_ok else "degraded",
            service=settings.app_name,
            environment=settings.app_env,
            mongodb="connected" if mongo_ok else "unavailable",
            database=settings.mongodb_db_name,
            vector_store=vector_status,
            llm_mode=provider,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

    return app


app = create_app()
