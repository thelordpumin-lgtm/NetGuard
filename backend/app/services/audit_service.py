"""Audit logging service with outcome normalization for NetGuard."""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy.orm import Session

from app.core.exceptions import ValidationDomainError
from app.models.audit_log import AuditLog
from app.repositories import audit_repository

_OUTCOME_TO_DB_STATUS: dict[str, str] = {
    "success": "success",
    "blocked": "blocked",
    "rejected": "blocked",
    "denied": "blocked",
    "failed": "failed",
    "error": "failed",
}


def normalize_outcome_status(outcome: str) -> str:
    """Map an API/service outcome string onto the `audit_logs.status` constraint."""
    key = outcome.strip().lower()
    mapped = _OUTCOME_TO_DB_STATUS.get(key)
    if mapped is None:
        raise ValidationDomainError(
            f"Unsupported audit outcome '{outcome}'. Allowed values: success, blocked, rejected, failed.",
            code="INVALID_AUDIT_OUTCOME",
        )
    return mapped


def record_audit(
    db: Session,
    action: str,
    resource_type: str,
    resource_id: str | int | None,
    outcome: str,
    details: dict[str, Any] | None = None,
    actor: str = "local_operator",
    source_ip: str = "127.0.0.1",
) -> AuditLog:
    """Create and stage an immutable audit log entry inside the provided session."""
    db_status = normalize_outcome_status(outcome)
    payload: dict[str, Any] = dict(details) if details else {}
    if source_ip:
        payload.setdefault("source_ip", source_ip)
    normalized_outcome = outcome.strip().lower()
    if normalized_outcome != db_status:
        payload.setdefault("outcome", normalized_outcome)

    entry = AuditLog(
        actor=actor,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id) if resource_id is not None else None,
        status=db_status,
        details_json=json.dumps(payload, default=str),
    )
    return audit_repository.create_audit_log(db, entry)


def list_audit_logs(
    db: Session,
    *,
    action: str | None = None,
    resource_type: str | None = None,
    outcome: str | None = None,
    page: int = 1,
    per_page: int = 20,
) -> tuple[list[AuditLog], int]:
    """Query paginated audit logs with optional action, resource type, and outcome filters."""
    status_filter = normalize_outcome_status(outcome) if outcome is not None else None
    return audit_repository.list_audit_logs(
        db,
        action=action,
        resource_type=resource_type,
        status=status_filter,
        page=page,
        per_page=per_page,
    )
