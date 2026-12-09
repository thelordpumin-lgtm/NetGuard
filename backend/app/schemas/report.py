"""Operational and security assessment report schemas (FR-10)."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.finding import FindingRead


class ReportMonitoringPeriod(BaseModel):
    """Time window and probe sample coverage metadata for the report."""

    model_config = ConfigDict(from_attributes=True)

    start_time: datetime | None = None
    end_time: datetime | None = None
    window_hours: int | None = None
    total_samples: int = 0
    observable_samples: int = 0
    monitoring_failed_samples: int = 0


class ReportScopeItem(BaseModel):
    """Authorized scope summary included in generated reports."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    cidr: str
    description: str | None = None
    owner: str | None = None
    max_hosts: int
    expected_services: list[str] = Field(default_factory=list)
    is_active: bool
    is_demo_scope: bool


class ReportDeviceInventorySummary(BaseModel):
    """Aggregated device inventory counts and category breakdown."""

    model_config = ConfigDict(from_attributes=True)

    total_devices: int = 0
    monitored_devices: int = 0
    online_devices: int = 0
    degraded_devices: int = 0
    offline_devices: int = 0
    unknown_devices: int = 0
    by_type: dict[str, int] = Field(default_factory=dict)


class ReportAvailabilitySummary(BaseModel):
    """Availability KPI summary excluding monitoring_failed/unknown from uptime math."""

    model_config = ConfigDict(from_attributes=True)

    availability_pct: float | None = None
    online_samples: int = 0
    degraded_samples: int = 0
    offline_samples: int = 0
    observable_samples: int = 0
    monitoring_failed_samples: int = 0
    unknown_samples: int = 0


class ReportPerformanceMetrics(BaseModel):
    """Aggregated latency, packet loss, and jitter metrics across observable samples."""

    model_config = ConfigDict(from_attributes=True)

    average_latency_ms: float | None = None
    min_latency_ms: float | None = None
    max_latency_ms: float | None = None
    average_packet_loss_pct: float | None = None
    average_jitter_ms: float | None = None


class ReportFindingsSummary(BaseModel):
    """Aggregated counts of security findings by status and severity."""

    model_config = ConfigDict(from_attributes=True)

    total_findings: int = 0
    open_findings: int = 0
    acknowledged_findings: int = 0
    resolved_findings: int = 0
    false_positive_findings: int = 0
    by_severity: dict[str, int] = Field(default_factory=dict)


class ReportAlertsSummary(BaseModel):
    """Aggregated operational and security alert status counts."""

    model_config = ConfigDict(from_attributes=True)

    total_alerts: int = 0
    active_alerts: int = 0
    new_alerts: int = 0
    acknowledged_alerts: int = 0
    resolved_alerts: int = 0
    by_severity: dict[str, int] = Field(default_factory=dict)


class ReportRecommendation(BaseModel):
    """Prioritized remediation or operational improvement recommendation."""

    model_config = ConfigDict(from_attributes=True)

    priority: str
    title: str
    description: str
    source_rule_id: str | None = None
    affected_count: int = 0


class ReportSummaryRead(BaseModel):
    """Complete FR-10 operational and security summary report."""

    model_config = ConfigDict(from_attributes=True)

    title: str
    generated_at: datetime
    demo_mode: bool
    monitoring_period: ReportMonitoringPeriod
    authorized_scopes: list[ReportScopeItem] = Field(default_factory=list)
    device_inventory_summary: ReportDeviceInventorySummary
    availability_summary: ReportAvailabilitySummary
    performance_metrics: ReportPerformanceMetrics
    security_findings_summary: ReportFindingsSummary
    findings: list[FindingRead] = Field(default_factory=list)
    active_alerts_summary: ReportAlertsSummary
    recommended_improvements: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
