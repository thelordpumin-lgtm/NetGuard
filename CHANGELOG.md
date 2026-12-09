# Changelog

All notable changes to **NetGuard** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- **Phase 1 Repository & Environment Scaffolding:**
  - Configured Python 3.12 virtual environment (`backend/.venv`) with FastAPI, SQLAlchemy 2.x, Pydantic v2, Uvicorn, and Pytest dependencies (`requirements.txt`, `requirements-dev.txt`).
  - Added `.env.example` with safe defaults (`DEMO_MODE=true`, `MAX_ASSESSMENT_HOSTS=64`, `MAX_CIDR_PREFIX_LEN=24`, `ASSESSMENT_TIMEOUT_SECONDS=30`) and `.gitignore`.
- **Core Infrastructure & Server-Side Security Guard (`backend/app/core/`):**
  - `config.py`: Pydantic `BaseSettings` loader (`get_settings()`) and `detect_nmap_path()` cross-platform check.
  - `database.py`: SQLAlchemy 2.x `DeclarativeBase`, `SessionLocal`, `get_db()`, `init_db()`, and SQLite-specific pragmas (`PRAGMA foreign_keys=ON`, `PRAGMA journal_mode=WAL`).
  - `exceptions.py`: Domain exception hierarchy (`NetGuardError`, `NotFoundError`, `ConflictError`, `ScopeNotAuthorizedError`, `ValidationDomainError`, `RateLimitExceededError`, `AssessmentTimeoutError`) and global FastAPI handlers returning the uniform `{"error": {"code", "message", "details"}}` envelope without stack-trace leakage.
  - `scope_guard.py`: Strict server-side `ScopeGuard` enforcing `DEMO_MODE` RFC 5737 boundaries (`192.0.2.0/24`), RFC 1918 explicit allowlisting (no auto-allow), hard `403` blocks on public/multicast/link-local/unspecified/reserved/IPv6 ranges, CIDR size bounds (`>= /24`), and per-run host caps.
- **Database Models & Idempotent Seeding (`backend/app/models/`, `backend/app/services/`):**
  - Designed and scaffolded the 10-table relational schema (`devices`, `monitoring_jobs`, `monitoring_results`, `authorized_scopes`, `assessments`, `assessment_results`, `security_findings`, `alerts`, `settings`, `audit_logs`) with explicit foreign keys, check/unique constraints, and composite indexes.
  - Added idempotent Demo Lab seeding (`seed_service.py`) for default settings, the `RFC 5737 Demo Lab` (`192.0.2.0/24`) scope, and 6 simulated lab devices (`192.0.2.1`–`192.0.2.30`) with no real credentials.
- **Phase 1 APIs, Schemas, Repositories & Services:**
  - Implemented Pydantic v2 DTOs (`common.py`, `health.py`, `device.py`, `scope.py`, `setting.py`, `audit_log.py`), parameterized SQLAlchemy repositories, application services (`audit_service.py`, `device_service.py`, `settings_service.py`), and FastAPI `/api/v1` routers (`/health`, `/devices`, `/settings`, `/settings/scopes`, `/audit-logs`) with `backend/app/main.py`.
- **Phase 2–3 Monitoring, Assessments, Alerts & Reporting (`backend/app/`):**
  - Updated ORM schema refinements (`Device.mac_address`, `MonitoringJob.last_status`/`last_error`, `MonitoringResult.status` with `monitoring_failed` + `is_demo`, `Alert` deduplication columns `dedup_key`/`occurrence_count`/`first_triggered_at`/`last_triggered_at`, `SecurityFinding.classification_reason`/`informational`/`is_demo`) and seeded `Default Demo Lab Monitor`.
  - Implemented `backend/app/monitoring/` (`icmp_probe.py` `shell=False`, `tcp_probe.py`, `demo_probe.py`, `engine.py`, `scheduler.py`) and `/api/v1/monitoring/*`, `/api/v1/metrics/*`, plus deduplicated `/api/v1/alerts/*` lifecycle endpoints.
  - Implemented `backend/app/assessment/` (`demo_scanner.py`, `nmap_scanner.py` `shell=False`, `tcp_scanner.py`, `discovery.py`, `risk_rules.py`, `rate_limiter.py`, `engine.py`) and `/api/v1/assessments/*`, `/api/v1/findings/*`, `/api/v1/reports/{summary,export/csv}` (8-section summary + formula-safe CSV exports).
- **Phase 4 Frontend Dashboard (`frontend/`):**
  - Built React 19 + TypeScript + Tailwind CSS v4 + Recharts SPA across all 8 views (`Overview`, `Devices`, `Network Monitoring`, `Security Assessment`, `Alerts`, `Reports` with `@media print`, `Audit Logs`, `Settings`), persistent `DEMO DATA MODE (RFC 5737)` badge, and Vitest suite (`4` files, `5` tests passing).
- **UI Redesign (Obsidian-Grid + Acid-Lime Aesthetic) & UX Bug Fixes (`frontend/`):**
  - Redesigned the dashboard into a SecuNet-inspired **Obsidian-Grid (`#060709`) + Acid-Lime (`#8CEB34`)** theme (`Plus Jakarta Sans` & `JetBrains Mono`, `.bg-cyber-grid`, `#12151B` panels with `border-white/[0.08]`, floating crisp white pill topbar with `DEMO DATA MODE (RFC 5737)` / `AUTHORIZED LAB MODE` badge, and sidebar active alert count pill).
  - Added `NetworkTopologyHero.tsx` (central metallic padlock SVG with 4 live `API`/`DB`/`SCHED`/`SCOPE` LED pips and 45-degree circuit traces to clickable device nodes), `DeviceDetailDrawer.tsx` (slide-over device metrics, findings, and latency chart), Recharts threshold `<ReferenceLine>` markers (`thresholdMs`, `thresholdPct`), and `Off / 15s / 30s / 60s` Auto-Refresh selectors on `OverviewPage` and `MonitoringPage`.
  - Resolved 4 UX/performance issues: fixed `AssessmentsPage` history click re-fetch flicker (`hasAutoSelectedRef`), added `300ms` search debounce + inline `Updating...` badge on `DevicesPage`, added explicit `Unknown Devices` KPI card on `OverviewPage`, and implemented `React.lazy` + `<Suspense>` route splitting in `App.tsx` (eliminating Vite chunk-size warnings).
  - Added `frontend/src/__tests__/ui_enhancements.test.tsx` (3 tests), bringing frontend Vitest coverage to **6 test files / 11 tests passed** (with backend `pytest` at **34 passed, 1 skipped**).
  - Fixed collapsed desktop sidebar logo clipping in `AppLayout.tsx` (centered logo icon with floating border collapse/expand toggle) and added `/tech-stack` (`TechStackPage.tsx`) as the final sidebar route displaying Python, pip, SQLite, PostgreSQL, Node.js, npm, Windows Tools, Nmap, Git, GitHub, Docker, and live runtime telemetry (**6 test files / 13 tests passed**).
- **Phases 5–6 DevOps, Full-Stack Integration & Portfolio Documentation:**
  - Added containerization and CI/CD configs (`backend/Dockerfile`, `frontend/Dockerfile`, `frontend/nginx.conf`, `docker-compose.yml`, `.github/workflows/ci.yml`), Windows dev launcher (`scripts/start-dev.ps1`), and live proxy smoke test (`tests/test_integration_fullstack.py`).
  - Added responsive mobile drawer and UI-state Vitest coverage (`frontend/src/__tests__/responsive_and_states.test.tsx`), bringing frontend verification to **5 test files / 8 tests passed**.
  - Executed clean-room installation verification (`TC-20`: **34 passed** in fresh temp venv) and live full-stack proxy smoke check against `http://127.0.0.1:5173` (`[PASS]`).
  - Completed all 18-file documentation deliverables, updated `README.md` with 7 embedded live screenshots, synced `TEST_PLAN.md` & `TEST_REPORT.md` (`20/20` Critical Test Cases Passed, including `TC-19` Chrome Desktop `1440px`, Tablet `768px`, and Mobile `390x844` CDP emulation verification), published public GitHub repository `https://github.com/thelordpumin-lgtm/NetGuard` (`main`), and advanced `PROJECT_CHECKLIST.md` honestly to **`8/10`**.

### Fixed
- **Visual Layout & Responsive Fixes (`frontend/`):**
  - Eliminated mobile horizontal overflow (`AppLayout.tsx`, `OverviewPage.tsx`, `NetworkTopologyHero.tsx`) with `overflow-x-clip`, `min-w-0` grid constraints, and responsive stacked CTA pills (`scrollWidth === 390px` at `390x844`).
  - Replaced raw `JSON.stringify` object output in `ReportsPage.tsx` Sections 3 & 6 with responsive wrapped key-value pill chips (`Router: 1`, `High: 1`, etc.).
  - Added right column padding to `MonitoringPage.tsx` Historical Probe Results headers/cells (`Packet Loss` / `Notes / Error` separation) and adjusted `PacketLossChart` `<ReferenceLine>` threshold label placement in `Charts.tsx` so it sits cleanly above the dashed 5% line.
