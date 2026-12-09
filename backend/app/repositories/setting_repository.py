"""Repository for key-value application settings."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.setting import Setting


def list_settings(db: Session) -> list[Setting]:
    """Return all persisted setting entries."""
    return list(db.scalars(select(Setting).order_by(Setting.key.asc())).all())


def get_setting_by_key(db: Session, key: str) -> Setting | None:
    """Fetch a single setting entry by key."""
    return db.scalar(select(Setting).where(Setting.key == key))


def upsert_setting(
    db: Session,
    *,
    key: str,
    value: str,
    value_type: str,
    description: str | None = None,
) -> Setting:
    """Update an existing setting or insert it if missing."""
    existing = get_setting_by_key(db, key)
    if existing is not None:
        existing.value = value
        existing.value_type = value_type
        if description is not None:
            existing.description = description
        db.flush()
        return existing

    entry = Setting(
        key=key,
        value=value,
        value_type=value_type,
        description=description,
    )
    db.add(entry)
    db.flush()
    return entry
