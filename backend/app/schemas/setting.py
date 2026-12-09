"""Typed runtime settings schemas."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SettingsRead(BaseModel):
    """Typed view of persisted NetGuard runtime settings."""

    model_config = ConfigDict(from_attributes=True)

    monitoring_interval_seconds: int = Field(ge=10, le=3600)
    latency_threshold_ms: float = Field(ge=1.0, le=10000.0)
    packet_loss_threshold_pct: float = Field(ge=0.0, le=100.0)
    demo_mode: bool
    report_title: str = Field(min_length=1, max_length=200)
    report_include_limitations: bool


class SettingsUpdate(BaseModel):
    """Validated update payload for runtime settings."""

    model_config = ConfigDict(from_attributes=True)

    monitoring_interval_seconds: int | None = Field(default=None, ge=10, le=3600)
    latency_threshold_ms: float | None = Field(default=None, ge=1.0, le=10000.0)
    packet_loss_threshold_pct: float | None = Field(default=None, ge=0.0, le=100.0)
    demo_mode: bool | None = None
    report_title: str | None = Field(default=None, min_length=1, max_length=200)
    report_include_limitations: bool | None = None

    @field_validator("report_title")
    @classmethod
    def _strip_report_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("report_title cannot be blank.")
        return cleaned
