"""Repository for alert persistence, deduplication lookup, and filtering."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.alert import Alert


def find_active_by_dedup_key(db: Session, dedup_key: str) -> Alert | None:
    """Find an open or acknowledged alert matching a deduplication key."""
    return db.scalar(
        select(Alert)
        .options(selectinload(Alert.device))
        .where(
            Alert.dedup_key == dedup_key,
            Alert.status.in_(("new", "acknowledged")),
        )
        .order_by(Alert.id.desc())
    )


def create_alert(db: Session, alert: Alert) -> Alert:
    """Stage a new alert record and flush to assign its primary key."""
    db.add(alert)
    db.flush()
    return alert


def get_alert_by_id(db: Session, alert_id: int) -> Alert | None:
    """Fetch an alert by primary key with device metadata."""
    return db.scalar(
        select(Alert).options(selectinload(Alert.device)).where(Alert.id == alert_id)
    )


def list_alerts(
    db: Session,
    *,
    status: str | None = None,
    alert_type: str | None = None,
    severity: str | None = None,
    device_id: int | None = None,
    page: int = 1,
    per_page: int = 20,
) -> tuple[list[Alert], int]:
    """Return paginated alerts ordered most recently triggered first."""
    filters = []
    if status is not None and status.strip():
        filters.append(Alert.status == status.strip())
    if alert_type is not None and alert_type.strip():
        filters.append(Alert.alert_type == alert_type.strip())
    if severity is not None and severity.strip():
        filters.append(Alert.severity == severity.strip())
    if device_id is not None:
        filters.append(Alert.device_id == device_id)

    total = int(db.scalar(select(func.count(Alert.id)).where(*filters)) or 0)
    offset = (page - 1) * per_page
    items = list(
        db.scalars(
            select(Alert)
            .options(selectinload(Alert.device))
            .where(*filters)
            .order_by(Alert.last_triggered_at.desc(), Alert.id.desc())
            .offset(offset)
            .limit(per_page)
        ).all()
    )
    return items, total


def count_active_alerts(db: Session) -> int:
    """Count alerts currently in new or acknowledged state."""
    return int(
        db.scalar(select(func.count(Alert.id)).where(Alert.status.in_(("new", "acknowledged"))))
        or 0
    )
