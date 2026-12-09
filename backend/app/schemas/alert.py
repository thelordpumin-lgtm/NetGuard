"""Alert lifecycle and deduplication schemas."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict


class AlertStatus(str, Enum):
    """Supported alert lifecycle states."""

    NEW = "new"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"


class AlertSeverity(str, Enum):
    """Supported alert severity levels."""

    CRITICAL = "critical"
    HIGH = "high"
    WARNING = "warning"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class AlertRead(BaseModel):
    """Serialized operational or security alert record."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    device_id: int | None = None
    device_name: str | None = None
    device_ip: str | None = None
    assessment_id: int | None = None
    alert_type: str
    dedup_key: str
    severity: AlertSeverity
    status: AlertStatus
    title: str
    message: str
    metric_value: float | None = None
    threshold_value: float | None = None
    occurrence_count: int
    first_triggered_at: datetime
    last_triggered_at: datetime
    is_demo: bool
    acknowledged_by: str | None = None
    acknowledged_at: datetime | None = None
    resolved_at: datetime | None = None
    created_at: datetime
