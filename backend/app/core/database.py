"""SQLAlchemy 2.x database engine, session management, and initialization helpers."""

from __future__ import annotations

from collections.abc import Generator
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Shared declarative base for all NetGuard ORM models."""


def utc_now() -> datetime:
    """Return current timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


def create_engine_from_url(url: str) -> Engine:
    """Create a SQLAlchemy engine, configuring SQLite foreign keys and WAL mode."""
    is_sqlite = url.startswith("sqlite")
    connect_args: dict[str, Any] = {"check_same_thread": False} if is_sqlite else {}
    db_engine = create_engine(
        url,
        connect_args=connect_args,
        pool_pre_ping=not is_sqlite,
        future=True,
    )

    if is_sqlite:

        @event.listens_for(db_engine, "connect")
        def _set_sqlite_pragmas(dbapi_connection: Any, _connection_record: Any) -> None:
            cursor = dbapi_connection.cursor()
            try:
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.execute("PRAGMA journal_mode=WAL")
            finally:
                cursor.close()

    return db_engine


engine: Engine = create_engine_from_url(get_settings().database_url)
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
    bind=engine,
    class_=Session,
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a database session and closing it afterward."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db(bind_engine: Engine | None = None) -> None:
    """Register all ORM models and create missing database tables."""
    import app.models  # noqa: F401  # Ensure all models are registered on Base.metadata

    target_engine = bind_engine or engine
    Base.metadata.create_all(bind=target_engine)
