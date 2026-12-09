"""Security assessment run and discovered service result ORM models."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, utc_now

if TYPE_CHECKING:
    from app.models.alert import Alert
    from app.models.device import Device
    from app.models.finding import SecurityFinding
    from app.models.scope import AuthorizedScope


class Assessment(Base):
    """Non-offensive port/service discovery assessment run."""

    __tablename__ = "assessments"
    __table_args__ = (
        CheckConstraint(
            "engine IN ('demo', 'nmap', 'tcp_socket')",
            name="ck_assessments_engine",
        ),
        CheckConstraint(
            "status IN ('pending', 'running', 'completed', 'failed', 'cancelled', 'timed_out')",
            name="ck_assessments_status",
        ),
        CheckConstraint(
            "hosts_total >= 0 AND hosts_scanned >= 0",
            name="ck_assessments_hosts_nonneg",
        ),
        CheckConstraint(
            "open_ports_count >= 0 AND findings_count >= 0",
            name="ck_assessments_counts_nonneg",
        ),
        Index("ix_assessments_status_created", "status", "created_at"),
        Index("ix_assessments_scope_created", "scope_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scope_id: Mapped[int | None] = mapped_column(
        ForeignKey("authorized_scopes.id", ondelete="SET NULL"), nullable=True, index=True
    )
    target_spec: Mapped[str] = mapped_column(String(64), nullable=False)
    profile: Mapped[str] = mapped_column(String(40), nullable=False, default="top_ports")
    engine: Mapped[str] = mapped_column(String(30), nullable=False, default="demo")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    hosts_total: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    hosts_scanned: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    open_ports_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    findings_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    summary_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    limitations_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    scope: Mapped[AuthorizedScope | None] = relationship(back_populates="assessments")
    results: Mapped[list[AssessmentResult]] = relationship(
        back_populates="assessment", cascade="all, delete-orphan", passive_deletes=True
    )
    findings: Mapped[list[SecurityFinding]] = relationship(
        back_populates="assessment", passive_deletes=True
    )
    alerts: Mapped[list[Alert]] = relationship(
        back_populates="assessment", passive_deletes=True
    )


class AssessmentResult(Base):
    """Per-host port and service observation produced by an assessment run."""

    __tablename__ = "assessment_results"
    __table_args__ = (
        UniqueConstraint(
            "assessment_id",
            "host_ip",
            "port",
            "protocol",
            name="uq_assessment_result_host_port_proto",
        ),
        CheckConstraint("port >= 1 AND port <= 65535", name="ck_assessment_results_port"),
        CheckConstraint("protocol IN ('tcp', 'udp')", name="ck_assessment_results_protocol"),
        Index("ix_assessment_results_assessment_host", "assessment_id", "host_ip"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    assessment_id: Mapped[int] = mapped_column(
        ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    device_id: Mapped[int | None] = mapped_column(
        ForeignKey("devices.id", ondelete="SET NULL"), nullable=True, index=True
    )
    host_ip: Mapped[str] = mapped_column(String(45), nullable=False)
    port: Mapped[int] = mapped_column(Integer, nullable=False)
    protocol: Mapped[str] = mapped_column(String(10), nullable=False, default="tcp")
    state: Mapped[str] = mapped_column(String(20), nullable=False, default="open")
    service_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    service_version: Mapped[str | None] = mapped_column(String(128), nullable=True)
    banner: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_expected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    discovered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    assessment: Mapped[Assessment] = relationship(back_populates="results")
    device: Mapped[Device | None] = relationship(back_populates="assessment_results")
