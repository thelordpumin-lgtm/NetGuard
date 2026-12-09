"""Security findings query and triage endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.api.deps import build_pagination_meta, get_client_ip, get_db
from app.schemas.common import ApiResponse, PaginatedResponse
from app.schemas.finding import FindingRead, FindingSeverity, FindingStatus, FindingUpdate
from app.services import finding_service

router = APIRouter(prefix="/findings", tags=["findings"])


@router.get("", response_model=PaginatedResponse[FindingRead])
def list_findings(
    severity: FindingSeverity | None = Query(default=None),
    finding_status: FindingStatus | None = Query(default=None, alias="status"),
    assessment_id: int | None = Query(default=None, ge=1),
    device_id: int | None = Query(default=None, ge=1),
    category: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[FindingRead]:
    """List security findings with optional severity, status, assessment, and device filters."""
    items, total = finding_service.list_findings(
        db,
        severity=severity.value if severity is not None else None,
        status=finding_status.value if finding_status is not None else None,
        assessment_id=assessment_id,
        device_id=device_id,
        category=category,
        page=page,
        per_page=per_page,
    )
    return PaginatedResponse(
        data=[FindingRead.model_validate(item) for item in items],
        meta=build_pagination_meta(total, page, per_page),
    )


@router.get("/{finding_id}", response_model=ApiResponse[FindingRead])
def get_finding(finding_id: int, db: Session = Depends(get_db)) -> ApiResponse[FindingRead]:
    """Retrieve a single security finding by ID."""
    finding = finding_service.get_finding(db, finding_id)
    return ApiResponse(data=FindingRead.model_validate(finding))


@router.patch("/{finding_id}", response_model=ApiResponse[FindingRead])
def update_finding(
    finding_id: int,
    payload: FindingUpdate,
    request: Request,
    db: Session = Depends(get_db),
) -> ApiResponse[FindingRead]:
    """Update triage status and optional risk note on a security finding."""
    updated = finding_service.update_finding(
        db,
        finding_id,
        payload,
        source_ip=get_client_ip(request),
    )
    return ApiResponse(data=FindingRead.model_validate(updated))
