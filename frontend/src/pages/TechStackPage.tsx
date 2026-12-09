import {
  CheckCircle2,
  Container,
  Cpu,
  Database,
  GitBranch,
  Globe,
  Layers,
  Monitor,
  Network,
  Package,
  ShieldCheck,
  Terminal,
} from 'lucide-react'
import { useAppMode } from '../context/ModeContext'

type TechStatus = 'active' | 'migration_ready' | 'ci_ready' | 'pending_admin' | 'local_active'

interface TechItem {
  name: string
  version: string
  role: string
  details: string
  status: TechStatus
  statusLabel: string
}

interface TechGroup {
  title: string
  subtitle: string
  icon: typeof Cpu
  items: TechItem[]
}

const STATUS_BADGE_MAP: Record<TechStatus, string> = {
  active: 'border-[#8CEB34]/40 bg-[#8CEB34]/15 text-[#9EF24B]',
  local_active: 'border-[#8CEB34]/40 bg-[#8CEB34]/15 text-[#9EF24B]',
  migration_ready: 'border-sky-500/40 bg-sky-500/15 text-sky-300',
  ci_ready: 'border-cyan-500/40 bg-cyan-500/15 text-cyan-300',
  pending_admin: 'border-amber-500/40 bg-amber-500/15 text-amber-300',
}

export function TechStackPage() {
  const { health, demoMode } = useAppMode()

  const groups: TechGroup[] = [
    {
      title: 'Backend & Core Runtime',
      subtitle: 'API server, typed validation, and isolated Python dependency management',
      icon: Cpu,
      items: [
        {
          name: 'Python',
          version: '3.12.5',
          role: 'Core Backend Language',
          details: 'Powers FastAPI endpoints, asyncio monitoring scheduler, ScopeGuard, and assessment engines.',
          status: 'active',
          statusLabel: 'Active',
        },
        {
          name: 'pip',
          version: '26.3 (venv)',
          role: 'Python Package Manager',
          details: 'Isolated inside backend/.venv with exact pinned dependencies in requirements.txt and requirements-dev.txt.',
          status: 'active',
          statusLabel: 'Active',
        },
        {
          name: 'FastAPI',
          version: '0.166.0',
          role: 'REST API Framework (/api/v1)',
          details: 'Provides 27 OpenAPI-documented endpoints, lifespan scheduler hooks, and standardized JSON error envelopes.',
          status: 'active',
          statusLabel: 'Active',
        },
        {
          name: 'Pydantic & Uvicorn',
          version: '2.14.4 / 0.56.0',
          role: 'Schema Validation & ASGI Server',
          details: 'Validates IPv4/IPv6/CIDR/MAC inputs and serves the local FastAPI app on 127.0.0.1:8000.',
          status: 'active',
          statusLabel: 'Active',
        },
      ],
    },
    {
      title: 'Database & Persistence Layer',
      subtitle: '10 relational tables designed for local MVP simplicity and seamless PostgreSQL upgrade',
      icon: Database,
      items: [
        {
          name: 'SQLite',
          version: '3.45.3 (Python built-in)',
          role: 'MVP Operational Database',
          details: 'Zero-setup local persistence with WAL journal mode and strict PRAGMA foreign_keys=ON.',
          status: 'active',
          statusLabel: 'Active (MVP)',
        },
        {
          name: 'PostgreSQL',
          version: 'SQLAlchemy 2.1.10 Ready',
          role: 'Production Database Target',
          details: 'All 10 ORM models use dialect-portable SQLAlchemy 2.x types and switch via DATABASE_URL.',
          status: 'migration_ready',
          statusLabel: 'Ready for Migration',
        },
      ],
    },
    {
      title: 'Frontend & Data Visualization',
      subtitle: 'Obsidian-Grid + Acid-Lime single-page dashboard and component testing',
      icon: Monitor,
      items: [
        {
          name: 'Node.js',
          version: 'v24.18.0',
          role: 'Frontend Build & Test Runtime',
          details: 'Runs Vite dev/production bundler, TypeScript compiler, and Vitest test runner.',
          status: 'active',
          statusLabel: 'Active',
        },
        {
          name: 'npm',
          version: '11.16.0',
          role: 'Frontend Package Manager',
          details: 'Manages reproducible frontend packages locked via frontend/package-lock.json.',
          status: 'active',
          statusLabel: 'Active',
        },
        {
          name: 'React + TypeScript + Vite',
          version: 'React 19 / TS 5.9 / Vite 8',
          role: 'SPA Architecture & Code-Splitting',
          details: 'Lazy-loaded 9-route React Router application with strict TypeScript contracts and API proxy.',
          status: 'active',
          statusLabel: 'Active',
        },
        {
          name: 'Tailwind CSS + Recharts + Lucide',
          version: 'TW v4 / Recharts 2.15',
          role: 'Design System & Telemetry Charts',
          details: 'Renders dark Obsidian surfaces, Acid-Lime accents, threshold reference lines, and SVG topology hub.',
          status: 'active',
          statusLabel: 'Active',
        },
      ],
    },
    {
      title: 'Network Monitoring & OS Tools',
      subtitle: 'Safe, non-offensive probes bounded by server-side ScopeGuard allowlists',
      icon: Network,
      items: [
        {
          name: 'Windows Tools',
          version: 'PING.EXE / ARP.EXE / nslookup',
          role: 'Native OS Network Probes',
          details: 'Invoked with validated IPs and shell=False subprocess arguments for Authorized Lab ICMP checks.',
          status: 'active',
          statusLabel: 'Active',
        },
        {
          name: 'Python asyncio TCP Probes',
          version: 'Built-in stdlib asyncio',
          role: 'TCP Reachability & Fallback Scan',
          details: 'Measures TCP handshake RTT in ms and provides bounded fallback port observation without raw sockets.',
          status: 'active',
          statusLabel: 'Active',
        },
        {
          name: 'Nmap',
          version: health?.nmap_available ? 'Detected on Host' : '7.80+ (Fallback Ready)',
          role: 'Authorized Service Fingerprinting',
          details: health?.nmap_available
            ? `Nmap detected at ${health.nmap_path ?? 'system PATH'} for safe -sT -sV -oX assessment scans.`
            : 'Adapter implemented (-sT -sV -Pn -oX -). Currently using Demo/TCP fallback until installed with Admin UAC.',
          status: health?.nmap_available ? 'active' : 'pending_admin',
          statusLabel: health?.nmap_available ? 'Available' : 'Fallback / Pending Admin Install',
        },
      ],
    },
    {
      title: 'Version Control, Containers & QA',
      subtitle: 'Reproducible environments, automated verification, and CI/CD pipelines',
      icon: Container,
      items: [
        {
          name: 'Git',
          version: '2.56.1',
          role: 'Local Version Control',
          details: 'Tracks NetGuard on branch main with .gitignore rules preventing .env, .db, or secret commits.',
          status: 'local_active',
          statusLabel: 'Active (Local)',
        },
        {
          name: 'GitHub',
          version: 'Actions CI + gh CLI 2.106',
          role: 'CI Pipeline & Remote Hosting',
          details: 'Configured in .github/workflows/ci.yml for pytest, tsc, vite build, and vitest; awaiting remote publish approval.',
          status: 'ci_ready',
          statusLabel: 'CI Ready / Publish Pending',
        },
        {
          name: 'Docker & Docker Compose',
          version: 'Compose v2 Specs Ready',
          role: 'Containerized Deployment',
          details: 'backend/Dockerfile, frontend/Dockerfile, nginx.conf, and localhost-bound docker-compose.yml ready; Docker Desktop install requires Admin UAC.',
          status: 'pending_admin',
          statusLabel: 'Configured / Desktop Pending',
        },
        {
          name: 'Pytest & Vitest',
          version: 'Pytest 9.2 / Vitest 5.1',
          role: 'Automated Testing Suites',
          details: 'Verifies ScopeGuard rules, persistence, monitoring math, alert deduplication, React components, and UI states.',
          status: 'active',
          statusLabel: 'Active',
        },
      ],
    },
  ]

  return (
    <div className="space-y-6">
      {/* Cyber-Grid Hero Summary */}
      <section className="bg-cyber-grid relative overflow-hidden rounded-3xl border border-white/10 px-6 py-7 shadow-[0_20px_50px_rgba(0,0,0,0.6)]">
        <div className="pointer-events-none absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-[#8CEB34]/40 to-transparent" />
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="space-y-2">
            <span className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-[#12151B] px-3 py-1 text-[11px] font-medium text-zinc-300">
              <Layers className="h-3.5 w-3.5 text-[#8CEB34]" />
              NetGuard Engineering Stack &amp; Runtime Provenance
            </span>
            <h2 className="text-2xl font-bold tracking-tight text-white">
              Built With Modern <span className="text-[#8CEB34]">Full-Stack &amp; Network</span> Tooling
            </h2>
            <p className="max-w-3xl text-xs text-zinc-400 sm:text-sm">
              Transparent inventory of every language, package manager, database, OS networking utility,
              container spec, and testing framework powering this NetGuard web application.
            </p>
          </div>

          {/* Live Telemetry Snapshot */}
          <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4 lg:w-[460px]">
            <div className="rounded-2xl border border-white/[0.08] bg-[#12151B]/90 px-3.5 py-2.5">
              <p className="text-[10px] font-semibold uppercase tracking-wider text-zinc-400">API</p>
              <p className="tabular-mono mt-1 text-xs font-bold text-[#8CEB34]">
                {health ? `${health.status} v${health.version}` : 'offline'}
              </p>
            </div>
            <div className="rounded-2xl border border-white/[0.08] bg-[#12151B]/90 px-3.5 py-2.5">
              <p className="text-[10px] font-semibold uppercase tracking-wider text-zinc-400">Database</p>
              <p className="tabular-mono mt-1 text-xs font-bold text-zinc-100">
                {health ? `SQLite (${health.database})` : 'N/A'}
              </p>
            </div>
            <div className="rounded-2xl border border-white/[0.08] bg-[#12151B]/90 px-3.5 py-2.5">
              <p className="text-[10px] font-semibold uppercase tracking-wider text-zinc-400">Mode</p>
              <p className="mt-1 text-xs font-bold text-zinc-100">
                {demoMode ? 'RFC 5737 Demo' : 'Authorized Lab'}
              </p>
            </div>
            <div className="rounded-2xl border border-white/[0.08] bg-[#12151B]/90 px-3.5 py-2.5">
              <p className="text-[10px] font-semibold uppercase tracking-wider text-zinc-400">Nmap</p>
              <p className="mt-1 text-xs font-bold text-zinc-100">
                {health?.nmap_available ? 'Ready' : 'Fallback Mode'}
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Categorized Stack Grid */}
      <div className="space-y-6">
        {groups.map((group) => {
          const GroupIcon = group.icon
          return (
            <section
              key={group.title}
              className="rounded-2xl border border-white/[0.08] bg-[#12151B] p-5 space-y-4"
            >
              <div className="flex items-start gap-3">
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-[#8CEB34]/30 bg-[#8CEB34]/10 text-[#8CEB34]">
                  <GroupIcon className="h-4 w-4" />
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-white">{group.title}</h3>
                  <p className="text-xs text-zinc-400">{group.subtitle}</p>
                </div>
              </div>

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                {group.items.map((item) => (
                  <div
                    key={item.name}
                    className="rounded-xl border border-white/[0.08] bg-[#0B0D11] p-4 transition-colors hover:border-white/20"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div>
                        <h4 className="text-sm font-bold text-zinc-100">{item.name}</h4>
                        <p className="text-xs font-medium text-zinc-400">{item.role}</p>
                      </div>
                      <span
                        className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide ${STATUS_BADGE_MAP[item.status]}`}
                      >
                        {item.statusLabel}
                      </span>
                    </div>

                    <p className="mt-2.5 text-xs leading-relaxed text-zinc-300">{item.details}</p>

                    <div className="mt-3 flex items-center gap-1.5 text-[11px] text-zinc-400">
                      <Package className="h-3.5 w-3.5 text-zinc-500" />
                      <span className="tabular-mono text-zinc-200">{item.version}</span>
                    </div>
                  </div>
                ))}
              </div>
            </section>
          )
        })}
      </div>

      {/* Honest Project Phase & Portfolio Completion Footer */}
      <section className="rounded-2xl border border-white/[0.08] bg-[#12151B] p-5">
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
          <div className="space-y-2.5">
            <div className="flex items-center gap-2 text-sm font-semibold text-white">
              <CheckCircle2 className="h-4 w-4 text-[#8CEB34]" />
              Engineering Delivery Status: Phases 0–6 Complete
            </div>
            <p className="text-xs leading-relaxed text-zinc-300">
              All planned software phases are built and verified locally: 10-table SQLite/PostgreSQL-ready
              schema, 27 FastAPI endpoints, ScopeGuard allowlist enforcement, ICMP/TCP/Demo monitoring,
              authorized assessment &amp; rule-based findings, deduplicated alerts, CSV/Print reports,
              Docker/CI specs, and 18 project documentation files.
            </p>
          </div>

          <div className="space-y-2.5 rounded-xl border border-white/[0.08] bg-[#0B0D11] p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-white">
                <ShieldCheck className="h-4 w-4 text-[#8CEB34]" />
                Portfolio Completion Checklist
              </span>
              <span className="tabular-mono rounded-full border border-[#8CEB34]/40 bg-[#8CEB34]/15 px-2.5 py-0.5 text-[11px] font-bold text-[#9EF24B]">
                6 / 10 Verified
              </span>
            </div>
            <div className="grid grid-cols-1 gap-1.5 text-[11px] text-zinc-400 sm:grid-cols-2">
              <span className="inline-flex items-center gap-1.5">
                <Terminal className="h-3.5 w-3.5 text-amber-400" />
                Owner Code Walkthrough Review
              </span>
              <span className="inline-flex items-center gap-1.5">
                <Monitor className="h-3.5 w-3.5 text-amber-400" />
                Real Browser Screenshots
              </span>
              <span className="inline-flex items-center gap-1.5">
                <GitBranch className="h-3.5 w-3.5 text-amber-400" />
                GitHub Remote Publish (On Approval)
              </span>
              <span className="inline-flex items-center gap-1.5">
                <Globe className="h-3.5 w-3.5 text-amber-400" />
                Demo Video Recording
              </span>
            </div>
          </div>
        </div>
      </section>
    </div>
  )
}
