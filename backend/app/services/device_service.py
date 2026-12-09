"""Device inventory business logic and audit integration."""

from __future__ import annotations

import json
from enum import Enum

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models.device import Device
from app.repositories import device_repository
from app.schemas.device import DeviceCreate, DeviceUpdate
from app.services.audit_service import record_audit

_NON_NULLABLE_FIELDS = frozenset(
    {"name", "ip_address", "device_type", "environment", "status", "is_monitored", "is_demo"}
)


def list_devices(
    db: Session,
    *,
    q: str | None = None,
    device_type: str | None = None,
    status: str | None = None,
    page: int = 1,
    per_page: int = 20,
) -> tuple[list[Device], int]:
    """Return paginated device inventory filtered by search query, type, and status."""
    return device_repository.list_devices(
        db,
        q=q,
        device_type=device_type,
        status=status,
        page=page,
        per_page=per_page,
    )


def get_device(db: Session, device_id: int) -> Device:
    """Return a device by ID or raise NotFoundError."""
    device = device_repository.get_device_by_id(db, device_id)
    if device is None:
        raise NotFoundError(f"Device with id {device_id} was not found.")
    return device


def create_device(
    db: Session,
    payload: DeviceCreate,
    *,
    actor: str = "local_operator",
    source_ip: str = "127.0.0.1",
) -> Device:
    """Create a new device after enforcing unique IP address and recording an audit trail."""
    existing = device_repository.get_device_by_ip(db, payload.ip_address)
    if existing is not None:
        raise ConflictError(
            f"Device with IP address '{payload.ip_address}' already exists.",
            details=[{"field": "ip_address", "ip_address": payload.ip_address}],
        )

    device = Device(
        name=payload.name,
        ip_address=payload.ip_address,
        hostname=payload.hostname,
        device_type=payload.device_type.value,
        environment=payload.environment,
        os_guess=payload.os_guess,
        vendor=payload.vendor,
        location=payload.location,
        description=payload.description,
        tags_json=json.dumps(payload.tags),
        status=payload.status.value,
        is_monitored=payload.is_monitored,
        is_demo=payload.is_demo,
    )
    device_repository.create_device(db, device)

    audit_details = {
        "name": device.name,
        "ip_address": device.ip_address,
        "device_type": device.device_type,
    }
    if payload.mac_address is not None:
        audit_details["mac_address"] = payload.mac_address

    record_audit(
        db,
        action="device.create",
        resource_type="device",
        resource_id=device.id,
        outcome="success",
        details=audit_details,
        actor=actor,
        source_ip=source_ip,
    )
    db.commit()
    db.refresh(device)
    return device


def update_device(
    db: Session,
    device_id: int,
    payload: DeviceUpdate,
    *,
    actor: str = "local_operator",
    source_ip: str = "127.0.0.1",
) -> Device:
    """Apply partial updates to an existing device and record an audit trail."""
    device = get_device(db, device_id)
    updates = payload.model_dump(exclude_unset=True)

    new_ip = updates.get("ip_address")
    if new_ip is not None and new_ip != device.ip_address:
        conflict = device_repository.get_device_by_ip(db, new_ip)
        if conflict is not None and conflict.id != device_id:
            raise ConflictError(
                f"Device with IP address '{new_ip}' already exists.",
                details=[{"field": "ip_address", "ip_address": new_ip}],
            )

    for field, value in updates.items():
        if field == "mac_address":
            # `devices` ORM table does not store MAC address directly; keep validated input in audit details.
            continue
        if field == "tags":
            if value is not None:
                device.tags_json = json.dumps(value)
            continue
        if field in _NON_NULLABLE_FIELDS and value is None:
            continue
        if isinstance(value, Enum):
            setattr(device, field, value.value)
        else:
            setattr(device, field, value)

    db.flush()
    record_audit(
        db,
        action="device.update",
        resource_type="device",
        resource_id=device.id,
        outcome="success",
        details={"updated_fields": sorted(updates.keys()), "ip_address": device.ip_address},
        actor=actor,
        source_ip=source_ip,
    )
    db.commit()
    db.refresh(device)
    return device


def delete_device(
    db: Session,
    device_id: int,
    *,
    actor: str = "local_operator",
    source_ip: str = "127.0.0.1",
) -> None:
    """Delete an existing device and record an audit trail."""
    device = get_device(db, device_id)
    snapshot = {"name": device.name, "ip_address": device.ip_address}
    device_repository.delete_device(db, device)
    record_audit(
        db,
        action="device.delete",
        resource_type="device",
        resource_id=device_id,
        outcome="success",
        details=snapshot,
        actor=actor,
        source_ip=source_ip,
    )
    db.commit()
