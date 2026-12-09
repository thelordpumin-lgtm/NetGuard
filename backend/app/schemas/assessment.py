"""Security assessment request and response schemas."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Literal

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator

from app.schemas.device import (
    DeviceRead,
    DeviceType,
    _normalize_mac_address,
    _validate_ip_address,
)
from app.schemas.finding import FindingRead


class DiscoveryRequest(BaseModel):
    """Request payload for bounded authorized network host discovery."""

    model_config = ConfigDict(from_attributes=True)

    target_cidr: str = Field(..., min_length=1, max_length=64)
    timeout_seconds: int = Field(default=30, ge=1, le=60)

    @field_validator("target_cidr")
    @classmethod
    def _strip_target_cidr(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("target_cidr cannot be blank.")
        return cleaned


class PortScanRequest(BaseModel):
    """Request payload for bounded non-offensive port and service assessment."""

    model_config = ConfigDict(from_attributes=True)

    target_spec: str = Field(..., min_length=1, max_length=64)
    device_id: int | None = Field(default=None, ge=1)
    profile: Literal["top_ports", "common_web", "custom"] = "top_ports"
    ports: list[int] | None = None
    timeout_seconds: int = Field(default=30, ge=1, le=60)
    engine: Literal["auto", "demo", "nmap", "tcp_socket"] = "auto"

    @field_validator("target_spec")
    @classmethod
    def _strip_target_spec(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("target_spec cannot be blank.")
        return cleaned


class ImportHostItem(BaseModel):
    """Single discovered host candidate to import into device inventory."""

    model_config = ConfigDict(from_attributes=True)

    ip_address: str = Field(..., min_length=1, max_length=45)
    name: str | None = Field(default=None, max_length=120)
    hostname: str | None = Field(default=None, max_length=255)
    mac_address: str | None = Field(default=None, max_length=17)
    device_type: DeviceType = DeviceType.UNKNOWN

    @field_validator("ip_address")
    @classmethod
    def _validate_ip(cls, value: str) -> str:
        return _validate_ip_address(value)

    @field_validator("mac_address")
    @classmethod
    def _validate_mac(cls, value: str | None) -> str | None:
        return _normalize_mac_address(value)

    @field_validator("name", "hostname")
    @classmethod
    def _strip_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ImportDevicesRequest(BaseModel):
    """Batch request to import discovered hosts into device inventory."""

    model_config = ConfigDict(from_attributes=True)

    hosts: list[ImportHostItem] = Field(..., min_length=1, max_length=64)


class DiscoveredHostRead(BaseModel):
    """Discovered host summary annotated with inventory membership."""

    model_config = ConfigDict(from_attributes=True)

    ip_address: str
    hostname: str | None = None
    mac_address: str | None = None
    status: str = "online"
    latency_ms: float | None = None
    already_in_inventory: bool = False
    device_id: int | None = None


class AssessmentResultRead(BaseModel):
    """Serialized port/service observation row from an assessment run."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    assessment_id: int
    device_id: int | None = None
    host_ip: str
    port: int
    protocol: str
    state: str
    service_name: str | None = None
    service_version: str | None = None
    banner: str | None = None
    is_expected: bool
    discovered_at: datetime


class AssessmentSummaryRead(BaseModel):
    """Summary representation of a security discovery or port-scan assessment."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    scope_id: int | None = None
    target_spec: str
    profile: str
    engine: str
    status: str
    is_demo: bool
    hosts_total: int
    hosts_scanned: int
    open_ports_count: int
    findings_count: int
    summary: dict[str, Any] = Field(
        default_factory=dict,
        validation_alias=AliasChoices("summary", "summary_json"),
    )
    limitations_note: str | None = None
    error_message: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime

    @field_validator("summary", mode="before")
    @classmethod
    def _parse_summary_json(cls, value: Any) -> dict[str, Any]:
        if value is None:
            return {}
        if isinstance(value, str):
            try:
                parsed = json.loads(value)
                return parsed if isinstance(parsed, dict) else {}
            except json.JSONDecodeError:
                return {}
        if isinstance(value, dict):
            return dict(value)
        return {}


class AssessmentDetailRead(AssessmentSummaryRead):
    """Full assessment detail including discovered hosts, port results, and findings."""

    discovered_hosts: list[DiscoveredHostRead] = Field(default_factory=list)
    results: list[AssessmentResultRead] = Field(default_factory=list)
    findings: list[FindingRead] = Field(default_factory=list)


class ImportDevicesResultRead(BaseModel):
    """Outcome summary of importing discovered hosts into device inventory."""

    model_config = ConfigDict(from_attributes=True)

    assessment_id: int
    imported_count: int
    skipped_count: int
    devices: list[DeviceRead] = Field(default_factory=list)
    imported_devices: list[DeviceRead] = Field(default_factory=list)
    skipped_ips: list[str] = Field(default_factory=list)
