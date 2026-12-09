"""Operational and security report summary and sanitized CSV export endpoints."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.common import ApiResponse
from app.schemas.report import ReportSummaryRead
from app.services import report_service

router = APIRouter(prefix="/reports", tags=["reports"])

ReportCsvSection = Literal["summary", "monitoring", "devices", "findings"]


@router.get("/summary", response_model=ApiResponse[ReportSummaryRead])
def get_report_summary(
    assessment_id: int | None = Query(default=None, ge=1),
    window_hours: int | None = Query(default=None, ge=1, le=8760),
    start_time: datetime | None = Query(default=None),
    end_time: datetime | None = Query(default=None),
    db: Session = Depends(get_db),
) -> ApiResponse[ReportSummaryRead]:
    """Aggregate all 8 FR-10 operational and security report sections from live data."""
    summary = report_service.get_report_summary(
        db,
        assessment_id=assessment_id,
        window_hours=window_hours,
        start_time=start_time,
        end_time=end_time,
    )
    return ApiResponse(data=summary)


@router.get("/export/csv")
def export_report_csv(
    report_type: ReportCsvSection | None = Query(default=None),
    section: ReportCsvSection | None = Query(default=None),
    assessment_id: int | None = Query(default=None, ge=1),
    window_hours: int | None = Query(default=None, ge=1, le=8760),
    start_time: datetime | None = Query(default=None),
    end_time: datetime | None = Query(default=None),
    db: Session = Depends(get_db),
) -> Response:
    """Export a formula-safe CSV attachment for summary, monitoring, devices, or findings."""
    csv_body, filename = report_service.export_report_csv(
        db,
        section=section,
        report_type=report_type,
        assessment_id=assessment_id,
        window_hours=window_hours,
        start_time=start_time,
        end_time=end_time,
    )
    return Response(
        content=csv_body,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
