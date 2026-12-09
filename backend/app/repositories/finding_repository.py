"""Repository for security finding persistence, filtering, and reporting queries."""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.finding import SecurityFinding


def create_findings(db: Session, findings: Sequence[SecurityFinding]) -> list[SecurityFinding]:
    """Stage a batch of security finding records and flush."""
    if not findings:
        return []
    items = list(findings)
    db.add_all(items)
    db.flush()
    return items


def get_finding_by_id(db: Session, finding_id: int) -> SecurityFinding | None:
    """Fetch a single security finding by primary key."""
    return db.scalar(select(SecurityFinding).where(SecurityFinding.id == finding_id))


def _build_finding_filters(
    *,
    severity: str | None = None,
    status: str | None = None,
    assessment_id: int | None = None,
    device_id: int | None = None,
    category: str | None = None,
) -> list:
    filters = []
    if severity is not None and severity.strip():
        filters.append(SecurityFinding.severity == severity.strip())
    if status is not None and status.strip():
        filters.append(SecurityFinding.status == status.strip())
    if assessment_id is not None:
        filters.append(SecurityFinding.assessment_id == assessment_id)
    if device_id is not None:
        filters.append(SecurityFinding.device_id == device_id)
    if category is not None and category.strip():
        filters.append(SecurityFinding.category == category.strip())
    return filters


def list_findings(
    db: Session,
    *,
    severity: str | None = None,
    status: str | None = None,
    assessment_id: int | None = None,
    device_id: int | None = None,
    category: str | None = None,
    page: int = 1,
    per_page: int = 20,
) -> tuple[list[SecurityFinding], int]:
    """Return paginated security findings ordered newest first with optional filters."""
    filters = _build_finding_filters(
        severity=severity,
        status=status,
        assessment_id=assessment_id,
        device_id=device_id,
        category=category,
    )

    total = int(db.scalar(select(func.count(SecurityFinding.id)).where(*filters)) or 0)
    offset = (page - 1) * per_page
    items = list(
        db.scalars(
            select(SecurityFinding)
            .where(*filters)
            .order_by(SecurityFinding.detected_at.desc(), SecurityFinding.id.desc())
            .offset(offset)
            .limit(per_page)
        ).all()
    )
    return items, total


def list_all_findings(
    db: Session,
    *,
    assessment_id: int | None = None,
    limit: int = 1000,
) -> list[SecurityFinding]:
    """Fetch bounded security findings ordered newest first for reports and CSV export."""
    filters = _build_finding_filters(assessment_id=assessment_id)
    return list(
        db.scalars(
            select(SecurityFinding)
            .where(*filters)
            .order_by(SecurityFinding.detected_at.desc(), SecurityFinding.id.desc())
            .limit(limit)
        ).all()
    )
