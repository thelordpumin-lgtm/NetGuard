"""Repository for monitoring jobs and probe result time-series queries."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.finding import SecurityFinding
from app.models.monitoring import MonitoringJob, MonitoringResult


def list_jobs(
    db: Session,
    *,
    device_id: int | None = None,
    is_active: bool | None = None,
    probe_method: str | None = None,
    page: int = 1,
    per_page: int = 20,
) -> tuple[list[MonitoringJob], int]:
    """Return paginated monitoring jobs with optional filters."""
    filters = []
    if device_id is not None:
        filters.append(MonitoringJob.device_id == device_id)
    if is_active is not None:
        filters.append(MonitoringJob.is_active == is_active)
    if probe_method is not None and probe_method.strip():
        filters.append(MonitoringJob.probe_method == probe_method.strip())

    total = int(db.scalar(select(func.count(MonitoringJob.id)).where(*filters)) or 0)
    offset = (page - 1) * per_page
    items = list(
        db.scalars(
            select(MonitoringJob)
            .where(*filters)
            .order_by(MonitoringJob.id.asc())
            .offset(offset)
            .limit(per_page)
        ).all()
    )
    return items, total


def get_job_by_id(db: Session, job_id: int) -> MonitoringJob | None:
    """Fetch a monitoring job by primary key."""
    return db.scalar(select(MonitoringJob).where(MonitoringJob.id == job_id))


def create_job(db: Session, job: MonitoringJob) -> MonitoringJob:
    """Stage a new monitoring job and flush to assign its ID."""
    db.add(job)
    db.flush()
    return job


def delete_job(db: Session, job: MonitoringJob) -> None:
    """Stage deletion of an existing monitoring job."""
    db.delete(job)
    db.flush()


def create_result(db: Session, result: MonitoringResult) -> MonitoringResult:
    """Stage a monitoring result sample and flush to assign its ID."""
    db.add(result)
    db.flush()
    return result


def list_results(
    db: Session,
    *,
    device_id: int | None = None,
    status: str | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    page: int = 1,
    per_page: int = 50,
) -> tuple[list[MonitoringResult], int]:
    """Return paginated monitoring results ordered newest first."""
    filters = []
    if device_id is not None:
        filters.append(MonitoringResult.device_id == device_id)
    if status is not None and status.strip():
        filters.append(MonitoringResult.status == status.strip())
    if start_time is not None:
        filters.append(MonitoringResult.checked_at >= start_time)
    if end_time is not None:
        filters.append(MonitoringResult.checked_at <= end_time)

    total = int(db.scalar(select(func.count(MonitoringResult.id)).where(*filters)) or 0)
    offset = (page - 1) * per_page
    items = list(
        db.scalars(
            select(MonitoringResult)
            .options(selectinload(MonitoringResult.device))
            .where(*filters)
            .order_by(MonitoringResult.checked_at.desc(), MonitoringResult.id.desc())
            .offset(offset)
            .limit(per_page)
        ).all()
    )
    return items, total


def list_results_for_export(
    db: Session,
    *,
    device_id: int | None = None,
    status: str | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    limit: int = 5000,
) -> list[MonitoringResult]:
    """Fetch bounded monitoring results ordered newest first for CSV export."""
    filters = []
    if device_id is not None:
        filters.append(MonitoringResult.device_id == device_id)
    if status is not None and status.strip():
        filters.append(MonitoringResult.status == status.strip())
    if start_time is not None:
        filters.append(MonitoringResult.checked_at >= start_time)
    if end_time is not None:
        filters.append(MonitoringResult.checked_at <= end_time)

    return list(
        db.scalars(
            select(MonitoringResult)
            .options(selectinload(MonitoringResult.device))
            .where(*filters)
            .order_by(MonitoringResult.checked_at.desc(), MonitoringResult.id.desc())
            .limit(limit)
        ).all()
    )


def list_metrics_samples(
    db: Session,
    *,
    device_id: int | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    limit: int = 100,
) -> list[MonitoringResult]:
    """Fetch latest monitoring samples ordered chronologically for time-series charts."""
    filters = []
    if device_id is not None:
        filters.append(MonitoringResult.device_id == device_id)
    if start_time is not None:
        filters.append(MonitoringResult.checked_at >= start_time)
    if end_time is not None:
        filters.append(MonitoringResult.checked_at <= end_time)

    latest_desc = list(
        db.scalars(
            select(MonitoringResult)
            .where(*filters)
            .order_by(MonitoringResult.checked_at.desc(), MonitoringResult.id.desc())
            .limit(limit)
        ).all()
    )
    latest_desc.reverse()
    return latest_desc


def list_all_results_window(db: Session, *, limit: int = 2000) -> list[MonitoringResult]:
    """Fetch recent monitoring results for dashboard summary KPI aggregation."""
    return list(
        db.scalars(
            select(MonitoringResult)
            .order_by(MonitoringResult.checked_at.desc(), MonitoringResult.id.desc())
            .limit(limit)
        ).all()
    )


def count_open_findings(db: Session) -> int:
    """Count open security findings for monitoring summary KPI."""
    return int(
        db.scalar(select(func.count(SecurityFinding.id)).where(SecurityFinding.status == "open"))
        or 0
    )
