"""Device inventory ORM model."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, utc_now

if TYPE_CHECKING:
    from app.models.alert import Alert
    from app.models.assessment import AssessmentResult
    from app.models.finding import SecurityFinding
    from app.models.monitoring import MonitoringJob, MonitoringResult


class Device(Base):
    """Managed network device or host asset tracked by NetGuard."""

    __tablename__ = "devices"
    __table_args__ = (
        CheckConstraint(
            "status IN ('online', 'degraded', 'offline', 'unknown')",
            name="ck_devices_status",
        ),
        CheckConstraint(
            "last_latency_ms IS NULL OR last_latency_ms >= 0",
            name="ck_devices_latency_nonneg",
        ),
        CheckConstraint(
            "last_packet_loss_pct IS NULL OR "
            "(last_packet_loss_pct >= 0 AND last_packet_loss_pct <= 100)",
            name="ck_devices_packet_loss_range",
        ),
        Index("ix_devices_status_monitored", "status", "is_monitored"),
        Index("ix_devices_demo_type", "is_demo", "device_type"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    ip_address: Mapped[str] = mapped_column(String(45), nullable=False, unique=True, index=True)
    hostname: Mapped[str | None] = mapped_column(String(255), nullable=True)
    mac_address: Mapped[str | None] = mapped_column(String(17), nullable=True)
    device_type: Mapped[str] = mapped_column(String(50), nullable=False, default="server")
    environment: Mapped[str] = mapped_column(String(32), nullable=False, default="lab")
    os_guess: Mapped[str | None] = mapped_column(String(120), nullable=True)
    vendor: Mapped[str | None] = mapped_column(String(120), nullable=True)
    location: Mapped[str | None] = mapped_column(String(120), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    tags_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="unknown")
    is_monitored: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    last_packet_loss_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    monitoring_jobs: Mapped[list[MonitoringJob]] = relationship(
        back_populates="device", cascade="all, delete-orphan", passive_deletes=True
    )
    monitoring_results: Mapped[list[MonitoringResult]] = relationship(
        back_populates="device", cascade="all, delete-orphan", passive_deletes=True
    )
    assessment_results: Mapped[list[AssessmentResult]] = relationship(
        back_populates="device", passive_deletes=True
    )
    findings: Mapped[list[SecurityFinding]] = relationship(
        back_populates="device", cascade="all, delete-orphan", passive_deletes=True
    )
    alerts: Mapped[list[Alert]] = relationship(
        back_populates="device", cascade="all, delete-orphan", passive_deletes=True
    )
