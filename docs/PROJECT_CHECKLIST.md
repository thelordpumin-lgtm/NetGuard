# NetGuard — Portfolio Completion Checklist

> **Current Completion:** **`6 / 10`** (Phases 1–6 Engineering & Automated Verification Complete; remaining 4 items are User-owned Portfolio Actions)

---

## Checklist (เกณฑ์ความสมบูรณ์ระดับ Portfolio)

- [x] **1. README ภาษาอังกฤษ (`README.md`):** เอกสารหลักภาษาอังกฤษครบทั้ง Problem Statement, Objectives, FR-01..FR-12, Mandatory Safety Scope, Mermaid Architecture, Pinned Tech Stack, Quickstart, Test Commands, Limitations และ Documentation Index 18 ไฟล์
- [x] **2. คำอธิบายวัตถุประสงค์ของระบบ (`README.md`, `docs/PROJECT_SPECIFICATION.md`):** ระบุปัญหาที่แก้ไข วัตถุประสงค์ กลุ่มเป้าหมาย/สายอาชีพที่เกี่ยวข้อง ข้อกำหนด FR-01..FR-12, NFRs และ MVP vs Post-MVP Scope ชัดเจน
- [x] **3. System Architecture หรือแผนภาพระบบ (`docs/ARCHITECTURE.md`, `docs/DATABASE_DESIGN.md`):** มีสถาปัตยกรรม 9-Layer Modular Monolith, Mermaid `flowchart TD` และ `erDiagram` ครบทั้ง 10 ตาราง พร้อม ADRs 4 ข้อและข้อมูล Data Flow
- [x] **4. คู่มือการติดตั้งและใช้งาน (`docs/INSTALLATION_GUIDE.md`, `docs/USER_GUIDE.md`):** มีคู่มือติดตั้งตั้งแต่ต้นที่ตรวจสอบผ่าน **TC-20 Clean Installation Check** (`34/34` pytest บน Temp venv) และคู่มือใช้งานครบทั้ง 8 หน้า
- [x] **5. ผลการทดสอบระบบ (`docs/TEST_REPORT.md`, `docs/TEST_PLAN.md`):** **19 / 20 Passed** (`TC-01`–`TC-18` และ `TC-20` ผ่านสมบูรณ์: `34` Backend Pytest, Live Proxy Smoke `[PASS]`, `5` Files / `8` Tests Vitest, `0` tsc/build errors) + **`TC-19` Partial** (Responsive & UI-state automated tests ผ่านแล้ว, เหลือภาพหน้าจอ Browser จริง)
- [x] **6. ระบุข้อจำกัดและงานที่ต้องพัฒนาต่อ (`docs/LIMITATIONS.md`, `docs/HANDOVER.md`, `docs/SECURITY_SCOPE.md`):** เปิดเผยข้อจำกัดทางเทคนิคอย่างซื่อสัตย์ (Open ports $\neq$ confirmed vulnerabilities, ICMP/Windows ping limitations, `tcp_socket` fallback, localhost-only MVP, Nmap/Docker Desktop รอ Admin UAC install)
- [ ] **7. Source Code บน GitHub:** *รอผู้ใช้อนุญาตสร้าง/Publish Remote Repository (ปัจจุบัน Commit เรียบร้อยใน Local Git `main` เท่านั้น)*
- [ ] **8. ภาพหน้าจอระบบจริง (`screenshots/`):** *รอผู้ใช้รัน `.\scripts\start-dev.ps1` และเก็บภาพหน้าจอจริง 6 ภาพลง `screenshots/` (`TC-19` Live Browser Capture)*
- [ ] **9. คลิปสาธิตการใช้งาน:** *มี Demo Video Script 90 วินาทีเตรียมไว้ใน `docs/PORTFOLIO_CONTENT.md` แล้ว รอผู้ใช้อัดคลิปจริง*
- [ ] **10. เจ้าของโปรเจกต์สามารถอธิบายโค้ดและหน้าที่ของตนเองได้:** *มี `docs/CODE_WALKTHROUGH_TH.md` และ `docs/INTERVIEW_QA_TH_EN.md` (30 ข้อ) พร้อมให้เจ้าของโปรเจกต์ทบทวนและตอบคำถามทบทวนด้วยตนเองก่อนประเมินผ่าน*
