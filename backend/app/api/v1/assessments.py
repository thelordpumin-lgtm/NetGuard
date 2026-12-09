"""Authorized security discovery, port-scan assessment, and device import endpoints."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import build_pagination_meta, get_client_ip, get_db
from app.schemas.assessment import (
    AssessmentDetailRead,
    AssessmentSummaryRead,
    DiscoveryRequest,
    ImportDevicesRequest,
    ImportDevicesResultRead,
    PortScanRequest,
)
from app.schemas.common import ApiResponse, PaginatedResponse
from app.services import assessment_service

router = APIRouter(prefix="/assessments", tags=["assessments"])


@router.post(
    "/discovery",
    response_model=ApiResponse[AssessmentDetailRead],
    status_code=status.HTTP_201_CREATED,
)
async def run_discovery_assessment(
    payload: DiscoveryRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> ApiResponse[AssessmentDetailRead]:
    """Run scope-authorized host discovery and annotate inventory membership."""
    created = await assessment_service.run_discovery(
        db,
        payload,
        source_ip=get_client_ip(request),
    )
    response.headers["Location"] = f"/api/v1/assessments/{created.id}"
    return ApiResponse(data=assessment_service.serialize_assessment_detail(db, created))


@router.post(
    "/port-scan",
    response_model=ApiResponse[AssessmentDetailRead],
    status_code=status.HTTP_201_CREATED,
)
async def run_port_scan_assessment(
    payload: PortScanRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> ApiResponse[AssessmentDetailRead]:
    """Run scope-authorized non-offensive port scan and classify exposure findings."""
    created = await assessment_service.run_port_scan(
        db,
        payload,
        source_ip=get_client_ip(request),
    )
    response.headers["Location"] = f"/api/v1/assessments/{created.id}"
    return ApiResponse(data=assessment_service.serialize_assessment_detail(db, created))


@router.get("", response_model=PaginatedResponse[AssessmentSummaryRead])
def list_assessments(
    assessment_status: Literal[
        "pending", "running", "completed", "failed", "cancelled", "timed_out"
    ]
    | None = Query(default=None, alias="status"),
    engine: Literal["demo", "nmap", "tcp_socket"] | None = Query(default=None),
    profile: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[AssessmentSummaryRead]:
    """List paginated assessment runs ordered newest first."""
    items, total = assessment_service.list_assessments(
        db,
        status=assessment_status,
        engine=engine,
        profile=profile,
        page=page,
        per_page=per_page,
    )
    return PaginatedResponse(
        data=[AssessmentSummaryRead.model_validate(item) for item in items],
        meta=build_pagination_meta(total, page, per_page),
    )


@router.get("/{assessment_id}", response_model=ApiResponse[AssessmentDetailRead])
def get_assessment(
    assessment_id: int,
    db: Session = Depends(get_db),
) -> ApiResponse[AssessmentDetailRead]:
    """Retrieve full details, port results, and security findings for an assessment."""
    assessment = assessment_service.get_assessment(db, assessment_id)
    return ApiResponse(data=assessment_service.serialize_assessment_detail(db, assessment))


@router.post(
    "/{assessment_id}/import-devices",
    response_model=ApiResponse[ImportDevicesResultRead],
    status_code=status.HTTP_201_CREATED,
)
def import_discovered_devices(
    assessment_id: int,
    payload: ImportDevicesRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> ApiResponse[ImportDevicesResultRead]:
    """Import discovered hosts from an assessment into device inventory."""
    result = assessment_service.import_discovered_devices(
        db,
        assessment_id,
        payload,
        source_ip=get_client_ip(request),
    )
    return ApiResponse(data=result)
