"""Monitoring job, probe execution, summary, and result schemas."""

from __future__ import annotations

import ipaddress
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProbeMethodEnum(str, Enum):
    """Supported monitoring probe methods."""

    ICMP = "icmp"
    TCP = "tcp"
    DEMO = "demo"


class MonitoringResultStatus(str, Enum):
    """Supported monitoring result statuses."""

    ONLINE = "online"
    DEGRADED = "degraded"
    OFFLINE = "offline"
    MONITORING_FAILED = "monitoring_failed"
    UNKNOWN = "unknown"


def _validate_target_ip_or_cidr(value: str) -> str:
    """Validate an IP or CIDR target specification and return its normalized string."""
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("Target cannot be blank.")
    try:
        if "/" in cleaned:
            return str(ipaddress.ip_network(cleaned, strict=False))
        return str(ipaddress.ip_address(cleaned))
    except ValueError as exc:
        raise ValueError(f"Invalid target IP or CIDR: '{value}'.") from exc


class MonitoringJobCreate(BaseModel):
    """Payload to create a scheduled monitoring job."""

    model_config = ConfigDict(from_attributes=True)

    name: str = Field(..., min_length=1, max_length=120)
    device_id: int | None = None
    target: str = Field(..., min_length=1, max_length=64)
    probe_method: ProbeMethodEnum = ProbeMethodEnum.ICMP
    probe_port: int | None = Field(default=None, ge=1, le=65535)
    interval_seconds: int = Field(default=60, ge=5, le=86400)
    timeout_seconds: int = Field(default=5, ge=1, le=60)
    latency_threshold_ms: float = Field(default=100.0, gt=0.0, le=60000.0)
    packet_loss_threshold_pct: float = Field(default=5.0, ge=0.0, le=100.0)
    is_active: bool = True
    is_demo: bool = False

    @field_validator("name")
    @classmethod
    def _strip_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Job name cannot be blank.")
        return cleaned

    @field_validator("target")
    @classmethod
    def _validate_target(cls, value: str) -> str:
        return _validate_target_ip_or_cidr(value)


class MonitoringJobUpdate(BaseModel):
    """Partial update payload for an existing monitoring job."""

    model_config = ConfigDict(from_attributes=True)

    name: str | None = Field(default=None, min_length=1, max_length=120)
    device_id: int | None = None
    target: str | None = Field(default=None, min_length=1, max_length=64)
    probe_method: ProbeMethodEnum | None = None
    probe_port: int | None = Field(default=None, ge=1, le=65535)
    interval_seconds: int | None = Field(default=None, ge=5, le=86400)
    timeout_seconds: int | None = Field(default=None, ge=1, le=60)
    latency_threshold_ms: float | None = Field(default=None, gt=0.0, le=60000.0)
    packet_loss_threshold_pct: float | None = Field(default=None, ge=0.0, le=100.0)
    is_active: bool | None = None
    is_demo: bool | None = None

    @field_validator("name")
    @classmethod
    def _strip_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Job name cannot be blank.")
        return cleaned

    @field_validator("target")
    @classmethod
    def _validate_target(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _validate_target_ip_or_cidr(value)


class MonitoringJobRead(BaseModel):
    """Serialized monitoring job configuration and run status."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    device_id: int | None = None
    target: str
    probe_method: ProbeMethodEnum
    probe_port: int | None = None
    interval_seconds: int
    timeout_seconds: int
    latency_threshold_ms: float
    packet_loss_threshold_pct: float
    is_active: bool
    is_demo: bool
    last_status: str
    last_error: str | None = None
    last_run_at: datetime | None = None
    next_run_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class MonitoringResultRead(BaseModel):
    """Serialized monitoring probe sample."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    device_id: int
    device_name: str | None = None
    device_ip: str | None = None
    job_id: int | None = None
    status: MonitoringResultStatus
    probe_method: ProbeMethodEnum
    latency_ms: float | None = None
    min_latency_ms: float | None = None
    max_latency_ms: float | None = None
    jitter_ms: float | None = None
    packet_loss_pct: float
    packets_sent: int
    packets_received: int
    error_message: str | None = None
    is_demo: bool
    checked_at: datetime


class MonitoringRunRequest(BaseModel):
    """Optional parameters for triggering an on-demand monitoring cycle."""

    model_config = ConfigDict(from_attributes=True)

    device_ids: list[int] | None = None
    probe_method: ProbeMethodEnum | None = None
    probe_port: int | None = Field(default=None, ge=1, le=65535)
    job_id: int | None = None
    scenario_overrides: dict[str, str] | None = None


class MonitoringRunResponse(BaseModel):
    """Response returned after executing a monitoring cycle."""

    model_config = ConfigDict(from_attributes=True)

    checked_count: int
    results: list[MonitoringResultRead]
    alerts_triggered: int
    demo_mode: bool
    checked_at: datetime


class MonitoringSummaryRead(BaseModel):
    """Dashboard overview KPI snapshot."""

    model_config = ConfigDict(from_attributes=True)

    total_devices: int
    online_devices: int
    degraded_devices: int
    offline_devices: int
    unknown_devices: int
    average_latency_ms: float | None = None
    average_packet_loss_pct: float | None = None
    network_availability_pct: float | None = None
    active_alerts_count: int
    open_findings_count: int
    demo_mode: bool
    last_updated_at: datetime | None = None
