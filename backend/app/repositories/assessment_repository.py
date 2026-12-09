"""Repository for security assessment and port observation persistence."""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.assessment import Assessment, AssessmentResult


def create_assessment(db: Session, assessment: Assessment) -> Assessment:
    """Stage a new assessment record and flush to assign its primary key."""
    db.add(assessment)
    db.flush()
    return assessment


def create_results(db: Session, results: Sequence[AssessmentResult]) -> list[AssessmentResult]:
    """Stage a batch of assessment port observation records and flush."""
    if not results:
        return []
    items = list(results)
    db.add_all(items)
    db.flush()
    return items


def get_assessment_by_id(
    db: Session,
    assessment_id: int,
    *,
    include_relations: bool = True,
) -> Assessment | None:
    """Fetch a single assessment by primary key with optional results and findings."""
    stmt = select(Assessment).where(Assessment.id == assessment_id)
    if include_relations:
        stmt = stmt.options(
            selectinload(Assessment.results),
            selectinload(Assessment.findings),
        )
    return db.scalar(stmt)


def list_assessments(
    db: Session,
    *,
    status: str | None = None,
    engine: str | None = None,
    profile: str | None = None,
    page: int = 1,
    per_page: int = 20,
) -> tuple[list[Assessment], int]:
    """Return paginated assessments ordered newest first with optional filters."""
    filters = []
    if status is not None and status.strip():
        filters.append(Assessment.status == status.strip())
    if engine is not None and engine.strip():
        filters.append(Assessment.engine == engine.strip())
    if profile is not None and profile.strip():
        filters.append(Assessment.profile == profile.strip())

    total = int(db.scalar(select(func.count(Assessment.id)).where(*filters)) or 0)
    offset = (page - 1) * per_page
    items = list(
        db.scalars(
            select(Assessment)
            .where(*filters)
            .order_by(Assessment.created_at.desc(), Assessment.id.desc())
            .offset(offset)
            .limit(per_page)
        ).all()
    )
    return items, total


def list_recent_assessments(db: Session, *, limit: int = 50) -> list[Assessment]:
    """Fetch recent assessments ordered newest first for reporting."""
    return list(
        db.scalars(
            select(Assessment)
            .order_by(Assessment.created_at.desc(), Assessment.id.desc())
            .limit(limit)
        ).all()
    )


def list_results_by_assessment(db: Session, assessment_id: int) -> list[AssessmentResult]:
    """Fetch all port/service observations for a specific assessment run."""
    return list(
        db.scalars(
            select(AssessmentResult)
            .where(AssessmentResult.assessment_id == assessment_id)
            .order_by(AssessmentResult.host_ip.asc(), AssessmentResult.port.asc())
        ).all()
    )
