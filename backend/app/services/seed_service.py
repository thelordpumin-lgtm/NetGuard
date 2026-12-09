"""Idempotent default database seeding for NetGuard demo and baseline settings."""

from __future__ import annotations

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.device import Device
from app.models.monitoring import MonitoringJob
from app.models.scope import AuthorizedScope
from app.models.setting import Setting


def _build_default_settings() -> list[dict[str, str]]:
    """Build baseline settings rows using current runtime configuration defaults."""
    cfg = get_settings()
    return [
        {
            "key": "monitoring_interval_seconds",
            "value": str(cfg.default_monitoring_interval_seconds),
            "value_type": "int",
            "description": "Default interval in seconds between scheduled monitoring checks.",
        },
        {
            "key": "latency_threshold_ms",
            "value": str(cfg.default_latency_threshold_ms),
            "value_type": "float",
            "description": "Latency threshold in milliseconds before raising a degraded alert.",
        },
        {
            "key": "packet_loss_threshold_pct",
            "value": str(cfg.default_packet_loss_threshold_pct),
            "value_type": "float",
            "description": "Packet loss percentage threshold before raising an alert.",
        },
        {
            "key": "demo_mode",
            "value": "true" if cfg.demo_mode else "false",
            "value_type": "bool",
            "description": "When true, NetGuard operates in safe RFC 5737 demo/simulation mode.",
        },
        {
            "key": "report_title",
            "value": "NetGuard Network & Security Assessment Report",
            "value_type": "string",
            "description": "Default title displayed on generated assessment reports.",
        },
        {
            "key": "report_include_limitations",
            "value": "true",
            "value_type": "bool",
            "description": "Include explicit non-offensive scope and methodology limitations in reports.",
        },
    ]


_DEMO_DEVICES: tuple[dict[str, object], ...] = (
    {
        "name": "Demo Core Router",
        "ip_address": "192.0.2.1",
        "hostname": "rtr-demo-01.lab.local",
        "device_type": "router",
        "environment": "demo",
        "os_guess": "RouterOS (Simulated)",
        "vendor": "RFC 5737 Lab",
        "location": "Demo Rack A1",
        "description": "Simulated perimeter router for RFC 5737 demo monitoring and assessments.",
        "tags_json": '["demo","core","router"]',
        "status": "online",
        "is_monitored": True,
        "is_demo": True,
    },
    {
        "name": "Demo Access Switch",
        "ip_address": "192.0.2.2",
        "hostname": "sw-demo-01.lab.local",
        "device_type": "switch",
        "environment": "demo",
        "os_guess": "SwitchOS (Simulated)",
        "vendor": "RFC 5737 Lab",
        "location": "Demo Rack A1",
        "description": "Simulated L2 access switch in the RFC 5737 demo lab.",
        "tags_json": '["demo","switching"]',
        "status": "online",
        "is_monitored": True,
        "is_demo": True,
    },
    {
        "name": "Demo Wireless Access Point",
        "ip_address": "192.0.2.3",
        "hostname": "ap-demo-01.lab.local",
        "device_type": "access_point",
        "environment": "demo",
        "os_guess": "Embedded Linux (Simulated)",
        "vendor": "RFC 5737 Lab",
        "location": "Demo Floor 1",
        "description": "Simulated wireless access point in the RFC 5737 demo lab.",
        "tags_json": '["demo","wireless"]',
        "status": "online",
        "is_monitored": True,
        "is_demo": True,
    },
    {
        "name": "Demo App Server",
        "ip_address": "192.0.2.10",
        "hostname": "app-demo-01.lab.local",
        "device_type": "server",
        "environment": "demo",
        "os_guess": "Ubuntu Linux (Simulated)",
        "vendor": "RFC 5737 Lab",
        "location": "Demo Rack B2",
        "description": "Simulated web application server in the RFC 5737 demo lab.",
        "tags_json": '["demo","application"]',
        "status": "online",
        "is_monitored": True,
        "is_demo": True,
    },
    {
        "name": "Demo DB Server",
        "ip_address": "192.0.2.20",
        "hostname": "db-demo-01.lab.local",
        "device_type": "server",
        "environment": "demo",
        "os_guess": "Debian Linux (Simulated)",
        "vendor": "RFC 5737 Lab",
        "location": "Demo Rack B2",
        "description": "Simulated database host in the RFC 5737 demo lab.",
        "tags_json": '["demo","database"]',
        "status": "online",
        "is_monitored": True,
        "is_demo": True,
    },
    {
        "name": "Demo Lab Workstation",
        "ip_address": "192.0.2.30",
        "hostname": "ws-demo-01.lab.local",
        "device_type": "workstation",
        "environment": "demo",
        "os_guess": "Windows 11 (Simulated)",
        "vendor": "RFC 5737 Lab",
        "location": "Demo Desk 04",
        "description": "Simulated operator workstation in the RFC 5737 demo lab.",
        "tags_json": '["demo","workstation"]',
        "status": "online",
        "is_monitored": True,
        "is_demo": True,
    },
)


def seed_defaults(db: Session) -> dict[str, int]:
    """Idempotently populate baseline settings, RFC 5737 demo scope, and 6 demo devices."""
    settings_created = 0
    scopes_created = 0
    devices_created = 0
    jobs_created = 0

    existing_keys = set(db.scalars(select(Setting.key)).all())
    for item in _build_default_settings():
        if item["key"] not in existing_keys:
            db.add(Setting(**item))
            settings_created += 1

    existing_demo_scope = db.scalar(
        select(AuthorizedScope).where(
            or_(
                AuthorizedScope.cidr == "192.0.2.0/24",
                AuthorizedScope.name == "RFC 5737 Demo Lab",
            )
        )
    )
    if existing_demo_scope is None:
        db.add(
            AuthorizedScope(
                name="RFC 5737 Demo Lab",
                cidr="192.0.2.0/24",
                description="Default RFC 5737 TEST-NET-1 documentation scope for safe demo labs.",
                owner="system",
                max_hosts=64,
                expected_services_json='["ssh","https","dns"]',
                is_active=True,
                is_demo_scope=True,
            )
        )
        scopes_created += 1

    existing_ips = set(db.scalars(select(Device.ip_address)).all())
    for device_data in _DEMO_DEVICES:
        if device_data["ip_address"] not in existing_ips:
            db.add(Device(**device_data))
            devices_created += 1

    existing_demo_job = db.scalar(
        select(MonitoringJob).where(MonitoringJob.name == "Default Demo Lab Monitor")
    )
    if existing_demo_job is None:
        db.add(
            MonitoringJob(
                name="Default Demo Lab Monitor",
                target="192.0.2.0/24",
                probe_method="demo",
                interval_seconds=60,
                is_active=True,
                is_demo=True,
                last_status="idle",
            )
        )
        jobs_created += 1

    if settings_created or scopes_created or devices_created or jobs_created:
        db.commit()

    return {
        "settings_created": settings_created,
        "scopes_created": scopes_created,
        "devices_created": devices_created,
        "jobs_created": jobs_created,
    }
