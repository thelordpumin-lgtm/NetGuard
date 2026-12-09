"""Device inventory CRUD endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import build_pagination_meta, get_client_ip, get_db
from app.schemas.common import ApiResponse, PaginatedResponse
from app.schemas.device import DeviceCreate, DeviceRead, DeviceStatus, DeviceType, DeviceUpdate
from app.services import device_service

router = APIRouter(prefix="/devices", tags=["devices"])


@router.get("", response_model=PaginatedResponse[DeviceRead])
def list_devices(
    q: str | None = Query(default=None, description="Search name, IP, hostname, or description."),
    device_type: DeviceType | None = Query(default=None),
    device_status: DeviceStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[DeviceRead]:
    """List managed devices with search, filtering, and pagination."""
    items, total = device_service.list_devices(
        db,
        q=q,
        device_type=device_type.value if device_type is not None else None,
        status=device_status.value if device_status is not None else None,
        page=page,
        per_page=per_page,
    )
    return PaginatedResponse(
        data=[DeviceRead.model_validate(item) for item in items],
        meta=build_pagination_meta(total, page, per_page),
    )


@router.post("", response_model=ApiResponse[DeviceRead], status_code=status.HTTP_201_CREATED)
def create_device(
    payload: DeviceCreate,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> ApiResponse[DeviceRead]:
    """Create a new device in inventory and set the Location header."""
    created = device_service.create_device(db, payload, source_ip=get_client_ip(request))
    response.headers["Location"] = f"/api/v1/devices/{created.id}"
    return ApiResponse(data=DeviceRead.model_validate(created))


@router.get("/{device_id}", response_model=ApiResponse[DeviceRead])
def get_device(device_id: int, db: Session = Depends(get_db)) -> ApiResponse[DeviceRead]:
    """Retrieve a single device by ID."""
    device = device_service.get_device(db, device_id)
    return ApiResponse(data=DeviceRead.model_validate(device))


@router.patch("/{device_id}", response_model=ApiResponse[DeviceRead])
def update_device(
    device_id: int,
    payload: DeviceUpdate,
    request: Request,
    db: Session = Depends(get_db),
) -> ApiResponse[DeviceRead]:
    """Partially update an existing device."""
    updated = device_service.update_device(
        db,
        device_id,
        payload,
        source_ip=get_client_ip(request),
    )
    return ApiResponse(data=DeviceRead.model_validate(updated))


@router.delete("/{device_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_device(
    device_id: int,
    request: Request,
    db: Session = Depends(get_db),
) -> Response:
    """Delete a device and its cascaded telemetry records."""
    device_service.delete_device(db, device_id, source_ip=get_client_ip(request))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
