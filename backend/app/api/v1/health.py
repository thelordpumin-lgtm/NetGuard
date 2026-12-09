"""Health and runtime capability endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.config import detect_nmap_path, get_settings
from app.schemas.common import ApiResponse
from app.schemas.health import HealthRead
from app.services import settings_service

router = APIRouter(tags=["health"])


@router.get("/health", response_model=ApiResponse[HealthRead])
def get_health(request: Request, db: Session = Depends(get_db)) -> ApiResponse[HealthRead]:
    """Verify database connectivity, demo mode flag, scheduler state, and local Nmap availability."""
    db.execute(text("SELECT 1"))
    cfg = get_settings()
    demo_mode = settings_service.get_demo_mode(db)
    nmap_path = detect_nmap_path()
    scheduler = getattr(request.app.state, "scheduler", None)
    scheduler_running = (
        bool(scheduler.get_status().get("running", False)) if scheduler is not None else False
    )
    return ApiResponse(
        data=HealthRead(
            status="ok",
            database="connected",
            demo_mode=demo_mode,
            nmap_available=nmap_path is not None,
            nmap_path=nmap_path,
            scheduler_running=scheduler_running,
            version=cfg.app_version,
            environment=cfg.app_env,
        )
    )
