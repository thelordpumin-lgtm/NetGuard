# NetGuard — Technical & Operational Limitations (ข้อจำกัดทางเทคนิคและขอบเขตการใช้งาน)

> **Purpose:** เอกสารนี้อธิบายข้อจำกัดทางเทคนิคของ NetGuard อย่างตรงไปตรงมา สำหรับผู้ดูแลระบบ ผู้ตรวจสอบ และกรรมการประเมินผลงาน (Portfolio / Mentor Review) เพื่อป้องกันการตีความผลลัพธ์เกินจริง

---

## 1. ICMP Monitoring Limitations (ข้อจำกัดของการตรวจสอบด้วย ICMP)

การตรวจสอบสถานะอุปกรณ์ด้วย ICMP Echo Request (`ping`) มีข้อจำกัดสำคัญที่ต้องคำนึงถึง:

1. **Host Firewalls Dropping ICMP Echo Requests:**
   - ระบบปฏิบัติการจำนวนมาก (เช่น Windows Defender Firewall หรือ Linux `iptables`/`nftables`) มักตั้งค่า Default เป็น Block ICMP Echo Request ทำให้เครื่องที่ทำงานปกติอาจถูกแสดงผลเป็น `offline` หากพึ่งพา ICMP เพียงอย่างเดียว
   - *แนวทางบรรเทาใน NetGuard:* รองรับ `tcp` probe method (`probe_method="tcp"`, เช่น ทดสอบพอร์ต `22`, `80`, `443`) สำหรับอุปกรณ์ที่บล็อก ICMP
2. **Router & Switch ICMP Rate-Limiting / Control-Plane Deprioritization:**
   - อุปกรณ์เครือข่ายระดับ Core/Distribution (Cisco IOS, MikroTik, Juniper) ให้ความสำคัญกับ Control-plane ICMP ต่ำกว่า Data-plane forwarding (Control Plane Policing — CoPP) และอาจจำกัดอัตราตอบกลับ ICMP ทำให้ค่า Latency หรือ Packet Loss ที่วัดจาก ICMP ดูสูงกว่า Traffic ใช้งานจริงชั่วคราว
3. **Windows `PING.EXE` Millisecond Granularity:**
   - บนระบบปฏิบัติการ Windows คำสั่ง `ping` รายงานค่า RTT เป็นจำนวนเต็มมิลลิวินาที (เช่น `time<1ms` ซึ่ง NetGuard แปลงเป็น `0.5 ms` หรือ `time=1ms`) จึงไม่สามารถวัดความละเอียดระดับ Sub-millisecond (`< 1 ms`) ได้แม่นยำเท่าอุปกรณ์วัดระดับ Hardware หรือ Linux kernel timestamps
4. **Non-Admin Raw Socket Constraints:**
   - การสร้าง Raw ICMP Socket โดยตรงใน Python บน Windows/Linux มักต้องใช้สิทธิ์ Administrator หรือ `CAP_NET_RAW` ดังนั้น NetGuard จึงเรียกใช้ระบบ `ping` ผ่าน `asyncio.create_subprocess_exec(..., shell=False)` เพื่อความปลอดภัยตามหลัก Least Privilege ซึ่งขึ้นอยู่กับ Binary `ping` ของ OS Host
5. **ICMP Reachability $\neq$ Application Availability:**
   - การที่อุปกรณ์ตอบกลับ ICMP (`online`) ยืนยันได้เพียงว่า Network Stack (Layer 3) ของเครื่องปลายทางตอบสนองได้ **ไม่ได้ยืนยันว่า Web Server, Database, หรือ Application Service บนเครื่องนั้นทำงานปกติ** (เช่น Web server อาจค้างหรือคืน HTTP 500 แม้ Ping จะผ่าน)

---

## 2. Assessment & Port Scan Limitations (ข้อจำกัดของการประเมินและสแกนพอร์ต)

1. **Open Ports $\neq$ Confirmed Exploitable Vulnerabilities:**
   - การพบพอร์ตเปิด (เช่น `22/ssh`, `8080/http-proxy`, `23/telnet`) หรือบริการที่ไม่คาดคิด เป็นเพียง **Observational Evidence (หลักฐานเชิงสังเกตการณ์ด้าน Exposure/Configuration)** เท่านั้น
   - NetGuard **ไม่ได้ทำการโจมตี (No Exploitation)**, ไม่ได้ทดสอบ Authentication/Brute-Force และไม่ได้ตรวจสอบ Patch Level ภายในเครื่องเป้าหมาย ดังนั้นการพบพอร์ตเปิดหรือ Risk Rule Match จึงไม่ใช่การยืนยันว่าเครื่องเป้าหมายถูก Compromise หรือมีช่องโหว่ที่เจาะได้จริง
2. **`tcp_socket` Fallback Scanner Limitations:**
   - เมื่อไม่มี `nmap` หรือเลือกใช้ `tcp_socket` fallback ระบบจะทำเพียง **TCP Connect Handshake** บนรายการพอร์ตที่กำหนดไว้ล่วงหน้า:
     - **ไม่สามารถระบุ Service Version / Banner Fingerprinting เชิงลึก** ได้เทียบเท่า `nmap -sV`
     - **ไม่สามารถสแกน UDP Ports** (เช่น `53/udp`, `161/udp` SNMP) ได้อย่างน่าเชื่อถือ เนื่องจาก UDP ไม่มี Connection Handshake
3. **Host Tooling Availability (`nmap` & `docker`):**
   - ณ เครื่อง Local Windows ปัจจุบัน ยังไม่ได้ติดตั้งเครื่องมือภายนอก `nmap` และ `docker` (การติดตั้งจำเป็นต้องใช้สิทธิ์ Administrator PowerShell เนื่องจาก Windows UAC)
   - `detect_nmap_path()` จึงรายงาน `nmap_available=false` อย่างถูกต้อง และระบบจะใช้โหมด `demo` (เมื่อ `DEMO_MODE=true`) หรือ `tcp_socket` fallback (เมื่อ `DEMO_MODE=false` บน Scope ที่ได้รับอนุญาต) แทนโดยไม่ Crash
4. **No Authenticated Host Audit:**
   - NetGuard ประเมินเฉพาะมุมมอง Network Reachability & Port Exposure จากภายนอก ไม่ได้ใช้ Agent หรือ SSH/WinRM Credentials เพื่อตรวจสอบ Local packages, Kernel CVEs หรือ File permissions ภายในเครื่อง

---

## 3. Security & Scope Boundaries (ขอบเขตความปลอดภัยและสถาปัตยกรรม)

1. **Localhost-Only MVP (`127.0.0.1`) & Single-Operator Default:**
   - NetGuard MVP ผูกค่าเริ่มต้นไว้ที่ `APP_HOST=127.0.0.1` และ CORS สำหรับ Local dev (`127.0.0.1:5173`, `localhost:5173`) โดย **ยังไม่มี Authentication หรือ Role-Based Access Control (RBAC)** ใน Phase ปัจจุบัน
   - **คำเตือนการใช้งานจริง:** ห้าม Expose backend APIs ออกสู่เครือข่ายสาธารณะหรือ LAN ภายนอกโดยไม่มี Reverse Proxy + Authentication / TLS (วางแผนไว้ใน Post-MVP)
2. **Safe `DEMO_MODE=true` Default (RFC 5737):**
   - ระบบเริ่มต้นด้วย `DEMO_MODE=true` เสมอ และจำกัดขอบเขตเริ่มต้นไว้ที่ `192.0.2.0/24` (`RFC 5737 Demo Lab`) พร้อมอุปกรณ์จำลอง 6 เครื่องที่ไม่มี Real Credentials เพื่อป้องกันการส่ง Packet โดยไม่ได้ตั้งใจระหว่างการพัฒนาและสาธิต
3. **Strict Server-Side `ScopeGuard` Allowlist Enforcement:**
   - `ScopeGuard` (`backend/app/core/scope_guard.py`) บังคับตรวจสอบทุกคำขอฝั่ง Server (ไม่เชื่อถือการกรองจาก UI เพียงอย่างเดียว):
     - **Hard-Block (`403`):** Public/Global IPs, IPv6, Multicast (`224.0.0.0/4`), Link-Local (`169.254.0.0/16`), Unspecified (`0.0.0.0/8`), และ Reserved ranges
     - **No Auto-Allowed RFC 1918:** แม้เป็น Private IP (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`) ต้องถูกเพิ่มลง `authorized_scopes` แบบ Explicit, Active และมี Mode (`is_demo_scope`) ตรงกับระบบก่อนจึงจะรัน Probe/Assessment จริงได้
     - **Bounded Blast Radius:** จำกัดขนาด Subnet สูงสุด `/24` (ไม่เกิน `256` addresses) และ Host cap ต่อการรัน (`MAX_ASSESSMENT_HOSTS=64`) พร้อม `ASSESSMENT_TIMEOUT_SECONDS=30` และ Audit logging ทั้งกรณีอนุญาตและถูกปฏิเสธ
