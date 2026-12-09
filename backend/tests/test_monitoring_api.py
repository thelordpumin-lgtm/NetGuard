"""Monitoring API, alert deduplication, metrics, CSV export, and scheduler tests (TC-07..09, TC-12..13)."""

from __future__ import annotations

import asyncio
import csv
import io

from fastapi.testclient import TestClient
import pytest

from app.monitoring.engine import MonitoringEngine
from app.monitoring.models import ProbeResult
from app.monitoring.scheduler import MonitoringScheduler
from app.services import monitoring_service


def _create_demo_device(client: TestClient, *, name: str, ip: str) -> dict:
    resp = client.post(
        "/api/v1/devices",
        json={
            "name": name,
            "ip_address": ip,
            "device_type": "server",
            "status": "unknown",
            "is_monitored": True,
            "is_demo": True,
        },
    )
    assert resp.status_code == 201
    return resp.json()["data"]


def _patch_monitoring_engine(
    monkeypatch: pytest.MonkeyPatch,
    probe_result: ProbeResult,
) -> None:
    """Inject a deterministic ProbeResult into monitoring_service.MonitoringEngine."""

    async def _fake_runner(**_kwargs: object) -> ProbeResult:
        return probe_result

    def _factory() -> MonitoringEngine:
        return MonitoringEngine(
            icmp_runner=_fake_runner,
            tcp_runner=_fake_runner,
            demo_runner=_fake_runner,
        )

    monkeypatch.setattr(monitoring_service, "MonitoringEngine", _factory)


def test_tc07_online_device_monitoring_records_result_and_updates_device(
    client: TestClient,
) -> None:
    """TC-07: Running monitoring on an online target saves online result, RTT, 0% loss, and last_seen_at."""
    run_resp = client.post("/api/v1/monitoring/run", json={"device_ids": [1]})
    assert run_resp.status_code == 200
    run_data = run_resp.json()["data"]
    assert run_data["checked_count"] == 1
    assert run_data["demo_mode"] is True
    assert run_data["alerts_triggered"] == 0

    result = run_data["results"][0]
    assert result["device_id"] == 1
    assert result["status"] == "online"
    assert result["packet_loss_pct"] == 0.0
    assert result["latency_ms"] is not None and result["latency_ms"] >= 0.0

    device = client.get("/api/v1/devices/1").json()["data"]
    assert device["status"] == "online"
    assert device["last_seen_at"] is not None
    assert device["last_latency_ms"] == result["latency_ms"]
    assert device["last_packet_loss_pct"] == 0.0


def test_tc08_offline_device_monitoring_updates_status_and_triggers_alert(
    client: TestClient,
) -> None:
    """TC-08: Offline target records status='offline', 100% loss, updates device, and triggers critical alert."""
    device = _create_demo_device(client, name="Offline Demo Host", ip="192.0.2.55")

    run_resp = client.post(
        "/api/v1/monitoring/run",
        json={
            "device_ids": [device["id"]],
            "scenario_overrides": {str(device["id"]): "offline"},
        },
    )
    assert run_resp.status_code == 200
    run_data = run_resp.json()["data"]
    assert run_data["alerts_triggered"] == 1
    result = run_data["results"][0]
    assert result["status"] == "offline"
    assert result["packet_loss_pct"] == 100.0
    assert result["latency_ms"] is None

    updated_device = client.get(f"/api/v1/devices/{device['id']}").json()["data"]
    assert updated_device["status"] == "offline"
    assert updated_device["last_seen_at"] is None

    alerts = client.get(
        "/api/v1/alerts",
        params={"device_id": device["id"], "alert_type": "device_unavailable"},
    ).json()["data"]
    assert len(alerts) == 1
    assert alerts[0]["severity"] == "critical"
    assert alerts[0]["status"] == "new"


def test_tc09_monitoring_failure_does_not_mark_device_offline(
    client: TestClient,
) -> None:
    """TC-09: Probe error saves status='monitoring_failed', preserves device status, and creates monitoring_failure alert."""
    # Seeded device 1 starts as 'online'; verify monitoring_failed keeps it 'online'.
    before = client.get("/api/v1/devices/1").json()["data"]
    assert before["status"] == "online"

    run_resp = client.post(
        "/api/v1/monitoring/run",
        json={
            "device_ids": [1],
            "scenario_overrides": {"1": "monitoring_failed"},
        },
    )
    assert run_resp.status_code == 200
    result = run_resp.json()["data"]["results"][0]
    assert result["status"] == "monitoring_failed"

    after = client.get("/api/v1/devices/1").json()["data"]
    assert after["status"] == "online"

    alerts = client.get(
        "/api/v1/alerts",
        params={"device_id": 1, "alert_type": "monitoring_failure"},
    ).json()["data"]
    assert len(alerts) == 1
    assert alerts[0]["severity"] == "warning"
    assert alerts[0]["status"] == "new"


def test_tc12_and_tc13_high_latency_alert_and_deduplication_lifecycle(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """TC-12 & TC-13: 185ms latency triggers high_latency alert and 4 repeats keep 1 row with occurrence_count=4."""
    high_latency_probe = ProbeResult(
        status="degraded",
        probe_method="demo",
        packets_sent=4,
        packets_received=4,
        packet_loss_pct=0.0,
        latency_ms=185.0,
        min_latency_ms=180.0,
        max_latency_ms=190.0,
        jitter_ms=3.5,
        is_demo=True,
    )
    _patch_monitoring_engine(monkeypatch, high_latency_probe)

    for _ in range(4):
        resp = client.post("/api/v1/monitoring/run", json={"device_ids": [1]})
        assert resp.status_code == 200
        assert resp.json()["data"]["alerts_triggered"] == 1

    alerts_resp = client.get(
        "/api/v1/alerts",
        params={"device_id": 1, "alert_type": "high_latency"},
    )
    assert alerts_resp.status_code == 200
    alerts = alerts_resp.json()["data"]
    assert len(alerts) == 1
    alert = alerts[0]
    assert alert["status"] == "new"
    assert alert["severity"] == "warning"
    assert alert["metric_value"] == 185.0
    assert alert["threshold_value"] == 100.0
    assert alert["occurrence_count"] == 4

    # Acknowledge keeps deduplicating into the same active alert.
    ack_resp = client.patch(f"/api/v1/alerts/{alert['id']}/acknowledge")
    assert ack_resp.status_code == 200
    assert ack_resp.json()["data"]["status"] == "acknowledged"

    fifth_resp = client.post("/api/v1/monitoring/run", json={"device_ids": [1]})
    assert fifth_resp.status_code == 200
    alerts_after_ack = client.get(
        "/api/v1/alerts",
        params={"device_id": 1, "alert_type": "high_latency"},
    ).json()["data"]
    assert len(alerts_after_ack) == 1
    assert alerts_after_ack[0]["occurrence_count"] == 5

    # Resolve closes the alert; a subsequent trigger creates a fresh alert row.
    resolve_resp = client.patch(f"/api/v1/alerts/{alert['id']}/resolve")
    assert resolve_resp.status_code == 200
    assert resolve_resp.json()["data"]["status"] == "resolved"
    assert resolve_resp.json()["data"]["resolved_at"] is not None

    # Acknowledging an already-resolved alert returns 409 Conflict.
    ack_resolved = client.patch(f"/api/v1/alerts/{alert['id']}/acknowledge")
    assert ack_resolved.status_code == 409

    sixth_resp = client.post("/api/v1/monitoring/run", json={"device_ids": [1]})
    assert sixth_resp.status_code == 200
    all_high_latency = client.get(
        "/api/v1/alerts",
        params={"device_id": 1, "alert_type": "high_latency"},
    ).json()["data"]
    assert len(all_high_latency) == 2


def test_non_demo_monitoring_enforces_scope_guard_and_audits(client: TestClient) -> None:
    """In non-demo mode, unallowlisted private target 192.168.50.1 is blocked with 403 and audited."""
    dev_resp = client.post(
        "/api/v1/devices",
        json={
            "name": "Unallowlisted Lab Host",
            "ip_address": "192.168.50.1",
            "is_monitored": True,
            "is_demo": False,
        },
    )
    assert dev_resp.status_code == 201
    device_id = dev_resp.json()["data"]["id"]

    settings_resp = client.put("/api/v1/settings", json={"demo_mode": False})
    assert settings_resp.status_code == 200

    blocked = client.post(
        "/api/v1/monitoring/run",
        json={"device_ids": [device_id], "probe_method": "icmp"},
    )
    assert blocked.status_code == 403
    assert blocked.json()["error"]["code"] == "TARGET_NOT_IN_ALLOWLIST"

    audit_resp = client.get(
        "/api/v1/audit-logs",
        params={"action": "monitoring.run", "outcome": "rejected"},
    )
    assert audit_resp.status_code == 200
    entries = audit_resp.json()["data"]
    assert any(entry["details"].get("ip_address") == "192.168.50.1" for entry in entries)


def test_monitoring_jobs_summary_results_csv_and_metrics_endpoints(
    client: TestClient,
) -> None:
    """Exercise jobs CRUD, summary, results filtering, CSV export, and overview/device metrics."""
    # Initially 0 samples -> metrics availability_pct must be None (not 0 or 100).
    empty_overview = client.get("/api/v1/metrics/overview").json()["data"]
    assert empty_overview["availability_pct"] is None
    assert empty_overview["observable_samples"] == 0

    empty_device_metrics = client.get("/api/v1/metrics/devices/1").json()["data"]
    assert empty_device_metrics["availability_pct"] is None
    assert empty_device_metrics["total_samples"] == 0

    assert client.get("/api/v1/metrics/devices/999999").status_code == 404

    # Jobs CRUD (seeded job 1 already exists).
    list_jobs = client.get("/api/v1/monitoring/jobs")
    assert list_jobs.status_code == 200
    assert list_jobs.json()["meta"]["total"] >= 1

    create_job = client.post(
        "/api/v1/monitoring/jobs",
        json={
            "name": "QA Custom Demo Job",
            "device_id": 1,
            "target": "192.0.2.1",
            "probe_method": "demo",
            "interval_seconds": 30,
            "is_demo": True,
        },
    )
    assert create_job.status_code == 201
    job_id = create_job.json()["data"]["id"]
    assert create_job.headers["Location"] == f"/api/v1/monitoring/jobs/{job_id}"

    patch_job = client.patch(
        f"/api/v1/monitoring/jobs/{job_id}",
        json={"interval_seconds": 45, "is_active": False},
    )
    assert patch_job.status_code == 200
    assert patch_job.json()["data"]["interval_seconds"] == 45
    assert patch_job.json()["data"]["is_active"] is False

    # Run job + formula-injection-named device to test results, metrics, and CSV neutralization.
    formula_dev = _create_demo_device(client, name="=CMD('calc')", ip="192.0.2.88")
    assert client.post(
        "/api/v1/monitoring/run",
        json={"device_ids": [1], "job_id": job_id},
    ).status_code == 200
    assert client.post(
        "/api/v1/monitoring/run",
        json={"device_ids": [1], "scenario_overrides": {"1": "offline"}},
    ).status_code == 200
    assert client.post(
        "/api/v1/monitoring/run",
        json={"device_ids": [1], "scenario_overrides": {"1": "monitoring_failed"}},
    ).status_code == 200
    assert client.post(
        "/api/v1/monitoring/run",
        json={"device_ids": [formula_dev["id"]]},
    ).status_code == 200

    summary = client.get("/api/v1/monitoring/summary").json()["data"]
    assert summary["total_devices"] >= 7
    assert summary["network_availability_pct"] is not None
    assert summary["active_alerts_count"] >= 2

    # Device 1 had 1 online, 1 offline, 1 monitoring_failed -> 50.0% availability.
    dev1_metrics = client.get("/api/v1/metrics/devices/1").json()["data"]
    assert dev1_metrics["total_samples"] == 3
    assert dev1_metrics["observable_samples"] == 2
    assert dev1_metrics["monitoring_failed_samples"] == 1
    assert dev1_metrics["availability_pct"] == 50.0
    assert len(dev1_metrics["series"]) == 3

    overview = client.get("/api/v1/metrics/overview").json()["data"]
    assert overview["total_samples"] == 4
    assert overview["observable_samples"] == 3
    assert overview["monitoring_failed_samples"] == 1
    assert len(overview["series"]) >= 1

    # Results filtering.
    failed_results = client.get(
        "/api/v1/monitoring/results",
        params={"device_id": 1, "status": "monitoring_failed"},
    ).json()
    assert failed_results["meta"]["total"] == 1

    # CSV export is valid and neutralizes formula prefixes.
    csv_resp = client.get("/api/v1/monitoring/results/export.csv")
    assert csv_resp.status_code == 200
    assert csv_resp.headers["content-type"].startswith("text/csv")
    assert "netguard-monitoring-results.csv" in csv_resp.headers["content-disposition"]
    rows = list(csv.DictReader(io.StringIO(csv_resp.text)))
    assert len(rows) == 4
    formula_rows = [row for row in rows if row["device_ip"] == "192.0.2.88"]
    assert len(formula_rows) == 1
    assert formula_rows[0]["device_name"] == "'=CMD('calc')"

    # Delete job cleanly.
    assert client.delete(f"/api/v1/monitoring/jobs/{job_id}").status_code == 204


def test_monitoring_scheduler_start_tick_error_isolation_and_stop() -> None:
    """MonitoringScheduler runs cycles, isolates exceptions, and stops cleanly."""

    async def _run() -> None:
        calls = 0

        async def _cycle() -> None:
            nonlocal calls
            calls += 1
            if calls == 1:
                raise RuntimeError("transient cycle boom")

        scheduler = MonitoringScheduler(
            cycle_callback=_cycle,
            default_interval_seconds=1,
            min_interval_seconds=1,
        )
        await scheduler.start()
        try:
            # Give the first loop iteration a brief moment to run and fail safely.
            await asyncio.sleep(0.05)
            status_mid = scheduler.get_status()
            assert status_mid["running"] is True
            assert status_mid["last_error"] == "transient cycle boom"

            # Manual run_once succeeds and clears last_error.
            await scheduler.run_once()
            status_recovered = scheduler.get_status()
            assert status_recovered["cycles_completed"] >= 1
            assert status_recovered["last_error"] is None
        finally:
            await scheduler.stop(timeout_seconds=0.5)

        status_stopped = scheduler.get_status()
        assert status_stopped["running"] is False

    asyncio.run(_run())
