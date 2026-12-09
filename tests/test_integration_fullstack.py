"""Full-stack integration smoke tests for a running NetGuard backend or Nginx/Vite proxy.

Usage:
  1. Via pytest (skips automatically unless NETGUARD_LIVE_URL is set):
       NETGUARD_LIVE_URL=http://127.0.0.1:5173 pytest -v tests/test_integration_fullstack.py
  2. Via CLI directly:
       python tests/test_integration_fullstack.py --base-url http://127.0.0.1:5173
       python tests/test_integration_fullstack.py --base-url http://127.0.0.1:8000
"""

from __future__ import annotations

import argparse
import os
import sys
from typing import Any

import httpx
import pytest

LIVE_URL_ENV = "NETGUARD_LIVE_URL"

pytestmark = pytest.mark.skipif(
    not os.environ.get(LIVE_URL_ENV, "").strip(),
    reason=f"{LIVE_URL_ENV} is not set; skipping live full-stack integration smoke test.",
)


def _get_live_base_url() -> str:
    return os.environ[LIVE_URL_ENV].strip().rstrip("/")


def run_fullstack_smoke_checks(base_url: str, *, timeout: float = 30.0) -> dict[str, Any]:
    """Execute end-to-end API smoke checks against a live NetGuard URL."""
    normalized_url = base_url.strip().rstrip("/")
    results: dict[str, Any] = {"base_url": normalized_url}

    with httpx.Client(base_url=normalized_url, timeout=timeout) as client:
        # 1. Health endpoint
        health_resp = client.get("/api/v1/health")
        assert health_resp.status_code == 200, (
            f"GET /api/v1/health failed ({health_resp.status_code}): {health_resp.text}"
        )
        health_data = health_resp.json()["data"]
        assert health_data["status"] == "ok", f"Unexpected health status: {health_data}"
        assert health_data["database"] == "connected", f"Database not connected: {health_data}"
        demo_mode = bool(health_data.get("demo_mode", True))
        results["health"] = {
            "status": health_data["status"],
            "demo_mode": demo_mode,
            "nmap_available": health_data.get("nmap_available"),
        }

        # 2. Device inventory endpoint
        devices_resp = client.get("/api/v1/devices", params={"page": 1, "per_page": 20})
        assert devices_resp.status_code == 200, (
            f"GET /api/v1/devices failed ({devices_resp.status_code}): {devices_resp.text}"
        )
        devices_body = devices_resp.json()
        devices = devices_body["data"]
        assert isinstance(devices, list) and len(devices) >= 1, (
            f"Expected at least 1 seeded device, got: {devices_body}"
        )
        first_device = devices[0]
        assert "id" in first_device and "ip_address" in first_device
        results["devices_count"] = len(devices)

        # 3. On-demand monitoring run
        mon_resp = client.post("/api/v1/monitoring/run", json={})
        assert mon_resp.status_code == 200, (
            f"POST /api/v1/monitoring/run failed ({mon_resp.status_code}): {mon_resp.text}"
        )
        mon_data = mon_resp.json()["data"]
        assert mon_data["checked_count"] >= 1, f"Expected >=1 checked devices: {mon_data}"
        assert isinstance(mon_data["results"], list)
        results["monitoring_checked"] = mon_data["checked_count"]

        # 4. Authorized port-scan assessment (uses RFC 5737 demo IP in demo_mode or first scoped device)
        target_ip = "192.0.2.10" if demo_mode else first_device["ip_address"]
        scan_payload = {
            "target_spec": target_ip,
            "profile": "top_ports",
            "engine": "demo" if demo_mode else "auto",
            "timeout_seconds": 30,
        }
        scan_resp = client.post("/api/v1/assessments/port-scan", json=scan_payload)
        assert scan_resp.status_code == 201, (
            f"POST /api/v1/assessments/port-scan failed ({scan_resp.status_code}): {scan_resp.text}"
        )
        scan_data = scan_resp.json()["data"]
        assert scan_data["status"] == "completed", f"Expected completed assessment: {scan_data}"
        assert scan_data["target_spec"] in (target_ip, f"{target_ip}/32"), (
            f"Unexpected target_spec in assessment: {scan_data}"
        )
        results["assessment_id"] = scan_data["id"]
        results["assessment_findings"] = scan_data["findings_count"]

        # 5. Report summary aggregation
        report_resp = client.get("/api/v1/reports/summary")
        assert report_resp.status_code == 200, (
            f"GET /api/v1/reports/summary failed ({report_resp.status_code}): {report_resp.text}"
        )
        report_data = report_resp.json()["data"]
        for required_key in (
            "title",
            "monitoring_period",
            "authorized_scopes",
            "device_inventory_summary",
            "availability_summary",
            "performance_metrics",
            "security_findings_summary",
            "active_alerts_summary",
        ):
            assert required_key in report_data, f"Missing '{required_key}' in report summary"
        results["report_total_devices"] = report_data["device_inventory_summary"]["total_devices"]

    return results


def test_fullstack_smoke_flow() -> None:
    """Pytest entrypoint verifying the full NetGuard API flow against NETGUARD_LIVE_URL."""
    summary = run_fullstack_smoke_checks(_get_live_base_url())
    assert summary["monitoring_checked"] >= 1
    assert summary["report_total_devices"] >= 1


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run NetGuard full-stack HTTP smoke checks against a live server."
    )
    parser.add_argument(
        "--base-url",
        default=os.environ.get(LIVE_URL_ENV, "http://127.0.0.1:8000"),
        help="Base URL of the NetGuard backend or frontend proxy (default: %(default)s)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=30.0,
        help="HTTP request timeout in seconds (default: %(default)s)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    try:
        summary = run_fullstack_smoke_checks(args.base_url, timeout=args.timeout)
    except Exception as exc:
        print(f"[FAIL] NetGuard full-stack smoke check failed: {exc!r}", file=sys.stderr)
        return 1

    print(
        "[PASS] NetGuard full-stack smoke checks succeeded: "
        f"url={summary['base_url']} "
        f"devices={summary['devices_count']} "
        f"monitored={summary['monitoring_checked']} "
        f"assessment_id={summary['assessment_id']} "
        f"findings={summary['assessment_findings']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
