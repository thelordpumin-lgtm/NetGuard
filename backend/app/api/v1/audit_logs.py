"""Audit log query endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import build_pagination_meta, get_db
from app.schemas.audit_log import AuditLogRead
from app.schemas.common import PaginatedResponse
from app.services import audit_service

router = APIRouter(prefix="/audit-logs", tags=["audit-logs"])


@router.get("", response_model=PaginatedResponse[AuditLogRead])
def list_audit_logs(
    action: str | None = Query(default=None),
    resource_type: str | None = Query(default=None),
    outcome: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[AuditLogRead]:
    """List immutable audit log records newest-first with optional filtering."""
    items, total = audit_service.list_audit_logs(
        db,
        action=action,
        resource_type=resource_type,
        outcome=outcome,
        page=page,
        per_page=per_page,
    )
    return PaginatedResponse(
        data=[AuditLogRead.model_validate(item) for item in items],
        meta=build_pagination_meta(total, page, per_page),
    )
