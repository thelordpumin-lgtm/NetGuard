"""Alert deduplication and lifecycle service."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.database import utc_now
from app.core.exceptions import ConflictError, NotFoundError
from app.models.alert import Alert
from app.repositories import alert_repository
from app.schemas.alert import AlertRead
from app.services.audit_service import record_audit


def serialize_alert(alert: Alert) -> AlertRead:
    """Convert an Alert ORM instance into AlertRead with optional device context."""
    return AlertRead(
        id=alert.id,
        device_id=alert.device_id,
        device_name=alert.device.name if alert.device is not None else None,
        device_ip=alert.device.ip_address if alert.device is not None else None,
        assessment_id=alert.assessment_id,
        alert_type=alert.alert_type,
        dedup_key=alert.dedup_key,
        severity=alert.severity,
        status=alert.status,
        title=alert.title,
        message=alert.message,
        metric_value=alert.metric_value,
        threshold_value=alert.threshold_value,
        occurrence_count=alert.occurrence_count,
        first_triggered_at=alert.first_triggered_at,
        last_triggered_at=alert.last_triggered_at,
        is_demo=alert.is_demo,
        acknowledged_by=alert.acknowledged_by,
        acknowledged_at=alert.acknowledged_at,
        resolved_at=alert.resolved_at,
        created_at=alert.created_at,
    )


def trigger_alert(
    db: Session,
    *,
    alert_type: str,
    severity: str,
    title: str,
    message: str,
    device_id: int | None = None,
    assessment_id: int | None = None,
    dedup_qualifier: str = "",
    metric_value: float | None = None,
    threshold_value: float | None = None,
    is_demo: bool = False,
) -> Alert:
    """Create a new alert or increment an active/acknowledged deduplicated alert."""
    scope_part = str(device_id) if device_id is not None else "system"
    dedup_key = f"{alert_type}:{scope_part}:{dedup_qualifier}"

    existing = alert_repository.find_active_by_dedup_key(db, dedup_key)
    now = utc_now()
    if existing is not None:
        existing.occurrence_count += 1
        existing.last_triggered_at = now
        existing.metric_value = metric_value
        existing.threshold_value = threshold_value
        existing.message = message
        existing.severity = severity
        existing.title = title
        db.flush()
        return existing

    alert = Alert(
        device_id=device_id,
        assessment_id=assessment_id,
        alert_type=alert_type,
        dedup_key=dedup_key,
        severity=severity,
        status="new",
        title=title,
        message=message,
        metric_value=metric_value,
        threshold_value=threshold_value,
        occurrence_count=1,
        first_triggered_at=now,
        last_triggered_at=now,
        is_demo=is_demo,
    )
    return alert_repository.create_alert(db, alert)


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
    """Return paginated alerts matching filter criteria."""
    return alert_repository.list_alerts(
        db,
        status=status,
        alert_type=alert_type,
        severity=severity,
        device_id=device_id,
        page=page,
        per_page=per_page,
    )


def get_alert(db: Session, alert_id: int) -> Alert:
    """Return an alert by ID or raise NotFoundError."""
    alert = alert_repository.get_alert_by_id(db, alert_id)
    if alert is None:
        raise NotFoundError(f"Alert with id {alert_id} was not found.")
    return alert


def acknowledge_alert(
    db: Session,
    alert_id: int,
    *,
    actor: str = "local_operator",
    source_ip: str = "127.0.0.1",
) -> Alert:
    """Acknowledge a new alert and record an audit log entry."""
    alert = get_alert(db, alert_id)
    if alert.status == "resolved":
        raise ConflictError(
            f"Alert {alert_id} is already resolved and cannot be acknowledged.",
            details=[{"alert_id": alert_id, "status": alert.status}],
        )

    if alert.status == "new":
        alert.status = "acknowledged"
        alert.acknowledged_by = actor
        alert.acknowledged_at = utc_now()
        record_audit(
            db,
            action="alert.acknowledge",
            resource_type="alert",
            resource_id=alert.id,
            outcome="success",
            details={"alert_type": alert.alert_type, "dedup_key": alert.dedup_key},
            actor=actor,
            source_ip=source_ip,
        )
        db.commit()
        db.refresh(alert)

    return alert


def resolve_alert(
    db: Session,
    alert_id: int,
    *,
    actor: str = "local_operator",
    source_ip: str = "127.0.0.1",
) -> Alert:
    """Resolve a new or acknowledged alert and record an audit log entry."""
    alert = get_alert(db, alert_id)
    if alert.status != "resolved":
        alert.status = "resolved"
        alert.resolved_at = utc_now()
        record_audit(
            db,
            action="alert.resolve",
            resource_type="alert",
            resource_id=alert.id,
            outcome="success",
            details={"alert_type": alert.alert_type, "dedup_key": alert.dedup_key},
            actor=actor,
            source_ip=source_ip,
        )
        db.commit()
        db.refresh(alert)

    return alert
