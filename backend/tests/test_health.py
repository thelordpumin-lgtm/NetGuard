"""Health and OpenAPI contract tests for NetGuard Phase 1."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_endpoint_returns_ok_and_runtime_capabilities(client: TestClient) -> None:
    """GET /api/v1/health reports database connectivity, demo_mode, and nmap availability."""
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    body = response.json()
    assert "data" in body

    health = body["data"]
    assert health["status"] == "ok"
    assert health["database"] == "connected"
    assert health["demo_mode"] is True
    assert isinstance(health["nmap_available"], bool)
    assert health["scheduler_running"] is False
    assert isinstance(health["version"], str) and health["version"]
    assert isinstance(health["environment"], str) and health["environment"]


def test_openapi_schema_exposes_phase1_routes(client: TestClient) -> None:
    """GET /openapi.json returns 200 and includes all expected Phase 1 API paths."""
    response = client.get("/openapi.json")

    assert response.status_code == 200
    spec = response.json()
    assert spec["info"]["title"] == "NetGuard"

    paths = spec["paths"]
    expected_paths = {
        "/api/v1/health",
        "/api/v1/devices",
        "/api/v1/devices/{device_id}",
        "/api/v1/settings",
        "/api/v1/settings/scopes",
        "/api/v1/settings/scopes/{scope_id}",
        "/api/v1/audit-logs",
    }
    assert expected_paths.issubset(paths.keys())
