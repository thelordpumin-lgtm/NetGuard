"""Database persistence verification across engine dispose/reopen cycles (TC-16)."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.database import create_engine_from_url, init_db
from app.models.audit_log import AuditLog
from app.models.device import Device
from app.schemas.device import DeviceCreate, DeviceStatus, DeviceType
from app.schemas.setting import SettingsUpdate
from app.services import device_service, seed_service, settings_service


def test_tc16_sqlite_persistence_survives_engine_dispose_and_reopen(tmp_path: Path) -> None:
    """TC-16: Devices, updated settings, and audit logs persist across full engine disposal."""
    db_file = tmp_path / "persistence_check.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    # Phase 1: Initialize DB, seed defaults, write new device + updated setting, then dispose engine.
    engine_1 = create_engine_from_url(db_url)
    session_factory_1 = sessionmaker(
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
        bind=engine_1,
        class_=Session,
    )
    try:
        init_db(bind_engine=engine_1)
        with session_factory_1() as session_1:
            seed_service.seed_defaults(session_1)
            created_device = device_service.create_device(
                session_1,
                DeviceCreate(
                    name="Persistent Core Firewall",
                    ip_address="10.99.0.1",
                    hostname="fw-persist-01.lab.local",
                    device_type=DeviceType.ROUTER,
                    status=DeviceStatus.ONLINE,
                    tags=["persistent", "qa"],
                ),
            )
            created_device_id = created_device.id

            settings_service.update_runtime_settings(
                session_1,
                SettingsUpdate(
                    monitoring_interval_seconds=180,
                    report_title="Persisted Restart Report",
                    demo_mode=False,
                ),
            )
    finally:
        engine_1.dispose()

    assert db_file.exists()

    # Phase 2: Open a brand-new engine and session against the same SQLite file.
    engine_2 = create_engine_from_url(db_url)
    session_factory_2 = sessionmaker(
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
        bind=engine_2,
        class_=Session,
    )
    try:
        with session_factory_2() as session_2:
            persisted_device = session_2.scalar(
                select(Device).where(Device.ip_address == "10.99.0.1")
            )
            assert persisted_device is not None
            assert persisted_device.id == created_device_id
            assert persisted_device.name == "Persistent Core Firewall"
            assert persisted_device.device_type == "router"
            assert persisted_device.status == "online"

            # Verify seeded demo devices also persisted.
            all_devices = list(session_2.scalars(select(Device)).all())
            assert len(all_devices) == 7

            persisted_settings = settings_service.get_runtime_settings(session_2)
            assert persisted_settings.monitoring_interval_seconds == 180
            assert persisted_settings.report_title == "Persisted Restart Report"
            assert persisted_settings.demo_mode is False

            audit_actions = set(session_2.scalars(select(AuditLog.action)).all())
            assert {"device.create", "settings.update"}.issubset(audit_actions)
    finally:
        engine_2.dispose()
