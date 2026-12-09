"""Monitoring job and check result ORM models."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, utc_now

if TYPE_CHECKING:
    from app.models.device import Device


class MonitoringJob(Base):
    """Scheduled availability and latency monitoring configuration."""

    __tablename__ = "monitoring_jobs"
    __table_args__ = (
        CheckConstraint(
            "probe_method IN ('icmp', 'tcp', 'demo')",
            name="ck_monitoring_jobs_probe_method",
        ),
        CheckConstraint(
            "probe_port IS NULL OR (probe_port >= 1 AND probe_port <= 65535)",
            name="ck_monitoring_jobs_probe_port",
        ),
        CheckConstraint(
            "interval_seconds >= 5 AND interval_seconds <= 86400",
            name="ck_monitoring_jobs_interval",
        ),
        CheckConstraint(
            "timeout_seconds >= 1 AND timeout_seconds <= 60",
            name="ck_monitoring_jobs_timeout",
        ),
        CheckConstraint(
            "latency_threshold_ms > 0",
            name="ck_monitoring_jobs_latency_threshold",
        ),
        CheckConstraint(
            "packet_loss_threshold_pct >= 0 AND packet_loss_threshold_pct <= 100",
            name="ck_monitoring_jobs_loss_threshold",
        ),
        CheckConstraint(
            "last_status IN ('idle', 'running', 'completed', 'failed', 'partial')",
            name="ck_monitoring_jobs_last_status",
        ),
        Index("ix_monitoring_jobs_active_next_run", "is_active", "next_run_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    device_id: Mapped[int | None] = mapped_column(
        ForeignKey("devices.id", ondelete="CASCADE"), nullable=True, index=True
    )
    target: Mapped[str] = mapped_column(String(64), nullable=False)
    probe_method: Mapped[str] = mapped_column(String(20), nullable=False, default="icmp")
    probe_port: Mapped[int | None] = mapped_column(Integer, nullable=True)
    interval_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=60)
    timeout_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    latency_threshold_ms: Mapped[float] = mapped_column(Float, nullable=False, default=100.0)
    packet_loss_threshold_pct: Mapped[float] = mapped_column(Float, nullable=False, default=5.0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    last_status: Mapped[str] = mapped_column(String(20), nullable=False, default="idle")
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    next_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    device: Mapped[Device | None] = relationship(back_populates="monitoring_jobs")
    results: Mapped[list[MonitoringResult]] = relationship(
        back_populates="job", passive_deletes=True
    )


class MonitoringResult(Base):
    """Historical latency, packet loss, and availability sample for a device."""

    __tablename__ = "monitoring_results"
    __table_args__ = (
        CheckConstraint(
            "status IN ('online', 'degraded', 'offline', 'monitoring_failed', 'unknown')",
            name="ck_monitoring_results_status",
        ),
        CheckConstraint(
            "latency_ms IS NULL OR latency_ms >= 0",
            name="ck_monitoring_results_latency_nonneg",
        ),
        CheckConstraint(
            "packet_loss_pct >= 0 AND packet_loss_pct <= 100",
            name="ck_monitoring_results_loss_range",
        ),
        CheckConstraint(
            "packets_sent >= 0 AND packets_received >= 0 AND packets_received <= packets_sent",
            name="ck_monitoring_results_packets",
        ),
        Index("ix_monitoring_results_device_checked", "device_id", "checked_at"),
        Index("ix_monitoring_results_job_checked", "job_id", "checked_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    device_id: Mapped[int] = mapped_column(
        ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_id: Mapped[int | None] = mapped_column(
        ForeignKey("monitoring_jobs.id", ondelete="SET NULL"), nullable=True, index=True
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    probe_method: Mapped[str] = mapped_column(String(20), nullable=False, default="icmp")
    latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    min_latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    jitter_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    packet_loss_pct: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    packets_sent: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    packets_received: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    checked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, index=True
    )

    device: Mapped[Device] = relationship(back_populates="monitoring_results")
    job: Mapped[MonitoringJob | None] = relationship(back_populates="results")
