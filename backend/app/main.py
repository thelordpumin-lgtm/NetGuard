"""FastAPI application entrypoint and factory for NetGuard."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_v1_router
from app.core.config import get_settings
from app.core.database import SessionLocal, init_db
from app.core.exceptions import register_exception_handlers
from app.monitoring.scheduler import MonitoringScheduler
from app.services import monitoring_service, settings_service
from app.services.seed_service import seed_defaults


def create_app(*, enable_scheduler: bool = True) -> FastAPI:
    """Construct and configure the NetGuard FastAPI application."""
    cfg = get_settings()

    async def _scheduled_cycle() -> None:
        with SessionLocal() as db:
            await monitoring_service.run_monitoring_cycle(
                db,
                actor="scheduler",
                source_ip="127.0.0.1",
            )

    def _get_interval_seconds() -> int:
        with SessionLocal() as db:
            return settings_service.get_runtime_settings(db).monitoring_interval_seconds

    scheduler = MonitoringScheduler(
        cycle_callback=_scheduled_cycle,
        interval_provider=_get_interval_seconds,
        default_interval_seconds=cfg.default_monitoring_interval_seconds,
    )

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        """Initialize database schema, seed defaults, and manage the monitoring scheduler."""
        init_db()
        with SessionLocal() as db:
            seed_defaults(db)
        if enable_scheduler:
            await scheduler.start()
        try:
            yield
        finally:
            if enable_scheduler:
                await scheduler.stop()

    application = FastAPI(
        title=cfg.app_name,
        version=cfg.app_version,
        description="Local-first network monitoring & authorized security assessment platform.",
        lifespan=lifespan,
    )
    application.state.scheduler = scheduler

    application.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(application)
    application.include_router(api_v1_router, prefix="/api/v1")
    return application


app = create_app()
