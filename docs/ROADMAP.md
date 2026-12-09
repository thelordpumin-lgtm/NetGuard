# NetGuard — 7-Day Roadmap (แผนการพัฒนา 7 วันตาม Phases 0–6)

> **Current Honest Status:** **Phases 0–4 — Complete** (Backend Core, Monitoring Engine & Scheduler, Pluggable Assessment & Findings, Deduplicated Alerts, Sanitized CSV Reports, React + TypeScript Dashboard, `34` Backend Pytest + `5` Frontend Vitest Passing) · **Phases 5–6 — Remaining** (Live Browser E2E, Screenshots, Clean-Install Verification & Portfolio Polish)  
> **Last Updated:** Phases 2–4 Complete

---

## Phase Overview & Progress Table

| Day | Phase | Focus Area | Key Deliverables | Current Status |
| :--- | :--- | :--- | :--- | :--- |
| **Day 1** | **Phase 0 & Phase 1** | **Workspace, Core Guard, Database Models, Phase 1 APIs & Docs Baseline** | Virtual environment, `.env.example`, `core/*`, 10 SQLAlchemy models, `seed_service.py`, `/health`, `/devices`, `/settings`, `/settings/scopes`, `/audit-logs`, Phase 1 docs + `CHANGELOG.md` (`cf68ef5`) | **Completed** |
| **Day 2** | **Phase 2** | **Monitoring Engine, Probers, Scheduler, Metrics & Alert Deduplication** | Schema refinements (`mac_address`, `monitoring_failed`, alert deduplication, finding classification fields), `monitoring/` package (`icmp`, `tcp`, `demo`, `engine`, `scheduler`), `/monitoring/*`, `/metrics/*`, `/alerts/*` | **Completed** |
| **Day 3** | **Phase 3** | **Pluggable Assessment Runner, Risk Rules & Reporting** | `assessment/` package (`demo_scanner`, `nmap_scanner` `shell=False`, `tcp_scanner`, `discovery`, `risk_rules`, `rate_limiter`, `engine`), `/assessments/*`, `/findings/*`, `/reports/summary` (8 sections) & `/reports/export/csv` | **Completed** |
| **Day 4–5** | **Phase 4** | **Frontend Dashboard & All 8 Operational Views (React 19 + TypeScript)** | Vite + Tailwind v4 + Recharts SPA (`Overview`, `Devices`, `Monitoring`, `Assessments`, `Alerts`, `Reports` with `@media print`, `Audit Logs`, `Settings`), persistent `DEMO DATA MODE (RFC 5737)` badge, Vitest suite (`4 files, 5 tests`) | **Completed** |
| **Day 6** | **Phase 5** | **Live Browser E2E (`TC-19`), Hardening & Clean-Install Verification (`TC-20`)** | Live full-stack browser walkthrough across desktop/mobile viewports (`TC-19`), clean install check (`TC-20`), `500` error hygiene verification | **Pending** |
| **Day 7** | **Phase 6** | **Portfolio Polish, Screenshots & Final Verification** | UI screenshots in `screenshots/`, final `README.md`, `docs/PROJECT_CHECKLIST.md` sign-off (`10/10` only after full pass), final release notes | **Pending** |

---

## Phase 1–4 Exit Criteria Achieved
- [x] `backend/app/core/` + 10 SQLAlchemy 2.x models + idempotent `seed_defaults` (`Default Demo Lab Monitor`, `RFC 5737 Demo Lab`, 6 demo devices)
- [x] `backend/app/monitoring/` (`icmp_probe`, `tcp_probe`, `demo_probe`, `engine`, `scheduler`) + `/monitoring/*` + `/metrics/*` + deduplicated `/alerts/*`
- [x] `backend/app/assessment/` (`demo_scanner`, `nmap_scanner`, `tcp_scanner`, `discovery`, `risk_rules`, `rate_limiter`, `engine`) + `/assessments/*` + `/findings/*` + `/reports/*`
- [x] `frontend/` React 19 + TypeScript + Tailwind v4 + Recharts dashboard (`tsc --noEmit`, `npm run build`, `vitest run` passing)
- [x] Automated verification (`34 passed` pytest covering `TC-01`–`TC-18`, `4 files / 5 tests` vitest, zero secrets/db/env hygiene)
