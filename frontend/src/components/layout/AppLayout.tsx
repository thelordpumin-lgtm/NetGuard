import { Suspense, useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import { LoadingState } from '../ui/StateViews'
import {
  Activity,
  Bell,
  ChevronLeft,
  ChevronRight,
  FileBarChart2,
  History,
  Layers,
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
  isAlerts?: boolean
}

const NAV_ITEMS: NavItem[] = [
  { to: '/', label: 'Overview', icon: LayoutDashboard },
  { to: '/devices', label: 'Devices', icon: Server },
  { to: '/monitoring', label: 'Network Monitoring', icon: Activity },
  { to: '/assessments', label: 'Security Assessment', icon: ShieldAlert },
  { to: '/alerts', label: 'Alerts', icon: Bell, isAlerts: true },
  { to: '/reports', label: 'Reports', icon: FileBarChart2 },
  { to: '/audit-logs', label: 'Audit Logs', icon: History },
  { to: '/settings', label: 'Settings', icon: SettingsIcon },
  { to: '/tech-stack', label: 'Tech Stack', icon: Layers },
]

export function AppLayout() {
  const { demoMode, health, activeAlertsCount } = useAppMode()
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
        const showAlertBadge = Boolean(item.isAlerts && activeAlertsCount > 0)
        return (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === '/'}
            onClick={onNavigate}
            title={isCollapsed ? item.label : undefined}
            className={({ isActive }) =>
              `relative flex items-center gap-3 rounded-xl text-sm font-medium transition-colors ${
                isActive
                  ? 'border border-[#8CEB34]/40 bg-[#8CEB34]/10 text-[#8CEB34]'
                  : 'border border-transparent text-zinc-400 hover:bg-white/[0.04] hover:text-zinc-100'
              } ${isCollapsed ? 'mx-auto h-10 w-10 justify-center p-0' : 'px-3 py-2.5'}`
            }
          >
            <Icon className="h-4 w-4 shrink-0" />
            {!isCollapsed && (
              <>
                <span className="flex-1 truncate">{item.label}</span>
                {showAlertBadge && (
                  <span className="tabular-mono rounded-full bg-rose-500/20 border border-rose-500/40 px-2 py-0.5 text-[10px] font-bold text-rose-300">
                    {activeAlertsCount}
                  </span>
                )}
              </>
            )}
            {isCollapsed && showAlertBadge && (
              <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-rose-500 ring-2 ring-[#0A0C10]" />
            )}
          </NavLink>
        )
      })}
    </nav>
  )

  return (
    <div className="flex min-h-screen overflow-x-clip bg-[#060709] text-zinc-100">
      {/* Desktop Sidebar */}
      <aside
        className={`no-print relative hidden lg:flex lg:flex-col lg:shrink-0 border-r border-white/[0.08] bg-[#0A0C10] transition-[width] duration-150 ${
          collapsed ? 'w-[72px]' : 'w-64'
        }`}
      >
        <button
          type="button"
          onClick={() => setCollapsed((c) => !c)}
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          className="absolute -right-3 top-5 z-20 flex h-6 w-6 items-center justify-center rounded-full border border-white/15 bg-[#12151B] text-zinc-300 shadow-md transition-colors hover:border-[#8CEB34]/60 hover:text-[#8CEB34]"
        >
          {collapsed ? <ChevronRight className="h-3.5 w-3.5" /> : <ChevronLeft className="h-3.5 w-3.5" />}
        </button>

        <div
          className={`flex h-16 items-center border-b border-white/[0.08] ${
            collapsed ? 'justify-center px-2' : 'px-4'
          }`}
        >
          <div className="flex items-center gap-2.5 overflow-hidden">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-[#8CEB34]/35 bg-[#8CEB34]/15 text-[#8CEB34]">
              <ShieldCheck className="h-5 w-5" />
            </div>
            {!collapsed && (
              <div className="min-w-0">
                <p className="truncate text-sm font-bold tracking-tight text-white">NetGuard</p>
                <p className="truncate text-[11px] text-zinc-400">Network Audit Suite</p>
              </div>
            )}
          </div>
        </div>

        {renderNavLinks(collapsed)}

        {!collapsed && (
          <div className="border-t border-white/[0.08] px-4 py-3 text-[11px] text-zinc-400">
            <div className="flex items-center justify-between">
              <span>API Status</span>
              <span className={health?.database ? 'text-[#8CEB34] font-medium' : 'text-zinc-400'}>
                {health ? `${health.status} (${health.database})` : 'checking...'}
              </span>
            </div>
            <div className="mt-1 flex items-center justify-between">
              <span>Nmap Engine</span>
              <span className="tabular-mono text-zinc-300">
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
            className="fixed inset-0 bg-black/75 backdrop-blur-xs"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-10 flex w-64 flex-col border-r border-white/[0.08] bg-[#0A0C10]">
            <div className="flex h-16 items-center justify-between border-b border-white/[0.08] px-4">
              <div className="flex items-center gap-2.5">
                <div className="flex h-9 w-9 items-center justify-center rounded-xl border border-[#8CEB34]/35 bg-[#8CEB34]/15 text-[#8CEB34]">
                  <ShieldCheck className="h-5 w-5" />
                </div>
                <div>
                  <p className="text-sm font-bold text-white">NetGuard</p>
                  <p className="text-[11px] text-zinc-400">Network Audit Suite</p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                aria-label="Close navigation menu"
                className="rounded-lg p-1 text-zinc-400 hover:bg-white/[0.06] hover:text-white"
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
        <header className="no-print sticky top-0 z-30 px-3 pt-3 pb-2 sm:px-6 sm:pt-4">
          <div className="mx-auto flex max-w-7xl items-center justify-between gap-2 rounded-full bg-white px-3 py-1.5 text-[#090B0E] shadow-[0_8px_30px_rgba(0,0,0,0.5)] sm:px-4">
            <div className="flex min-w-0 items-center gap-2.5">
              <button
                type="button"
                onClick={() => setMobileOpen(true)}
                aria-label="Open navigation menu"
                className="rounded-full border border-zinc-200 bg-zinc-100 p-1.5 text-[#090B0E] hover:bg-zinc-200 lg:hidden"
              >
                <Menu className="h-4 w-4" />
              </button>
              <span className="hidden h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[#090B0E] text-[#8CEB34] sm:inline-flex">
                <ShieldCheck className="h-4 w-4" />
              </span>
              <h1 className="truncate text-sm font-bold tracking-tight text-[#090B0E] sm:text-base">
                {activeNav?.label ?? 'NetGuard'}
              </h1>
            </div>

            <div className="flex shrink-0 items-center gap-2">
              {health && (
                <span className="hidden md:inline-flex items-center gap-1.5 rounded-full border border-zinc-200 bg-zinc-100 px-2.5 py-1 text-[11px] font-medium text-zinc-700">
                  <span
                    className={`h-2 w-2 rounded-full ${
                      health.scheduler_running ? 'bg-emerald-500' : 'bg-zinc-400'
                    }`}
                  />
                  Scheduler: {health.scheduler_running ? 'Active' : 'Paused'}
                </span>
              )}

              <span
                data-testid="global-mode-badge"
                className="inline-flex items-center gap-1.5 rounded-full bg-[#090B0E] px-2.5 py-1 text-[10px] font-bold tracking-wide text-white sm:px-3 sm:text-xs"
              >
                <span
                  className={`h-2 w-2 shrink-0 rounded-full ${
                    demoMode
                      ? 'bg-[#8CEB34] shadow-[0_0_8px_#8CEB34]'
                      : 'bg-amber-400 shadow-[0_0_8px_#F59E0B]'
                  }`}
                />
                <span className="truncate max-w-[125px] sm:max-w-none">
                  {demoMode ? 'DEMO DATA MODE (RFC 5737)' : 'AUTHORIZED LAB MODE'}
                </span>
              </span>
            </div>
          </div>
        </header>

        <main className="min-w-0 flex-1 p-3 sm:p-6">
          <div className="mx-auto w-full min-w-0 max-w-7xl">
            <Suspense fallback={<LoadingState message="Loading view..." />}>
              <Outlet />
            </Suspense>
          </div>
        </main>
      </div>
    </div>
  )
}
