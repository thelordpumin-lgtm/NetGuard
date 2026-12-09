"""Shared pytest fixtures for NetGuard Phase 1 backend tests."""

from __future__ import annotations

import sys
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import main as app_main  # noqa: E402
from app.core import database as core_database  # noqa: E402
from app.core.database import create_engine_from_url, get_db, init_db  # noqa: E402
from app.services.assessment_service import get_assessment_rate_limiter  # noqa: E402
from app.services.seed_service import seed_defaults  # noqa: E402


@pytest.fixture()
def db_path(tmp_path: Path) -> Path:
    """Return an isolated per-test SQLite file path."""
    return tmp_path / "netguard_test.db"


@pytest.fixture()
def test_engine(
    db_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Generator[Engine, None, None]:
    """Create and seed an isolated SQLite engine, disposing it cleanly on teardown."""
    db_url = f"sqlite:///{db_path.as_posix()}"
    engine = create_engine_from_url(db_url)
    testing_session_local = sessionmaker(
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
        bind=engine,
        class_=Session,
    )

    monkeypatch.setattr(core_database, "engine", engine)
    monkeypatch.setattr(core_database, "SessionLocal", testing_session_local)
    monkeypatch.setattr(app_main, "SessionLocal", testing_session_local)
    monkeypatch.setattr(
        app_main,
        "init_db",
        lambda bind_engine=None: init_db(bind_engine or engine),
    )

    init_db(bind_engine=engine)
    with testing_session_local() as db:
        seed_defaults(db)
    get_assessment_rate_limiter().reset()

    try:
        yield engine
    finally:
        get_assessment_rate_limiter().reset()
        engine.dispose()


@pytest.fixture()
def db_session(test_engine: Engine) -> Generator[Session, None, None]:
    """Yield a SQLAlchemy session bound to the isolated test engine."""
    testing_session_local = sessionmaker(
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
        bind=test_engine,
        class_=Session,
    )
    session = testing_session_local()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(test_engine: Engine) -> Generator[TestClient, None, None]:
    """Yield a FastAPI TestClient wired to the isolated temporary SQLite database."""
    testing_session_local = sessionmaker(
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
        bind=test_engine,
        class_=Session,
    )

    def _override_get_db() -> Generator[Session, None, None]:
        db = testing_session_local()
        try:
            yield db
        finally:
            db.close()

    test_app = app_main.create_app(enable_scheduler=False)
    test_app.dependency_overrides[get_db] = _override_get_db

    with TestClient(test_app) as test_client:
        yield test_client

    test_app.dependency_overrides.clear()
