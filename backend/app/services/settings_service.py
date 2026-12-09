"""Runtime settings and authorized scope management with ScopeGuard audit logging."""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ConflictError, NotFoundError, ScopeNotAuthorizedError, ValidationDomainError
from app.core.scope_guard import ScopeGuard
from app.models.scope import AuthorizedScope
from app.repositories import scope_repository, setting_repository
from app.schemas.scope import AuthorizedScopeCreate, AuthorizedScopeUpdate
from app.schemas.setting import SettingsRead, SettingsUpdate
from app.services.audit_service import record_audit

_SETTING_METADATA: dict[str, tuple[str, str]] = {
    "monitoring_interval_seconds": (
        "int",
        "Default interval in seconds between scheduled monitoring checks.",
    ),
    "latency_threshold_ms": (
        "float",
        "Latency threshold in milliseconds before raising a degraded alert.",
    ),
    "packet_loss_threshold_pct": (
        "float",
        "Packet loss percentage threshold before raising an alert.",
    ),
    "demo_mode": (
        "bool",
        "When true, NetGuard operates in safe RFC 5737 demo/simulation mode.",
    ),
    "report_title": (
        "string",
        "Default title displayed on generated assessment reports.",
    ),
    "report_include_limitations": (
        "bool",
        "Include explicit non-offensive scope and methodology limitations in reports.",
    ),
}


def _parse_bool(raw: str, default: bool) -> bool:
    lowered = raw.strip().lower()
    if lowered in {"true", "1", "yes", "on"}:
        return True
    if lowered in {"false", "0", "no", "off"}:
        return False
    return default


def _parse_int(raw: str, default: int) -> int:
    try:
        return int(raw)
    except ValueError:
        return default


def _parse_float(raw: str, default: float) -> float:
    try:
        return float(raw)
    except ValueError:
        return default


def _serialize_setting_value(value: Any, value_type: str) -> str:
    if value_type == "bool":
        return "true" if bool(value) else "false"
    return str(value)


def get_demo_mode(db: Session) -> bool:
    """Read current persisted `demo_mode` setting, falling back to env config."""
    cfg = get_settings()
    row = setting_repository.get_setting_by_key(db, "demo_mode")
    if row is None:
        return cfg.demo_mode
    return _parse_bool(row.value, cfg.demo_mode)


def get_runtime_settings(db: Session) -> SettingsRead:
    """Return typed runtime settings merged with configuration defaults."""
    cfg = get_settings()
    rows = {row.key: row.value for row in setting_repository.list_settings(db)}

    return SettingsRead(
        monitoring_interval_seconds=_parse_int(
            rows.get("monitoring_interval_seconds", ""),
            cfg.default_monitoring_interval_seconds,
        ),
        latency_threshold_ms=_parse_float(
            rows.get("latency_threshold_ms", ""),
            cfg.default_latency_threshold_ms,
        ),
        packet_loss_threshold_pct=_parse_float(
            rows.get("packet_loss_threshold_pct", ""),
            cfg.default_packet_loss_threshold_pct,
        ),
        demo_mode=_parse_bool(rows.get("demo_mode", ""), cfg.demo_mode),
        report_title=rows.get("report_title") or "NetGuard Network & Security Assessment Report",
        report_include_limitations=_parse_bool(
            rows.get("report_include_limitations", ""),
            True,
        ),
    )


def update_runtime_settings(
    db: Session,
    payload: SettingsUpdate,
    *,
    actor: str = "local_operator",
    source_ip: str = "127.0.0.1",
) -> SettingsRead:
    """Update typed runtime settings in the DB and record an audit log."""
    updates = payload.model_dump(exclude_unset=True, exclude_none=True)
    for key, value in updates.items():
        if key not in _SETTING_METADATA:
            continue
        value_type, description = _SETTING_METADATA[key]
        setting_repository.upsert_setting(
            db,
            key=key,
            value=_serialize_setting_value(value, value_type),
            value_type=value_type,
            description=description,
        )

    record_audit(
        db,
        action="settings.update",
        resource_type="setting",
        resource_id="global",
        outcome="success",
        details={"updated": updates},
        actor=actor,
        source_ip=source_ip,
    )
    db.commit()
    return get_runtime_settings(db)


def list_scopes(
    db: Session,
    *,
    is_active: bool | None = None,
    is_demo_scope: bool | None = None,
    page: int = 1,
    per_page: int = 20,
) -> tuple[list[AuthorizedScope], int]:
    """Return paginated authorized scopes."""
    return scope_repository.list_scopes(
        db,
        is_active=is_active,
        is_demo_scope=is_demo_scope,
        page=page,
        per_page=per_page,
    )


def get_scope(db: Session, scope_id: int) -> AuthorizedScope:
    """Return an authorized scope by ID or raise NotFoundError."""
    scope = scope_repository.get_scope_by_id(db, scope_id)
    if scope is None:
        raise NotFoundError(f"Authorized scope with id {scope_id} was not found.")
    return scope


def _persist_scope_rejection_audit(
    db: Session,
    *,
    action: str,
    resource_id: int | None,
    details: dict[str, Any],
    actor: str,
    source_ip: str,
) -> None:
    """Commit a rejected scope mutation audit record before raising the error response."""
    record_audit(
        db,
        action=action,
        resource_type="authorized_scope",
        resource_id=resource_id,
        outcome="rejected",
        details=details,
        actor=actor,
        source_ip=source_ip,
    )
    db.commit()


def create_scope(
    db: Session,
    payload: AuthorizedScopeCreate,
    *,
    actor: str = "local_operator",
    source_ip: str = "127.0.0.1",
) -> AuthorizedScope:
    """Validate and create a new authorized scope, persisting audit trails on both allow and reject."""
    cfg = get_settings()
    try:
        normalized_cidr = ScopeGuard.validate_scope_definition(
            cidr_or_ip=payload.cidr,
            max_hosts=payload.max_hosts,
            is_demo_scope=payload.is_demo_scope,
            max_cidr_prefix=cfg.max_cidr_prefix_len,
        )
    except (ScopeNotAuthorizedError, ValidationDomainError) as exc:
        _persist_scope_rejection_audit(
            db,
            action="scope.create",
            resource_id=None,
            details={
                "name": payload.name,
                "cidr": payload.cidr,
                "is_demo_scope": payload.is_demo_scope,
                "error_code": exc.code,
                "reason": exc.message,
            },
            actor=actor,
            source_ip=source_ip,
        )
        raise

    existing_cidr = scope_repository.get_scope_by_cidr(db, normalized_cidr)
    if existing_cidr is not None:
        msg = f"Authorized scope with CIDR '{normalized_cidr}' already exists."
        _persist_scope_rejection_audit(
            db,
            action="scope.create",
            resource_id=existing_cidr.id,
            details={
                "name": payload.name,
                "cidr": normalized_cidr,
                "error_code": "CONFLICT",
                "reason": msg,
            },
            actor=actor,
            source_ip=source_ip,
        )
        raise ConflictError(msg, details=[{"field": "cidr", "cidr": normalized_cidr}])

    existing_name = scope_repository.get_scope_by_name(db, payload.name)
    if existing_name is not None:
        msg = f"Authorized scope with name '{payload.name}' already exists."
        _persist_scope_rejection_audit(
            db,
            action="scope.create",
            resource_id=existing_name.id,
            details={
                "name": payload.name,
                "cidr": normalized_cidr,
                "error_code": "CONFLICT",
                "reason": msg,
            },
            actor=actor,
            source_ip=source_ip,
        )
        raise ConflictError(msg, details=[{"field": "name", "name": payload.name}])

    scope = AuthorizedScope(
        name=payload.name,
        cidr=normalized_cidr,
        description=payload.description,
        owner=payload.owner,
        max_hosts=payload.max_hosts,
        expected_services_json=json.dumps(payload.expected_services),
        is_active=payload.is_active,
        is_demo_scope=payload.is_demo_scope,
    )
    scope_repository.create_scope(db, scope)
    record_audit(
        db,
        action="scope.create",
        resource_type="authorized_scope",
        resource_id=scope.id,
        outcome="success",
        details={
            "name": scope.name,
            "cidr": scope.cidr,
            "max_hosts": scope.max_hosts,
            "is_demo_scope": scope.is_demo_scope,
        },
        actor=actor,
        source_ip=source_ip,
    )
    db.commit()
    db.refresh(scope)
    return scope


def update_scope(
    db: Session,
    scope_id: int,
    payload: AuthorizedScopeUpdate,
    *,
    actor: str = "local_operator",
    source_ip: str = "127.0.0.1",
) -> AuthorizedScope:
    """Validate and update an authorized scope, persisting audit trails on both allow and reject."""
    scope = get_scope(db, scope_id)
    updates = payload.model_dump(exclude_unset=True)

    target_cidr = updates.get("cidr") if updates.get("cidr") is not None else scope.cidr
    target_max_hosts = (
        updates.get("max_hosts") if updates.get("max_hosts") is not None else scope.max_hosts
    )
    target_is_demo = (
        updates.get("is_demo_scope")
        if updates.get("is_demo_scope") is not None
        else scope.is_demo_scope
    )
    target_name = updates.get("name") if updates.get("name") is not None else scope.name

    cfg = get_settings()
    try:
        normalized_cidr = ScopeGuard.validate_scope_definition(
            cidr_or_ip=target_cidr,
            max_hosts=target_max_hosts,
            is_demo_scope=target_is_demo,
            max_cidr_prefix=cfg.max_cidr_prefix_len,
        )
    except (ScopeNotAuthorizedError, ValidationDomainError) as exc:
        _persist_scope_rejection_audit(
            db,
            action="scope.update",
            resource_id=scope_id,
            details={
                "name": target_name,
                "cidr": target_cidr,
                "is_demo_scope": target_is_demo,
                "error_code": exc.code,
                "reason": exc.message,
            },
            actor=actor,
            source_ip=source_ip,
        )
        raise

    if normalized_cidr != scope.cidr:
        existing_cidr = scope_repository.get_scope_by_cidr(db, normalized_cidr)
        if existing_cidr is not None and existing_cidr.id != scope_id:
            msg = f"Authorized scope with CIDR '{normalized_cidr}' already exists."
            _persist_scope_rejection_audit(
                db,
                action="scope.update",
                resource_id=scope_id,
                details={
                    "name": target_name,
                    "cidr": normalized_cidr,
                    "error_code": "CONFLICT",
                    "reason": msg,
                },
                actor=actor,
                source_ip=source_ip,
            )
            raise ConflictError(msg, details=[{"field": "cidr", "cidr": normalized_cidr}])

    if target_name != scope.name:
        existing_name = scope_repository.get_scope_by_name(db, target_name)
        if existing_name is not None and existing_name.id != scope_id:
            msg = f"Authorized scope with name '{target_name}' already exists."
            _persist_scope_rejection_audit(
                db,
                action="scope.update",
                resource_id=scope_id,
                details={
                    "name": target_name,
                    "cidr": normalized_cidr,
                    "error_code": "CONFLICT",
                    "reason": msg,
                },
                actor=actor,
                source_ip=source_ip,
            )
            raise ConflictError(msg, details=[{"field": "name", "name": target_name}])

    if "name" in updates and updates["name"] is not None:
        scope.name = updates["name"]
    if "cidr" in updates and updates["cidr"] is not None:
        scope.cidr = normalized_cidr
    if "description" in updates:
        scope.description = updates["description"]
    if "owner" in updates:
        scope.owner = updates["owner"]
    if "max_hosts" in updates and updates["max_hosts"] is not None:
        scope.max_hosts = updates["max_hosts"]
    if "expected_services" in updates and updates["expected_services"] is not None:
        scope.expected_services_json = json.dumps(updates["expected_services"])
    if "is_active" in updates and updates["is_active"] is not None:
        scope.is_active = updates["is_active"]
    if "is_demo_scope" in updates and updates["is_demo_scope"] is not None:
        scope.is_demo_scope = updates["is_demo_scope"]

    db.flush()
    record_audit(
        db,
        action="scope.update",
        resource_type="authorized_scope",
        resource_id=scope.id,
        outcome="success",
        details={
            "name": scope.name,
            "cidr": scope.cidr,
            "updated_fields": sorted(updates.keys()),
        },
        actor=actor,
        source_ip=source_ip,
    )
    db.commit()
    db.refresh(scope)
    return scope


def delete_scope(
    db: Session,
    scope_id: int,
    *,
    actor: str = "local_operator",
    source_ip: str = "127.0.0.1",
) -> None:
    """Delete an authorized scope and record an audit log."""
    scope = get_scope(db, scope_id)
    snapshot = {"name": scope.name, "cidr": scope.cidr}
    scope_repository.delete_scope(db, scope)
    record_audit(
        db,
        action="scope.delete",
        resource_type="authorized_scope",
        resource_id=scope_id,
        outcome="success",
        details=snapshot,
        actor=actor,
        source_ip=source_ip,
    )
    db.commit()
