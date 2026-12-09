"""Health and runtime capability endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.config import detect_nmap_path, get_settings
from app.schemas.common import ApiResponse
from app.schemas.health import HealthRead
from app.services import settings_service

router = APIRouter(tags=["health"])


@router.get("/health", response_model=ApiResponse[HealthRead])
def get_health(db: Session = Depends(get_db)) -> ApiResponse[HealthRead]:
    """Verify database connectivity, demo mode flag, and local Nmap availability."""
    db.execute(text("SELECT 1"))
    cfg = get_settings()
    demo_mode = settings_service.get_demo_mode(db)
    nmap_path = detect_nmap_path()
    return ApiResponse(
        data=HealthRead(
            status="ok",
            database="connected",
            demo_mode=demo_mode,
            nmap_available=nmap_path is not None,
            nmap_path=nmap_path,
            version=cfg.app_version,
            environment=cfg.app_env,
        )
    )
