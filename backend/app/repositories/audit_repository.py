"""Repository for immutable audit trail persistence and querying."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


def create_audit_log(db: Session, entry: AuditLog) -> AuditLog:
    """Stage a new audit log record and flush to assign its ID."""
    db.add(entry)
    db.flush()
    return entry


def list_audit_logs(
    db: Session,
    *,
    action: str | None = None,
    resource_type: str | None = None,
    status: str | None = None,
    page: int = 1,
    per_page: int = 20,
) -> tuple[list[AuditLog], int]:
    """Return paginated audit log entries ordered newest first."""
    filters = []
    if action is not None and action.strip():
        filters.append(AuditLog.action == action.strip())
    if resource_type is not None and resource_type.strip():
        filters.append(AuditLog.resource_type == resource_type.strip())
    if status is not None and status.strip():
        filters.append(AuditLog.status == status.strip())

    total = int(db.scalar(select(func.count(AuditLog.id)).where(*filters)) or 0)
    offset = (page - 1) * per_page
    items = list(
        db.scalars(
            select(AuditLog)
            .where(*filters)
            .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
            .offset(offset)
            .limit(per_page)
        ).all()
    )
    return items, total
