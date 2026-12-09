"""Alert management and lifecycle endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.api.deps import build_pagination_meta, get_client_ip, get_db
from app.schemas.alert import AlertRead, AlertSeverity, AlertStatus
from app.schemas.common import ApiResponse, PaginatedResponse
from app.services import alert_service

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("", response_model=PaginatedResponse[AlertRead])
def list_alerts(
    alert_status: AlertStatus | None = Query(default=None, alias="status"),
    alert_type: str | None = Query(default=None),
    severity: AlertSeverity | None = Query(default=None),
    device_id: int | None = Query(default=None, ge=1),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[AlertRead]:
    """List deduplicated alerts with optional status, type, severity, and device filters."""
    items, total = alert_service.list_alerts(
        db,
        status=alert_status.value if alert_status is not None else None,
        alert_type=alert_type,
        severity=severity.value if severity is not None else None,
        device_id=device_id,
        page=page,
        per_page=per_page,
    )
    return PaginatedResponse(
        data=[alert_service.serialize_alert(item) for item in items],
        meta=build_pagination_meta(total, page, per_page),
    )


@router.patch("/{alert_id}/acknowledge", response_model=ApiResponse[AlertRead])
def acknowledge_alert(
    alert_id: int,
    request: Request,
    db: Session = Depends(get_db),
) -> ApiResponse[AlertRead]:
    """Acknowledge a new alert."""
    alert = alert_service.acknowledge_alert(db, alert_id, source_ip=get_client_ip(request))
    return ApiResponse(data=alert_service.serialize_alert(alert))


@router.patch("/{alert_id}/resolve", response_model=ApiResponse[AlertRead])
def resolve_alert(
    alert_id: int,
    request: Request,
    db: Session = Depends(get_db),
) -> ApiResponse[AlertRead]:
    """Resolve an active or acknowledged alert."""
    alert = alert_service.resolve_alert(db, alert_id, source_ip=get_client_ip(request))
    return ApiResponse(data=alert_service.serialize_alert(alert))
