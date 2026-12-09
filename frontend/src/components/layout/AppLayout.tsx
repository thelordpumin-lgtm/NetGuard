import { useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import {
  Activity,
  Bell,
  ChevronLeft,
  ChevronRight,
  FileBarChart2,
  History,
  LayoutDashboard,
  Menu,
  Server,
  Settings as SettingsIcon,
  ShieldAlert,
  ShieldCheck,
  X,
} from 'lucide-react'
import { useAppMode } from '../../context/ModeContext'

interface NavItem {
  to: string
  label: string
  icon: typeof LayoutDashboard
}

const NAV_ITEMS: NavItem[] = [
  { to: '/', label: 'Overview', icon: LayoutDashboard },
  { to: '/devices', label: 'Devices', icon: Server },
  { to: '/monitoring', label: 'Network Monitoring', icon: Activity },
  { to: '/assessments', label: 'Security Assessment', icon: ShieldAlert },
  { to: '/alerts', label: 'Alerts', icon: Bell },
  { to: '/reports', label: 'Reports', icon: FileBarChart2 },
  { to: '/audit-logs', label: 'Audit Logs', icon: History },
  { to: '/settings', label: 'Settings', icon: SettingsIcon },
]

export function AppLayout() {
  const { demoMode, health } = useAppMode()
  const [collapsed, setCollapsed] = useState(false)
  const [mobileOpen, setMobileOpen] = useState(false)
  const location = useLocation()

  const activeNav = NAV_ITEMS.find((item) =>
    item.to === '/' ? location.pathname === '/' : location.pathname.startsWith(item.to),
  )

  const renderNavLinks = (isCollapsed: boolean, onNavigate?: () => void) => (
    <nav aria-label="Primary Navigation" className="flex-1 space-y-1 px-3 py-4">
      {NAV_ITEMS.map((item) => {
        const Icon = item.icon
        return (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === '/'}
            onClick={onNavigate}
            title={isCollapsed ? item.label : undefined}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                isActive
                  ? 'border border-blue-500/40 bg-blue-600/20 text-blue-300'
                  : 'border border-transparent text-slate-300 hover:bg-slate-800/70 hover:text-slate-100'
              } ${isCollapsed ? 'justify-center px-2' : ''}`
            }
          >
            <Icon className="h-4 w-4 shrink-0" />
            {!isCollapsed && <span className="truncate">{item.label}</span>}
          </NavLink>
        )
      })}
    </nav>
  )

  return (
    <div className="flex min-h-screen bg-[#0B1120] text-slate-100">
      {/* Desktop Sidebar */}
      <aside
        className={`no-print hidden lg:flex lg:flex-col lg:shrink-0 border-r border-[#334155] bg-[#111827] transition-[width] duration-150 ${
          collapsed ? 'w-[72px]' : 'w-64'
        }`}
      >
        <div className="flex h-16 items-center justify-between border-b border-[#334155] px-4">
          <div className="flex items-center gap-2.5 overflow-hidden">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-blue-600/20 text-cyan-400 border border-cyan-500/30">
              <ShieldCheck className="h-5 w-5" />
            </div>
            {!collapsed && (
              <div className="min-w-0">
                <p className="truncate text-sm font-bold tracking-tight text-white">NetGuard</p>
                <p className="truncate text-[11px] text-slate-400">Network Audit Suite</p>
              </div>
            )}
          </div>
          <button
            type="button"
            onClick={() => setCollapsed((c) => !c)}
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            className="rounded-md p-1 text-slate-400 hover:bg-slate-800 hover:text-slate-100"
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>
        </div>

        {renderNavLinks(collapsed)}

        {!collapsed && (
          <div className="border-t border-[#334155] px-4 py-3 text-[11px] text-slate-400">
            <div className="flex items-center justify-between">
              <span>API Status</span>
              <span className={health?.database ? 'text-emerald-400 font-medium' : 'text-slate-400'}>
                {health ? `${health.status} (${health.database})` : 'checking...'}
              </span>
            </div>
            <div className="mt-1 flex items-center justify-between">
              <span>Nmap Engine</span>
              <span className="tabular-mono text-slate-300">
                {health?.nmap_available ? 'available' : 'fallback'}
              </span>
            </div>
          </div>
        )}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="no-print fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-950/70 backdrop-blur-xs"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-10 flex w-64 flex-col border-r border-[#334155] bg-[#111827]">
            <div className="flex h-16 items-center justify-between border-b border-[#334155] px-4">
              <div className="flex items-center gap-2.5">
                <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-blue-600/20 text-cyan-400 border border-cyan-500/30">
                  <ShieldCheck className="h-5 w-5" />
                </div>
                <div>
                  <p className="text-sm font-bold text-white">NetGuard</p>
                  <p className="text-[11px] text-slate-400">Network Audit Suite</p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                aria-label="Close navigation menu"
                className="rounded-md p-1 text-slate-400 hover:bg-slate-800 hover:text-slate-100"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            {renderNavLinks(false, () => setMobileOpen(false))}
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="no-print sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b border-[#334155] bg-[#111827]/95 px-4 backdrop-blur-xs sm:px-6">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation menu"
              className="rounded-lg border border-[#334155] bg-[#1E293B] p-2 text-slate-200 hover:bg-slate-700 lg:hidden"
            >
              <Menu className="h-4 w-4" />
            </button>
            <div className="min-w-0">
              <h1 className="truncate text-base font-semibold text-slate-100 sm:text-lg">
                {activeNav?.label ?? 'NetGuard'}
              </h1>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {health && (
              <span className="hidden md:inline-flex items-center gap-1.5 rounded-md border border-[#334155] bg-[#1E293B] px-2.5 py-1 text-xs text-slate-300">
                <span
                  className={`h-2 w-2 rounded-full ${
                    health.scheduler_running ? 'bg-emerald-400' : 'bg-slate-500'
                  }`}
                />
                Scheduler: {health.scheduler_running ? 'Active' : 'Paused'}
              </span>
            )}

            <span
              data-testid="global-mode-badge"
              className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-bold tracking-wide ${
                demoMode
                  ? 'border-cyan-500/50 bg-cyan-500/15 text-cyan-300'
                  : 'border-amber-500/50 bg-amber-500/15 text-amber-300'
              }`}
            >
              <span
                className={`h-2 w-2 rounded-full ${demoMode ? 'bg-cyan-400' : 'bg-amber-400'}`}
              />
              {demoMode ? 'DEMO DATA MODE (RFC 5737)' : 'AUTHORIZED LAB MODE'}
            </span>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6">
          <div className="mx-auto max-w-7xl">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  )
}
