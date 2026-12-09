# NetGuard — Security Scope & Safety Policy (ขอบเขตความปลอดภัยและจริยธรรมการใช้งาน)

> **Status:** Active Enforcement Rule (Phase 1 Core Baseline)  
> **Primary Enforcer:** `backend/app/core/scope_guard.py` (`ScopeGuard`)

---

## 1. Mandatory Safety Scope (หลักการบังคับใช้ความปลอดภัย)

NetGuard ถูกออกแบบมาเพื่อ **Defensive Network Monitoring** และ **Authorized Security Assessment** เท่านั้น ระบบใช้หลัก **Fail-Closed Authorization** ฝั่งเซิร์ฟเวอร์ (Server-side enforcement) — ไม่เชื่อถือการตรวจสอบจากฝั่ง Frontend เพียงอย่างเดียว และปฏิเสธเป้าหมายที่ไม่อยู่ในขอบเขตที่ได้รับอนุญาตทันทีด้วย HTTP `403 Forbidden` (`SCOPE_NOT_AUTHORIZED`)

---

## 2. Default `DEMO_MODE=true` & RFC 5737 Lab Policy

- ค่าเริ่มต้นใน `.env.example` และ `Settings` คือ `DEMO_MODE=true`
- เมื่อระบบทำงานใน `DEMO_MODE=true`:
  - ระบบอนุญาตให้สร้าง `authorized_scopes` และรัน Assessment **เฉพาะช่วง IP เอกสาร/จำลองตาม RFC 5737** เท่านั้น ได้แก่:
    - `192.0.2.0/24` (TEST-NET-1 — Default Demo Lab)
    - `198.51.100.0/24` (TEST-NET-2)
    - `203.0.113.0/24` (TEST-NET-3)
  - ฐานข้อมูล Seed เริ่มต้นจะสร้าง Scope `RFC 5737 Demo Lab` (`192.0.2.0/24`, `max_hosts=64`, `is_demo_scope=True`) พร้อมอุปกรณ์จำลอง 6 เครื่อง (`192.0.2.1`, `192.0.2.2`, `192.0.2.3`, `192.0.2.10`, `192.0.2.20`, `192.0.2.30`)
  - อุปกรณ์ Demo ทุกตัวตั้งค่า `is_demo=True` และ **ไม่มีข้อมูลรหัสผ่านจริง (No Real Credentials)**

---

## 3. Strict Allowlist Rules (กฎการอนุญาตเป้าหมาย)

การตรวจสอบเป้าหมายเกิดขึ้น 2 ชั้นใน `ScopeGuard`:

### 3.1 Scope Definition Validation (`validate_scope_definition`)
1. แปลงค่า Input ด้วย `ipaddress.ip_network(cidr_or_ip, strict=False)` หากผิดรูปแบบคืน `422 VALIDATION_ERROR`
2. ตรวจสอบขนาดเครือข่าย:
   - สำหรับ IPv4: Prefix Length ต้องไม่กว้างกว่า `/24` (`prefixlen >= max_cidr_prefix`, ค่าเริ่มต้น `24`) และ `num_addresses <= 256`
   - `max_hosts` ต้องอยู่ระหว่าง `1` ถึง `254` (`hard_max_hosts`)
3. **Hard Block Network Classes (คืน `403 SCOPE_NOT_AUTHORIZED`):**
   - Public / Global IPv4 & IPv6 ทุกช่วง
   - Multicast (`224.0.0.0/4`)
   - Link-Local (`169.254.0.0/16`)
   - Unspecified (`0.0.0.0/8`) และ Reserved networks
4. **Mode-Specific Network Rules:**
   - เมื่อ `is_demo_scope=True`: อนุญาตเฉพาะ RFC 5737 (`192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`)
   - เมื่อ `is_demo_scope=False` (Lab/Internal Mode): อนุญาตเฉพาะ RFC 1918 (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`) และ Loopback (`127.0.0.0/8`)

### 3.2 Target Authorization (`authorize_target`)
1. **No Auto-Allowed RFC 1918:** แม้เป้าหมายจะเป็น Private IP (`10.x.x.x`, `172.16.x.x`, `192.168.x.x`) **ระบบจะไม่อนุญาตอัตโนมัติ** เป้าหมายต้องเป็น Subnet (`network.subnet_of(scope_net)`) ของ `authorized_scopes` ที่ `is_active=True` และมี `is_demo_scope == demo_mode` ตรงกับโหมดปัจจุบันของระบบ
2. **Public IP Hard Block (`403`):** หากมีการส่ง Public IP (เช่น `8.8.8.8`, `1.1.1.1`) เข้ามายัง Scope Creation หรือ Assessment Runner ระบบจะบล็อกด้วย `403 Forbidden` และบันทึกเหตุการณ์ลง `audit_logs` (เมื่อเชื่อม Service layer ใน Phase 2–3)
3. **Host Cap:** จำนวน Usable hosts ต่อการประเมินต้องไม่เกิน `MAX_ASSESSMENT_HOSTS` (ค่าเริ่มต้น `64`)

---

## 4. Non-Offensive Guarantees (ข้อจำกัดเชิงป้องกัน — ห้ามโจมตี)

NetGuard ยึดหลัก **Non-Intrusive Defensive Visibility** โดยมีข้อห้ามเด็ดขาดดังนี้:
- **No Exploitation:** ไม่มี Exploit payloads, Buffer overflow checks, หรือ Post-exploitation modules
- **No Brute-Force / Credential Stuffing:** ไม่มีการเดารหัสผ่าน SSH, HTTP, SMB หรือบริการใดๆ
- **No Denial-of-Service (DoS) / Flooding:** ไม่ส่ง Traffic ปริมาณสูงเพื่อทำให้ระบบเป้าหมายหยุดทำงาน; มี Timeout และ Host cap กำกับทุกงาน
- **Allowed Assessment Actions Only:**
  - `demo` engine: จำลองผลลัพธ์จากข้อมูล Demo profile โดยไม่ส่ง Packet ออกนอกระบบ
  - `tcp_socket` engine (Phase 3): ตรวจสอบ TCP Connect handshake เฉพาะพอร์ตมาตรฐานตาม List ที่กำหนดภายใต้ Timeout
  - `nmap` engine (Phase 3): ใช้เฉพาะ Discovery / Service Version flags ที่ไม่รุกราน เช่น `-sT -sV --top-ports` หรือพอร์ตที่ระบุ พร้อม `-Pn` / `-T3` ภายใต้ Timeout (ห้ามใช้ `--script exploit`, `--script brute`, หรือ Aggressive DoS scripts)

---

## 5. Safe Subprocess Execution (`shell=False`)

สำหรับการเรียกใช้เครื่องมือภายนอก เช่น `nmap` (Planned Phase 3):
- ใช้ `asyncio.create_subprocess_exec` หรือ `subprocess.run(..., shell=False)` **เท่านั้น**
- **ห้ามใช้ `shell=True`** และห้ามต่อ String เพื่อส่งเข้า Shell
- ส่ง Argument เป็น List ของ Token ที่ผ่านการ Validate และ Escape แล้ว (`target_ip` ผ่าน `ipaddress` normalization)
- มี `asyncio.wait_for(..., timeout=settings.assessment_timeout_seconds)` กำกับเสมอ และยุติ Process ทันทีเมื่อหมดเวลา (คืน `504 ASSESSMENT_TIMEOUT`)

---

## 6. Honest Technical Limitations (ข้อจำกัดของเครื่องมือที่ต้องระบุชัดเจน)

> [!IMPORTANT]
> **Open Ports $\neq$ Confirmed Exploitable Vulnerabilities**

รายงานและการแสดงผลของ NetGuard ต้องสื่อสารข้อเท็จจริงทางเทคนิคอย่างซื่อสัตย์เสมอ:
1. การตรวจพบ **Open Port** หรือ **Unexpected Service** (เช่น พบ Port `23/telnet` หรือ `21/ftp` เปิดอยู่) เป็นเพียง **Exposure / Configuration Risk Indicator** ไม่ใช่การยืนยันว่าเครื่องเป้าหมายถูก Compromise หรือมีช่องโหว่ที่ Exploitable แน่นอน
2. NetGuard **ไม่ได้ทำการตรวจสอบ Patch Level เชิงลึก (Authenticated Patch Audit)** หรือ **Vulnerability Exploitation**
3. ใน `DEMO_MODE=true` ผล Monitoring และ Assessment เป็นข้อมูลจำลองเชิงโครงสร้างเพื่อการทดสอบระบบและสาธิตสถาปัตยกรรมเท่านั้น
4. รายงานทุกฉบับที่ส่งออก (`report_include_limitations=true`) จะแนบหัวข้อ **Scope & Methodology Limitations** กำกับไว้เสมอ
