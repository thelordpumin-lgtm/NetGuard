# NetGuard — Phase 1 Test Execution Report

> **Execution Date:** 2026-12-09  
> **Phase Scope:** Phase 1 (Backend Core, 10-Table Relational Schema, `ScopeGuard`, Device/Settings/Scopes/Audit/Health APIs)  
> **Overall Pytest Result:** **13 passed, 0 failed** (1 Starlette `httpx` deprecation warning) in `2.47s`  
> **Test Plan Coverage:** `8 / 20` Test Cases (`TC-01`–`TC-06`, `TC-16`, `TC-17`) **Passed** · `12 / 20` (`TC-07`–`TC-15`, `TC-18`–`TC-20`) **Pending** (Phases 2–5)

---

## 1. Command & Verbatim Output

```text
C:\Users\thelo\.gemini\antigravity\scratch\NetGuard\backend\.venv\Scripts\pytest.exe -v C:\Users\thelo\.gemini\antigravity\scratch\NetGuard\backend\tests
```

```text
============================= test session starts =============================
platform win32 -- Python 3.12.5, pytest-9.2.0, pluggy-1.7.0 -- C:\Users\thelo\.gemini\antigravity\scratch\NetGuard\backend\.venv\Scripts\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\thelo
plugins: anyio-4.16.0
collecting ... collected 13 items

..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_devices.py::test_tc01_device_crud_search_filter_pagination_and_audit PASSED [  7%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_devices.py::test_tc02_invalid_ip_address_rejected_with_422 PASSED [ 15%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_devices.py::test_tc03_duplicate_ip_address_rejected_with_409 PASSED [ 23%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_devices.py::test_nonexistent_device_returns_404 PASSED [ 30%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_health.py::test_health_endpoint_returns_ok_and_runtime_capabilities PASSED [ 38%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_health.py::test_openapi_schema_exposes_phase1_routes PASSED [ 46%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_persistence.py::test_tc16_sqlite_persistence_survives_engine_dispose_and_reopen PASSED [ 53%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_scope_guard.py::test_tc04_public_and_unallowlisted_private_targets_rejected_with_403_and_audited PASSED [ 61%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_scope_guard.py::test_tc05_invalid_cidr_rejected_with_422_and_audited PASSED [ 69%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_scope_guard.py::test_tc06_oversized_cidr_rejected_with_422 PASSED [ 76%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_scope_guard.py::test_valid_rfc1918_and_rfc5737_scopes_and_authorize_target_mode_match PASSED [ 84%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_settings_and_audit.py::test_tc17_api_validation_returns_422_with_standard_error_envelope PASSED [ 92%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_settings_and_audit.py::test_settings_get_put_and_audit_log_filtering PASSED [100%]

============================== warnings summary ===============================
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\.venv\Lib\site-packages\fastapi\testclient.py:1
  C:\Users\thelo\.gemini\antigravity\scratch\NetGuard\backend\.venv\Lib\site-packages\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
======================== 13 passed, 1 warning in 2.47s ========================
```

---

## 2. Results by Master Test Plan ID (`TC-01` – `TC-20`)

| Test ID | Summary | Test File / Function | Actual Result | Status |
| :--- | :--- | :--- | :--- | :--- |
| **TC-01** | Device CRUD, search, filter, pagination & audit | `backend/tests/test_devices.py::test_tc01_device_crud_search_filter_pagination_and_audit` | Passed (CRUD, search `q`, filters, pagination, and `device.create`/`device.update`/`device.delete` audit entries verified) | **Passed** |
| **TC-02** | Reject invalid device IP address (`422`) | `backend/tests/test_devices.py::test_tc02_invalid_ip_address_rejected_with_422` | Passed (malformed IPs rejected with `422`) | **Passed** |
| **TC-03** | Reject duplicate device IP (`409`) | `backend/tests/test_devices.py::test_tc03_duplicate_ip_address_rejected_with_409` | Passed (duplicate IP on create/patch rejected with `409 Conflict`) | **Passed** |
| **TC-04** | ScopeGuard blocks public & unallowlisted private targets (`403` + audit) | `backend/tests/test_scope_guard.py::test_tc04_public_and_unallowlisted_private_targets_rejected_with_403_and_audited` | Passed (`8.8.8.8` & unallowlisted `192.168.50.1` blocked with `403` and persisted in `audit_logs`) | **Passed** |
| **TC-05** | ScopeGuard rejects invalid CIDR (`422` + audit) | `backend/tests/test_scope_guard.py::test_tc05_invalid_cidr_rejected_with_422_and_audited` | Passed (invalid CIDR rejected with `422` and audited) | **Passed** |
| **TC-06** | ScopeGuard rejects oversized CIDR `< /24` (`422`) | `backend/tests/test_scope_guard.py::test_tc06_oversized_cidr_rejected_with_422` | Passed (`10.0.0.0/16` rejected with `422`) | **Passed** |
| **TC-07 – TC-15** | Monitoring, Metrics, Assessments, Findings, Alerts, Subprocess Timeout & Reports | — | Not yet executed (Phase 2–3 features not yet implemented) | **Pending** |
| **TC-16** | SQLite persistence across `engine.dispose()` & reopen | `backend/tests/test_persistence.py::test_tc16_sqlite_persistence_survives_engine_dispose_and_reopen` | Passed (devices, updated settings, seeded records, and audit logs persisted across DB reopen) | **Passed** |
| **TC-17** | API validation `422` standard error envelope | `backend/tests/test_settings_and_audit.py::test_tc17_api_validation_returns_422_with_standard_error_envelope` | Passed (`{"error": {"code", "message", "details"}}` verified on invalid settings/device enums) | **Passed** |
| **TC-18 – TC-20** | Dedicated idempotent seed test, `500` no-traceback test & Frontend E2E | — | Not yet executed (Phase 4–5 features/tests pending) | **Pending** |

### Additional Verified Tests (Beyond TC-01..TC-20)
- `test_devices.py::test_nonexistent_device_returns_404` — **Passed**
- `test_health.py::test_health_endpoint_returns_ok_and_runtime_capabilities` — **Passed**
- `test_health.py::test_openapi_schema_exposes_phase1_routes` — **Passed**
- `test_scope_guard.py::test_valid_rfc1918_and_rfc5737_scopes_and_authorize_target_mode_match` — **Passed**
- `test_settings_and_audit.py::test_settings_get_put_and_audit_log_filtering` — **Passed**
