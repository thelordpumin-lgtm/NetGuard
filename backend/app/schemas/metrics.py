"""Time-series and aggregated monitoring metrics schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class OverviewMetricPoint(BaseModel):
    """Single aggregated time-series point across monitored devices."""

    model_config = ConfigDict(from_attributes=True)

    checked_at: datetime
    avg_latency_ms: float | None = None
    packet_loss_pct: float | None = None
    availability_pct: float | None = None
    online_count: int
    offline_count: int


class MetricsOverviewRead(BaseModel):
    """Aggregated availability, latency, and packet loss overview."""

    model_config = ConfigDict(from_attributes=True)

    availability_pct: float | None = None
    avg_latency_ms: float | None = None
    min_latency_ms: float | None = None
    max_latency_ms: float | None = None
    avg_packet_loss_pct: float | None = None
    total_samples: int
    observable_samples: int
    monitoring_failed_samples: int
    series: list[OverviewMetricPoint]


class DeviceMetricPoint(BaseModel):
    """Single device time-series probe sample."""

    model_config = ConfigDict(from_attributes=True)

    checked_at: datetime
    status: str
    latency_ms: float | None = None
    min_latency_ms: float | None = None
    max_latency_ms: float | None = None
    packet_loss_pct: float


class DeviceMetricsRead(BaseModel):
    """Per-device aggregated metrics and time-series samples."""

    model_config = ConfigDict(from_attributes=True)

    device_id: int
    device_name: str
    ip_address: str
    availability_pct: float | None = None
    avg_latency_ms: float | None = None
    min_latency_ms: float | None = None
    max_latency_ms: float | None = None
    avg_packet_loss_pct: float | None = None
    total_samples: int
    observable_samples: int
    monitoring_failed_samples: int
    series: list[DeviceMetricPoint]
