"""Repository for authorized network scope persistence."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.scope import AuthorizedScope


def list_scopes(
    db: Session,
    *,
    is_active: bool | None = None,
    is_demo_scope: bool | None = None,
    page: int = 1,
    per_page: int = 20,
) -> tuple[list[AuthorizedScope], int]:
    """Return paginated authorized scopes with optional active/demo filters."""
    filters = []
    if is_active is not None:
        filters.append(AuthorizedScope.is_active == is_active)
    if is_demo_scope is not None:
        filters.append(AuthorizedScope.is_demo_scope == is_demo_scope)

    total = int(db.scalar(select(func.count(AuthorizedScope.id)).where(*filters)) or 0)
    offset = (page - 1) * per_page
    items = list(
        db.scalars(
            select(AuthorizedScope)
            .where(*filters)
            .order_by(AuthorizedScope.id.asc())
            .offset(offset)
            .limit(per_page)
        ).all()
    )
    return items, total


def get_scope_by_id(db: Session, scope_id: int) -> AuthorizedScope | None:
    """Fetch an authorized scope by primary key."""
    return db.scalar(select(AuthorizedScope).where(AuthorizedScope.id == scope_id))


def get_scope_by_cidr(db: Session, cidr: str) -> AuthorizedScope | None:
    """Fetch an authorized scope by normalized CIDR string."""
    return db.scalar(select(AuthorizedScope).where(AuthorizedScope.cidr == cidr))


def get_scope_by_name(db: Session, name: str) -> AuthorizedScope | None:
    """Fetch an authorized scope by exact name."""
    return db.scalar(select(AuthorizedScope).where(AuthorizedScope.name == name))


def create_scope(db: Session, scope: AuthorizedScope) -> AuthorizedScope:
    """Stage a new authorized scope and flush to assign its ID."""
    db.add(scope)
    db.flush()
    return scope


def delete_scope(db: Session, scope: AuthorizedScope) -> None:
    """Stage deletion of an authorized scope."""
    db.delete(scope)
    db.flush()
