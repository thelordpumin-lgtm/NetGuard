"""Monitoring job orchestration, probe execution, summary KPIs, and time-series metrics."""

from __future__ import annotations

import csv
import io
from collections import OrderedDict
from datetime import datetime, timedelta
from enum import Enum

from sqlalchemy.orm import Session

from app.core.database import utc_now
from app.core.exceptions import (
    NotFoundError,
    ScopeNotAuthorizedError,
    ValidationDomainError,
)
from app.core.scope_guard import ScopeGuard
from app.models.device import Device
from app.models.monitoring import MonitoringJob, MonitoringResult
from app.monitoring.engine import MonitoringEngine
from app.monitoring.models import (
    OBSERVABLE_STATUSES,
    UP_STATUSES,
    calculate_availability_pct,
)
from app.repositories import (
    alert_repository,
    device_repository,
    monitoring_repository,
    scope_repository,
)
from app.schemas.metrics import (
    DeviceMetricPoint,
    DeviceMetricsRead,
    MetricsOverviewRead,
    OverviewMetricPoint,
)
from app.schemas.monitoring import (
    MonitoringJobCreate,
    MonitoringJobUpdate,
    MonitoringResultRead,
    MonitoringRunResponse,
    MonitoringSummaryRead,
)
from app.services import alert_service, settings_service
from app.services.audit_service import record_audit

_CSV_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _sanitize_csv_cell(value: object) -> str:
    """Neutralize spreadsheet formula prefixes in exported CSV cells."""
    if value is None:
        return ""
    text_val = str(value)
    if text_val and text_val[0] in _CSV_FORMULA_PREFIXES:
        return "'" + text_val
    return text_val


def serialize_result(result: MonitoringResult) -> MonitoringResultRead:
    """Convert MonitoringResult ORM instance into MonitoringResultRead."""
    return MonitoringResultRead(
        id=result.id,
        device_id=result.device_id,
        device_name=result.device.name if result.device is not None else None,
        device_ip=result.device.ip_address if result.device is not None else None,
        job_id=result.job_id,
        status=result.status,
        probe_method=result.probe_method,
        latency_ms=result.latency_ms,
        min_latency_ms=result.min_latency_ms,
        max_latency_ms=result.max_latency_ms,
        jitter_ms=result.jitter_ms,
        packet_loss_pct=result.packet_loss_pct,
        packets_sent=result.packets_sent,
        packets_received=result.packets_received,
        error_message=result.error_message,
        is_demo=result.is_demo,
        checked_at=result.checked_at,
    )


def list_jobs(
    db: Session,
    *,
    device_id: int | None = None,
    is_active: bool | None = None,
    probe_method: str | None = None,
    page: int = 1,
    per_page: int = 20,
) -> tuple[list[MonitoringJob], int]:
    """Return paginated monitoring jobs."""
    return monitoring_repository.list_jobs(
        db,
        device_id=device_id,
        is_active=is_active,
        probe_method=probe_method,
        page=page,
        per_page=per_page,
    )


def get_job(db: Session, job_id: int) -> MonitoringJob:
    """Fetch a monitoring job by ID or raise NotFoundError."""
    job = monitoring_repository.get_job_by_id(db, job_id)
    if job is None:
        raise NotFoundError(f"Monitoring job with id {job_id} was not found.")
    return job


def create_job(
    db: Session,
    payload: MonitoringJobCreate,
    *,
    actor: str = "local_operator",
    source_ip: str = "127.0.0.1",
) -> MonitoringJob:
    """Create a monitoring job and record an audit trail."""
    if payload.device_id is not None:
        device = device_repository.get_device_by_id(db, payload.device_id)
        if device is None:
            raise NotFoundError(f"Device with id {payload.device_id} was not found.")

    job = MonitoringJob(
        name=payload.name,
        device_id=payload.device_id,
        target=payload.target,
        probe_method=payload.probe_method.value,
        probe_port=payload.probe_port,
        interval_seconds=payload.interval_seconds,
        timeout_seconds=payload.timeout_seconds,
        latency_threshold_ms=payload.latency_threshold_ms,
        packet_loss_threshold_pct=payload.packet_loss_threshold_pct,
        is_active=payload.is_active,
        is_demo=payload.is_demo,
        last_status="idle",
    )
    monitoring_repository.create_job(db, job)
    record_audit(
        db,
        action="monitoring_job.create",
        resource_type="monitoring_job",
        resource_id=job.id,
        outcome="success",
        details={"name": job.name, "target": job.target, "probe_method": job.probe_method},
        actor=actor,
        source_ip=source_ip,
    )
    db.commit()
    db.refresh(job)
    return job


def update_job(
    db: Session,
    job_id: int,
    payload: MonitoringJobUpdate,
    *,
    actor: str = "local_operator",
    source_ip: str = "127.0.0.1",
) -> MonitoringJob:
    """Partially update a monitoring job and record an audit trail."""
    job = get_job(db, job_id)
    updates = payload.model_dump(exclude_unset=True)

    if "device_id" in updates and updates["device_id"] is not None:
        device = device_repository.get_device_by_id(db, updates["device_id"])
        if device is None:
            raise NotFoundError(f"Device with id {updates['device_id']} was not found.")

    for field, value in updates.items():
        if value is None and field not in {"device_id", "probe_port"}:
            continue
        if isinstance(value, Enum):
            setattr(job, field, value.value)
        else:
            setattr(job, field, value)

    db.flush()
    record_audit(
        db,
        action="monitoring_job.update",
        resource_type="monitoring_job",
        resource_id=job.id,
        outcome="success",
        details={"updated_fields": sorted(updates.keys())},
        actor=actor,
        source_ip=source_ip,
    )
    db.commit()
    db.refresh(job)
    return job


def delete_job(
    db: Session,
    job_id: int,
    *,
    actor: str = "local_operator",
    source_ip: str = "127.0.0.1",
) -> None:
    """Delete a monitoring job and record an audit trail."""
    job = get_job(db, job_id)
    snapshot = {"name": job.name, "target": job.target}
    monitoring_repository.delete_job(db, job)
    record_audit(
        db,
        action="monitoring_job.delete",
        resource_type="monitoring_job",
        resource_id=job_id,
        outcome="success",
        details=snapshot,
        actor=actor,
        source_ip=source_ip,
    )
    db.commit()


def _resolve_target_devices(
    db: Session,
    *,
    device_ids: list[int] | None,
    job: MonitoringJob | None,
    demo_mode: bool,
) -> list[Device]:
    """Resolve target Device records for a monitoring cycle."""
    if device_ids is not None and len(device_ids) > 0:
        unique_ids = list(dict.fromkeys(device_ids))
        devices = device_repository.list_devices_by_ids(db, unique_ids)
        found_ids = {d.id for d in devices}
        missing = [did for did in unique_ids if did not in found_ids]
        if missing:
            raise NotFoundError(f"Device(s) not found: {missing}.")
        return devices

    if job is not None and job.device_id is not None:
        device = device_repository.get_device_by_id(db, job.device_id)
        if device is None:
            raise NotFoundError(f"Device with id {job.device_id} was not found.")
        return [device]

    return device_repository.list_monitored_devices(db, is_demo=demo_mode)


async def run_monitoring_cycle(
    db: Session,
    *,
    device_ids: list[int] | None = None,
    probe_method: str | None = None,
    probe_port: int | None = None,
    job_id: int | None = None,
    engine: MonitoringEngine | None = None,
    scenario_overrides: dict[str, str] | None = None,
    actor: str = "local_operator",
    source_ip: str = "127.0.0.1",
) -> MonitoringRunResponse:
    """Execute a scope-guarded monitoring cycle across target devices and emit alerts."""
    runtime_settings = settings_service.get_runtime_settings(db)
    demo_mode = runtime_settings.demo_mode

    job = get_job(db, job_id) if job_id is not None else None
    devices = _resolve_target_devices(db, device_ids=device_ids, job=job, demo_mode=demo_mode)

    active_scopes, _ = scope_repository.list_scopes(db, is_active=True, page=1, per_page=250)

    # Mandatory pre-flight ScopeGuard check on every real-mode target before running probes.
    if not demo_mode:
        for device in devices:
            try:
                ScopeGuard.authorize_target(
                    device.ip_address,
                    active_scopes=active_scopes,
                    demo_mode=False,
                )
            except (ScopeNotAuthorizedError, ValidationDomainError) as exc:
                record_audit(
                    db,
                    action="monitoring.run",
                    resource_type="monitoring",
                    resource_id=device.id,
                    outcome="rejected",
                    details={
                        "device_name": device.name,
                        "ip_address": device.ip_address,
                        "error_code": exc.code,
                        "reason": exc.message,
                    },
                    actor=actor,
                    source_ip=source_ip,
                )
                db.commit()
                raise

    effective_method = "demo"
    if not demo_mode:
        if probe_method is not None:
            effective_method = probe_method
        elif job is not None and job.probe_method != "demo":
            effective_method = job.probe_method
        else:
            effective_method = "icmp"

    effective_port = probe_port if probe_port is not None else (job.probe_port if job else None)
    latency_threshold = (
        job.latency_threshold_ms if job is not None else runtime_settings.latency_threshold_ms
    )
    loss_threshold = (
        job.packet_loss_threshold_pct
        if job is not None
        else runtime_settings.packet_loss_threshold_pct
    )
    timeout_seconds = job.timeout_seconds if job is not None else 5

    probe_engine = engine or MonitoringEngine()
    checked_at = utc_now()
    saved_results: list[MonitoringResult] = []
    alerts_triggered = 0
    failed_messages: list[str] = []

    for device in devices:
        scenario = None
        if scenario_overrides:
            scenario = scenario_overrides.get(str(device.id)) or scenario_overrides.get(
                device.ip_address
            )

        try:
            probe_result = await probe_engine.probe_target(
                ip_address=device.ip_address,
                probe_method=effective_method,
                active_scopes=active_scopes,
                demo_mode=demo_mode,
                latency_threshold_ms=latency_threshold,
                packet_loss_threshold_pct=loss_threshold,
                probe_port=effective_port,
                timeout_seconds=timeout_seconds,
                scenario=scenario,
            )
        except (ScopeNotAuthorizedError, ValidationDomainError) as exc:
            record_audit(
                db,
                action="monitoring.run",
                resource_type="monitoring",
                resource_id=device.id,
                outcome="rejected",
                details={
                    "device_name": device.name,
                    "ip_address": device.ip_address,
                    "error_code": exc.code,
                    "reason": exc.message,
                },
                actor=actor,
                source_ip=source_ip,
            )
            db.commit()
            raise

        result_row = MonitoringResult(
            device_id=device.id,
            job_id=job.id if job is not None else None,
            status=probe_result.status,
            probe_method=probe_result.probe_method,
            latency_ms=probe_result.latency_ms,
            min_latency_ms=probe_result.min_latency_ms,
            max_latency_ms=probe_result.max_latency_ms,
            jitter_ms=probe_result.jitter_ms,
            packet_loss_pct=probe_result.packet_loss_pct,
            packets_sent=probe_result.packets_sent,
            packets_received=probe_result.packets_received,
            error_message=probe_result.error_message,
            is_demo=probe_result.is_demo,
            checked_at=checked_at,
        )
        monitoring_repository.create_result(db, result_row)
        result_row.device = device
        saved_results.append(result_row)

        if probe_result.status == "monitoring_failed":
            # Never falsely mark a host offline when the probe tool itself failed.
            if not device.status:
                device.status = "unknown"
            failed_messages.append(
                f"{device.ip_address}: {probe_result.error_message or 'probe failed'}"
            )
        else:
            device.status = probe_result.status
            if probe_result.status in UP_STATUSES:
                device.last_seen_at = checked_at
            device.last_latency_ms = probe_result.latency_ms
            device.last_packet_loss_pct = probe_result.packet_loss_pct

        # Trigger deduplicated threshold and availability alerts.
        if probe_result.status == "offline":
            alert_service.trigger_alert(
                db,
                alert_type="device_unavailable",
                severity="critical",
                title=f"Device unreachable: {device.name}",
                message=(
                    f"{device.name} ({device.ip_address}) returned 0 replies via "
                    f"{probe_result.probe_method.upper()} probe."
                ),
                device_id=device.id,
                dedup_qualifier="offline",
                metric_value=probe_result.packet_loss_pct,
                threshold_value=loss_threshold,
                is_demo=probe_result.is_demo,
            )
            alerts_triggered += 1
        elif probe_result.status == "monitoring_failed":
            alert_service.trigger_alert(
                db,
                alert_type="monitoring_failure",
                severity="warning",
                title=f"Monitoring probe failed: {device.name}",
                message=(
                    probe_result.error_message
                    or f"Probe execution error while checking {device.ip_address}."
                ),
                device_id=device.id,
                dedup_qualifier="monitoring_failed",
                is_demo=probe_result.is_demo,
            )
            alerts_triggered += 1
        else:
            if probe_result.latency_ms is not None and probe_result.latency_ms > latency_threshold:
                alert_service.trigger_alert(
                    db,
                    alert_type="high_latency",
                    severity="warning",
                    title=f"High latency detected on {device.name}",
                    message=(
                        f"{device.name} ({device.ip_address}) average latency "
                        f"{probe_result.latency_ms:.2f} ms exceeded threshold "
                        f"{latency_threshold:.2f} ms."
                    ),
                    device_id=device.id,
                    dedup_qualifier="latency",
                    metric_value=probe_result.latency_ms,
                    threshold_value=latency_threshold,
                    is_demo=probe_result.is_demo,
                )
                alerts_triggered += 1

            if (
                probe_result.status in UP_STATUSES
                and probe_result.packet_loss_pct > loss_threshold
            ):
                alert_service.trigger_alert(
                    db,
                    alert_type="packet_loss",
                    severity="warning",
                    title=f"Packet loss detected on {device.name}",
                    message=(
                        f"{device.name} ({device.ip_address}) packet loss "
                        f"{probe_result.packet_loss_pct:.2f}% exceeded threshold "
                        f"{loss_threshold:.2f}%."
                    ),
                    device_id=device.id,
                    dedup_qualifier="packet_loss",
                    metric_value=probe_result.packet_loss_pct,
                    threshold_value=loss_threshold,
                    is_demo=probe_result.is_demo,
                )
                alerts_triggered += 1

    if job is not None:
        job.last_run_at = checked_at
        job.next_run_at = checked_at + timedelta(seconds=job.interval_seconds)
        if not saved_results:
            job.last_status = "completed"
            job.last_error = None
        elif len(failed_messages) == len(saved_results):
            job.last_status = "failed"
            job.last_error = "; ".join(failed_messages[:5])
        elif failed_messages:
            job.last_status = "partial"
            job.last_error = "; ".join(failed_messages[:5])
        else:
            job.last_status = "completed"
            job.last_error = None

    record_audit(
        db,
        action="monitoring.run",
        resource_type="monitoring",
        resource_id=job.id if job is not None else "manual",
        outcome="success",
        details={
            "checked_count": len(saved_results),
            "alerts_triggered": alerts_triggered,
            "demo_mode": demo_mode,
            "probe_method": effective_method,
        },
        actor=actor,
        source_ip=source_ip,
    )
    db.commit()

    return MonitoringRunResponse(
        checked_count=len(saved_results),
        results=[serialize_result(item) for item in saved_results],
        alerts_triggered=alerts_triggered,
        demo_mode=demo_mode,
        checked_at=checked_at,
    )


def get_monitoring_summary(db: Session) -> MonitoringSummaryRead:
    """Compute overview device counts, availability, latency, and alert/finding KPIs."""
    devices = device_repository.list_all_devices(db)
    online_devices = sum(1 for d in devices if d.status == "online")
    degraded_devices = sum(1 for d in devices if d.status == "degraded")
    offline_devices = sum(1 for d in devices if d.status == "offline")
    unknown_devices = sum(1 for d in devices if d.status == "unknown")

    recent_results = monitoring_repository.list_all_results_window(db, limit=2000)
    observable = [r for r in recent_results if r.status in OBSERVABLE_STATUSES]
    latencies = [r.latency_ms for r in observable if r.latency_ms is not None]

    avg_latency = round(sum(latencies) / len(latencies), 2) if latencies else None
    avg_loss = (
        round(sum(r.packet_loss_pct for r in observable) / len(observable), 2)
        if observable
        else None
    )
    availability = calculate_availability_pct([r.status for r in recent_results])
    last_updated_at = recent_results[0].checked_at if recent_results else None

    return MonitoringSummaryRead(
        total_devices=len(devices),
        online_devices=online_devices,
        degraded_devices=degraded_devices,
        offline_devices=offline_devices,
        unknown_devices=unknown_devices,
        average_latency_ms=avg_latency,
        average_packet_loss_pct=avg_loss,
        network_availability_pct=availability,
        active_alerts_count=alert_repository.count_active_alerts(db),
        open_findings_count=monitoring_repository.count_open_findings(db),
        demo_mode=settings_service.get_demo_mode(db),
        last_updated_at=last_updated_at,
    )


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
    """Return paginated monitoring results."""
    return monitoring_repository.list_results(
        db,
        device_id=device_id,
        status=status,
        start_time=start_time,
        end_time=end_time,
        page=page,
        per_page=per_page,
    )


def export_results_csv(
    db: Session,
    *,
    device_id: int | None = None,
    status: str | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
) -> str:
    """Export matching monitoring results to a formula-safe CSV string."""
    rows = monitoring_repository.list_results_for_export(
        db,
        device_id=device_id,
        status=status,
        start_time=start_time,
        end_time=end_time,
    )
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "id",
            "checked_at",
            "device_id",
            "device_name",
            "device_ip",
            "job_id",
            "status",
            "probe_method",
            "latency_ms",
            "min_latency_ms",
            "max_latency_ms",
            "jitter_ms",
            "packet_loss_pct",
            "packets_sent",
            "packets_received",
            "is_demo",
            "error_message",
        ]
    )
    for row in rows:
        writer.writerow(
            [
                row.id,
                row.checked_at.isoformat(),
                row.device_id,
                _sanitize_csv_cell(row.device.name if row.device else ""),
                _sanitize_csv_cell(row.device.ip_address if row.device else ""),
                row.job_id if row.job_id is not None else "",
                _sanitize_csv_cell(row.status),
                _sanitize_csv_cell(row.probe_method),
                row.latency_ms if row.latency_ms is not None else "",
                row.min_latency_ms if row.min_latency_ms is not None else "",
                row.max_latency_ms if row.max_latency_ms is not None else "",
                row.jitter_ms if row.jitter_ms is not None else "",
                row.packet_loss_pct,
                row.packets_sent,
                row.packets_received,
                row.is_demo,
                _sanitize_csv_cell(row.error_message or ""),
            ]
        )
    return buffer.getvalue()


def _aggregate_sample_stats(
    samples: list[MonitoringResult],
) -> tuple[float | None, float | None, float | None, float | None, float | None, int, int]:
    """Compute availability, latency, loss stats, observable count, and failed count."""
    observable = [s for s in samples if s.status in OBSERVABLE_STATUSES]
    failed_count = sum(1 for s in samples if s.status == "monitoring_failed")

    availability = calculate_availability_pct([s.status for s in samples])
    latencies = [s.latency_ms for s in observable if s.latency_ms is not None]
    min_candidates = [
        s.min_latency_ms if s.min_latency_ms is not None else s.latency_ms
        for s in observable
        if (s.min_latency_ms is not None or s.latency_ms is not None)
    ]
    max_candidates = [
        s.max_latency_ms if s.max_latency_ms is not None else s.latency_ms
        for s in observable
        if (s.max_latency_ms is not None or s.latency_ms is not None)
    ]

    avg_latency = round(sum(latencies) / len(latencies), 2) if latencies else None
    min_latency = round(min(min_candidates), 2) if min_candidates else None
    max_latency = round(max(max_candidates), 2) if max_candidates else None
    avg_loss = (
        round(sum(s.packet_loss_pct for s in observable) / len(observable), 2)
        if observable
        else None
    )

    return (
        availability,
        avg_latency,
        min_latency,
        max_latency,
        avg_loss,
        len(observable),
        failed_count,
    )


def get_metrics_overview(
    db: Session,
    *,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    limit: int = 100,
) -> MetricsOverviewRead:
    """Compute aggregated overview metrics and chronological time-series buckets."""
    samples = monitoring_repository.list_metrics_samples(
        db,
        start_time=start_time,
        end_time=end_time,
        limit=limit,
    )
    (
        availability,
        avg_latency,
        min_latency,
        max_latency,
        avg_loss,
        observable_count,
        failed_count,
    ) = _aggregate_sample_stats(samples)

    buckets: OrderedDict[datetime, list[MonitoringResult]] = OrderedDict()
    for sample in samples:
        bucket_ts = sample.checked_at.replace(microsecond=0)
        buckets.setdefault(bucket_ts, []).append(sample)

    series: list[OverviewMetricPoint] = []
    for bucket_ts, bucket_samples in buckets.items():
        b_avail, b_avg_lat, _b_min, _b_max, b_loss, _b_obs, _b_fail = _aggregate_sample_stats(
            bucket_samples
        )
        online_count = sum(1 for s in bucket_samples if s.status in UP_STATUSES)
        offline_count = sum(1 for s in bucket_samples if s.status == "offline")
        series.append(
            OverviewMetricPoint(
                checked_at=bucket_ts,
                avg_latency_ms=b_avg_lat,
                packet_loss_pct=b_loss,
                availability_pct=b_avail,
                online_count=online_count,
                offline_count=offline_count,
            )
        )

    return MetricsOverviewRead(
        availability_pct=availability,
        avg_latency_ms=avg_latency,
        min_latency_ms=min_latency,
        max_latency_ms=max_latency,
        avg_packet_loss_pct=avg_loss,
        total_samples=len(samples),
        observable_samples=observable_count,
        monitoring_failed_samples=failed_count,
        series=series,
    )


def get_device_metrics(
    db: Session,
    device_id: int,
    *,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    limit: int = 100,
) -> DeviceMetricsRead:
    """Compute per-device metrics and chronological time-series samples."""
    device = device_repository.get_device_by_id(db, device_id)
    if device is None:
        raise NotFoundError(f"Device with id {device_id} was not found.")

    samples = monitoring_repository.list_metrics_samples(
        db,
        device_id=device_id,
        start_time=start_time,
        end_time=end_time,
        limit=limit,
    )
    (
        availability,
        avg_latency,
        min_latency,
        max_latency,
        avg_loss,
        observable_count,
        failed_count,
    ) = _aggregate_sample_stats(samples)

    series = [
        DeviceMetricPoint(
            checked_at=sample.checked_at,
            status=sample.status,
            latency_ms=sample.latency_ms,
            min_latency_ms=sample.min_latency_ms,
            max_latency_ms=sample.max_latency_ms,
            packet_loss_pct=sample.packet_loss_pct,
        )
        for sample in samples
    ]

    return DeviceMetricsRead(
        device_id=device.id,
        device_name=device.name,
        ip_address=device.ip_address,
        availability_pct=availability,
        avg_latency_ms=avg_latency,
        min_latency_ms=min_latency,
        max_latency_ms=max_latency,
        avg_packet_loss_pct=avg_loss,
        total_samples=len(samples),
        observable_samples=observable_count,
        monitoring_failed_samples=failed_count,
        series=series,
    )
