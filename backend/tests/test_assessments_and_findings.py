"""Assessment discovery, port scan, finding classification, timeout, and rate-limit tests (TC-14, TC-15)."""

from __future__ import annotations

import asyncio

from fastapi.testclient import TestClient
import pytest

from app.assessment.engine import AssessmentEngine
from app.assessment.nmap_scanner import parse_nmap_xml
from app.assessment.tcp_scanner import run_tcp_port_scan
from app.services import assessment_service


def test_authorized_demo_discovery_and_selective_import_devices(
    client: TestClient,
) -> None:
    """Authorized discovery on 192.0.2.0/26 (<=64 hosts) annotates inventory and imports new hosts."""
    # Oversized /24 (>64 max_hosts per run) is cleanly rejected with 422 TARGET_TOO_LARGE.
    oversized = client.post(
        "/api/v1/assessments/discovery",
        json={"target_cidr": "192.0.2.0/24", "timeout_seconds": 30},
    )
    assert oversized.status_code == 422
    assert oversized.json()["error"]["code"] == "TARGET_TOO_LARGE"

    # Seeded database already has 192.0.2.1..3, .10, .20, .30. Remove .30 so discovery sees 1 new host.
    devices = client.get("/api/v1/devices", params={"per_page": 50}).json()["data"]
    ws_device = next(d for d in devices if d["ip_address"] == "192.0.2.30")
    assert client.delete(f"/api/v1/devices/{ws_device['id']}").status_code == 204

    disc_resp = client.post(
        "/api/v1/assessments/discovery",
        json={"target_cidr": "192.0.2.0/26", "timeout_seconds": 30},
    )
    assert disc_resp.status_code == 201
    assessment = disc_resp.json()["data"]
    assert disc_resp.headers["Location"] == f"/api/v1/assessments/{assessment['id']}"
    assert assessment["engine"] == "demo"
    assert assessment["status"] == "completed"
    assert assessment["is_demo"] is True

    discovered_by_ip = {h["ip_address"]: h for h in assessment["discovered_hosts"]}
    assert discovered_by_ip["192.0.2.1"]["already_in_inventory"] is True
    assert discovered_by_ip["192.0.2.30"]["already_in_inventory"] is False

    # Selectively import 192.0.2.30 (new) and 192.0.2.1 (already exists -> skipped).
    import_resp = client.post(
        f"/api/v1/assessments/{assessment['id']}/import-devices",
        json={
            "hosts": [
                {
                    "ip_address": "192.0.2.30",
                    "name": "Re-imported Demo Workstation",
                    "device_type": "workstation",
                },
                {
                    "ip_address": "192.0.2.1",
                    "name": "Duplicate Router",
                    "device_type": "router",
                },
            ]
        },
    )
    assert import_resp.status_code == 201
    import_data = import_resp.json()["data"]
    assert import_data["imported_count"] == 1
    assert import_data["skipped_count"] == 1
    assert import_data["skipped_ips"] == ["192.0.2.1"]
    assert len(import_data["devices"]) == 1
    assert import_data["devices"][0]["ip_address"] == "192.0.2.30"
    assert import_data["devices"][0]["is_demo"] is True


def test_out_of_scope_targets_blocked_on_discovery_and_port_scan_with_audit(
    client: TestClient,
) -> None:
    """Public IP 8.8.8.8 and unallowlisted private IP 192.168.50.10 return 403 and log blocked audit entries."""
    # Check both demo_mode=True and demo_mode=False so unallowlisted private IP hits TARGET_NOT_IN_ALLOWLIST too.
    assert client.post(
        "/api/v1/assessments/discovery",
        json={"target_cidr": "8.8.8.8/32"},
    ).status_code == 403
    assert client.post(
        "/api/v1/assessments/port-scan",
        json={"target_spec": "8.8.8.8"},
    ).status_code == 403

    assert client.put("/api/v1/settings", json={"demo_mode": False}).status_code == 200
    priv_disc = client.post(
        "/api/v1/assessments/discovery",
        json={"target_cidr": "192.168.50.10/32"},
    )
    assert priv_disc.status_code == 403
    assert priv_disc.json()["error"]["code"] == "TARGET_NOT_IN_ALLOWLIST"

    priv_scan = client.post(
        "/api/v1/assessments/port-scan",
        json={"target_spec": "192.168.50.10"},
    )
    assert priv_scan.status_code == 403
    assert priv_scan.json()["error"]["code"] == "TARGET_NOT_IN_ALLOWLIST"

    blocked_logs = client.get(
        "/api/v1/audit-logs",
        params={"resource_type": "assessment", "outcome": "blocked", "per_page": 20},
    ).json()["data"]
    logged_targets = {entry["details"].get("target_spec") for entry in blocked_logs}
    assert {"8.8.8.8/32", "8.8.8.8", "192.168.50.10/32", "192.168.50.10"}.issubset(
        logged_targets
    )
    assert all(entry["status"] == "blocked" for entry in blocked_logs)


def test_tc14_assessment_timeout_returns_504_persists_timed_out_and_audit(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """TC-14: Slow scanner exceeding timeout_seconds returns 504, saves status='timed_out', and logs audit."""

    async def _slow_scanner(**_kwargs: object) -> tuple[list, list, str]:
        await asyncio.sleep(2.5)
        return [], [], ""

    original_run_port_scan = assessment_service.run_port_scan

    async def _run_port_scan_with_slow_engine(db, payload, **kwargs):
        limiter = assessment_service.get_assessment_rate_limiter()
        slow_engine = AssessmentEngine(demo_runner=_slow_scanner, rate_limiter=limiter)
        kwargs["engine"] = slow_engine
        return await original_run_port_scan(db, payload, **kwargs)

    monkeypatch.setattr(assessment_service, "run_port_scan", _run_port_scan_with_slow_engine)

    resp = client.post(
        "/api/v1/assessments/port-scan",
        json={"target_spec": "192.0.2.20", "timeout_seconds": 1},
    )
    assert resp.status_code == 504
    assert resp.json()["error"]["code"] == "ASSESSMENT_TIMEOUT"

    assessments = client.get(
        "/api/v1/assessments",
        params={"status": "timed_out"},
    ).json()["data"]
    assert len(assessments) == 1
    assert assessments[0]["status"] == "timed_out"
    assert assessments[0]["target_spec"] == "192.0.2.20"

    failed_audits = client.get(
        "/api/v1/audit-logs",
        params={"action": "assessment.port_scan", "outcome": "failed"},
    ).json()["data"]
    assert len(failed_audits) == 1
    assert failed_audits[0]["status"] == "failed"
    assert failed_audits[0]["details"]["error_code"] == "ASSESSMENT_TIMEOUT"


def test_tc15_finding_classification_rules_and_triage_update(
    client: TestClient,
) -> None:
    """TC-15: Port scan on 192.0.2.20 classifies 22/ssh informational, 5432/postgresql medium, 23/telnet high, and supports PATCH triage."""
    scan_resp = client.post(
        "/api/v1/assessments/port-scan",
        json={"target_spec": "192.0.2.20", "profile": "top_ports"},
    )
    assert scan_resp.status_code == 201
    detail = scan_resp.json()["data"]
    assert detail["status"] == "completed"
    assert detail["engine"] == "demo"
    assert detail["open_ports_count"] == 3
    assert detail["findings_count"] == 3

    findings_by_port = {f["port"]: f for f in detail["findings"]}
    assert set(findings_by_port.keys()) == {22, 23, 5432}

    ssh_finding = findings_by_port[22]
    assert ssh_finding["severity"] == "informational"
    assert ssh_finding["rule_id"] == "AUTHORIZED_BASELINE_SERVICE"

    pg_finding = findings_by_port[5432]
    assert pg_finding["severity"] == "medium"
    assert pg_finding["rule_id"] == "UNEXPECTED_DATABASE_OR_REMOTE_MGMT"

    telnet_finding = findings_by_port[23]
    assert telnet_finding["severity"] == "high"
    assert telnet_finding["rule_id"] == "UNENCRYPTED_LEGACY_ADMIN"

    for finding in detail["findings"]:
        assert finding["evidence"]
        assert finding["classification_reason"]
        assert finding["remediation"]
        assert finding["risk_note"]

    # List/filter findings & PATCH triage status with audit trail.
    high_findings = client.get(
        "/api/v1/findings",
        params={"severity": "high", "assessment_id": detail["id"]},
    ).json()["data"]
    assert len(high_findings) == 1
    assert high_findings[0]["id"] == telnet_finding["id"]

    triage_resp = client.patch(
        f"/api/v1/findings/{telnet_finding['id']}",
        json={"status": "resolved", "risk_note": "Telnet disabled in lab verification."},
    )
    assert triage_resp.status_code == 200
    triaged = triage_resp.json()["data"]
    assert triaged["status"] == "resolved"
    assert triaged["resolved_at"] is not None
    assert triaged["risk_note"] == "Telnet disabled in lab verification."

    triage_audit = client.get(
        "/api/v1/audit-logs",
        params={"action": "finding.update", "resource_type": "security_finding"},
    ).json()["data"]
    assert any(entry["resource_id"] == str(telnet_finding["id"]) for entry in triage_audit)


def test_assessment_rate_limiter_enforces_429_and_audits(client: TestClient) -> None:
    """Exceeding 5 assessments within the sliding window returns 429 RATE_LIMIT_EXCEEDED."""
    for _ in range(5):
        ok = client.post(
            "/api/v1/assessments/discovery",
            json={"target_cidr": "192.0.2.0/29"},
        )
        assert ok.status_code == 201

    limited = client.post(
        "/api/v1/assessments/discovery",
        json={"target_cidr": "192.0.2.0/29"},
    )
    assert limited.status_code == 429
    assert limited.json()["error"]["code"] == "RATE_LIMIT_EXCEEDED"

    audit_resp = client.get(
        "/api/v1/audit-logs",
        params={"action": "assessment.discovery", "outcome": "blocked"},
    ).json()["data"]
    assert any(
        entry["details"].get("error_code") == "RATE_LIMIT_EXCEEDED" for entry in audit_resp
    )


def test_nmap_xml_parser_and_local_tcp_fallback_scanner() -> None:
    """Unit test Nmap XML parsing and real 127.0.0.1 ephemeral socket TCP fallback scanner."""
    sample_xml = """<?xml version="1.0"?>
    <nmaprun scanner="nmap">
      <host>
        <status state="up" reason="syn-ack"/>
        <address addr="10.0.0.15" addrtype="ipv4"/>
        <address addr="AA:BB:CC:DD:EE:FF" addrtype="mac"/>
        <hostnames><hostname name="db01.lab.local" type="PTR"/></hostnames>
        <times srtt="1450" rttvar="200" to="100000"/>
        <ports>
          <port protocol="tcp" portid="22">
            <state state="open" reason="syn-ack"/>
            <service name="ssh" product="OpenSSH" version="9.6"/>
          </port>
          <port protocol="tcp" portid="80">
            <state state="closed" reason="reset"/>
            <service name="http"/>
          </port>
        </ports>
      </host>
    </nmaprun>"""
    hosts, observations = parse_nmap_xml(sample_xml)
    assert len(hosts) == 1
    assert hosts[0].ip_address == "10.0.0.15"
    assert hosts[0].hostname == "db01.lab.local"
    assert hosts[0].mac_address == "AA:BB:CC:DD:EE:FF"
    assert hosts[0].latency_ms == 1.45

    assert len(observations) == 1
    assert observations[0].port == 22
    assert observations[0].service_name == "ssh"
    assert observations[0].service_version == "OpenSSH 9.6"

    async def _run_local_tcp_scan() -> None:
        async def _noop(_r: asyncio.StreamReader, w: asyncio.StreamWriter) -> None:
            w.close()
            await w.wait_closed()

        server = await asyncio.start_server(_noop, "127.0.0.1", 0)
        try:
            open_port = server.sockets[0].getsockname()[1]
            disc_hosts, obs_list, note = await run_tcp_port_scan(
                ["127.0.0.1"],
                profile="custom",
                ports=[open_port],
                per_port_timeout=1.0,
            )
            assert len(disc_hosts) == 1
            assert disc_hosts[0].ip_address == "127.0.0.1"
            assert len(obs_list) == 1
            assert obs_list[0].port == open_port
            assert obs_list[0].state == "open"
            assert "cannot fingerprint" in note.lower()
        finally:
            server.close()
            await server.wait_closed()

    asyncio.run(_run_local_tcp_scan())
