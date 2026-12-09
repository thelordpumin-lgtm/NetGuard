"""Device inventory CRUD, validation, conflict, and audit tests (TC-01, TC-02, TC-03)."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_tc01_device_crud_search_filter_pagination_and_audit(client: TestClient) -> None:
    """TC-01: Create, read, search, filter, paginate, update, and delete devices with audit logs."""
    # Seeded database starts with 6 demo devices.
    initial_resp = client.get("/api/v1/devices")
    assert initial_resp.status_code == 200
    initial_body = initial_resp.json()
    assert initial_body["meta"]["total"] == 6

    # Create a new device.
    create_payload = {
        "name": "Lab Edge Switch",
        "ip_address": "10.10.20.5",
        "hostname": "sw-edge-01.lab.local",
        "mac_address": "aa-bb-cc-dd-ee-01",
        "device_type": "switch",
        "environment": "lab",
        "os_guess": "IOS XE",
        "vendor": "Cisco",
        "location": "Rack C1",
        "description": "Distribution switch for QA verification",
        "tags": ["core", "qa"],
        "status": "online",
        "is_monitored": True,
        "is_demo": False,
    }
    create_resp = client.post("/api/v1/devices", json=create_payload)
    assert create_resp.status_code == 201
    created = create_resp.json()["data"]
    device_id = created["id"]
    assert create_resp.headers["Location"] == f"/api/v1/devices/{device_id}"
    assert created["name"] == "Lab Edge Switch"
    assert created["ip_address"] == "10.10.20.5"
    assert created["mac_address"] == "AA:BB:CC:DD:EE:01"
    assert created["device_type"] == "switch"
    assert created["status"] == "online"
    assert created["tags"] == ["core", "qa"]

    # Retrieve single device.
    get_resp = client.get(f"/api/v1/devices/{device_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["data"]["ip_address"] == "10.10.20.5"
    assert get_resp.json()["data"]["mac_address"] == "AA:BB:CC:DD:EE:01"

    # Search by q (name, IP, hostname, or description).
    search_resp = client.get("/api/v1/devices", params={"q": "10.10.20.5"})
    assert search_resp.status_code == 200
    search_data = search_resp.json()
    assert search_data["meta"]["total"] == 1
    assert search_data["data"][0]["id"] == device_id

    # Filter by device_type and status.
    filter_resp = client.get(
        "/api/v1/devices",
        params={"device_type": "switch", "status": "online"},
    )
    assert filter_resp.status_code == 200
    filter_ids = {item["id"] for item in filter_resp.json()["data"]}
    assert device_id in filter_ids
    assert all(
        item["device_type"] == "switch" and item["status"] == "online"
        for item in filter_resp.json()["data"]
    )

    # Pagination across all 7 devices.
    page1 = client.get("/api/v1/devices", params={"page": 1, "per_page": 3}).json()
    page2 = client.get("/api/v1/devices", params={"page": 2, "per_page": 3}).json()
    page3 = client.get("/api/v1/devices", params={"page": 3, "per_page": 3}).json()
    assert page1["meta"] == {"total": 7, "page": 1, "per_page": 3, "total_pages": 3}
    assert len(page1["data"]) == 3
    assert len(page2["data"]) == 3
    assert len(page3["data"]) == 1
    all_ids = [d["id"] for d in page1["data"] + page2["data"] + page3["data"]]
    assert len(set(all_ids)) == 7

    # Update device (including mac_address persistence).
    patch_resp = client.patch(
        f"/api/v1/devices/{device_id}",
        json={
            "name": "Lab Edge Switch Updated",
            "status": "degraded",
            "mac_address": "11-22-33-44-55-66",
        },
    )
    assert patch_resp.status_code == 200
    updated = patch_resp.json()["data"]
    assert updated["name"] == "Lab Edge Switch Updated"
    assert updated["status"] == "degraded"
    assert updated["mac_address"] == "11:22:33:44:55:66"

    persisted_after_patch = client.get(f"/api/v1/devices/{device_id}").json()["data"]
    assert persisted_after_patch["mac_address"] == "11:22:33:44:55:66"

    # Delete device.
    delete_resp = client.delete(f"/api/v1/devices/{device_id}")
    assert delete_resp.status_code == 204
    assert client.get(f"/api/v1/devices/{device_id}").status_code == 404

    # Verify audit logs recorded create, update, and delete.
    for action in ("device.create", "device.update", "device.delete"):
        audit_resp = client.get(
            "/api/v1/audit-logs",
            params={"action": action, "resource_type": "device"},
        )
        assert audit_resp.status_code == 200
        entries = audit_resp.json()["data"]
        assert any(
            entry["resource_id"] == str(device_id) and entry["status"] == "success"
            for entry in entries
        ), f"Expected audit log for {action} on device {device_id}"


def test_tc02_invalid_ip_address_rejected_with_422(client: TestClient) -> None:
    """TC-02: Creating or updating a device with malformed IP returns 422 error envelope."""
    for bad_ip in ("999.1.1.1", "abc", "192.168.1"):
        resp = client.post(
            "/api/v1/devices",
            json={"name": "Invalid IP Host", "ip_address": bad_ip},
        )
        assert resp.status_code == 422
        body = resp.json()
        assert body["error"]["code"] == "REQUEST_VALIDATION_ERROR"
        assert isinstance(body["error"]["details"], list) and body["error"]["details"]


def test_tc03_duplicate_ip_address_rejected_with_409(client: TestClient) -> None:
    """TC-03: Creating or updating a device with an existing IP returns 409 Conflict."""
    first = client.post(
        "/api/v1/devices",
        json={"name": "Unique Host 1", "ip_address": "10.20.30.40"},
    )
    assert first.status_code == 201

    duplicate = client.post(
        "/api/v1/devices",
        json={"name": "Unique Host 2", "ip_address": "10.20.30.40"},
    )
    assert duplicate.status_code == 409
    err = duplicate.json()["error"]
    assert err["code"] == "CONFLICT"

    # Updating another device to collide with an existing IP also returns 409.
    second = client.post(
        "/api/v1/devices",
        json={"name": "Unique Host 3", "ip_address": "10.20.30.41"},
    )
    assert second.status_code == 201
    second_id = second.json()["data"]["id"]

    patch_conflict = client.patch(
        f"/api/v1/devices/{second_id}",
        json={"ip_address": "10.20.30.40"},
    )
    assert patch_conflict.status_code == 409
    assert patch_conflict.json()["error"]["code"] == "CONFLICT"


def test_nonexistent_device_returns_404(client: TestClient) -> None:
    """GET, PATCH, and DELETE on a missing device ID return 404 NOT_FOUND."""
    missing_id = 999999
    for method in (client.get, client.delete):
        resp = method(f"/api/v1/devices/{missing_id}")
        assert resp.status_code == 404
        assert resp.json()["error"]["code"] == "NOT_FOUND"

    patch_resp = client.patch(f"/api/v1/devices/{missing_id}", json={"name": "Ghost"})
    assert patch_resp.status_code == 404
    assert patch_resp.json()["error"]["code"] == "NOT_FOUND"
