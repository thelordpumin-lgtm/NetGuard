"""Monitoring summary, on-demand runs, jobs CRUD, results history, and CSV export endpoints."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Body, Depends, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import build_pagination_meta, get_client_ip, get_db
from app.schemas.common import ApiResponse, PaginatedResponse
from app.schemas.monitoring import (
    MonitoringJobCreate,
    MonitoringJobRead,
    MonitoringJobUpdate,
    MonitoringResultRead,
    MonitoringResultStatus,
    MonitoringRunRequest,
    MonitoringRunResponse,
    MonitoringSummaryRead,
    ProbeMethodEnum,
)
from app.services import monitoring_service

router = APIRouter(prefix="/monitoring", tags=["monitoring"])


@router.get("/summary", response_model=ApiResponse[MonitoringSummaryRead])
def get_monitoring_summary(db: Session = Depends(get_db)) -> ApiResponse[MonitoringSummaryRead]:
    """Return high-level device inventory, availability, latency, and alert/finding KPIs."""
    return ApiResponse(data=monitoring_service.get_monitoring_summary(db))


@router.post("/run", response_model=ApiResponse[MonitoringRunResponse])
async def run_monitoring_now(
    request: Request,
    payload: MonitoringRunRequest | None = Body(default=None),
    db: Session = Depends(get_db),
) -> ApiResponse[MonitoringRunResponse]:
    """Trigger an immediate scope-checked monitoring cycle."""
    req = payload or MonitoringRunRequest()
    result = await monitoring_service.run_monitoring_cycle(
        db,
        device_ids=req.device_ids,
        probe_method=req.probe_method.value if req.probe_method is not None else None,
        probe_port=req.probe_port,
        job_id=req.job_id,
        scenario_overrides=req.scenario_overrides,
        source_ip=get_client_ip(request),
    )
    return ApiResponse(data=result)


@router.get("/jobs", response_model=PaginatedResponse[MonitoringJobRead])
def list_monitoring_jobs(
    device_id: int | None = Query(default=None, ge=1),
    is_active: bool | None = Query(default=None),
    probe_method: ProbeMethodEnum | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[MonitoringJobRead]:
    """List configured monitoring jobs."""
    items, total = monitoring_service.list_jobs(
        db,
        device_id=device_id,
        is_active=is_active,
        probe_method=probe_method.value if probe_method is not None else None,
        page=page,
        per_page=per_page,
    )
    return PaginatedResponse(
        data=[MonitoringJobRead.model_validate(item) for item in items],
        meta=build_pagination_meta(total, page, per_page),
    )


@router.post(
    "/jobs",
    response_model=ApiResponse[MonitoringJobRead],
    status_code=status.HTTP_201_CREATED,
)
def create_monitoring_job(
    payload: MonitoringJobCreate,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> ApiResponse[MonitoringJobRead]:
    """Create a new monitoring job and set the Location header."""
    created = monitoring_service.create_job(db, payload, source_ip=get_client_ip(request))
    response.headers["Location"] = f"/api/v1/monitoring/jobs/{created.id}"
    return ApiResponse(data=MonitoringJobRead.model_validate(created))


@router.patch("/jobs/{job_id}", response_model=ApiResponse[MonitoringJobRead])
def update_monitoring_job(
    job_id: int,
    payload: MonitoringJobUpdate,
    request: Request,
    db: Session = Depends(get_db),
) -> ApiResponse[MonitoringJobRead]:
    """Partially update an existing monitoring job."""
    updated = monitoring_service.update_job(
        db,
        job_id,
        payload,
        source_ip=get_client_ip(request),
    )
    return ApiResponse(data=MonitoringJobRead.model_validate(updated))


@router.delete("/jobs/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_monitoring_job(
    job_id: int,
    request: Request,
    db: Session = Depends(get_db),
) -> Response:
    """Delete a monitoring job."""
    monitoring_service.delete_job(db, job_id, source_ip=get_client_ip(request))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/results", response_model=PaginatedResponse[MonitoringResultRead])
def list_monitoring_results(
    device_id: int | None = Query(default=None, ge=1),
    result_status: MonitoringResultStatus | None = Query(default=None, alias="status"),
    start_time: datetime | None = Query(default=None),
    end_time: datetime | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> PaginatedResponse[MonitoringResultRead]:
    """List historical monitoring probe results ordered newest first."""
    items, total = monitoring_service.list_results(
        db,
        device_id=device_id,
        status=result_status.value if result_status is not None else None,
        start_time=start_time,
        end_time=end_time,
        page=page,
        per_page=per_page,
    )
    return PaginatedResponse(
        data=[monitoring_service.serialize_result(item) for item in items],
        meta=build_pagination_meta(total, page, per_page),
    )


@router.get("/results/export.csv")
def export_monitoring_results_csv(
    device_id: int | None = Query(default=None, ge=1),
    result_status: MonitoringResultStatus | None = Query(default=None, alias="status"),
    start_time: datetime | None = Query(default=None),
    end_time: datetime | None = Query(default=None),
    db: Session = Depends(get_db),
) -> Response:
    """Export monitoring probe results as a formula-safe CSV attachment."""
    csv_body = monitoring_service.export_results_csv(
        db,
        device_id=device_id,
        status=result_status.value if result_status is not None else None,
        start_time=start_time,
        end_time=end_time,
    )
    return Response(
        content=csv_body,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="netguard-monitoring-results.csv"'
        },
    )
