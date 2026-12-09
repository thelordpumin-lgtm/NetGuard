# NetGuard — 7-Day Roadmap (แผนการพัฒนา 7 วันตาม Phases 0–6)

> **Current Honest Status:** **Phases 0–6 Engineering, Visual Verification (`20/20` TC), Public GitHub Publish & Docs Sync Complete (`8 / 10` Portfolio Checklist)** — Automated Backend (`34/34` Pytest + `TC-20` Clean Install `34/34` + Live Proxy Smoke), Frontend (`13/13` Vitest + `tsc` + `vite build` + Chrome `1440px`/`768px`/`390px` visual verification + `7` archived PNGs), Public GitHub Repo (`https://github.com/thelordpumin-lgtm/NetGuard`), Docker/CI Configs, and 18 Docs Complete. **Remaining 2 items are User-gated:** Demo Video Recording and Owner Walkthrough Mastery.  
> **Last Updated:** Public GitHub Publish (`8/10`) & Handover

---

## Phase Overview & Progress Table

| Day | Phase | Focus Area | Key Deliverables | Current Status |
| :--- | :--- | :--- | :--- | :--- |
| **Day 1** | **Phase 0 & Phase 1** | **Workspace, Core Guard, Database Models, Phase 1 APIs & Docs Baseline** | `.venv`, `.env.example`, `core/*`, 10 SQLAlchemy models, `seed_service.py`, `/health`, `/devices`, `/settings`, `/settings/scopes`, `/audit-logs`, Phase 1 docs (`cf68ef5`) | **Completed** |
| **Day 2** | **Phase 2** | **Monitoring Engine, Probers, Scheduler, Metrics & Alert Deduplication** | Schema refinements, `monitoring/` package (`icmp`, `tcp`, `demo`, `engine`, `scheduler`), `/monitoring/*`, `/metrics/*`, deduplicated `/alerts/*` (`769076d`) | **Completed** |
| **Day 3** | **Phase 3** | **Pluggable Assessment Runner, Risk Rules & Reporting** | `assessment/` package (`demo_scanner`, `nmap_scanner` `shell=False`, `tcp_scanner`, `discovery`, `risk_rules`, `rate_limiter`, `engine`), `/assessments/*`, `/findings/*`, `/reports/*` (`769076d`) | **Completed** |
| **Day 4–5** | **Phase 4** | **Frontend Dashboard & All 9 Operational Views (React 19 + TypeScript)** | Vite + Tailwind v4 + Recharts Obsidian-Grid SPA (`Overview` w/ `NetworkTopologyHero` & `DeviceDetailDrawer`, `Devices`, `Monitoring`, `Assessments`, `Alerts`, `Reports`, `Audit Logs`, `Settings`, `Tech Stack` `/tech-stack`), persistent `DEMO DATA MODE (RFC 5737)` badge, Vitest suite (`6` files / `13` tests), visual polish across `1440px`/`768px`/`390px` | **Completed** |
| **Day 6** | **Phase 5** | **Docker/CI, Clean-Install (`TC-20`), Visual Verification (`TC-19`) & Live Proxy Smoke** | `backend/Dockerfile`, `frontend/Dockerfile`, `nginx.conf`, `docker-compose.yml`, `.github/workflows/ci.yml`, `scripts/start-dev.ps1`, `tests/test_integration_fullstack.py`, `TC-20` (`34/34`), `13/13` Vitest, Chrome `7` live screenshots (`scrollWidth === 390px`), **`20/20` TC Passed** | **Completed** *(Local Docker build & Nmap pending Admin UAC)* |
| **Day 7** | **Phase 6** | **Complete 18-File Docs, Public GitHub Publish & User-Gated Sign-off** | `README.md` (with 7 embedded PNGs), `INSTALLATION_GUIDE.md`, `USER_GUIDE.md`, `PORTFOLIO_CONTENT.md`, `CODE_WALKTHROUGH_TH.md`, `INTERVIEW_QA_TH_EN.md`, `TEST_REPORT.md` (`20/20`), `HANDOVER.md`, `PROJECT_CHECKLIST.md` (`8/10`), Public GitHub `thelordpumin-lgtm/NetGuard` | **Published on GitHub** *(2 user-gated items remaining)* |
