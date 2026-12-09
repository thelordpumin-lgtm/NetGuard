# NetGuard — Phases 1–6 & UI Redesign Test Execution Report

> **Execution Date:** 2026-12-09  
> **Phase Scope:** Phases 1–6 Complete Verification + Obsidian-Grid / Acid-Lime UI Redesign & UX Bug Fixes  
> **Backend Pytest Result:** **34 passed, 1 skipped** (`tests/test_integration_fullstack.py` skips cleanly without `NETGUARD_LIVE_URL`)  
> **Clean-Room `TC-20` Pytest Result:** **34 passed, 0 failed** in `10.04s` (fresh `$env:TEMP\netguard-clean-venv`)  
> **Live Proxy Smoke (`http://127.0.0.1:5173`):** `[PASS] NetGuard full-stack smoke checks succeeded: url=http://127.0.0.1:5173 devices=6 monitored=6 assessment_id=3 findings=4` (`GET /` returned `200`)  
> **Frontend Typecheck / Build / Vitest:** `tsc --noEmit` (0 errors) · `vite build` (`1.07s`, zero chunk-size warnings) · `vitest run` (**6 test files passed, 11 tests passed** in `7.60s`)  
> **Master Test Plan Score:** **`19 / 20` Passed** (`TC-01`–`TC-18`, `TC-20`) · **`TC-19` Partial** (Automated responsive, UI-state, topology hero, drawer, flicker-fix & debounce Vitest suites passed; live Chrome screenshots in `screenshots/` pending `DevToolsActivePort`)  
> **Host Tooling Note:** Local Docker image build (`docker compose`) and live `nmap` binary execution remain pending Administrator UAC installation on Windows.

---

## 1. Backend Verification (`pytest -v backend\tests tests\test_integration_fullstack.py`)

```text
.\backend\.venv\Scripts\pytest.exe -v backend\tests tests\test_integration_fullstack.py
```

```text
============================= test session starts =============================
platform win32 -- Python 3.12.5, pytest-9.2.0, pluggy-1.7.0 -- C:\Users\thelo\.gemini\antigravity\scratch\NetGuard\backend\.venv\Scripts\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\thelo\.gemini\antigravity\scratch\NetGuard
plugins: anyio-4.16.0
collecting ... collected 35 items

backend/tests/test_alerts_and_reports.py::test_unexpected_service_alert_deduplication_and_lifecycle PASSED [  2%]
backend/tests/test_alerts_and_reports.py::test_tc18_report_summary_all_8_sections_and_csv_exports PASSED [  5%]
backend/tests/test_assessments_and_findings.py::test_authorized_demo_discovery_and_selective_import_devices PASSED [  8%]
backend/tests/test_assessments_and_findings.py::test_out_of_scope_targets_blocked_on_discovery_and_port_scan_with_audit PASSED [ 11%]
backend/tests/test_assessments_and_findings.py::test_tc14_assessment_timeout_returns_504_persists_timed_out_and_audit PASSED [ 14%]
backend/tests/test_assessments_and_findings.py::test_tc15_finding_classification_rules_and_triage_update PASSED [ 17%]
backend/tests/test_assessments_and_findings.py::test_assessment_rate_limiter_enforces_429_and_audits PASSED [ 20%]
backend/tests/test_assessments_and_findings.py::test_nmap_xml_parser_and_local_tcp_fallback_scanner PASSED [ 22%]
backend/tests/test_devices.py::test_tc01_device_crud_search_filter_pagination_and_audit PASSED [ 25%]
backend/tests/test_devices.py::test_tc02_invalid_ip_address_rejected_with_422 PASSED [ 28%]
backend/tests/test_devices.py::test_tc03_duplicate_ip_address_rejected_with_409 PASSED [ 31%]
backend/tests/test_devices.py::test_nonexistent_device_returns_404 PASSED [ 34%]
backend/tests/test_health.py::test_health_endpoint_returns_ok_and_runtime_capabilities PASSED [ 37%]
backend/tests/test_health.py::test_openapi_schema_exposes_phase1_routes PASSED [ 40%]
backend/tests/test_monitoring_api.py::test_tc07_online_device_monitoring_records_result_and_updates_device PASSED [ 42%]
backend/tests/test_monitoring_api.py::test_tc08_offline_device_monitoring_updates_status_and_triggers_alert PASSED [ 45%]
backend/tests/test_monitoring_api.py::test_tc09_monitoring_failure_does_not_mark_device_offline PASSED [ 48%]
backend/tests/test_monitoring_api.py::test_tc12_and_tc13_high_latency_alert_and_deduplication_lifecycle PASSED [ 51%]
backend/tests/test_monitoring_api.py::test_non_demo_monitoring_enforces_scope_guard_and_audits PASSED [ 54%]
backend/tests/test_monitoring_api.py::test_monitoring_jobs_summary_results_csv_and_metrics_endpoints PASSED [ 57%]
backend/tests/test_monitoring_api.py::test_monitoring_scheduler_start_tick_error_isolation_and_stop PASSED [ 60%]
backend/tests/test_monitoring_probes.py::test_windows_and_posix_ping_output_parsers PASSED [ 62%]
backend/tests/test_monitoring_probes.py::test_tc10_packet_loss_and_latency_stats_calculations PASSED [ 65%]
backend/tests/test_monitoring_probes.py::test_tc11_availability_excludes_monitoring_failed_and_unknown PASSED [ 68%]
backend/tests/test_monitoring_probes.py::test_local_loopback_tcp_probe_open_and_closed_ports PASSED [ 71%]
backend/tests/test_monitoring_probes.py::test_icmp_probe_handles_missing_binary_as_monitoring_failed PASSED [ 74%]
backend/tests/test_monitoring_probes.py::test_demo_probe_scenarios_and_monitoring_engine_scope_guard PASSED [ 77%]
backend/tests/test_persistence.py::test_tc16_sqlite_persistence_survives_engine_dispose_and_reopen PASSED [ 80%]
backend/tests/test_scope_guard.py::test_tc04_public_and_unallowlisted_private_targets_rejected_with_403_and_audited PASSED [ 82%]
backend/tests/test_scope_guard.py::test_tc05_invalid_cidr_rejected_with_422_and_audited PASSED [ 85%]
backend/tests/test_scope_guard.py::test_tc06_oversized_cidr_rejected_with_422 PASSED [ 88%]
backend/tests/test_scope_guard.py::test_valid_rfc1918_and_rfc5737_scopes_and_authorize_target_mode_match PASSED [ 91%]
backend/tests/test_settings_and_audit.py::test_tc17_api_validation_returns_422_with_standard_error_envelope PASSED [ 94%]
backend/tests/test_settings_and_audit.py::test_settings_get_put_and_audit_log_filtering PASSED [ 97%]
tests/test_integration_fullstack.py::test_fullstack_smoke_flow SKIPPED   [100%]

============================== warnings summary ===============================
backend\.venv\Lib\site-packages\fastapi\testclient.py:1
  C:\Users\thelo\.gemini\antigravity\scratch\NetGuard\backend\.venv\Lib\site-packages\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

================== 34 passed, 1 skipped, 1 warning in 9.07s ===================
```

---

## 2. Clean-Room Installation (`TC-20`) & Live Proxy Integration Smoke (#50)

- **Clean-Room Virtual Environment (`TC-20`):** Created `$env:TEMP\netguard-clean-venv`, upgraded `pip`, installed strictly from `backend/requirements-dev.txt`, ran `pytest -v backend/tests` -> **`34 passed, 1 warning in 10.04s`**, then deleted temporary venv.
- **Live Full-Stack Proxy Smoke (`tests/test_integration_fullstack.py --base-url http://127.0.0.1:5173`):**
  - `[PASS] NetGuard full-stack smoke checks succeeded: url=http://127.0.0.1:5173 devices=6 monitored=6 assessment_id=3 findings=4`
  - `GET http://127.0.0.1:5173/` -> `FRONTEND_HTML_STATUS=200 LEN=711`
- **YAML Configs & Hygiene Scan (`#50`):**
  - `docker-compose.yml` & `.github/workflows/ci.yml`: valid YAML (`yaml.safe_load`)
  - Hygiene scan across `161` files (excluding `.venv`, `node_modules`, `.git`, `dist`, `__pycache__`, `.pytest_cache`): `FORBIDDEN_FILES=[]`, `SECRET_HITS=[]`

---

## 3. Frontend Verification (`tsc --noEmit`, `npm run build`, `vitest run`)

```text
> frontend@0.0.0 build
> tsc -b && vite build

vite v8.4.2 building client environment for production...
transforming...
✓ 2616 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                               0.88 kB │ gzip:   0.51 kB
dist/assets/index-DbR0jWi4.css               47.14 kB │ gzip:   8.63 kB
dist/assets/play-CfCBPhkM.js                  0.21 kB │ gzip:   0.19 kB
dist/assets/download-4k_c13qE.js              0.26 kB │ gzip:   0.21 kB
dist/assets/Pagination-DBvE_cOU.js            1.43 kB │ gzip:   0.52 kB
dist/assets/ConfirmDialog-Vv5_Qvgj.js         3.05 kB │ gzip:   1.26 kB
dist/assets/StatusBadge-LFGPQTQ7.js           3.28 kB │ gzip:   1.18 kB
dist/assets/AuditLogsPage-CP_HJAOB.js         4.91 kB │ gzip:   1.70 kB
dist/assets/AlertsPage-CY5a8fx3.js            6.22 kB │ gzip:   2.12 kB
dist/assets/DeviceDetailDrawer-46mlhuYu.js    7.12 kB │ gzip:   2.32 kB
dist/assets/SettingsPage-BnNG-3eb.js         13.35 kB │ gzip:   3.75 kB
dist/assets/ReportsPage-Cdi-Vj4j.js          13.39 kB │ gzip:   2.92 kB
dist/assets/DevicesPage-DmPRHe4b.js          13.48 kB │ gzip:   3.89 kB
dist/assets/MonitoringPage-DsWRwWGJ.js       18.59 kB │ gzip:   4.33 kB
dist/assets/AssessmentsPage-DHtRTUFX.js      20.94 kB │ gzip:   5.36 kB
dist/assets/OverviewPage-C0jTPs0i.js         23.45 kB │ gzip:   6.78 kB
dist/assets/index-C8kVtWww.js               286.21 kB │ gzip:  90.91 kB
dist/assets/Charts-oYcIxD2W.js              405.97 kB │ gzip: 105.47 kB

✓ built in 1.07s

 RUN  v5.1.2 C:/Users/thelo/.gemini/antigravity/scratch/NetGuard/frontend

 ✓ src/__tests__/reports.test.tsx (1 test) 771ms
   ✓ ReportsPage (1)
     ✓ renders all 8 report sections, CSV export links, and triggers window.print() 764ms
 ✓ src/__tests__/alerts.test.tsx (1 test) 771ms
   ✓ AlertsPage (1)
     ✓ renders occurrence_count badge and performs acknowledge and resolve actions 765ms
 ✓ src/__tests__/devices.test.tsx (1 test) 2066ms
   ✓ DevicesPage (1)
     ✓ validates modal fields and supports creating, editing, and deleting a device 2061ms
 ✓ src/__tests__/overview.test.tsx (2 tests) 2153ms
   ✓ OverviewPage (2)
     ✓ displays DEMO DATA MODE badge and N/A when summary metrics are null 524ms
     ✓ triggers Run Monitoring Check and switches badge when demo_mode is false 1623ms
 ✓ src/__tests__/responsive_and_states.test.tsx (3 tests) 3173ms
   ✓ Responsive Drawer, Shared States, and SettingsPage (3)
     ✓ opens and closes the responsive mobile sidebar drawer via menu buttons 434ms
     ✓ renders LoadingState, EmptyState, and ErrorState with Retry callback 1516ms
     ✓ confirms before disabling Demo Mode and displays 403 ScopeGuard rejection errors on SettingsPage 1216ms
 ✓ src/__tests__/ui_enhancements.test.tsx (3 tests) 3424ms
   ✓ UI Enhancements & UX Bug Fixes (Stage B) (3)
     ✓ renders NetworkTopologyHero, Unknown Devices KPI, Auto-Refresh selector, and DeviceDetailDrawer 2162ms
     ✓ AssessmentsPage selects history entries without re-calling listAssessments (Bug Fix #1) 499ms
     ✓ DevicesPage debounces search input by 300ms (Bug Fix #2) 758ms

 Test Files  6 passed (6)
      Tests  11 passed (11)
   Start at  17:38:29
   Duration  7.60s (environment 42%, tests 35%, setup 12%, import 9%, transform 1%)
```

---

## 4. Master Test Plan Summary (`TC-01` – `TC-20`)

| Test ID Range | Coverage | Status |
| :--- | :--- | :--- |
| **TC-01 – TC-06** | Device CRUD/Search/Validation/Conflict & `ScopeGuard` allowlist enforcement | **Passed** |
| **TC-07 – TC-13** | Monitoring run states (`online`/`offline`/`monitoring_failed`), Latency/Packet Loss/Availability math, High Latency alert & Deduplication lifecycle | **Passed** |
| **TC-14 – TC-15** | Assessment `504` timeout handling & Risk classification rules (`informational`/`medium`/`high`) + finding triage | **Passed** |
| **TC-16 – TC-18** | SQLite persistence across `engine.dispose()`, `422` standard error envelope, Report 8-section summary & sanitized CSV exports | **Passed** |
| **TC-19** | Responsive mobile drawer, `LoadingState`/`EmptyState`/`ErrorState` Retry, `SettingsPage` Demo Mode dialog & `403` banner, `NetworkTopologyHero`, `DeviceDetailDrawer`, `AssessmentsPage` flicker fix & `DevicesPage` 300ms debounce (`6` Vitest files / `11` tests passed) · *Live Chrome screenshots in `screenshots/` pending (`DevToolsActivePort` not enabled)* | **Partial** |
| **TC-20** | Clean-room installation (`34/34` pytest in fresh temp venv) + Live proxy smoke check (`http://127.0.0.1:5173`) | **Passed** |
