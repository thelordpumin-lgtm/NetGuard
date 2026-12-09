# NetGuard — Project Specification (ข้อกำหนดโครงงาน)

> **Version:** 0.1.0-phase1 (Baseline)  
> **Project Type:** Defensive Network Monitoring & Authorized Security Assessment Platform  
> **Stack:** Python 3.12 · FastAPI · SQLAlchemy 2.x · SQLite (PostgreSQL-ready) · React + TypeScript (Planned Phase 4)

---

## 1. Problem Statement (ปัญหาและความเป็นมา)

องค์กรขนาดเล็ก ทีมดูแลระบบเครือข่ายภายใน (Internal IT / Lab Operations) และผู้เริ่มต้นสาย Network / Security มักประสบปัญหาการแยกส่วนเครื่องมือ (Tool Fragmentation):
- เครื่องมือ **Network Monitoring** (เช่น Ping scripts, SNMP tools) มักแยกจากเครื่องมือตรวจสอบพื้นผิวความเสี่ยง (**Security Assessment** เช่น Nmap หรือ Port Checkers) ทำให้ไม่เห็นภาพรวมของอุปกรณ์เดียวกันในที่เดียว
- การใช้เครื่องมือสแกนโดยไม่มีการควบคุมขอบเขต (**Scope Governance**) เสี่ยงต่อการสแกนผิดเป้าหมาย (เช่น Public IP หรือเครือข่ายที่ไม่ได้รับอนุญาต) และขาด **Audit Trail** สำหรับการตรวจสอบย้อนหลัง
- ข้อมูลเวลาหน่วง (**Latency**), **Packet Loss**, พอร์ตที่เปิดอยู่ (**Open Ports**), และการแจ้งเตือน (**Alerts**) ไม่ได้ถูกเชื่อมโยงเข้าสู่รายงานสรุปเชิงปฏิบัติ (Actionable Operational & Security Report)

**NetGuard** ถูกออกแบบมาเพื่อแก้ปัญหาเหล่านี้ในรูปแบบ **Modular Monolith** ที่รวม **Defensive Network Monitoring** และ **Authorized Security Assessment** เข้าด้วยกันภายใต้ **Server-side ScopeGuard** ที่บังคับใช้ขอบเขตความปลอดภัยอย่างเข้มงวดตั้งแต่ระดับ Core

---

## 2. Project Objectives (วัตถุประสงค์)

1. **Unified Visibility:** รวมสถานะสุขภาพเครือข่าย (Up/Down, Latency, Packet Loss) และผลประเมินความปลอดภัยระดับ Host/Service ไว้ในแพลตฟอร์มเดียว
2. **Safety-by-Design Governance:** บังคับใช้ **Authorized Scope Allowlist** ฝั่งเซิร์ฟเวอร์ (ไม่ Auto-allow แม้แต่ RFC 1918 และ Block Public/Global IP ทุกกรณีด้วย HTTP `403`) พร้อม `DEMO_MODE=true` เป็นค่าเริ่มต้นบน RFC 5737 (`192.0.2.0/24`)
3. **Pluggable Assessment & Monitoring Engines:** รองรับการทำงานแบบ `demo` (ปลอดภัย 100% บน Lab จำลอง), `tcp_socket` (Pure Python fallback), และ `nmap` (Safe subprocess `shell=False` เมื่อติดตั้ง Nmap)
4. **Historical Metrics & Auditability:** จัดเก็บผล Monitoring และ Assessment แบบ Time-series / Historical พร้อม `audit_logs` สำหรับทุก Action สำคัญ
5. **Portfolio-Grade Engineering:** โครงสร้าง 9-layer ที่แยก Router, Schema, Service, Repository, Model, Core Guard ชัดเจน พร้อมชุด Test Plan (20 กรณี) และเอกสารสถาปัตยกรรมครบชุด

---

## 3. Target Career Paths (กลุ่มเป้าหมายและสายอาชีพที่สอดคล้อง)

| Career Path | Relevance in NetGuard |
| :--- | :--- |
| **Network Engineer / NOC Engineer** | ICMP/TCP reachability, Latency & Packet Loss monitoring, threshold-based alerting, device inventory management |
| **SOC Analyst / Blue Team Engineer** | Authorized asset exposure visibility, unexpected service detection, severity classification, audit logging |
| **DevSecOps / Security Automation Engineer** | Server-side ScopeGuard (`ipaddress` validation), safe subprocess execution (`shell=False`), structured API & automated testing |
| **Backend / Full-Stack Engineer** | FastAPI REST API (`/api/v1`), SQLAlchemy 2.x ORM with composite indexes, async scheduler, React + TypeScript dashboard |

---

## 4. Functional Requirements (FR-01 – FR-12)

| ID | Requirement Name | Description & Acceptance Criteria | Target Phase |
| :--- | :--- | :--- | :--- |
| **FR-01** | **Device Inventory Management** | เพิ่ม แก้ไข ลบ ค้นหา และกรองอุปกรณ์ (`devices`) ด้วย `name`, `hostname`, `ip_address`, `device_type`, `os_family`, `status`, `is_demo` พร้อมตรวจสอบ IP uniqueness | Phase 1–2 |
| **FR-02** | **Monitoring Job Configuration** | สร้างและจัดการงาน Monitoring (`monitoring_jobs`) กำหนด `probe_method` (`icmp`, `tcp`, `demo`), `interval_seconds`, `timeout_seconds`, `probe_port`, thresholds และ `is_active` | Phase 1–2 |
| **FR-03** | **Automated & On-Demand Probing** | รัน Probe แบบ Background Async Scheduler และ Trigger แบบ Manual พร้อมบันทึก `monitoring_results` (status, latency_ms, packet_loss_pct, error_message) และอัปเดต `devices.status` | Phase 2 |
| **FR-04** | **Time-Series Metrics Aggregation** | ให้บริการ Metrics รายอุปกรณ์และภาพรวมระบบ (Average/Max Latency, Packet Loss %, Availability %, Status Breakdown) สำหรับ Dashboard Charts | Phase 2–4 |
| **FR-05** | **Authorized Scope Management** | จัดการ `authorized_scopes` (CIDR / Host, `max_hosts`, `expected_services_json`, `is_demo_scope`, `is_active`) โดยผ่าน `ScopeGuard.validate_scope_definition()` ทุกครั้ง | Phase 1–2 |
| **FR-06** | **Server-Side ScopeGuard Enforcement** | ตรวจสอบทุกเป้าหมายใน Assessment ผ่าน `ScopeGuard.authorize_target()` — บังคับ Block Public/Multicast/Link-Local/Reserved (`403`) และ Block RFC 1918 ที่ไม่อยู่ใน Active Allowlist (`403`) | Phase 1–3 |
| **FR-07** | **Pluggable Security Assessment Execution** | รันงานประเมิน (`assessments`) ด้วย Engine `demo`, `tcp_socket`, หรือ `nmap` (เฉพาะ Non-offensive flags, Timeout-bounded) และบันทึกผลระดับ Host/Port ลง `assessment_results` | Phase 3 |
| **FR-08** | **Security Findings & Unexpected Port Detection** | วิเคราะห์ผลลัพธ์จาก `assessment_results` เทียบกับ `expected_services_json` และ Risk Rules เพื่อสร้าง `security_findings` (`critical`, `high`, `medium`, `low`, `info`) พร้อม Remediation และสถานะ (`open`, `acknowledged`, `resolved`, `false_positive`) | Phase 3 |
| **FR-09** | **Alerting Engine** | สร้าง `alerts` อัตโนมัติ (`status="active"`) เมื่อ Latency/Packet Loss เกิน Threshold, Device Offline, หรือพบ Finding ระดับ High/Critical พร้อม Workflow `Acknowledge` และ `Resolve` | Phase 2–3 |
| **FR-10** | **Operational & Security Reporting** | สร้างรายงานสรุปทั้งรูปแบบ JSON Summary และ Downloadable Markdown/HTML Report พร้อมหัวข้อ Limitations & Scope Disclaimer อย่างซื่อสัตย์ | Phase 3–4 |
| **FR-11** | **System Settings & Demo Mode Control** | จัดการ `settings` (`monitoring_interval_seconds`, `latency_threshold_ms`, `packet_loss_threshold_pct`, `demo_mode`, `report_title`, `report_include_limitations`) และ Seed ข้อมูล Lab เริ่มต้นแบบ Idempotent | Phase 1–2 |
| **FR-12** | **Immutable Audit Logging** | บันทึก `audit_logs` สำหรับเหตุการณ์สำคัญ (Create/Update/Delete Scope, Assessment Start/Reject, Alert Ack/Resolve, Settings Change) พร้อม `actor`, `action`, `resource_type`, `resource_id`, `status` | Phase 1–3 |

---

## 5. Non-Functional Requirements (NFRs)

| Category | Specification |
| :--- | :--- |
| **NFR-01 Safety & Security** | ห้ามใช้ `shell=True`, ห้ามเก็บ Real Credentials ใน Seed/Repo, ห้ามรัน Exploit/Brute-Force/DoS, ทุก Error ต้องไม่ Leak Stack Trace ใน Response |
| **NFR-02 Portability** | ใช้ SQLAlchemy 2.x Core/ORM ที่รองรับการย้ายจาก SQLite (`sqlite:///./netguard.db`) ไปยัง PostgreSQL ได้โดยไม่ต้องเขียน Query Logic ใหม่ทั้งหมด |
| **NFR-03 Performance & Concurrency** | SQLite เปิดใช้ `PRAGMA journal_mode=WAL` และ `PRAGMA foreign_keys=ON`; มี Composite Indexes บน Time-series queries (`device_id, checked_at`, `assessment_id, status`) |
| **NFR-04 Reliability & Bound Execution** | ทุก Assessment จำกัดจำนวน Host (`MAX_ASSESSMENT_HOSTS=64`, `MAX_CIDR_PREFIX_LEN=24`) และ Timeout (`ASSESSMENT_TIMEOUT_SECONDS=30`) เพื่อป้องกัน Runaway Tasks |
| **NFR-05 Observability & API Consistency** | API ทั้งหมดอยู่ภายใต้ `/api/v1` ใช้ Standard Error Envelope `{"error": {"code", "message", "details"}}` และมี `/api/v1/health` สำหรับตรวจสอบสถานะระบบ |
| **NFR-06 Testability** | แยก Business Logic ออกจาก FastAPI Routers เพื่อให้ทดสอบ Unit & Integration ด้วย `pytest` + `httpx` ได้โดยไม่ต้องพึ่งพา External Network |

---

## 6. MVP vs Post-MVP Scope

### MVP Scope (Phases 1–6 Target)
- Complete 10-table relational schema + idempotent Demo Lab seeding (`192.0.2.0/24`)
- Strict server-side `ScopeGuard` (`DEMO_MODE=true` default, RFC 5737 / RFC 1918 allowlist validation, hard block on Public IPs)
- Async Monitoring Scheduler + On-demand Probing (`demo`, `ping`, `tcp_port`, `http`)
- Pluggable Assessment Runner (`demo`, `tcp_socket`, `nmap` with `shell=False`) + Findings & Remediation Engine
- Alerting workflow (`open` -> `acknowledged` -> `resolved`) + Audit Trail
- Dashboard UI (React + TypeScript + Tailwind) + JSON/Markdown Report Export
- Automated verification suite (`TC-01` – `TC-20`)

### Post-MVP Scope (Future Enhancements)
- PostgreSQL + TimescaleDB deployment with Alembic migrations
- Multi-user Authentication / RBAC (JWT / OIDC) สำหรับทีมปฏิบัติการหลายบทบาท
- Webhook / Slack / Email Notification integrations สำหรับ Critical Alerts
- Distributed Agent / Remote Probe Collectors สำหรับ Multi-VLAN environments
- Scheduled Recurring Assessments และ PDF Report Generation
