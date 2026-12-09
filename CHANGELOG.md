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
- **Verification & Documentation (`docs/` & `backend/tests/`):**
  - Expanded backend pytest suite to **34 passed, 0 failed** covering `TC-01`–`TC-18` (with `TC-19` and `TC-20` remaining pending for Phases 5–6).
  - Updated `ARCHITECTURE.md`, `DATABASE_DESIGN.md`, `API_DOCUMENTATION.md`, `LIMITATIONS.md`, `ROADMAP.md`, `TEST_PLAN.md`, `TEST_REPORT.md`, and `HANDOVER.md`.
