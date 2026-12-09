"""Mandatory Safety Scope and ScopeGuard unit/API tests (TC-04, TC-05, TC-06)."""

from __future__ import annotations

from fastapi.testclient import TestClient
import pytest

from app.core.exceptions import ScopeNotAuthorizedError, ValidationDomainError
from app.core.scope_guard import ScopeGuard


def test_tc04_public_and_unallowlisted_private_targets_rejected_with_403_and_audited(
    client: TestClient,
) -> None:
    """TC-04: Public IP 8.8.8.8 and unallowlisted private IP 192.168.50.1 are blocked (403) and audited."""
    # Public IP is blocked on scope creation regardless of demo flag and logged as rejected.
    public_resp = client.post(
        "/api/v1/settings/scopes",
        json={
            "name": "Blocked Public Target",
            "cidr": "8.8.8.8/32",
            "max_hosts": 1,
            "is_demo_scope": False,
        },
    )
    assert public_resp.status_code == 403
    assert public_resp.json()["error"]["code"] == "SCOPE_BLOCKED_RANGE"

    # Private RFC 1918 IP submitted as a demo scope is also rejected with 403 and audited.
    demo_mismatch_resp = client.post(
        "/api/v1/settings/scopes",
        json={
            "name": "Mismatched Private Demo Scope",
            "cidr": "192.168.50.1/32",
            "max_hosts": 1,
            "is_demo_scope": True,
        },
    )
    assert demo_mismatch_resp.status_code == 403
    assert demo_mismatch_resp.json()["error"]["code"] == "SCOPE_DEMO_RANGE_REQUIRED"

    # Confirm both rejections were persisted to audit_logs with status='blocked' and outcome='rejected'.
    audit_resp = client.get(
        "/api/v1/audit-logs",
        params={"action": "scope.create", "outcome": "rejected"},
    )
    assert audit_resp.status_code == 200
    entries = audit_resp.json()["data"]
    assert len(entries) >= 2
    logged_cidrs = {entry["details"].get("cidr") for entry in entries}
    assert "8.8.8.8/32" in logged_cidrs
    assert "192.168.50.1/32" in logged_cidrs
    assert all(
        entry["status"] == "blocked" and entry["outcome"] == "rejected"
        for entry in entries
    )

    # Unit check: ScopeGuard.authorize_target rejects both 8.8.8.8 and unallowlisted 192.168.50.1.
    allowlist = [
        {"id": 1, "cidr": "10.10.0.0/24", "max_hosts": 64, "is_active": True, "is_demo_scope": False},
        {"id": 2, "cidr": "192.0.2.0/24", "max_hosts": 64, "is_active": True, "is_demo_scope": True},
    ]
    with pytest.raises(ScopeNotAuthorizedError) as public_exc:
        ScopeGuard.authorize_target("8.8.8.8", allowlist, demo_mode=False)
    assert public_exc.value.status_code == 403

    with pytest.raises(ScopeNotAuthorizedError) as unallowlisted_exc:
        ScopeGuard.authorize_target("192.168.50.1", allowlist, demo_mode=False)
    assert unallowlisted_exc.value.status_code == 403
    assert unallowlisted_exc.value.code == "TARGET_NOT_IN_ALLOWLIST"


def test_tc05_invalid_cidr_rejected_with_422_and_audited(client: TestClient) -> None:
    """TC-05: Malformed CIDR specifications return 422 INVALID_TARGET_SYNTAX and log audit entry."""
    for bad_cidr in ("192.168.1.0/33", "not-a-cidr"):
        resp = client.post(
            "/api/v1/settings/scopes",
            json={
                "name": f"Invalid CIDR {bad_cidr}",
                "cidr": bad_cidr,
                "max_hosts": 10,
                "is_demo_scope": False,
            },
        )
        assert resp.status_code == 422
        assert resp.json()["error"]["code"] == "INVALID_TARGET_SYNTAX"

        with pytest.raises(ValidationDomainError) as exc_info:
            ScopeGuard.validate_scope_definition(bad_cidr, max_hosts=10, is_demo_scope=False)
        assert exc_info.value.status_code == 422

    audit_resp = client.get(
        "/api/v1/audit-logs",
        params={"action": "scope.create", "outcome": "rejected"},
    )
    assert audit_resp.status_code == 200
    logged_cidrs = {entry["details"].get("cidr") for entry in audit_resp.json()["data"]}
    assert "192.168.1.0/33" in logged_cidrs
    assert "not-a-cidr" in logged_cidrs


def test_tc06_oversized_cidr_rejected_with_422(client: TestClient) -> None:
    """TC-06: Oversized RFC 1918 CIDR such as 10.0.0.0/16 is rejected with 422 SCOPE_CIDR_TOO_LARGE."""
    resp = client.post(
        "/api/v1/settings/scopes",
        json={
            "name": "Oversized Lab Network",
            "cidr": "10.0.0.0/16",
            "max_hosts": 64,
            "is_demo_scope": False,
        },
    )
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "SCOPE_CIDR_TOO_LARGE"

    with pytest.raises(ValidationDomainError) as exc_info:
        ScopeGuard.validate_scope_definition("10.0.0.0/16", max_hosts=64, is_demo_scope=False)
    assert exc_info.value.status_code == 422
    assert exc_info.value.code == "SCOPE_CIDR_TOO_LARGE"


def test_valid_rfc1918_and_rfc5737_scopes_and_authorize_target_mode_match(
    client: TestClient,
) -> None:
    """Valid RFC 1918 and RFC 5737 scopes succeed via API and enforce mode matching in ScopeGuard."""
    # Create valid RFC 1918 scope (is_demo_scope=False).
    rfc1918_resp = client.post(
        "/api/v1/settings/scopes",
        json={
            "name": "Internal Lab VLAN 50",
            "cidr": "192.168.50.0/24",
            "description": "Authorized home lab segment",
            "owner": "qa-verifier",
            "max_hosts": 32,
            "expected_services": ["SSH", "HTTPS"],
            "is_active": True,
            "is_demo_scope": False,
        },
    )
    assert rfc1918_resp.status_code == 201
    rfc1918_scope = rfc1918_resp.json()["data"]
    assert rfc1918_scope["cidr"] == "192.168.50.0/24"
    assert rfc1918_scope["expected_services"] == ["ssh", "https"]
    assert rfc1918_scope["is_demo_scope"] is False

    # Create valid secondary RFC 5737 TEST-NET-2 scope (is_demo_scope=True).
    rfc5737_resp = client.post(
        "/api/v1/settings/scopes",
        json={
            "name": "RFC 5737 TEST-NET-2",
            "cidr": "198.51.100.0/24",
            "max_hosts": 16,
            "is_active": True,
            "is_demo_scope": True,
        },
    )
    assert rfc5737_resp.status_code == 201
    rfc5737_scope = rfc5737_resp.json()["data"]
    assert rfc5737_scope["is_demo_scope"] is True

    scopes = [rfc1918_scope, rfc5737_scope]

    # Mode match succeeds: demo_mode=True authorizes RFC 5737 target; demo_mode=False authorizes RFC 1918.
    norm_demo, matched_demo, demo_hosts = ScopeGuard.authorize_target(
        "198.51.100.10", scopes, demo_mode=True
    )
    assert norm_demo == "198.51.100.10/32"
    assert matched_demo["id"] == rfc5737_scope["id"]
    assert demo_hosts == ["198.51.100.10"]

    norm_priv, matched_priv, priv_hosts = ScopeGuard.authorize_target(
        "192.168.50.0/29", scopes, demo_mode=False
    )
    assert norm_priv == "192.168.50.0/29"
    assert matched_priv["id"] == rfc1918_scope["id"]
    assert len(priv_hosts) == 6

    # Mode mismatch is blocked even if CIDR exists in scopes list.
    with pytest.raises(ScopeNotAuthorizedError):
        ScopeGuard.authorize_target("192.168.50.10", scopes, demo_mode=True)
    with pytest.raises(ScopeNotAuthorizedError):
        ScopeGuard.authorize_target("198.51.100.10", scopes, demo_mode=False)

    # Inactive scope is not matched.
    inactive_resp = client.patch(
        f"/api/v1/settings/scopes/{rfc1918_scope['id']}",
        json={"is_active": False},
    )
    assert inactive_resp.status_code == 200
    updated_scopes = [inactive_resp.json()["data"], rfc5737_scope]
    with pytest.raises(ScopeNotAuthorizedError) as inactive_exc:
        ScopeGuard.authorize_target("192.168.50.10", updated_scopes, demo_mode=False)
    assert inactive_exc.value.code == "TARGET_NOT_IN_ALLOWLIST"
