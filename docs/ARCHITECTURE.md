# NetGuard — System Architecture (สถาปัตยกรรมระบบ)

> **Architectural Style:** 9-Layer Modular Monolith  
> **Backend Stack:** Python 3.12 · FastAPI · Pydantic v2 · SQLAlchemy 2.x · `asyncio`  
> **Database:** SQLite (`WAL` + `FOREIGN KEYS`) with PostgreSQL portability path  
> **Frontend (Planned Phase 4):** React + TypeScript + Vite + Tailwind CSS

---

## 1. 9-Layer Modular Architecture (สถาปัตยกรรมแบบ 9 ชั้น)

NetGuard แบ่งความรับผิดชอบออกเป็น 9 ชั้นอย่างชัดเจน เพื่อให้สามารถทดสอบแยกส่วน (Unit/Integration Testing), สลับ Engine การสแกนแบบ Pluggable, และย้ายฐานข้อมูลหรือแยก Service ในอนาคตได้โดยไม่กระทบ Business Logic:

| Layer | Directory / Component | Responsibility |
| :--- | :--- | :--- |
| **Layer 1: Presentation UI** | `frontend/src/` *(Phase 4)* | React + TypeScript SPA สำหรับ Dashboard, Inventory, Monitoring Charts, Assessment Trigger, Alerts, Reports และ Audit Logs |
| **Layer 2: API Transport & Routing** | `backend/app/api/v1/` | FastAPI Routers (`/api/v1/*`), Dependency Injection (`get_db`, `get_settings`), HTTP Status Codes และ Global Exception Handlers |
| **Layer 3: Validation & Serialization** | `backend/app/schemas/` | Pydantic v2 Request/Response DTOs, Pagination wrappers, และ Standard Error Envelope |
| **Layer 4: Application Services** | `backend/app/services/` | Business Orchestration, Threshold evaluation, Finding generation, Alert lifecycle, Audit logging และ Idempotent `seed_service.py` |
| **Layer 5: Security & Governance Core** | `backend/app/core/` | `config.py`, `database.py`, `exceptions.py`, และ **`ScopeGuard`** (`scope_guard.py`) บังคับ Allowlist & Safety Scope ฝั่ง Server |
| **Layer 6: Monitoring Engine** | `backend/app/monitoring/` *(Phase 2)* | `asyncio` Background Scheduler และ Probers (`demo`, `ping`, `tcp_port`, `http`) สำหรับตรวจสุขภาพเครือข่าย |
| **Layer 7: Assessment Engine** | `backend/app/assessment/` *(Phase 3)* | Pluggable Assessment Runner (`demo`, `tcp_socket`, `nmap` with `shell=False`) และ Service/Port Risk Analyzer |
| **Layer 8: Data Access (Repositories)** | `backend/app/repositories/` *(Phase 2)* | Encapsulated SQLAlchemy 2.x Queries, Pagination, Time-series aggregations และ Bulk persistence |
| **Layer 9: Persistence & Models** | `backend/app/models/` + SQLite/PostgreSQL | 10 Relational Tables พร้อม PK/FK Cascade rules, Check/Unique Constraints และ Composite Indexes |

---

## 2. System Architecture Diagram

```mermaid
flowchart TD
    UI["Layer 1: Web Dashboard (React + TypeScript SPA)"]
    API["Layer 2: FastAPI REST API (/api/v1 Routers & Exception Handlers)"]
    SCHEMAS["Layer 3: Pydantic v2 Schemas (Validation & Serialization)"]
    SERVICES["Layer 4: Application Services (Orchestration, Alerts, Reports, Seed)"]
    CORE["Layer 5: Core & ScopeGuard (Config, Exceptions, Allowlist Enforcement)"]
    MON["Layer 6: Monitoring Engine (asyncio Scheduler & Probers)"]
    ASSESS["Layer 7: Assessment Engine (demo / tcp_socket / nmap shell=False)"]
    REPO["Layer 8: Repository Layer (SQLAlchemy 2.x Queries & Aggregations)"]
    DB["Layer 9: Relational Database (SQLite WAL / PostgreSQL)"]
    TARGETS["Authorized Lab Targets (RFC 5737 Demo / Approved RFC 1918)"]

    UI -->|"HTTP/JSON (/api/v1)"| API
    API --> SCHEMAS
    SCHEMAS --> SERVICES
    SERVICES --> CORE
    CORE -->|"Fail-Closed 403 Block"| API
    SERVICES --> MON
    SERVICES --> ASSESS
    SERVICES --> REPO
    MON --> REPO
    ASSESS --> REPO
    MON -->|"Reachability Probes (Bounded)"| TARGETS
    ASSESS -->|"Non-Offensive Discovery (Scope-Checked)"| TARGETS
    REPO --> DB
```

---

## 3. Core Data Flows (การไหลของข้อมูลหลัก)

### 3.1 Network Monitoring Flow (Phase 2)
1. `asyncio` Scheduler (หรือ On-demand endpoint) ดึงรายการ `monitoring_jobs` ที่ `enabled=True` จาก Repository
2. Prober (`demo`, `ping`, `tcp_port`, หรือ `http`) ทดสอบปลายทางภายใน Timeout ที่กำหนด (`timeout_ms`)
3. ผลลัพธ์ (`status`, `latency_ms`, `packet_loss_pct`, `detail`) ถูกบันทึกลง `monitoring_results` และอัปเดตสถานะล่าสุดใน `devices`
4. Monitoring Service เปรียบเทียบค่ากับ Threshold จาก `settings` (`latency_threshold_ms`, `packet_loss_threshold_pct`) — หากเกินเกณฑ์หรือสถานะเป็น `down` จะสร้าง `alerts` (`open`) อัตโนมัติ

### 3.2 Authorized Security Assessment Flow (Phase 3)
1. ผู้ใช้ส่งคำขอประเมินเป้าหมาย (`target_spec`, `engine`) มายัง `POST /api/v1/assessments`
2. Assessment Service เรียก `ScopeGuard.authorize_target()` **ก่อนเริ่มงานใดๆ**:
   - ตรวจสอบ Syntax, ปฏิเสธ Public/Multicast/Link-Local/Reserved (`403`), ตรวจสอบ Host cap (`<= 64`), และตรวจสอบว่าเป็น Subnet ของ `authorized_scopes` ที่ Active และตรงกับ `demo_mode`
   - หากไม่ผ่าน: บันทึกเหตุการณ์ `rejected` ลง `audit_logs` และคืน `403 SCOPE_NOT_AUTHORIZED`
3. หากผ่าน: สร้าง `assessments` (`running`), รัน Engine ที่เลือก (`demo`, `tcp_socket`, หรือ `nmap` แบบ `shell=False` ภายใต้ `assessment_timeout_seconds`)
4. บันทึกผลระดับ Host/Port ลง `assessment_results`, เทียบกับ `expected_services_json` ของ Scope เพื่อสร้าง `security_findings`, อัปเดต `assessments` (`completed`), สร้าง Alert สำหรับ High/Critical findings, และบันทึก `audit_logs`

---

## 4. Architecture Decision Records (ADRs)

### ADR-001: Modular Monolith with 9-Layer Separation
- **Decision:** ออกแบบเป็น **Modular Monolith** ใน Backend เดียว (`backend/app`) โดยแยกชั้น API, Schema, Service, Engine, Repository, Model และ Core Guard อย่างชัดเจน
- **Rationale:** เหมาะสมกับขอบเขตระบบจัดการเครือข่ายภายในและโครงงาน Portfolio ช่วยหลีกเลี่ยงความซับซ้อนของ Microservices (Network hops, Distributed transactions) ในขณะที่ยังคงแยก Domain Boundary ชัดเจนและขยายเป็น Worker แยกได้ในอนาคต

### ADR-002: `asyncio` In-Process Monitoring Scheduler
- **Decision:** ใช้ `asyncio` Background Task Loop ภายใน FastAPI Lifespan สำหรับ Monitoring Scheduler แทนการบังคับใช้ Celery + Redis ตั้งแต่ MVP
- **Rationale:** ลด Infrastructure Dependencies ทำให้รันบน Local/Lab ได้ด้วย Command เดียว และเพียงพอสำหรับการ Probe อุปกรณ์หลักสิบถึงหลักร้อยเครื่องในห้องปฏิบัติการ; สามารถปรับเป็น External Worker ได้ภายหลังผ่าน Repository interface

### ADR-003: Pluggable Assessment Engines (`demo` / `nmap` / `tcp_socket`)
- **Decision:** ออกแบบ Assessment Runner ผ่าน Base Interface เพื่อสลับใช้ Engine 3 แบบ:
  - `demo`: Default safe simulation บน RFC 5737 (`192.0.2.0/24`)
  - `tcp_socket`: Pure Python `asyncio` TCP connect fallback เมื่อไม่มี Nmap ในเครื่อง
  - `nmap`: External binary ตรวจจับผ่าน `detect_nmap_path()` และเรียกด้วย `shell=False` + Non-offensive flags
- **Rationale:** ให้ระบบทำงานได้ 100% บนทุกเครื่อง (ไม่ต้องพึ่ง Nmap เป็น Hard Requirement) แต่รองรับเครื่องมือมาตรฐานอุตสาหกรรมเมื่อพร้อมใช้งาน

### ADR-004: SQLite-to-PostgreSQL Portability
- **Decision:** ใช้ SQLAlchemy 2.x ORM, Standard Types, Explicit FK Constraints และ UTC `DateTime(timezone=True)` โดยตั้งค่า SQLite `PRAGMA foreign_keys=ON` และ `PRAGMA journal_mode=WAL` เฉพาะเมื่อ URL ขึ้นต้นด้วย `sqlite`
- **Rationale:** เริ่มต้นใช้งานได้ทันทีแบบ Zero-config ด้วย SQLite และสามารถย้ายไป PostgreSQL ใน Production ได้เพียงเปลี่ยน `DATABASE_URL` และรัน Migration

---

## 5. Repository Folder Structure (โครงสร้างโฟลเดอร์)

```text
NetGuard/
├── .env.example                    # Default safe environment variables (DEMO_MODE=true)
├── .gitignore
├── CHANGELOG.md                    # Keep a Changelog history
├── README.md                       # Project entry point (Phase 6 polish)
├── backend/
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   ├── app/
│   │   ├── main.py                 # FastAPI app & lifespan (Phase 1-2)
│   │   ├── core/
│   │   │   ├── config.py           # Pydantic BaseSettings + detect_nmap_path()
│   │   │   ├── database.py         # SQLAlchemy 2.x engine, WAL/FK pragmas, SessionLocal
│   │   │   ├── exceptions.py       # NetGuardError hierarchy + standard error envelope
│   │   │   └── scope_guard.py      # Server-side ScopeGuard allowlist & safety checks
│   │   ├── models/                 # 10 SQLAlchemy 2.x ORM models
│   │   ├── schemas/                # Pydantic v2 DTOs (Phase 2-3)
│   │   ├── repositories/           # Data access layer (Phase 2-3)
│   │   ├── services/               # Business logic + seed_service.py
│   │   ├── monitoring/             # asyncio scheduler & probers (Phase 2)
│   │   ├── assessment/             # Pluggable runners & risk rules (Phase 3)
│   │   └── api/v1/                 # FastAPI /api/v1 routers
│   └── tests/                      # Unit & API integration tests
├── frontend/                       # React + TypeScript + Tailwind SPA (Phase 4)
├── docs/                           # Architecture, DB, API, Security, Roadmap, Test Plan
├── scripts/                        # Utility/verification scripts
├── screenshots/                    # Portfolio UI captures (Phase 6)
└── tests/                          # End-to-end / cross-stack test artifacts
```
