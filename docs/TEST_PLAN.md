# NetGuard — Master Test Plan (`TC-01` – `TC-20`)

> **Last Synced:** Phase 1 Verification Complete  
> **Phase 1 Passed:** `TC-01, TC-02, TC-03, TC-04, TC-05, TC-06, TC-16, TC-17` (`8 / 20` TC IDs covered and passing across `13` pytest cases)  
> **Remaining Pending:** `TC-07..TC-15, TC-18..TC-20` (`12 / 20` awaiting Phases 2–5 implementation)

---

## Test Environment Baseline
- **Backend Runtime:** Python 3.12.5 (`backend\.venv\Scripts\python.exe`)
- **Test Runner:** `pytest 9.2.0` + `httpx 0.29.0` (`TestClient`)
- **Database:** Per-test isolated SQLite file in `tmp_path` (`PRAGMA foreign_keys=ON`, `PRAGMA journal_mode=WAL`)
- **Default Safety Mode:** `DEMO_MODE=true` (RFC 5737 `192.0.2.0/24`)

---

## Test Cases (`TC-01` – `TC-20`)

| Test ID | Title | Preconditions | Input / Steps | Expected Result | Actual Result | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-01** | Device CRUD, Search, Filtering, Pagination & Audit Logs | App running, isolated DB seeded | `POST /api/v1/devices` (`192.0.2.50`), `GET /api/v1/devices` (`q`, `device_type`, `status`, `page`, `per_page`), `PATCH`, `DELETE`, then check `GET /api/v1/audit-logs` | `201` with `Location`, filtered pagination works, `200` on patch, `204` on delete, and `device.create`/`device.update`/`device.delete` recorded in `audit_logs` | Passed in `test_devices.py::test_tc01_device_crud_search_filter_pagination_and_audit` | **Passed** |
| **TC-02** | Reject Invalid Device IP Address | App running | `POST /api/v1/devices` with invalid IPs (`"999.1.1.1"`, `"abc"`) | Rejected with `422 Unprocessable Entity` and standard error envelope | Passed in `test_devices.py::test_tc02_invalid_ip_address_rejected_with_422` | **Passed** |
| **TC-03** | Reject Duplicate Device IP Address | Device with `192.0.2.10` exists | `POST /api/v1/devices` and `PATCH` attempting duplicate `ip_address` | Rejected with `409 Conflict` (`code="CONFLICT"`) | Passed in `test_devices.py::test_tc03_duplicate_ip_address_rejected_with_409` | **Passed** |
| **TC-04** | ScopeGuard Blocks Public & Unallowlisted Private Targets (`403` + Audit) | `ScopeGuard` active | Attempt scope/target with public IP (`8.8.8.8`) and unallowlisted RFC 1918 (`192.168.50.1`) | Rejected with `403 Forbidden` and rejected/blocked audit entry persisted in `audit_logs` | Passed in `test_scope_guard.py::test_tc04_public_and_unallowlisted_private_targets_rejected_with_403_and_audited` | **Passed** |
| **TC-05** | ScopeGuard Rejects Invalid CIDR Syntax | `ScopeGuard` active | `POST /api/v1/settings/scopes` with malformed CIDR (`"192.168.1.0/33"`, `"not-a-cidr"`) | Rejected with `422 Unprocessable Entity` (`INVALID_TARGET_SYNTAX`) and rejection audited | Passed in `test_scope_guard.py::test_tc05_invalid_cidr_rejected_with_422_and_audited` | **Passed** |
| **TC-06** | ScopeGuard Rejects Oversized CIDR (`< /24`) | `ScopeGuard` active (`max_cidr_prefix=24`) | `POST /api/v1/settings/scopes` with `"10.0.0.0/16"` (`is_demo_scope=false`) | Rejected with `422 Unprocessable Entity` (`SCOPE_CIDR_TOO_LARGE`) | Passed in `test_scope_guard.py::test_tc06_oversized_cidr_rejected_with_422` | **Passed** |
| **TC-07** | Monitoring Job Creation & On-Demand Demo Probe | Seeded device `192.0.2.10` exists | `POST /api/v1/monitoring/jobs` (`probe_method="demo"`) then `POST /api/v1/monitoring/jobs/{id}/run` | Job created (`201`), probe executes safely, `monitoring_results` saved, device `last_seen_at` updated | Not yet executed | Pending |
| **TC-08** | Monitoring Threshold Alert Generation | Latency threshold set to `100.0 ms` | Record/simulate probe result with `latency_ms=250.0` or `status="offline"` | Automatically creates an `active` alert in `alerts` linked to the device | Not yet executed | Pending |
| **TC-09** | Metrics Overview & Device Time-Series Aggregation | Device has >= 3 `monitoring_results` records | `GET /api/v1/metrics/overview` and `GET /api/v1/metrics/devices/{id}` | Returns `200 OK` with accurate availability %, average/max latency, packet loss, and ordered series | Not yet executed | Pending |
| **TC-10** | Run Authorized Demo Assessment | `DEMO_MODE=true`, active scope `192.0.2.0/24` | `POST /api/v1/assessments` with `target_spec="192.0.2.10"`, `engine="demo"` | Assessment completes (`status="completed"`), `assessment_results` populated, `audit_logs` recorded | Not yet executed | Pending |
| **TC-11** | Unexpected Port & Security Finding Generation | Active scope `expected_services_json=["ssh","https"]` | Run assessment where host exposes unexpected port (e.g., `23/telnet`) | Creates `security_findings` row with severity, remediation text, and `status="open"` | Not yet executed | Pending |
| **TC-12** | Finding Triage Status Transition | Open finding exists | `PATCH /api/v1/findings/{id}` (`acknowledged` -> `resolved`) | Updates status and `resolved_at`, logs change to `audit_logs` | Not yet executed | Pending |
| **TC-13** | Alert Acknowledge & Resolve Workflow | Active alert exists | `POST /api/v1/alerts/{id}/acknowledge` then `POST /api/v1/alerts/{id}/resolve` | Transitions `active` -> `acknowledged` -> `resolved` with timestamps and audit trail | Not yet executed | Pending |
| **TC-14** | Safe Subprocess (`shell=False`) & Assessment Timeout | Assessment runner configured with short timeout | Trigger assessment that exceeds timeout or inspect subprocess call | Terminates cleanly with `504` (`ASSESSMENT_TIMEOUT`); verifies `shell=False` is enforced | Not yet executed | Pending |
| **TC-15** | Report Summary & Export with Honest Limitations | Completed assessments & monitoring data exist | `GET /api/v1/reports/summary` and `GET /api/v1/reports/export?format=markdown` | Returns structured summary and Markdown report with explicit "Open ports != confirmed vulnerabilities" disclaimer | Not yet executed | Pending |
| **TC-16** | Database Persistence Across Engine Dispose & Reopen | SQLite file DB initialized | Create device & update settings via API, call `engine.dispose()`, open brand-new engine + session on same file | All created devices, updated settings, seeded records, and audit logs persist intact | Passed in `test_persistence.py::test_tc16_sqlite_persistence_survives_engine_dispose_and_reopen` | **Passed** |
| **TC-17** | API Validation & Standard Error Envelope (`422`) | App running | Send negative monitoring interval, out-of-range thresholds, and invalid device enum values | Returns `422` matching `{"error": {"code", "message", "details"}}` without traceback leaks | Passed in `test_settings_and_audit.py::test_tc17_api_validation_returns_422_with_standard_error_envelope` | **Passed** |
| **TC-18** | Idempotent Demo Seed Verification | Fresh empty SQLite database | Call `seed_defaults(db)` twice consecutively | Creates 6 settings, `RFC 5737 Demo Lab`, and 6 demo devices once with `0` duplicates on second run | Not yet executed | Pending |
| **TC-19** | Unhandled Internal Error Without Traceback Leakage | App running | Simulate unhandled `500` server exception | Returns `500` with `code="INTERNAL_SERVER_ERROR"` and empty `details` (no Python stack trace) | Not yet executed | Pending |
| **TC-20** | Frontend Dashboard & Core Flows E2E | Backend + Frontend running | Navigate Dashboard, Devices, Scopes, Assessments, Alerts, Reports, Settings, Audit Logs | All views load without console errors, show Demo Mode banner, and respect ScopeGuard rejections | Not yet executed | Pending |
