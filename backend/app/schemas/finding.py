"""Security finding schemas for exposure triage and reporting."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class FindingStatus(str, Enum):
    """Supported security finding triage states."""

    OPEN = "open"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"
    FALSE_POSITIVE = "false_positive"


class FindingSeverity(str, Enum):
    """Supported security finding severity levels."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFORMATIONAL = "informational"
    INFO = "info"


class FindingRead(BaseModel):
    """Serialized security finding record."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    assessment_id: int | None = None
    device_id: int | None = None
    host_ip: str
    port: int | None = None
    protocol: str | None = None
    service_name: str | None = None
    rule_id: str
    title: str
    category: str
    severity: FindingSeverity
    status: FindingStatus
    evidence: str | None = None
    classification_reason: str | None = None
    remediation: str
    risk_note: str | None = None
    detected_at: datetime
    resolved_at: datetime | None = None
    updated_at: datetime
    is_demo: bool


class FindingUpdate(BaseModel):
    """Triage update payload for an existing security finding."""

    model_config = ConfigDict(from_attributes=True)

    status: FindingStatus
    risk_note: str | None = Field(default=None, max_length=2000)

    @field_validator("risk_note")
    @classmethod
    def _strip_risk_note(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None
