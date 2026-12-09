# NetGuard — 7-Day Roadmap (แผนการพัฒนา 7 วันตาม Phases 0–6)

> **Current Honest Status:** **Phases 0–6 Engineering Complete (`6 / 10` Portfolio Checklist)** — Automated Backend (`34/34` Pytest + `TC-20` Clean Install `34/34` + Live Proxy Smoke), Frontend (`8/8` Vitest + `tsc` + `vite build`), Docker/CI Configs, and 18 Docs Complete. **Remaining 4 items are User-owned:** GitHub Remote Publish, Live Browser Screenshots (`screenshots/`), Demo Video, and Owner Walkthrough Review.  
> **Last Updated:** Phases 5–6 Final Handover

---

## Phase Overview & Progress Table

| Day | Phase | Focus Area | Key Deliverables | Current Status |
| :--- | :--- | :--- | :--- | :--- |
| **Day 1** | **Phase 0 & Phase 1** | **Workspace, Core Guard, Database Models, Phase 1 APIs & Docs Baseline** | `.venv`, `.env.example`, `core/*`, 10 SQLAlchemy models, `seed_service.py`, `/health`, `/devices`, `/settings`, `/settings/scopes`, `/audit-logs`, Phase 1 docs (`cf68ef5`) | **Completed** |
| **Day 2** | **Phase 2** | **Monitoring Engine, Probers, Scheduler, Metrics & Alert Deduplication** | Schema refinements, `monitoring/` package (`icmp`, `tcp`, `demo`, `engine`, `scheduler`), `/monitoring/*`, `/metrics/*`, deduplicated `/alerts/*` (`769076d`) | **Completed** |
| **Day 3** | **Phase 3** | **Pluggable Assessment Runner, Risk Rules & Reporting** | `assessment/` package (`demo_scanner`, `nmap_scanner` `shell=False`, `tcp_scanner`, `discovery`, `risk_rules`, `rate_limiter`, `engine`), `/assessments/*`, `/findings/*`, `/reports/*` (`769076d`) | **Completed** |
| **Day 4–5** | **Phase 4** | **Frontend Dashboard & All 8 Operational Views (React 19 + TypeScript)** | Vite + Tailwind v4 + Recharts SPA (`Overview`, `Devices`, `Monitoring`, `Assessments`, `Alerts`, `Reports`, `Audit Logs`, `Settings`), persistent `DEMO DATA MODE (RFC 5737)` badge, Vitest suite (`769076d`) | **Completed** |
| **Day 6** | **Phase 5** | **Docker/CI, Clean-Install (`TC-20`), Responsive Tests & Live Proxy Smoke** | `backend/Dockerfile`, `frontend/Dockerfile`, `nginx.conf`, `docker-compose.yml`, `.github/workflows/ci.yml`, `scripts/start-dev.ps1`, `tests/test_integration_fullstack.py`, `TC-20` (`34/34`), `responsive_and_states.test.tsx` (`8/8` Vitest) | **Completed** *(Local Docker build & Nmap pending Admin UAC)* |
| **Day 7** | **Phase 6** | **Complete 18-File Docs, Portfolio Content & User-Owned Final Sign-off** | `README.md`, `INSTALLATION_GUIDE.md`, `USER_GUIDE.md`, `PORTFOLIO_CONTENT.md`, `CODE_WALKTHROUGH_TH.md`, `INTERVIEW_QA_TH_EN.md`, `TEST_REPORT.md`, `HANDOVER.md`, `PROJECT_CHECKLIST.md` (`6/10`) | **Engineering Complete** *(4 user-owned items pending)* |
