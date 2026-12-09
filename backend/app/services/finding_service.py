"""Security finding query and triage lifecycle service."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.database import utc_now
from app.core.exceptions import NotFoundError
from app.models.finding import SecurityFinding
from app.repositories import finding_repository
from app.schemas.finding import FindingStatus, FindingUpdate
from app.services.audit_service import record_audit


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
    """Return paginated security findings matching filter criteria."""
    return finding_repository.list_findings(
        db,
        severity=severity,
        status=status,
        assessment_id=assessment_id,
        device_id=device_id,
        category=category,
        page=page,
        per_page=per_page,
    )


def get_finding(db: Session, finding_id: int) -> SecurityFinding:
    """Return a security finding by ID or raise NotFoundError."""
    finding = finding_repository.get_finding_by_id(db, finding_id)
    if finding is None:
        raise NotFoundError(f"Security finding with id {finding_id} was not found.")
    return finding


def update_finding(
    db: Session,
    finding_id: int,
    payload: FindingUpdate,
    *,
    actor: str = "local_operator",
    source_ip: str = "127.0.0.1",
) -> SecurityFinding:
    """Transition security finding triage status and optionally update risk note."""
    finding = get_finding(db, finding_id)
    old_status = finding.status
    new_status = payload.status.value

    finding.status = new_status
    if payload.status == FindingStatus.RESOLVED:
        finding.resolved_at = utc_now()
    elif payload.status in (FindingStatus.OPEN, FindingStatus.ACKNOWLEDGED):
        finding.resolved_at = None

    if "risk_note" in payload.model_fields_set and payload.risk_note is not None:
        finding.risk_note = payload.risk_note

    db.flush()
    record_audit(
        db,
        action="finding.update",
        resource_type="security_finding",
        resource_id=finding.id,
        outcome="success",
        details={
            "old_status": old_status,
            "new_status": new_status,
            "host_ip": finding.host_ip,
            "port": finding.port,
            "rule_id": finding.rule_id,
        },
        actor=actor,
        source_ip=source_ip,
    )
    db.commit()
    db.refresh(finding)
    return finding
