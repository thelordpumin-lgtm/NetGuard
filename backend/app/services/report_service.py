"""Operational and security reporting aggregation and sanitized CSV export service."""

from __future__ import annotations

import csv
import io
import json
from collections import Counter
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.core.database import utc_now
from app.core.exceptions import NotFoundError, ValidationDomainError
from app.models.finding import SecurityFinding
from app.monitoring.models import OBSERVABLE_STATUSES, calculate_availability_pct
from app.repositories import (
    alert_repository,
    assessment_repository,
    device_repository,
    finding_repository,
    monitoring_repository,
    scope_repository,
)
from app.schemas.finding import FindingRead
from app.schemas.report import (
    ReportAlertsSummary,
    ReportAvailabilitySummary,
    ReportDeviceInventorySummary,
    ReportFindingsSummary,
    ReportMonitoringPeriod,
    ReportPerformanceMetrics,
    ReportRecommendation,
    ReportScopeItem,
    ReportSummaryRead,
)
from app.services import monitoring_service, settings_service

_VALID_CSV_SECTIONS: frozenset[str] = frozenset({"summary", "monitoring", "devices", "findings"})
_SEVERITY_RANK: dict[str, int] = {
    "critical": 0,
    "high": 1,
    "medium": 2,
    "low": 3,
    "informational": 4,
    "info": 5,
}

_sanitize_csv_cell = monitoring_service._sanitize_csv_cell


def _parse_expected_services(raw_json: str | None) -> list[str]:
    if not raw_json:
        return []
    try:
        parsed = json.loads(raw_json)
        return [str(item) for item in parsed] if isinstance(parsed, list) else []
    except json.JSONDecodeError:
        return []


def _build_recommendations(
    findings: list[SecurityFinding],
    *,
    offline_devices: int,
    degraded_devices: int,
    active_alerts: int,
    demo_mode: bool,
) -> list[ReportRecommendation]:
    """Derive deterministic operational and security improvement recommendations."""
    recommendations: list[ReportRecommendation] = []
    open_or_ack = [
        f
        for f in findings
        if f.status in ("open", "acknowledged") and f.rule_id != "AUTHORIZED_BASELINE_SERVICE"
    ]

    grouped_by_rule: dict[str, list[SecurityFinding]] = {}
    for finding in open_or_ack:
        grouped_by_rule.setdefault(finding.rule_id, []).append(finding)

    sorted_groups = sorted(
        grouped_by_rule.items(),
        key=lambda item: min(_SEVERITY_RANK.get(f.severity, 99) for f in item[1]),
    )
    for rule_id, rule_findings in sorted_groups:
        top = min(rule_findings, key=lambda f: _SEVERITY_RANK.get(f.severity, 99))
        recommendations.append(
            ReportRecommendation(
                priority=top.severity,
                title=f"Remediate {rule_id.replace('_', ' ').title()}",
                description=top.remediation,
                source_rule_id=rule_id,
                affected_count=len(rule_findings),
            )
        )

    if offline_devices > 0 or degraded_devices > 0:
        recommendations.append(
            ReportRecommendation(
                priority="high" if offline_devices > 0 else "medium",
                title="Investigate Offline or Degraded Network Assets",
                description=(
                    f"{offline_devices} offline and {degraded_devices} degraded device(s) detected. "
                    "Verify physical links, gateway reachability, and probe thresholds."
                ),
                source_rule_id="MONITORING_HEALTH",
                affected_count=offline_devices + degraded_devices,
            )
        )

    if active_alerts > 0:
        recommendations.append(
            ReportRecommendation(
                priority="medium",
                title="Triage Active Operational & Security Alerts",
                description=(
                    f"Review and acknowledge or resolve {active_alerts} active alert(s) "
                    "to maintain accurate incident tracking."
                ),
                source_rule_id="ALERT_TRIAGE",
                affected_count=active_alerts,
            )
        )

    if demo_mode:
        recommendations.append(
            ReportRecommendation(
                priority="informational",
                title="Review Demo Mode Before Production Lab Use",
                description=(
                    "NetGuard is currently running in RFC 5737 Demo Mode. Configure explicit "
                    "RFC 1918/loopback authorized scopes before switching demo_mode=false."
                ),
                source_rule_id="DEMO_MODE_GOVERNANCE",
                affected_count=1,
            )
        )

    return recommendations


def _build_limitations(
    *,
    demo_mode: bool,
    include_limitations: bool,
    recent_engines: set[str],
    monitoring_failed_samples: int,
) -> list[str]:
    """Assemble explicit methodology and scope limitations for FR-10 honesty."""
    limitations: list[str] = [
        "Open ports and exposed banners indicate network reachability only, not confirmed exploitable vulnerabilities or active compromise.",
        "NetGuard executes strictly non-offensive checks; exploit delivery, brute-force, credential guessing, and DoS tests are excluded by design.",
        "Availability percentage excludes 'monitoring_failed' and 'unknown' probe execution errors so tool errors do not distort uptime metrics.",
    ]
    if demo_mode or "demo" in recent_engines:
        limitations.append(
            "Demo Mode active (RFC 5737): monitoring probes and assessment observations use deterministic simulated lab fixtures with zero packets sent."
        )
    if "tcp_socket" in recent_engines:
        limitations.append(
            "TCP connect fallback scans selected TCP ports only and cannot fingerprint application service versions or scan UDP ports."
        )
    if monitoring_failed_samples > 0:
        limitations.append(
            f"{monitoring_failed_samples} monitoring probe(s) recorded 'monitoring_failed' and were excluded from availability calculations."
        )
    if not include_limitations:
        limitations.append(
            "Note: report_include_limitations is disabled in settings, but core safety scope disclaimers remain enforced."
        )
    return limitations


def _resolve_time_window(
    *,
    start_time: datetime | None,
    end_time: datetime | None,
    window_hours: int | None,
    reference_now: datetime,
) -> tuple[datetime | None, datetime | None]:
    """Resolve explicit start/end bounds or fall back to relative window_hours."""
    if start_time is not None or end_time is not None:
        return start_time, end_time
    if window_hours is not None:
        return reference_now - timedelta(hours=window_hours), reference_now
    return None, None


def get_report_summary(
    db: Session,
    *,
    assessment_id: int | None = None,
    window_hours: int | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
) -> ReportSummaryRead:
    """Aggregate all 8 FR-10 operational and security report sections from live DB tables."""
    runtime_settings = settings_service.get_runtime_settings(db)
    generated_at = utc_now()

    if assessment_id is not None:
        target_assessment = assessment_repository.get_assessment_by_id(
            db,
            assessment_id,
            include_relations=False,
        )
        if target_assessment is None:
            raise NotFoundError(f"Assessment with id {assessment_id} was not found.")

    scopes, _ = scope_repository.list_scopes(db, page=1, per_page=250)
    scope_items = [
        ReportScopeItem(
            id=scope.id,
            name=scope.name,
            cidr=scope.cidr,
            description=scope.description,
            owner=scope.owner,
            max_hosts=scope.max_hosts,
            expected_services=_parse_expected_services(scope.expected_services_json),
            is_active=scope.is_active,
            is_demo_scope=scope.is_demo_scope,
        )
        for scope in scopes
    ]

    devices = device_repository.list_all_devices(db)
    type_counts = Counter(device.device_type for device in devices)
    device_summary = ReportDeviceInventorySummary(
        total_devices=len(devices),
        monitored_devices=sum(1 for d in devices if d.is_monitored),
        online_devices=sum(1 for d in devices if d.status == "online"),
        degraded_devices=sum(1 for d in devices if d.status == "degraded"),
        offline_devices=sum(1 for d in devices if d.status == "offline"),
        unknown_devices=sum(1 for d in devices if d.status == "unknown"),
        by_type=dict(sorted(type_counts.items())),
    )

    window_start, window_end = _resolve_time_window(
        start_time=start_time,
        end_time=end_time,
        window_hours=window_hours,
        reference_now=generated_at,
    )
    samples = monitoring_repository.list_metrics_samples(
        db,
        start_time=window_start,
        end_time=window_end,
        limit=5000,
    )

    observable = [s for s in samples if s.status in OBSERVABLE_STATUSES]
    failed_count = sum(1 for s in samples if s.status == "monitoring_failed")
    unknown_count = sum(1 for s in samples if s.status == "unknown")
    availability_pct = calculate_availability_pct([s.status for s in samples])

    monitoring_period = ReportMonitoringPeriod(
        start_time=window_start or (samples[0].checked_at if samples else None),
        end_time=window_end or (samples[-1].checked_at if samples else None),
        window_hours=window_hours,
        total_samples=len(samples),
        observable_samples=len(observable),
        monitoring_failed_samples=failed_count,
    )

    availability_summary = ReportAvailabilitySummary(
        availability_pct=availability_pct,
        online_samples=sum(1 for s in observable if s.status == "online"),
        degraded_samples=sum(1 for s in observable if s.status == "degraded"),
        offline_samples=sum(1 for s in observable if s.status == "offline"),
        observable_samples=len(observable),
        monitoring_failed_samples=failed_count,
        unknown_samples=unknown_count,
    )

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
    jitters = [s.jitter_ms for s in observable if s.jitter_ms is not None]

    performance_metrics = ReportPerformanceMetrics(
        average_latency_ms=round(sum(latencies) / len(latencies), 2) if latencies else None,
        min_latency_ms=round(min(min_candidates), 2) if min_candidates else None,
        max_latency_ms=round(max(max_candidates), 2) if max_candidates else None,
        average_packet_loss_pct=(
            round(sum(s.packet_loss_pct for s in observable) / len(observable), 2)
            if observable
            else None
        ),
        average_jitter_ms=round(sum(jitters) / len(jitters), 2) if jitters else None,
    )

    findings = finding_repository.list_all_findings(db, assessment_id=assessment_id, limit=1000)
    finding_sev_counts = Counter(f.severity for f in findings)
    findings_summary = ReportFindingsSummary(
        total_findings=len(findings),
        open_findings=sum(1 for f in findings if f.status == "open"),
        acknowledged_findings=sum(1 for f in findings if f.status == "acknowledged"),
        resolved_findings=sum(1 for f in findings if f.status == "resolved"),
        false_positive_findings=sum(1 for f in findings if f.status == "false_positive"),
        by_severity=dict(sorted(finding_sev_counts.items())),
    )

    alerts, _ = alert_repository.list_alerts(db, page=1, per_page=1000)
    active_alerts = [a for a in alerts if a.status in ("new", "acknowledged")]
    active_alert_sev = Counter(a.severity for a in active_alerts)
    alerts_summary = ReportAlertsSummary(
        total_alerts=len(alerts),
        active_alerts=len(active_alerts),
        new_alerts=sum(1 for a in alerts if a.status == "new"),
        acknowledged_alerts=sum(1 for a in alerts if a.status == "acknowledged"),
        resolved_alerts=sum(1 for a in alerts if a.status == "resolved"),
        by_severity=dict(sorted(active_alert_sev.items())),
    )

    recent_assessments = assessment_repository.list_recent_assessments(db, limit=25)
    recent_engines = {a.engine for a in recent_assessments}

    recommendations = _build_recommendations(
        findings,
        offline_devices=device_summary.offline_devices,
        degraded_devices=device_summary.degraded_devices,
        active_alerts=alerts_summary.active_alerts,
        demo_mode=runtime_settings.demo_mode,
    )
    recommendation_strings = [
        f"[{rec.priority.upper()}] {rec.title} ({rec.affected_count} affected): {rec.description}"
        for rec in recommendations
    ]
    limitations = _build_limitations(
        demo_mode=runtime_settings.demo_mode,
        include_limitations=runtime_settings.report_include_limitations,
        recent_engines=recent_engines,
        monitoring_failed_samples=failed_count,
    )

    return ReportSummaryRead(
        title=runtime_settings.report_title,
        generated_at=generated_at,
        demo_mode=runtime_settings.demo_mode,
        monitoring_period=monitoring_period,
        authorized_scopes=scope_items,
        device_inventory_summary=device_summary,
        availability_summary=availability_summary,
        performance_metrics=performance_metrics,
        security_findings_summary=findings_summary,
        findings=[FindingRead.model_validate(item) for item in findings],
        active_alerts_summary=alerts_summary,
        recommended_improvements=recommendation_strings,
        limitations=limitations,
    )


def _export_summary_csv(report: ReportSummaryRead) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["section", "metric", "value"])
    writer.writerow(["metadata", "title", _sanitize_csv_cell(report.title)])
    writer.writerow(["metadata", "generated_at", report.generated_at.isoformat()])
    writer.writerow(["metadata", "demo_mode", report.demo_mode])
    writer.writerow(["devices", "total_devices", report.device_inventory_summary.total_devices])
    writer.writerow(["devices", "online_devices", report.device_inventory_summary.online_devices])
    writer.writerow(["devices", "degraded_devices", report.device_inventory_summary.degraded_devices])
    writer.writerow(["devices", "offline_devices", report.device_inventory_summary.offline_devices])
    writer.writerow(["devices", "unknown_devices", report.device_inventory_summary.unknown_devices])
    writer.writerow(
        [
            "availability",
            "availability_pct",
            report.availability_summary.availability_pct
            if report.availability_summary.availability_pct is not None
            else "",
        ]
    )
    writer.writerow(
        ["availability", "observable_samples", report.availability_summary.observable_samples]
    )
    writer.writerow(
        [
            "availability",
            "monitoring_failed_samples",
            report.availability_summary.monitoring_failed_samples,
        ]
    )
    writer.writerow(
        [
            "performance",
            "average_latency_ms",
            report.performance_metrics.average_latency_ms
            if report.performance_metrics.average_latency_ms is not None
            else "",
        ]
    )
    writer.writerow(
        [
            "performance",
            "average_packet_loss_pct",
            report.performance_metrics.average_packet_loss_pct
            if report.performance_metrics.average_packet_loss_pct is not None
            else "",
        ]
    )
    writer.writerow(
        ["findings", "total_findings", report.security_findings_summary.total_findings]
    )
    writer.writerow(["findings", "open_findings", report.security_findings_summary.open_findings])
    writer.writerow(["alerts", "active_alerts", report.active_alerts_summary.active_alerts])
    for idx, note in enumerate(report.limitations, start=1):
        writer.writerow(["limitations", f"note_{idx}", _sanitize_csv_cell(note)])
    return buffer.getvalue()


def _export_devices_csv(db: Session) -> str:
    devices = device_repository.list_all_devices(db)
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "id",
            "name",
            "ip_address",
            "hostname",
            "mac_address",
            "device_type",
            "environment",
            "os_guess",
            "vendor",
            "location",
            "status",
            "is_monitored",
            "is_demo",
            "last_seen_at",
            "last_latency_ms",
            "last_packet_loss_pct",
        ]
    )
    for device in devices:
        writer.writerow(
            [
                device.id,
                _sanitize_csv_cell(device.name),
                _sanitize_csv_cell(device.ip_address),
                _sanitize_csv_cell(device.hostname or ""),
                _sanitize_csv_cell(device.mac_address or ""),
                _sanitize_csv_cell(device.device_type),
                _sanitize_csv_cell(device.environment),
                _sanitize_csv_cell(device.os_guess or ""),
                _sanitize_csv_cell(device.vendor or ""),
                _sanitize_csv_cell(device.location or ""),
                _sanitize_csv_cell(device.status),
                device.is_monitored,
                device.is_demo,
                device.last_seen_at.isoformat() if device.last_seen_at else "",
                device.last_latency_ms if device.last_latency_ms is not None else "",
                device.last_packet_loss_pct if device.last_packet_loss_pct is not None else "",
            ]
        )
    return buffer.getvalue()


def _export_findings_csv(db: Session, *, assessment_id: int | None = None) -> str:
    findings = finding_repository.list_all_findings(db, assessment_id=assessment_id, limit=5000)
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "id",
            "assessment_id",
            "device_id",
            "host_ip",
            "port",
            "protocol",
            "service_name",
            "rule_id",
            "title",
            "category",
            "severity",
            "status",
            "evidence",
            "classification_reason",
            "remediation",
            "risk_note",
            "is_demo",
            "detected_at",
            "resolved_at",
        ]
    )
    for finding in findings:
        writer.writerow(
            [
                finding.id,
                finding.assessment_id if finding.assessment_id is not None else "",
                finding.device_id if finding.device_id is not None else "",
                _sanitize_csv_cell(finding.host_ip),
                finding.port if finding.port is not None else "",
                _sanitize_csv_cell(finding.protocol or ""),
                _sanitize_csv_cell(finding.service_name or ""),
                _sanitize_csv_cell(finding.rule_id),
                _sanitize_csv_cell(finding.title),
                _sanitize_csv_cell(finding.category),
                _sanitize_csv_cell(finding.severity),
                _sanitize_csv_cell(finding.status),
                _sanitize_csv_cell(finding.evidence or ""),
                _sanitize_csv_cell(finding.classification_reason or ""),
                _sanitize_csv_cell(finding.remediation),
                _sanitize_csv_cell(finding.risk_note or ""),
                finding.is_demo,
                finding.detected_at.isoformat(),
                finding.resolved_at.isoformat() if finding.resolved_at else "",
            ]
        )
    return buffer.getvalue()


def export_report_csv(
    db: Session,
    *,
    section: str | None = None,
    report_type: str | None = None,
    assessment_id: int | None = None,
    window_hours: int | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
) -> tuple[str, str]:
    """Export a formula-safe CSV section ('summary', 'monitoring', 'devices', or 'findings')."""
    raw_section = report_type if report_type is not None else (section or "summary")
    normalized = raw_section.strip().lower() if isinstance(raw_section, str) else ""
    if normalized not in _VALID_CSV_SECTIONS:
        raise ValidationDomainError(
            f"Unsupported report CSV section '{raw_section}'. Expected one of: summary, monitoring, devices, findings.",
            code="INVALID_REPORT_SECTION",
        )

    if normalized == "summary":
        report = get_report_summary(
            db,
            assessment_id=assessment_id,
            window_hours=window_hours,
            start_time=start_time,
            end_time=end_time,
        )
        return _export_summary_csv(report), "netguard-report-summary.csv"

    if normalized == "monitoring":
        resolved_start, resolved_end = _resolve_time_window(
            start_time=start_time,
            end_time=end_time,
            window_hours=window_hours,
            reference_now=utc_now(),
        )
        csv_body = monitoring_service.export_results_csv(
            db,
            start_time=resolved_start,
            end_time=resolved_end,
        )
        return csv_body, "netguard-report-monitoring.csv"

    if normalized == "devices":
        return _export_devices_csv(db), "netguard-report-devices.csv"

    if assessment_id is not None:
        target = assessment_repository.get_assessment_by_id(
            db,
            assessment_id,
            include_relations=False,
        )
        if target is None:
            raise NotFoundError(f"Assessment with id {assessment_id} was not found.")

    return _export_findings_csv(db, assessment_id=assessment_id), "netguard-report-findings.csv"
