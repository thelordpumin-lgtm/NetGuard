# NetGuard — Clean Installation Guide (คู่มือการติดตั้งตั้งแต่ต้น)

> **Supported Platforms:** Windows 10/11 (PowerShell) · Linux / macOS (Bash) · Docker Compose (Optional)  
> **Safety Default:** System initializes with `DEMO_MODE=true` (`192.0.2.0/24` RFC 5737 Demo Lab).

---

## 1. Prerequisites (ข้อกำหนดเบื้องต้น)

| Tool | Required Version | Purpose |
| :--- | :--- | :--- |
| **Python** | `3.12+` (Tested on `3.12.5`) | Backend FastAPI + SQLAlchemy + Pytest runtime |
| **Node.js & npm** | `Node 24+`, `npm 11+` | Frontend Vite + React 19 + TypeScript + Vitest |
| **Git** | `2.40+` | Version control |
| **Nmap** *(Optional)* | Latest stable | Service version fingerprinting (`-sT -sV`); without Nmap, NetGuard uses `demo` or `tcp_socket` fallback cleanly |
| **Docker Desktop** *(Optional)* | Latest | Containerized execution via `docker-compose.yml` |

---

## 2. Step-by-Step Local Setup (Windows PowerShell)

### Step 1: Clone Repository & Configure Environment
```powershell
cd C:\Users\<your-user>\Projects\NetGuard
Copy-Item .env.example .env
```
ตรวจสอบค่าเริ่มต้นใน `.env`:
- `DEMO_MODE=true` (ปลอดภัยสำหรับทดสอบและสาธิต)
- `DATABASE_URL=sqlite:///./netguard.db`
- `APP_HOST=127.0.0.1`, `APP_PORT=8000`
- `CORS_ORIGINS=http://127.0.0.1:5173,http://localhost:5173`

### Step 2: Provision Python Virtual Environment & Backend Dependencies
```powershell
python -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install --upgrade pip
.\backend\.venv\Scripts\pip.exe install -r backend\requirements-dev.txt
```
*(สำหรับ Production-only ที่ไม่ต้องการ `pytest` / `httpx` สามารถใช้ `backend\requirements.txt`)*

### Step 3: Install Frontend Dependencies
```powershell
cd frontend
npm ci
cd ..
```

### Step 4: Verify Installation Before First Launch
```powershell
# Backend test suite
.\backend\.venv\Scripts\pytest.exe -v backend\tests

# Frontend typecheck, build, and Vitest
cd frontend
npx tsc --noEmit
npm run build
npx vitest run
cd ..
```

---

## 3. Running NetGuard Locally

### Terminal 1 — Backend API (`http://127.0.0.1:8000`)
```powershell
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
```
เมื่อ Backend เริ่มทำงานครั้งแรก `lifespan` จะรัน `init_db()` และ `seed_defaults()` สร้างไฟล์ SQLite (`netguard.db`), Default Settings, `RFC 5737 Demo Lab` (`192.0.2.0/24`), 6 Demo Devices, และ `Default Demo Lab Monitor` อัตโนมัติ

- **Swagger / OpenAPI UI:** `http://127.0.0.1:8000/docs`
- **Health Check:** `http://127.0.0.1:8000/api/v1/health`

### Terminal 2 — Frontend Dashboard (`http://127.0.0.1:5173`)
```powershell
cd frontend
npm run dev
```
เปิดเบราว์เซอร์ไปที่ `http://127.0.0.1:5173` (Vite proxy จะส่ง `/api/*` ไปยัง `http://127.0.0.1:8000` ให้อัตโนมัติ)

---

## 4. Linux / macOS Quick Setup
```bash
cp .env.example .env
python3 -m venv backend/.venv
backend/.venv/bin/pip install -r backend/requirements-dev.txt
(cd frontend && npm ci)

# Terminal 1 (Backend)
(cd backend && .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload)

# Terminal 2 (Frontend)
(cd frontend && npm run dev)
```

---

## 5. Optional: Installing Nmap & Docker Desktop (Administrator PowerShell on Windows)

> [!NOTE]
> บน Windows การติดตั้ง `Nmap` (พร้อม Npcap) และ `Docker Desktop` จำเป็นต้องเปิด **PowerShell as Administrator** เนื่องจาก Windows UAC

```powershell
# Run in Administrator PowerShell:
winget install --id Insecure.Nmap -e
winget install --id Docker.DockerDesktop -e
```
หลังติดตั้ง Nmap และรีสตาร์ท Shell แล้ว ตรวจสอบที่ `GET /api/v1/health`:
- ค่า `nmap_available` จะเปลี่ยนเป็น `true` และ `nmap_path` จะแสดงตำแหน่ง `nmap.exe` โดยอัตโนมัติ (ผ่าน `detect_nmap_path()`)

---

## 6. Troubleshooting (การแก้ไขปัญหาที่พบบ่อย)

| Symptom | Cause | Resolution |
| :--- | :--- | :--- |
| **`sqlite3.OperationalError: database is locked`** | มี Process ค้างหรือเปิด DB พร้อมกันหลายตัว | ตรวจสอบว่ามี Uvicorn รันอยู่เพียงตัวเดียว; SQLite ใช้ WAL mode แล้ว |
| **Frontend shows `API Status: checking...` or Network Error** | Backend ยังไม่รันที่ `127.0.0.1:8000` | สตาร์ท `uvicorn` ใน `backend/` ก่อนเปิด `http://127.0.0.1:5173` |
| **Scope creation returns `403 SCOPE_DEMO_RANGE_REQUIRED`** | ระบบยังอยู่ใน `DEMO_MODE=true` แต่ใส่ IP นอก RFC 5737 (เช่น `192.168.1.0/24`) | ตั้ง `is_demo_scope=false` หรือเปลี่ยนไป `AUTHORIZED LAB MODE` ในหน้า `Settings` เฉพาะเมื่อทดสอบใน Lab ที่ได้รับอนุญาต |
| **Discovery returns `422 TARGET_TOO_LARGE`** | สั่ง Discovery `/24` (254 hosts) แต่ `max_hosts` ของ Scope ตั้งไว้ `64` | ใช้ Subnet `/26` (62 hosts) หรือ `/27` (30 hosts) เช่น `192.0.2.0/26` |
| **`nmap_available: false`** | ยังไม่ได้ติดตั้ง Nmap บนเครื่อง Host | ปกติสำหรับเครื่องที่ไม่มี Nmap — ระบบจะใช้ `demo` หรือ `tcp_socket` fallback โดยอัตโนมัติ |
