"""Repository for device inventory persistence and querying."""

from __future__ import annotations

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.device import Device


def _escape_like(term: str) -> str:
    """Escape SQL LIKE wildcard characters for safe substring matching."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def list_devices(
    db: Session,
    *,
    q: str | None = None,
    device_type: str | None = None,
    status: str | None = None,
    page: int = 1,
    per_page: int = 20,
) -> tuple[list[Device], int]:
    """Return paginated devices matching optional search and filter criteria."""
    filters = []
    if q is not None and q.strip():
        pattern = f"%{_escape_like(q.strip())}%"
        filters.append(
            or_(
                Device.name.ilike(pattern, escape="\\"),
                Device.ip_address.ilike(pattern, escape="\\"),
                Device.hostname.ilike(pattern, escape="\\"),
                Device.description.ilike(pattern, escape="\\"),
            )
        )
    if device_type is not None:
        filters.append(Device.device_type == device_type)
    if status is not None:
        filters.append(Device.status == status)

    count_stmt = select(func.count(Device.id)).where(*filters)
    total = int(db.scalar(count_stmt) or 0)

    offset = (page - 1) * per_page
    items_stmt = (
        select(Device)
        .where(*filters)
        .order_by(Device.id.asc())
        .offset(offset)
        .limit(per_page)
    )
    items = list(db.scalars(items_stmt).all())
    return items, total


def get_device_by_id(db: Session, device_id: int) -> Device | None:
    """Fetch a single device by primary key."""
    return db.scalar(select(Device).where(Device.id == device_id))


def get_device_by_ip(db: Session, ip_address: str) -> Device | None:
    """Fetch a single device by exact normalized IP address."""
    return db.scalar(select(Device).where(Device.ip_address == ip_address))


def create_device(db: Session, device: Device) -> Device:
    """Stage a new device record and flush to assign its primary key."""
    db.add(device)
    db.flush()
    return device


def delete_device(db: Session, device: Device) -> None:
    """Stage deletion of an existing device record."""
    db.delete(device)
    db.flush()
