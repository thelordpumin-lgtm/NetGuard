"""Device inventory request and response schemas."""

from __future__ import annotations

import ipaddress
import json
import re
from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator

_MAC_PATTERN = re.compile(r"^([0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}$")


class DeviceType(str, Enum):
    """Supported managed device categories."""

    ROUTER = "router"
    SWITCH = "switch"
    ACCESS_POINT = "access_point"
    SERVER = "server"
    COMPUTER = "computer"
    WORKSTATION = "workstation"
    UNKNOWN = "unknown"


class DeviceStatus(str, Enum):
    """Operational availability states matching the devices table check constraint."""

    ONLINE = "online"
    DEGRADED = "degraded"
    OFFLINE = "offline"
    UNKNOWN = "unknown"


def _validate_ip_address(value: str) -> str:
    """Validate and normalize an IPv4/IPv6 address string."""
    stripped = value.strip()
    try:
        parsed = ipaddress.ip_address(stripped)
    except ValueError as exc:
        raise ValueError(f"Invalid IP address: '{value}'.") from exc
    return str(parsed)


def _normalize_mac_address(value: str | None) -> str | None:
    """Validate optional MAC address and normalize to uppercase colon-separated form."""
    if value is None:
        return None
    stripped = value.strip()
    if not stripped:
        return None
    if not _MAC_PATTERN.match(stripped):
        raise ValueError("MAC address must match AA:BB:CC:DD:EE:FF or AA-BB-CC-DD-EE-FF format.")
    return stripped.replace("-", ":").upper()


class DeviceCreate(BaseModel):
    """Payload to register a new device in inventory."""

    model_config = ConfigDict(from_attributes=True)

    name: str = Field(..., min_length=1, max_length=120)
    ip_address: str = Field(..., min_length=1, max_length=45)
    hostname: str | None = Field(default=None, max_length=255)
    mac_address: str | None = Field(default=None, max_length=17)
    device_type: DeviceType = DeviceType.UNKNOWN
    environment: str = Field(default="lab", min_length=1, max_length=32)
    os_guess: str | None = Field(default=None, max_length=120)
    vendor: str | None = Field(default=None, max_length=120)
    location: str | None = Field(default=None, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    tags: list[str] = Field(default_factory=list)
    status: DeviceStatus = DeviceStatus.UNKNOWN
    is_monitored: bool = True
    is_demo: bool = False

    @field_validator("name")
    @classmethod
    def _strip_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Device name cannot be blank.")
        return cleaned

    @field_validator("ip_address")
    @classmethod
    def _validate_ip(cls, value: str) -> str:
        return _validate_ip_address(value)

    @field_validator("mac_address")
    @classmethod
    def _validate_mac(cls, value: str | None) -> str | None:
        return _normalize_mac_address(value)

    @field_validator("hostname", "os_guess", "vendor", "location", "description")
    @classmethod
    def _strip_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @field_validator("tags")
    @classmethod
    def _normalize_tags(cls, value: list[str]) -> list[str]:
        return [item.strip() for item in value if item and item.strip()]


class DeviceUpdate(BaseModel):
    """Partial update payload for an existing device."""

    model_config = ConfigDict(from_attributes=True)

    name: str | None = Field(default=None, min_length=1, max_length=120)
    ip_address: str | None = Field(default=None, min_length=1, max_length=45)
    hostname: str | None = Field(default=None, max_length=255)
    mac_address: str | None = Field(default=None, max_length=17)
    device_type: DeviceType | None = None
    environment: str | None = Field(default=None, min_length=1, max_length=32)
    os_guess: str | None = Field(default=None, max_length=120)
    vendor: str | None = Field(default=None, max_length=120)
    location: str | None = Field(default=None, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    tags: list[str] | None = None
    status: DeviceStatus | None = None
    is_monitored: bool | None = None
    is_demo: bool | None = None

    @field_validator("name")
    @classmethod
    def _strip_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Device name cannot be blank.")
        return cleaned

    @field_validator("ip_address")
    @classmethod
    def _validate_ip(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _validate_ip_address(value)

    @field_validator("mac_address")
    @classmethod
    def _validate_mac(cls, value: str | None) -> str | None:
        return _normalize_mac_address(value)

    @field_validator("hostname", "os_guess", "vendor", "location", "description")
    @classmethod
    def _strip_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @field_validator("tags")
    @classmethod
    def _normalize_tags(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        return [item.strip() for item in value if item and item.strip()]


class DeviceRead(BaseModel):
    """Serialized device inventory record."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    name: str
    ip_address: str
    hostname: str | None = None
    mac_address: str | None = None
    device_type: DeviceType
    environment: str
    os_guess: str | None = None
    vendor: str | None = None
    location: str | None = None
    description: str | None = None
    tags: list[str] = Field(
        default_factory=list,
        validation_alias=AliasChoices("tags", "tags_json"),
    )
    status: DeviceStatus
    is_monitored: bool
    is_demo: bool
    last_seen_at: datetime | None = None
    last_latency_ms: float | None = None
    last_packet_loss_pct: float | None = None
    created_at: datetime
    updated_at: datetime

    @field_validator("tags", mode="before")
    @classmethod
    def _parse_tags_json(cls, value: Any) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            try:
                parsed = json.loads(value)
                return [str(item) for item in parsed] if isinstance(parsed, list) else []
            except json.JSONDecodeError:
                return []
        if isinstance(value, list):
            return [str(item) for item in value]
        return []
