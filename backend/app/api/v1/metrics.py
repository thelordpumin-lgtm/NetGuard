"""Time-series and aggregated monitoring metrics endpoints."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.common import ApiResponse
from app.schemas.metrics import DeviceMetricsRead, MetricsOverviewRead
from app.services import monitoring_service

router = APIRouter(prefix="/metrics", tags=["metrics"])


@router.get("/overview", response_model=ApiResponse[MetricsOverviewRead])
def get_metrics_overview(
    start_time: datetime | None = Query(default=None),
    end_time: datetime | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
) -> ApiResponse[MetricsOverviewRead]:
    """Return aggregated availability, latency, packet loss, and time-series overview."""
    return ApiResponse(
        data=monitoring_service.get_metrics_overview(
            db,
            start_time=start_time,
            end_time=end_time,
            limit=limit,
        )
    )


@router.get("/devices/{device_id}", response_model=ApiResponse[DeviceMetricsRead])
def get_device_metrics(
    device_id: int,
    start_time: datetime | None = Query(default=None),
    end_time: datetime | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
) -> ApiResponse[DeviceMetricsRead]:
    """Return per-device availability, latency, packet loss, and time-series samples."""
    return ApiResponse(
        data=monitoring_service.get_device_metrics(
            db,
            device_id,
            start_time=start_time,
            end_time=end_time,
            limit=limit,
        )
    )
