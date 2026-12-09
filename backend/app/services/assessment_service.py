"""Security assessment, host discovery, device import, and alert integration service."""

from __future__ import annotations

import asyncio
import ipaddress
import json
from collections.abc import Sequence
from typing import Any

from sqlalchemy.orm import Session

from app.assessment.demo_scanner import DEMO_LIMITATIONS_NOTE
from app.assessment.discovery import DiscoveryCallable, discover_authorized_hosts
from app.assessment.engine import AssessmentEngine
from app.assessment.models import DiscoveredHost
from app.assessment.nmap_scanner import NMAP_LIMITATIONS_NOTE
from app.assessment.rate_limiter import AssessmentRateLimiter
from app.core.config import detect_nmap_path, get_settings
from app.core.database import utc_now
from app.core.exceptions import (
    AssessmentTimeoutError,
    ConflictError,
    NetGuardError,
    NotFoundError,
    RateLimitExceededError,
    ScopeNotAuthorizedError,
    ValidationDomainError,
)
from app.core.scope_guard import ScopeGuard
from app.models.assessment import Assessment, AssessmentResult
from app.models.device import Device
from app.models.finding import SecurityFinding
from app.repositories import (
    assessment_repository,
    device_repository,
    finding_repository,
    scope_repository,
)
from app.schemas.assessment import (
    AssessmentDetailRead,
    AssessmentResultRead,
    DiscoveredHostRead,
    DiscoveryRequest,
    ImportDevicesRequest,
    ImportDevicesResultRead,
    PortScanRequest,
)
from app.schemas.device import DeviceRead
from app.schemas.finding import FindingRead
from app.services import alert_service, settings_service
from app.services.audit_service import record_audit

_DISCOVERY_NMAP_LIMITATIONS_NOTE = (
    "Nmap host discovery (-sn): performs ICMP/TCP host reachability discovery only; "
    "hosts filtering discovery probes may not appear."
)
_DISCOVERY_FALLBACK_LIMITATIONS_NOTE = (
    "Fallback host discovery (TCP/ICMP): probes common TCP ports (22, 80, 443, 445) "
    "and single ICMP ping; hosts blocking those probes may appear offline."
)
_ALERTABLE_FINDING_SEVERITIES: frozenset[str] = frozenset({"critical", "high", "medium"})

_assessment_rate_limiter = AssessmentRateLimiter(max_requests=5, window_seconds=60)


def get_assessment_rate_limiter() -> AssessmentRateLimiter:
    """Return the shared AssessmentRateLimiter singleton (resettable in tests)."""
    return _assessment_rate_limiter


def _resolve_scope_id(target_spec: str, active_scopes: Sequence[Any], demo_mode: bool) -> int | None:
    """Resolve matching active scope ID for a normalized target specification."""
    try:
        target_net = ipaddress.ip_network(target_spec, strict=False)
    except ValueError:
        return None

    if not isinstance(target_net, ipaddress.IPv4Network):
        return None

    for scope in active_scopes:
        if not bool(getattr(scope, "is_active", False)):
            continue
        if bool(getattr(scope, "is_demo_scope", False)) != demo_mode:
            continue
        cidr = getattr(scope, "cidr", None)
        if not cidr:
            continue
        try:
            scope_net = ipaddress.ip_network(str(cidr), strict=False)
        except ValueError:
            continue
        if isinstance(scope_net, ipaddress.IPv4Network) and target_net.subnet_of(scope_net):
            return getattr(scope, "id", None)
    return None


def _persist_assessment_error_audit(
    db: Session,
    *,
    action: str,
    resource_id: int | None,
    outcome: str,
    exc: NetGuardError,
    target_spec: str,
    actor: str,
    source_ip: str,
    extra_details: dict[str, Any] | None = None,
) -> None:
    """Persist an audit log record for blocked/rejected/failed assessment operations."""
    details: dict[str, Any] = {
        "target_spec": target_spec,
        "error_code": exc.code,
        "reason": exc.message,
    }
    if extra_details:
        details.update(extra_details)

    record_audit(
        db,
        action=action,
        resource_type="assessment",
        resource_id=resource_id,
        outcome=outcome,
        details=details,
        actor=actor,
        source_ip=source_ip,
    )
    db.commit()


def _annotate_discovered_hosts(
    discovered_hosts: Sequence[DiscoveredHost],
    ip_to_device: dict[str, Device],
) -> list[dict[str, Any]]:
    """Convert DiscoveredHost dataclasses into dicts annotated with inventory status."""
    annotated: list[dict[str, Any]] = []
    for host in discovered_hosts:
        matched_device = ip_to_device.get(host.ip_address)
        annotated.append(
            {
                "ip_address": host.ip_address,
                "hostname": host.hostname,
                "mac_address": host.mac_address,
                "status": host.status,
                "latency_ms": host.latency_ms,
                "already_in_inventory": matched_device is not None,
                "device_id": matched_device.id if matched_device is not None else None,
            }
        )
    return annotated


def _parse_summary_json(raw: str | None) -> dict[str, Any]:
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except json.JSONDecodeError:
        return {}


def serialize_assessment_detail(db: Session, assessment: Assessment) -> AssessmentDetailRead:
    """Serialize an Assessment ORM row into AssessmentDetailRead with live inventory status."""
    summary_dict = _parse_summary_json(assessment.summary_json)
    raw_hosts = summary_dict.get("discovered_hosts", [])
    ip_to_device = {device.ip_address: device for device in device_repository.list_all_devices(db)}

    discovered_items: list[DiscoveredHostRead] = []
    if isinstance(raw_hosts, list):
        for entry in raw_hosts:
            if not isinstance(entry, dict):
                continue
            ip_addr = str(entry.get("ip_address") or "").strip()
            if not ip_addr:
                continue
            matched = ip_to_device.get(ip_addr)
            discovered_items.append(
                DiscoveredHostRead(
                    ip_address=ip_addr,
                    hostname=entry.get("hostname"),
                    mac_address=entry.get("mac_address"),
                    status=str(entry.get("status") or "online"),
                    latency_ms=entry.get("latency_ms"),
                    already_in_inventory=matched is not None,
                    device_id=matched.id if matched is not None else None,
                )
            )

    return AssessmentDetailRead(
        id=assessment.id,
        scope_id=assessment.scope_id,
        target_spec=assessment.target_spec,
        profile=assessment.profile,
        engine=assessment.engine,
        status=assessment.status,
        is_demo=assessment.is_demo,
        hosts_total=assessment.hosts_total,
        hosts_scanned=assessment.hosts_scanned,
        open_ports_count=assessment.open_ports_count,
        findings_count=assessment.findings_count,
        summary=summary_dict,
        limitations_note=assessment.limitations_note,
        error_message=assessment.error_message,
        started_at=assessment.started_at,
        completed_at=assessment.completed_at,
        created_at=assessment.created_at,
        discovered_hosts=discovered_items,
        results=[AssessmentResultRead.model_validate(item) for item in assessment.results],
        findings=[FindingRead.model_validate(item) for item in assessment.findings],
    )


def list_assessments(
    db: Session,
    *,
    status: str | None = None,
    engine: str | None = None,
    profile: str | None = None,
    page: int = 1,
    per_page: int = 20,
) -> tuple[list[Assessment], int]:
    """Return paginated assessment runs."""
    return assessment_repository.list_assessments(
        db,
        status=status,
        engine=engine,
        profile=profile,
        page=page,
        per_page=per_page,
    )


def get_assessment(db: Session, assessment_id: int) -> Assessment:
    """Return an assessment run by ID with results and findings, or raise NotFoundError."""
    assessment = assessment_repository.get_assessment_by_id(
        db,
        assessment_id,
        include_relations=True,
    )
    if assessment is None:
        raise NotFoundError(f"Assessment with id {assessment_id} was not found.")
    return assessment


async def run_discovery(
    db: Session,
    payload: DiscoveryRequest,
    *,
    rate_limit_key: str | None = None,
    rate_limiter: AssessmentRateLimiter | None = None,
    actor: str = "local_operator",
    source_ip: str = "127.0.0.1",
    demo_discovery_runner: DiscoveryCallable | None = None,
    nmap_discovery_runner: DiscoveryCallable | None = None,
    fallback_discovery_runner: DiscoveryCallable | None = None,
) -> Assessment:
    """Authorize CIDR target, run bounded host discovery, annotate inventory, and persist."""
    cfg = get_settings()
    demo_mode = settings_service.get_demo_mode(db)
    active_scopes, _ = scope_repository.list_scopes(db, is_active=True, page=1, per_page=250)
    limiter = rate_limiter or get_assessment_rate_limiter()
    bucket_key = rate_limit_key or source_ip or "global"
    started_at = utc_now()

    try:
        normalized_target, matched_scope, expanded_hosts = ScopeGuard.authorize_target(
            payload.target_cidr,
            active_scopes=active_scopes,
            demo_mode=demo_mode,
            max_hosts_per_run=cfg.max_assessment_hosts,
        )
    except (ScopeNotAuthorizedError, ValidationDomainError) as exc:
        _persist_assessment_error_audit(
            db,
            action="assessment.discovery",
            resource_id=None,
            outcome="rejected",
            exc=exc,
            target_spec=payload.target_cidr,
            actor=actor,
            source_ip=source_ip,
        )
        raise

    if demo_mode:
        planned_engine = "demo"
    elif nmap_discovery_runner is not None or detect_nmap_path() is not None:
        planned_engine = "nmap"
    else:
        planned_engine = "tcp_socket"

    try:
        limiter.check_rate_limit(bucket_key)
        with limiter.target_lock(normalized_target):
            try:
                (
                    normalized_target,
                    matched_scope,
                    expanded_hosts,
                    discovered_hosts,
                    used_engine,
                ) = await asyncio.wait_for(
                    discover_authorized_hosts(
                        normalized_target,
                        active_scopes=active_scopes,
                        demo_mode=demo_mode,
                        max_hosts=cfg.max_assessment_hosts,
                        timeout_seconds=payload.timeout_seconds,
                        demo_discovery_runner=demo_discovery_runner,
                        nmap_discovery_runner=nmap_discovery_runner,
                        fallback_discovery_runner=fallback_discovery_runner,
                    ),
                    timeout=float(payload.timeout_seconds),
                )
            except asyncio.TimeoutError as exc:
                raise AssessmentTimeoutError(
                    f"Discovery of '{normalized_target}' exceeded timeout of {payload.timeout_seconds} seconds.",
                    details=[{"target_spec": normalized_target, "timeout_seconds": payload.timeout_seconds}],
                ) from exc
    except (
        ScopeNotAuthorizedError,
        ValidationDomainError,
        RateLimitExceededError,
        ConflictError,
    ) as exc:
        _persist_assessment_error_audit(
            db,
            action="assessment.discovery",
            resource_id=None,
            outcome="rejected",
            exc=exc,
            target_spec=normalized_target,
            actor=actor,
            source_ip=source_ip,
        )
        raise
    except AssessmentTimeoutError as exc:
        timed_out_row = Assessment(
            scope_id=getattr(matched_scope, "id", None),
            target_spec=normalized_target,
            profile="discovery",
            engine=planned_engine,
            status="timed_out",
            is_demo=demo_mode,
            hosts_total=len(expanded_hosts),
            hosts_scanned=0,
            open_ports_count=0,
            findings_count=0,
            summary_json="{}",
            error_message=exc.message,
            started_at=started_at,
            completed_at=utc_now(),
        )
        assessment_repository.create_assessment(db, timed_out_row)
        _persist_assessment_error_audit(
            db,
            action="assessment.discovery",
            resource_id=timed_out_row.id,
            outcome="failed",
            exc=exc,
            target_spec=normalized_target,
            actor=actor,
            source_ip=source_ip,
            extra_details={"timeout_seconds": payload.timeout_seconds},
        )
        raise

    ip_to_device = {device.ip_address: device for device in device_repository.list_all_devices(db)}
    annotated_hosts = _annotate_discovered_hosts(discovered_hosts, ip_to_device)
    in_inventory_count = sum(1 for item in annotated_hosts if item["already_in_inventory"])

    if used_engine == "demo":
        limitations_note = DEMO_LIMITATIONS_NOTE
    elif used_engine == "nmap":
        limitations_note = NMAP_LIMITATIONS_NOTE + " " + _DISCOVERY_NMAP_LIMITATIONS_NOTE
    else:
        limitations_note = _DISCOVERY_FALLBACK_LIMITATIONS_NOTE

    summary_data = {
        "hosts_total": len(expanded_hosts),
        "hosts_online": len(annotated_hosts),
        "in_inventory_count": in_inventory_count,
        "new_hosts_count": len(annotated_hosts) - in_inventory_count,
        "discovered_hosts": annotated_hosts,
    }

    assessment = Assessment(
        scope_id=getattr(matched_scope, "id", None),
        target_spec=normalized_target,
        profile="discovery",
        engine=used_engine,
        status="completed",
        is_demo=(used_engine == "demo"),
        hosts_total=len(expanded_hosts),
        hosts_scanned=len(expanded_hosts),
        open_ports_count=0,
        findings_count=0,
        summary_json=json.dumps(summary_data),
        limitations_note=limitations_note,
        started_at=started_at,
        completed_at=utc_now(),
    )
    assessment_repository.create_assessment(db, assessment)
    record_audit(
        db,
        action="assessment.discovery",
        resource_type="assessment",
        resource_id=assessment.id,
        outcome="success",
        details={
            "target_spec": normalized_target,
            "engine": used_engine,
            "hosts_total": len(expanded_hosts),
            "hosts_discovered": len(annotated_hosts),
            "is_demo": assessment.is_demo,
        },
        actor=actor,
        source_ip=source_ip,
    )
    db.commit()
    return get_assessment(db, assessment.id)


async def run_port_scan(
    db: Session,
    payload: PortScanRequest,
    *,
    rate_limit_key: str | None = None,
    engine: AssessmentEngine | None = None,
    rate_limiter: AssessmentRateLimiter | None = None,
    actor: str = "local_operator",
    source_ip: str = "127.0.0.1",
) -> Assessment:
    """Execute a scope-enforced port scan, persist results/findings, and trigger alerts."""
    cfg = get_settings()
    demo_mode = settings_service.get_demo_mode(db)
    active_scopes, _ = scope_repository.list_scopes(db, is_active=True, page=1, per_page=250)

    target_device: Device | None = None
    if payload.device_id is not None:
        target_device = device_repository.get_device_by_id(db, payload.device_id)
        if target_device is None:
            raise NotFoundError(f"Device with id {payload.device_id} was not found.")

    limiter = rate_limiter or get_assessment_rate_limiter()
    assessment_engine = engine or AssessmentEngine(rate_limiter=limiter)
    bucket_key = rate_limit_key or source_ip or "global"
    started_at = utc_now()

    try:
        output = await assessment_engine.run_assessment(
            target_spec=payload.target_spec,
            active_scopes=active_scopes,
            demo_mode=demo_mode,
            engine=payload.engine,
            profile=payload.profile,
            ports=payload.ports,
            max_hosts=cfg.max_assessment_hosts,
            timeout_seconds=payload.timeout_seconds,
            rate_limit_key=bucket_key,
        )
    except (
        ScopeNotAuthorizedError,
        ValidationDomainError,
        RateLimitExceededError,
        ConflictError,
    ) as exc:
        _persist_assessment_error_audit(
            db,
            action="assessment.port_scan",
            resource_id=None,
            outcome="rejected",
            exc=exc,
            target_spec=payload.target_spec,
            actor=actor,
            source_ip=source_ip,
            extra_details={"profile": payload.profile, "engine": payload.engine},
        )
        raise
    except AssessmentTimeoutError as exc:
        planned_engine, _ = assessment_engine._select_engine(payload.engine, demo_mode=demo_mode)
        matched_scope_id = _resolve_scope_id(payload.target_spec, active_scopes, demo_mode=demo_mode)
        timed_out_row = Assessment(
            scope_id=matched_scope_id,
            target_spec=payload.target_spec,
            profile=payload.profile,
            engine=planned_engine,
            status="timed_out",
            is_demo=(planned_engine == "demo"),
            hosts_total=0,
            hosts_scanned=0,
            open_ports_count=0,
            findings_count=0,
            summary_json="{}",
            error_message=exc.message,
            started_at=started_at,
            completed_at=utc_now(),
        )
        assessment_repository.create_assessment(db, timed_out_row)
        _persist_assessment_error_audit(
            db,
            action="assessment.port_scan",
            resource_id=timed_out_row.id,
            outcome="failed",
            exc=exc,
            target_spec=payload.target_spec,
            actor=actor,
            source_ip=source_ip,
            extra_details={
                "profile": payload.profile,
                "engine": planned_engine,
                "timeout_seconds": payload.timeout_seconds,
            },
        )
        raise

    ip_to_device = {device.ip_address: device for device in device_repository.list_all_devices(db)}
    if target_device is not None:
        ip_to_device.setdefault(target_device.ip_address, target_device)

    matched_scope_id = _resolve_scope_id(output.target_spec, active_scopes, demo_mode=demo_mode)
    annotated_hosts = _annotate_discovered_hosts(output.discovered_hosts, ip_to_device)

    summary_payload = dict(output.summary)
    summary_payload["discovered_hosts"] = annotated_hosts

    assessment = Assessment(
        scope_id=matched_scope_id,
        target_spec=output.target_spec,
        profile=output.profile,
        engine=output.engine,
        status="completed",
        is_demo=output.is_demo,
        hosts_total=output.hosts_total,
        hosts_scanned=output.hosts_scanned,
        open_ports_count=len(output.observations),
        findings_count=len(output.findings),
        summary_json=json.dumps(summary_payload),
        limitations_note=output.limitations_note,
        started_at=started_at,
        completed_at=utc_now(),
    )
    assessment_repository.create_assessment(db, assessment)

    def _resolve_device_id(host_ip: str) -> int | None:
        matched = ip_to_device.get(host_ip)
        if matched is not None:
            return matched.id
        if target_device is not None and host_ip == target_device.ip_address:
            return target_device.id
        return None

    result_rows = [
        AssessmentResult(
            assessment_id=assessment.id,
            device_id=_resolve_device_id(obs.host_ip),
            host_ip=obs.host_ip,
            port=obs.port,
            protocol=obs.protocol,
            state=obs.state,
            service_name=obs.service_name,
            service_version=obs.service_version,
            banner=obs.banner,
            is_expected=obs.is_expected,
            discovered_at=started_at,
        )
        for obs in output.observations
    ]
    assessment_repository.create_results(db, result_rows)

    finding_rows = [
        SecurityFinding(
            assessment_id=assessment.id,
            device_id=_resolve_device_id(finding.host_ip),
            host_ip=finding.host_ip,
            port=finding.port,
            protocol=finding.protocol,
            service_name=finding.service_name,
            rule_id=finding.rule_id,
            title=finding.title,
            category=finding.category,
            severity=finding.severity,
            status="open",
            evidence=finding.evidence,
            classification_reason=finding.classification_reason,
            remediation=finding.remediation,
            risk_note=finding.risk_note,
            is_demo=output.is_demo,
            detected_at=started_at,
        )
        for finding in output.findings
    ]
    finding_repository.create_findings(db, finding_rows)

    alerts_triggered = 0
    for finding in finding_rows:
        if (
            finding.rule_id == "AUTHORIZED_BASELINE_SERVICE"
            or finding.severity not in _ALERTABLE_FINDING_SEVERITIES
        ):
            continue
        port_part = str(finding.port) if finding.port is not None else "unknown"
        alert_service.trigger_alert(
            db,
            alert_type="unexpected_service",
            severity=finding.severity,
            title=finding.title,
            message=finding.classification_reason or finding.title,
            device_id=finding.device_id,
            assessment_id=assessment.id,
            dedup_qualifier=f"{finding.host_ip}:{port_part}",
            is_demo=output.is_demo,
        )
        alerts_triggered += 1

    record_audit(
        db,
        action="assessment.port_scan",
        resource_type="assessment",
        resource_id=assessment.id,
        outcome="success",
        details={
            "target_spec": output.target_spec,
            "profile": output.profile,
            "engine": output.engine,
            "open_ports_count": len(result_rows),
            "findings_count": len(finding_rows),
            "alerts_triggered": alerts_triggered,
            "is_demo": output.is_demo,
        },
        actor=actor,
        source_ip=source_ip,
    )
    db.commit()
    return get_assessment(db, assessment.id)


def import_discovered_devices(
    db: Session,
    assessment_id: int,
    payload: ImportDevicesRequest,
    *,
    actor: str = "local_operator",
    source_ip: str = "127.0.0.1",
) -> ImportDevicesResultRead:
    """Authorize assessment scope, skip duplicate IPs, and import new devices."""
    assessment = get_assessment(db, assessment_id)
    cfg = get_settings()
    active_scopes, _ = scope_repository.list_scopes(db, is_active=True, page=1, per_page=250)

    try:
        ScopeGuard.authorize_target(
            assessment.target_spec,
            active_scopes=active_scopes,
            demo_mode=assessment.is_demo,
            max_hosts_per_run=cfg.max_assessment_hosts,
        )
        for host in payload.hosts:
            ScopeGuard.authorize_target(
                host.ip_address,
                active_scopes=active_scopes,
                demo_mode=assessment.is_demo,
                max_hosts_per_run=cfg.max_assessment_hosts,
            )
    except (ScopeNotAuthorizedError, ValidationDomainError) as exc:
        _persist_assessment_error_audit(
            db,
            action="assessment.import_devices",
            resource_id=assessment.id,
            outcome="rejected",
            exc=exc,
            target_spec=assessment.target_spec,
            actor=actor,
            source_ip=source_ip,
        )
        raise

    existing_ips = {device.ip_address for device in device_repository.list_all_devices(db)}
    imported_devices: list[Device] = []
    skipped_ips: list[str] = []

    for item in payload.hosts:
        if item.ip_address in existing_ips:
            skipped_ips.append(item.ip_address)
            continue

        existing_ips.add(item.ip_address)
        device = Device(
            name=item.name or item.hostname or f"Discovered {item.ip_address}",
            ip_address=item.ip_address,
            hostname=item.hostname,
            mac_address=item.mac_address,
            device_type=item.device_type.value,
            environment="demo" if assessment.is_demo else "lab",
            description=f"Imported from assessment #{assessment.id} ({assessment.target_spec}).",
            tags_json=json.dumps(["demo", "discovered"] if assessment.is_demo else ["discovered"]),
            status="online",
            is_monitored=True,
            is_demo=assessment.is_demo,
            last_seen_at=utc_now(),
        )
        device_repository.create_device(db, device)
        imported_devices.append(device)

    record_audit(
        db,
        action="assessment.import_devices",
        resource_type="assessment",
        resource_id=assessment.id,
        outcome="success",
        details={
            "target_spec": assessment.target_spec,
            "imported_count": len(imported_devices),
            "skipped_count": len(skipped_ips),
            "imported_ips": [device.ip_address for device in imported_devices],
            "skipped_ips": skipped_ips,
        },
        actor=actor,
        source_ip=source_ip,
    )
    db.commit()
    for device in imported_devices:
        db.refresh(device)

    imported_reads = [DeviceRead.model_validate(device) for device in imported_devices]
    return ImportDevicesResultRead(
        assessment_id=assessment.id,
        imported_count=len(imported_devices),
        skipped_count=len(skipped_ips),
        devices=imported_reads,
        imported_devices=imported_reads,
        skipped_ips=skipped_ips,
    )
