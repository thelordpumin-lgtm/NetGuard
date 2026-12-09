"""Authorized network scope allowlist ORM model."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, utc_now

if TYPE_CHECKING:
    from app.models.assessment import Assessment


class AuthorizedScope(Base):
    """Explicitly authorized CIDR allowlist for NetGuard assessments."""

    __tablename__ = "authorized_scopes"
    __table_args__ = (
        CheckConstraint(
            "max_hosts >= 1 AND max_hosts <= 254",
            name="ck_authorized_scopes_max_hosts",
        ),
        Index("ix_authorized_scopes_active_demo", "is_active", "is_demo_scope"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    cidr: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    owner: Mapped[str | None] = mapped_column(String(120), nullable=True)
    max_hosts: Mapped[int] = mapped_column(Integer, nullable=False, default=64)
    expected_services_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_demo_scope: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    assessments: Mapped[list[Assessment]] = relationship(
        back_populates="scope", passive_deletes=True
    )
