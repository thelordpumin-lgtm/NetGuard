# NetGuard — Portfolio Completion Checklist

> **Current Completion:** `0 / 10` (Initialized at Phase 1 Baseline — items will be checked `[x]` only after full implementation and direct verification)

---

## Checklist (เกณฑ์ความสมบูรณ์ระดับ Portfolio)

- [ ] **1. Clean Modular Architecture & Repository Hygiene:** โครงสร้าง 9-layer (`api`, `schemas`, `services`, `monitoring`, `assessment`, `repositories`, `models`, `core`, `tests`) แยกความรับผิดชอบชัดเจน พร้อม `.gitignore` และ `.env.example` โดยไม่มี Secrets หรือไฟล์ชั่วคราวหลุดเข้า Repository
- [ ] **2. Relational Database & Portability:** ตารางทั้ง 10 ตารางใน SQLAlchemy 2.x (`devices`, `monitoring_jobs`, `monitoring_results`, `authorized_scopes`, `assessments`, `assessment_results`, `security_findings`, `alerts`, `settings`, `audit_logs`) มี PK/FK, Check/Unique Constraints, Composite Indexes, WAL mode บน SQLite และ Idempotent Demo Seeding
- [ ] **3. Server-Side ScopeGuard & Safety Enforcement:** `ScopeGuard` บังคับ Block Public/Multicast/Link-Local/Reserved (`403`), ไม่ Auto-allow RFC 1918, จำกัดขนาด CIDR (`>= /24`) และ Host cap (`<= 64`), และรัน `DEMO_MODE=true` บน `192.0.2.0/24` เป็นค่าเริ่มต้น
- [ ] **4. Async Network Monitoring & Time-Series Metrics:** ระบบ Scheduler และ On-demand Probes (`demo`, `ping`, `tcp_port`, `http`) ทำงานได้จริง บันทึกผลลง `monitoring_results` และคำนวณ Metrics (Availability, Avg/Max Latency, Packet Loss)
- [ ] **5. Pluggable Assessment & Findings Engine:** รองรับ `demo`, `tcp_socket`, และ `nmap` (`shell=False`, Timeout-bounded) พร้อมวิเคราะห์ Unexpected Ports สร้าง `security_findings` และคำแนะนำแก้ไขที่ปฏิบัติตามได้จริง
- [ ] **6. Alerting & Audit Trail Workflows:** สร้าง Alert อัตโนมัติเมื่อเกิน Threshold หรือพบ Risk ระดับ High/Critical, รองรับ Acknowledge/Resolve และบันทึกทุก Action สำคัญลง `audit_logs`
- [ ] **7. REST API (`/api/v1`) & Standard Error Envelope:** Endpoints ทั้ง 10 กลุ่มทรัพยากรทำงานครบถ้วน มี OpenAPI schema ที่ถูกต้อง และทุก Error คืนรูปแบบ `{"error": {"code", "message", "details"}}` โดยไม่ Leak Traceback
- [ ] **8. Frontend Operational & Security Dashboard:** UI (React + TypeScript + Tailwind) ครบทุกหน้าหลัก (Dashboard, Devices, Monitoring, Assessments, Scopes, Alerts, Reports, Settings, Audit Logs) พร้อมแสดง Demo Mode Banner และ Scope Limitations
- [ ] **9. Automated Test Suite (`TC-01` – `TC-20` Passing):** รัน `pytest` ครอบคลุม 20 กรณีใน `docs/TEST_PLAN.md` ผ่านทั้งหมดพร้อมอัปเดตผลลัพธ์จริงในตาราง Test Plan
- [ ] **10. Complete Documentation & Visual Showcase:** เอกสารทั้งหมดใน `docs/`, `CHANGELOG.md`, `README.md`, และภาพหน้าจอการทำงานจริงใน `screenshots/` สมบูรณ์พร้อมนำเสนอสาย Network / SOC / DevSecOps
