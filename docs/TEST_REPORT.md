# NetGuard — Phases 1–4 Test Execution Report

> **Execution Date:** 2026-12-09  
> **Phase Scope:** Phases 1–4 (Backend Core, DB Models, `ScopeGuard`, Monitoring Engine & Scheduler, Pluggable Assessment Engines, Risk Rules, Alerts, Reports, and React + TypeScript Dashboard)  
> **Backend Pytest Result:** **34 passed, 0 failed** (1 Starlette `httpx` deprecation warning) in `8.52s`  
> **Frontend Typecheck / Build / Vitest:** `tsc --noEmit` (0 errors) · `vite build` (`773ms`) · `vitest run` (**4 test files passed, 5 tests passed** in `4.58s`)  
> **Master Test Plan Coverage:** `18 / 20` (`TC-01`–`TC-18`) **Passed** · `2 / 20` (`TC-19`, `TC-20`) **Pending** (Phase 5–6 Live Browser E2E & Clean Install Check)

---

## 1. Backend Verification (`pytest -v`)

```text
C:\Users\thelo\.gemini\antigravity\scratch\NetGuard\backend\.venv\Scripts\pytest.exe -v C:\Users\thelo\.gemini\antigravity\scratch\NetGuard\backend\tests
```

```text
============================= test session starts =============================
platform win32 -- Python 3.12.5, pytest-9.2.0, pluggy-1.7.0 -- C:\Users\thelo\.gemini\antigravity\scratch\NetGuard\backend\.venv\Scripts\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\thelo
plugins: anyio-4.16.0
collecting ... collected 34 items

..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_alerts_and_reports.py::test_unexpected_service_alert_deduplication_and_lifecycle PASSED [  2%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_alerts_and_reports.py::test_tc18_report_summary_all_8_sections_and_csv_exports PASSED [  5%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_assessments_and_findings.py::test_authorized_demo_discovery_and_selective_import_devices PASSED [  8%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_assessments_and_findings.py::test_out_of_scope_targets_blocked_on_discovery_and_port_scan_with_audit PASSED [ 11%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_assessments_and_findings.py::test_tc14_assessment_timeout_returns_504_persists_timed_out_and_audit PASSED [ 14%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_assessments_and_findings.py::test_tc15_finding_classification_rules_and_triage_update PASSED [ 17%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_assessments_and_findings.py::test_assessment_rate_limiter_enforces_429_and_audits PASSED [ 20%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_assessments_and_findings.py::test_nmap_xml_parser_and_local_tcp_fallback_scanner PASSED [ 23%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_devices.py::test_tc01_device_crud_search_filter_pagination_and_audit PASSED [ 26%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_devices.py::test_tc02_invalid_ip_address_rejected_with_422 PASSED [ 29%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_devices.py::test_tc03_duplicate_ip_address_rejected_with_409 PASSED [ 32%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_devices.py::test_nonexistent_device_returns_404 PASSED [ 35%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_health.py::test_health_endpoint_returns_ok_and_runtime_capabilities PASSED [ 38%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_health.py::test_openapi_schema_exposes_phase1_routes PASSED [ 41%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_monitoring_api.py::test_tc07_online_device_monitoring_records_result_and_updates_device PASSED [ 44%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_monitoring_api.py::test_tc08_offline_device_monitoring_updates_status_and_triggers_alert PASSED [ 47%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_monitoring_api.py::test_tc09_monitoring_failure_does_not_mark_device_offline PASSED [ 50%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_monitoring_api.py::test_tc12_and_tc13_high_latency_alert_and_deduplication_lifecycle PASSED [ 52%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_monitoring_api.py::test_non_demo_monitoring_enforces_scope_guard_and_audits PASSED [ 55%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_monitoring_api.py::test_monitoring_jobs_summary_results_csv_and_metrics_endpoints PASSED [ 58%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_monitoring_api.py::test_monitoring_scheduler_start_tick_error_isolation_and_stop PASSED [ 61%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_monitoring_probes.py::test_windows_and_posix_ping_output_parsers PASSED [ 64%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_monitoring_probes.py::test_tc10_packet_loss_and_latency_stats_calculations PASSED [ 67%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_monitoring_probes.py::test_tc11_availability_excludes_monitoring_failed_and_unknown PASSED [ 70%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_monitoring_probes.py::test_local_loopback_tcp_probe_open_and_closed_ports PASSED [ 73%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_monitoring_probes.py::test_icmp_probe_handles_missing_binary_as_monitoring_failed PASSED [ 76%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_monitoring_probes.py::test_demo_probe_scenarios_and_monitoring_engine_scope_guard PASSED [ 79%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_persistence.py::test_tc16_sqlite_persistence_survives_engine_dispose_and_reopen PASSED [ 82%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_scope_guard.py::test_tc04_public_and_unallowlisted_private_targets_rejected_with_403_and_audited PASSED [ 85%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_scope_guard.py::test_tc05_invalid_cidr_rejected_with_422_and_audited PASSED [ 88%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_scope_guard.py::test_tc06_oversized_cidr_rejected_with_422 PASSED [ 91%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_scope_guard.py::test_valid_rfc1918_and_rfc5737_scopes_and_authorize_target_mode_match PASSED [ 94%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_settings_and_audit.py::test_tc17_api_validation_returns_422_with_standard_error_envelope PASSED [ 97%]
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\tests\test_settings_and_audit.py::test_settings_get_put_and_audit_log_filtering PASSED [100%]

============================== warnings summary ===============================
..\..\..\..\.gemini\antigravity\scratch\NetGuard\backend\.venv\Lib\site-packages\fastapi\testclient.py:1
  C:\Users\thelo\.gemini\antigravity\scratch\NetGuard\backend\.venv\Lib\site-packages\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
======================== 34 passed, 1 warning in 8.52s ========================
```

---

## 2. Frontend Verification (`tsc --noEmit`, `npm run build`, `vitest run`)

```text
> frontend@0.0.0 build
> tsc -b && vite build

vite v8.4.2 building client environment for production...
transforming...
✓ 2613 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                   0.55 kB │ gzip:   0.38 kB
dist/assets/index-Co9cTmQd.css   39.43 kB │ gzip:   7.55 kB
dist/assets/index-TxYuRptr.js   790.72 kB │ gzip: 213.68 kB
✓ built in 773ms

 RUN  v5.1.2 C:/Users/thelo/.gemini/antigravity/scratch/NetGuard/frontend

 ✓ src/__tests__/overview.test.tsx (2 tests) 250ms
 ✓ src/__tests__/reports.test.tsx (1 test) 268ms
 ✓ src/__tests__/alerts.test.tsx (1 test) 309ms
   ✓ AlertsPage (1)
     ✓ renders occurrence_count badge and performs acknowledge and resolve actions 305ms
 ✓ src/__tests__/devices.test.tsx (1 test) 1446ms
   ✓ DevicesPage (1)
     ✓ validates modal fields and supports creating, editing, and deleting a device 1443ms

 Test Files  4 passed (4)
      Tests  5 passed (5)
   Start at  14:45:19
   Duration  4.58s (environment 38%, import 33%, tests 16%, setup 10%, transform 2%)
```

---

## 3. Master Test Plan Summary (`TC-01` – `TC-20`)

| Test ID Range | Coverage | Status |
| :--- | :--- | :--- |
| **TC-01 – TC-06** | Device CRUD/Search/Validation/Conflict & `ScopeGuard` allowlist enforcement | **Passed** |
| **TC-07 – TC-13** | Monitoring run states (`online`/`offline`/`monitoring_failed`), Latency/Packet Loss/Availability math, High Latency alert & Deduplication lifecycle | **Passed** |
| **TC-14 – TC-15** | Assessment `504` timeout handling & Risk classification rules (`informational`/`medium`/`high`) + finding triage | **Passed** |
| **TC-16 – TC-18** | SQLite persistence across `engine.dispose()`, `422` standard error envelope, Report 8-section summary & sanitized CSV exports | **Passed** |
| **TC-19** | Live browser responsive UI verification & screenshot capture (`screenshots/`) | **Pending** |
| **TC-20** | Clean installation check from fresh clone | **Pending** |
