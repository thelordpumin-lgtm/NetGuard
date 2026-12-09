"""Alert deduplication/lifecycle and FR-10 report summary & CSV export tests (TC-18)."""

from __future__ import annotations

import csv
import io

from fastapi.testclient import TestClient


def test_unexpected_service_alert_deduplication_and_lifecycle(client: TestClient) -> None:
    """Repeated port scans deduplicate unexpected_service alerts and support acknowledge/resolve."""
    for _ in range(2):
        resp = client.post(
            "/api/v1/assessments/port-scan",
            json={"target_spec": "192.0.2.20", "profile": "top_ports"},
        )
        assert resp.status_code == 201

    alerts_resp = client.get(
        "/api/v1/alerts",
        params={"alert_type": "unexpected_service"},
    )
    assert alerts_resp.status_code == 200
    alerts = alerts_resp.json()["data"]
    # 192.0.2.20 has unexpected 23/telnet (high) and 5432/postgresql (medium), deduplicated across 2 scans.
    assert len(alerts) == 2
    assert all(alert["occurrence_count"] == 2 for alert in alerts)

    target_alert = next(a for a in alerts if a["severity"] == "high")
    ack_resp = client.patch(f"/api/v1/alerts/{target_alert['id']}/acknowledge")
    assert ack_resp.status_code == 200
    assert ack_resp.json()["data"]["status"] == "acknowledged"

    resolve_resp = client.patch(f"/api/v1/alerts/{target_alert['id']}/resolve")
    assert resolve_resp.status_code == 200
    assert resolve_resp.json()["data"]["status"] == "resolved"

    audit_actions = {
        entry["action"]
        for entry in client.get("/api/v1/audit-logs", params={"resource_type": "alert"}).json()[
            "data"
        ]
    }
    assert {"alert.acknowledge", "alert.resolve"}.issubset(audit_actions)


def test_tc18_report_summary_all_8_sections_and_csv_exports(client: TestClient) -> None:
    """TC-18: /reports/summary returns all 8 sections and /reports/export/csv exports all 4 sanitized CSVs."""
    # Seed activity: monitoring run + port scan + formula-prefixed device name for CSV hygiene check.
    assert client.post(
        "/api/v1/devices",
        json={"name": "+FormulaDevice", "ip_address": "192.0.2.99", "is_demo": True},
    ).status_code == 201
    assert client.post("/api/v1/monitoring/run", json={"device_ids": [1]}).status_code == 200
    assert client.post(
        "/api/v1/assessments/port-scan",
        json={"target_spec": "192.0.2.20", "profile": "top_ports"},
    ).status_code == 201

    summary_resp = client.get(
        "/api/v1/reports/summary",
        params={
            "start_time": "2020-01-01T00:00:00Z",
            "end_time": "2099-01-01T00:00:00Z",
        },
    )
    assert summary_resp.status_code == 200
    report = summary_resp.json()["data"]

    expected_keys = {
        "title",
        "generated_at",
        "demo_mode",
        "monitoring_period",
        "authorized_scopes",
        "device_inventory_summary",
        "availability_summary",
        "performance_metrics",
        "security_findings_summary",
        "findings",
        "active_alerts_summary",
        "recommended_improvements",
        "limitations",
    }
    assert expected_keys.issubset(report.keys())
    assert isinstance(report["recommended_improvements"], list) and report["recommended_improvements"]
    assert all(isinstance(item, str) for item in report["recommended_improvements"])
    assert isinstance(report["limitations"], list) and len(report["limitations"]) >= 3
    assert report["security_findings_summary"]["total_findings"] == 3
    assert report["availability_summary"]["availability_pct"] == 100.0

    for report_type in ("summary", "monitoring", "devices", "findings"):
        csv_resp = client.get(
            "/api/v1/reports/export/csv",
            params={"report_type": report_type},
        )
        assert csv_resp.status_code == 200
        assert csv_resp.headers["content-type"].startswith("text/csv")
        assert f"netguard-report-{report_type}.csv" in csv_resp.headers["content-disposition"]

        rows = list(csv.reader(io.StringIO(csv_resp.text)))
        assert len(rows) >= 2
        if report_type == "devices":
            names = [row[1] for row in rows[1:]]
            assert "'+FormulaDevice" in names
