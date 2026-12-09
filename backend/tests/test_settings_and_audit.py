"""API validation, runtime settings, and audit log filtering tests (TC-17)."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _assert_standard_error_envelope(payload: dict) -> None:
    """Assert payload conforms to NetGuard's {'error': {'code', 'message', 'details'}} envelope."""
    assert set(payload.keys()) == {"error"}
    err = payload["error"]
    assert isinstance(err["code"], str) and err["code"]
    assert isinstance(err["message"], str) and err["message"]
    assert isinstance(err["details"], list)


def test_tc17_api_validation_returns_422_with_standard_error_envelope(
    client: TestClient,
) -> None:
    """TC-17: Negative intervals, out-of-range thresholds, and invalid enums fail with 422 envelope."""
    invalid_settings_payloads = [
        {"monitoring_interval_seconds": -10},
        {"monitoring_interval_seconds": 5},
        {"latency_threshold_ms": 0.5},
        {"latency_threshold_ms": 50000.0},
        {"packet_loss_threshold_pct": -1.0},
        {"packet_loss_threshold_pct": 105.0},
    ]
    for payload in invalid_settings_payloads:
        resp = client.put("/api/v1/settings", json=payload)
        assert resp.status_code == 422, f"Expected 422 for payload {payload}, got {resp.status_code}"
        body = resp.json()
        _assert_standard_error_envelope(body)
        assert body["error"]["code"] == "REQUEST_VALIDATION_ERROR"

    # Invalid device_type and status enums on POST and query filtering.
    bad_type_resp = client.post(
        "/api/v1/devices",
        json={
            "name": "Bad Type Device",
            "ip_address": "10.0.0.5",
            "device_type": "microwave",
        },
    )
    assert bad_type_resp.status_code == 422
    _assert_standard_error_envelope(bad_type_resp.json())

    bad_status_resp = client.post(
        "/api/v1/devices",
        json={
            "name": "Bad Status Device",
            "ip_address": "10.0.0.6",
            "status": "exploded",
        },
    )
    assert bad_status_resp.status_code == 422
    _assert_standard_error_envelope(bad_status_resp.json())

    bad_query_resp = client.get("/api/v1/devices", params={"device_type": "invalid_type"})
    assert bad_query_resp.status_code == 422
    _assert_standard_error_envelope(bad_query_resp.json())


def test_settings_get_put_and_audit_log_filtering(client: TestClient) -> None:
    """GET/PUT /api/v1/settings updates values, logs audit trail, and /audit-logs filters accurately."""
    get_resp = client.get("/api/v1/settings")
    assert get_resp.status_code == 200
    defaults = get_resp.json()["data"]
    assert defaults["monitoring_interval_seconds"] == 60
    assert defaults["demo_mode"] is True

    put_resp = client.put(
        "/api/v1/settings",
        json={
            "monitoring_interval_seconds": 120,
            "latency_threshold_ms": 150.5,
            "packet_loss_threshold_pct": 10.0,
            "report_title": "QA Phase 1 Verification Report",
        },
    )
    assert put_resp.status_code == 200
    updated = put_resp.json()["data"]
    assert updated["monitoring_interval_seconds"] == 120
    assert updated["latency_threshold_ms"] == 150.5
    assert updated["packet_loss_threshold_pct"] == 10.0
    assert updated["report_title"] == "QA Phase 1 Verification Report"

    # Generate a device event and a rejected scope event to test audit filtering across outcomes.
    dev_resp = client.post(
        "/api/v1/devices",
        json={"name": "Audit Filter Device", "ip_address": "10.30.40.50"},
    )
    assert dev_resp.status_code == 201

    bad_scope_resp = client.post(
        "/api/v1/settings/scopes",
        json={"name": "Public Block", "cidr": "1.1.1.1/32", "is_demo_scope": False},
    )
    assert bad_scope_resp.status_code == 403

    # Filter by action & resource_type.
    settings_audit = client.get(
        "/api/v1/audit-logs",
        params={"action": "settings.update", "resource_type": "setting", "outcome": "success"},
    )
    assert settings_audit.status_code == 200
    settings_entries = settings_audit.json()["data"]
    assert len(settings_entries) == 1
    assert settings_entries[0]["status"] == "success"
    assert settings_entries[0]["outcome"] == "success"
    assert settings_entries[0]["details"]["updated"]["monitoring_interval_seconds"] == 120

    # Filter by outcome=blocked vs outcome=rejected (both map to DB status='blocked').
    blocked_audit = client.get("/api/v1/audit-logs", params={"outcome": "blocked"})
    assert blocked_audit.status_code == 200
    blocked_entries = blocked_audit.json()["data"]
    assert len(blocked_entries) == 1
    assert blocked_entries[0]["action"] == "scope.create"
    assert blocked_entries[0]["resource_type"] == "authorized_scope"
    assert blocked_entries[0]["status"] == "blocked"
    assert blocked_entries[0]["outcome"] == "rejected"

    # Unsupported outcome filter raises 422 standard error envelope.
    invalid_outcome = client.get("/api/v1/audit-logs", params={"outcome": "unknown_status"})
    assert invalid_outcome.status_code == 422
    _assert_standard_error_envelope(invalid_outcome.json())
