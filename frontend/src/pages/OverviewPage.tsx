import { Suspense, lazy, useCallback, useEffect, useState } from 'react'
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Clock,
  HelpCircle,
  RefreshCw,
  Server,
  ShieldAlert,
  WifiOff,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import { DeviceDetailDrawer } from '../components/ui/DeviceDetailDrawer'
import { NetworkTopologyHero } from '../components/ui/NetworkTopologyHero'
import { EmptyState, ErrorState, LoadingState } from '../components/ui/StateViews'
import { StatusBadge } from '../components/ui/StatusBadge'
import { useToast } from '../components/ui/ToastProvider'
import { useAppMode } from '../context/ModeContext'
import { apiClient } from '../services/api'
import type { AlertItem, Device, MonitoringSummary, OverviewMetrics } from '../types/api'
import { extractErrorMessage, formatMetricNumber } from '../utils/format'

const DeviceStatusChart = lazy(() =>
  import('../components/ui/Charts').then((m) => ({ default: m.DeviceStatusChart })),
)
const LatencyLineChart = lazy(() =>
  import('../components/ui/Charts').then((m) => ({ default: m.LatencyLineChart })),
)
const PacketLossChart = lazy(() =>
  import('../components/ui/Charts').then((m) => ({ default: m.PacketLossChart })),
)
const AvailabilityAreaChart = lazy(() =>
  import('../components/ui/Charts').then((m) => ({ default: m.AvailabilityAreaChart })),
)

export function OverviewPage() {
  const {
    demoMode,
    health,
    latencyThresholdMs,
    packetLossThresholdPct,
    setDemoModeOverride,
    refreshSummaryMeta,
  } = useAppMode()
  const { pushToast } = useToast()

  const [summary, setSummary] = useState<MonitoringSummary | null>(null)
  const [metrics, setMetrics] = useState<OverviewMetrics | null>(null)
  const [alerts, setAlerts] = useState<AlertItem[]>([])
  const [devices, setDevices] = useState<Device[]>([])
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [runningCheck, setRunningCheck] = useState(false)
  const [actingAlertId, setActingAlertId] = useState<number | null>(null)
  const [autoRefreshSeconds, setAutoRefreshSeconds] = useState<number>(0)
  const [drawerDevice, setDrawerDevice] = useState<Device | null>(null)

  const loadData = useCallback(
    async (silent = false) => {
      if (silent) {
        setRefreshing(true)
      } else {
        setLoading(true)
      }
      setError(null)
      try {
        const [summaryRes, metricsRes, alertsRes, devicesRes] = await Promise.all([
          apiClient.getMonitoringSummary(),
          apiClient.getOverviewMetrics({ limit: 40 }),
          apiClient.listAlerts({ page: 1, per_page: 5 }),
          apiClient.listDevices({ page: 1, per_page: 8 }),
        ])
        setSummary(summaryRes)
        setMetrics(metricsRes)
        setAlerts(alertsRes.data)
        setDevices(devicesRes.data)
        setDemoModeOverride(summaryRes.demo_mode)
        void refreshSummaryMeta()
      } catch (err) {
        if (!silent) {
          setError(extractErrorMessage(err))
        }
      } finally {
        setLoading(false)
        setRefreshing(false)
      }
    },
    [setDemoModeOverride, refreshSummaryMeta],
  )

  useEffect(() => {
    void loadData(false)
  }, [loadData])

  useEffect(() => {
    if (autoRefreshSeconds <= 0) return
    const timer = window.setInterval(() => {
      void loadData(true)
    }, autoRefreshSeconds * 1000)
    return () => window.clearInterval(timer)
  }, [autoRefreshSeconds, loadData])

  const handleRunMonitoring = async () => {
    setRunningCheck(true)
    try {
      const res = await apiClient.runMonitoring({})
      pushToast({
        variant: 'success',
        title: 'Monitoring check completed',
        description: `Checked ${res.checked_count} device(s); ${res.alerts_triggered} alert(s) triggered.`,
      })
      await loadData(true)
    } catch (err) {
      pushToast({
        variant: 'error',
        title: 'Monitoring check failed',
        description: extractErrorMessage(err),
      })
    } finally {
      setRunningCheck(false)
    }
  }

  const handleAlertAction = async (alertId: number, action: 'acknowledge' | 'resolve') => {
    setActingAlertId(alertId)
    try {
      const updated =
        action === 'acknowledge'
          ? await apiClient.acknowledgeAlert(alertId)
          : await apiClient.resolveAlert(alertId)
      setAlerts((prev) => prev.map((a) => (a.id === alertId ? updated : a)))
      pushToast({
        variant: 'success',
        title: action === 'acknowledge' ? 'Alert acknowledged' : 'Alert resolved',
      })
      void apiClient
        .getMonitoringSummary()
        .then((s) => {
          setSummary(s)
          void refreshSummaryMeta()
        })
        .catch(() => {})
    } catch (err) {
      pushToast({
        variant: 'error',
        title: `Failed to ${action} alert`,
        description: extractErrorMessage(err),
      })
    } finally {
      setActingAlertId(null)
    }
  }

  if (loading) {
    return <LoadingState message="Loading network overview..." />
  }

  if (error) {
    return <ErrorState title="Failed to load overview" message={error} onRetry={() => void loadData(false)} />
  }

  const kpis = [
    {
      label: 'Total Devices',
      value: summary ? String(summary.total_devices) : 'N/A',
      subtitle: 'Registered inventory assets',
      to: '/devices',
      icon: Server,
      accent: 'text-[#8CEB34]',
    },
    {
      label: 'Online Devices',
      value: summary ? String(summary.online_devices) : 'N/A',
      subtitle: 'Healthy probe response',
      to: '/devices',
      icon: CheckCircle2,
      accent: 'text-[#8CEB34]',
    },
    {
      label: 'Degraded Devices',
      value: summary ? String(summary.degraded_devices) : 'N/A',
      subtitle: 'Threshold warning state',
      to: '/monitoring',
      icon: AlertTriangle,
      accent: 'text-amber-400',
    },
    {
      label: 'Offline Devices',
      value: summary ? String(summary.offline_devices) : 'N/A',
      subtitle: 'Unreachable on last probe',
      to: '/monitoring',
      icon: WifiOff,
      accent: 'text-rose-400',
    },
    {
      label: 'Unknown Devices',
      value: summary ? String(summary.unknown_devices) : 'N/A',
      subtitle: 'Awaiting initial probe',
      to: '/devices',
      icon: HelpCircle,
      accent: 'text-zinc-400',
    },
    {
      label: 'Network Availability',
      value: formatMetricNumber(summary?.network_availability_pct, '%', 2),
      subtitle: 'Excludes monitoring_failed',
      to: '/monitoring',
      icon: Activity,
      accent: 'text-[#8CEB34]',
    },
    {
      label: 'Average Latency',
      value: formatMetricNumber(summary?.average_latency_ms, ' ms', 1),
      subtitle: `Threshold: ${latencyThresholdMs} ms`,
      to: '/monitoring',
      icon: Clock,
      accent: 'text-[#8CEB34]',
    },
    {
      label: 'Packet Loss',
      value: formatMetricNumber(summary?.average_packet_loss_pct, '%', 2),
      subtitle: `Threshold: ${packetLossThresholdPct}%`,
      to: '/monitoring',
      icon: Activity,
      accent: 'text-amber-400',
    },
    {
      label: 'Active Alerts / Open Findings',
      value: summary
        ? `${summary.active_alerts_count} / ${summary.open_findings_count}`
        : 'N/A',
      subtitle: 'Deduplicated alerts & findings',
      to: '/alerts',
      icon: ShieldAlert,
      accent: 'text-rose-400',
    },
  ]

  const series = metrics?.series ?? []

  return (
    <div className="space-y-6">
      {/* SecuNet-inspired Obsidian Cyber-Grid Topology Hero */}
      <NetworkTopologyHero
        devices={devices}
        totalDevices={summary?.total_devices ?? devices.length}
        demoMode={demoMode}
        health={health}
        lastUpdatedAt={summary?.last_updated_at ?? null}
        runningCheck={runningCheck}
        onRunMonitoring={() => void handleRunMonitoring()}
        onSelectDevice={setDrawerDevice}
      />

      {/* Telemetry Controls Strip */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-white/[0.08] bg-[#12151B] px-4 py-3">
        <div className="flex items-center gap-2 text-xs text-zinc-400">
          <span
            className={`h-2 w-2 rounded-full ${
              autoRefreshSeconds > 0 ? 'bg-[#8CEB34] shadow-[0_0_8px_#8CEB34]' : 'bg-zinc-600'
            }`}
          />
          <span>
            {autoRefreshSeconds > 0
              ? `Live auto-refresh every ${autoRefreshSeconds}s`
              : 'Auto-refresh paused'}
          </span>
          {refreshing && <span className="text-[#8CEB34]">· Updating...</span>}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <label htmlFor="overview-autorefresh" className="text-xs text-zinc-400">
            Auto-refresh:
          </label>
          <select
            id="overview-autorefresh"
            value={autoRefreshSeconds}
            onChange={(e) => setAutoRefreshSeconds(Number(e.target.value))}
            aria-label="Overview auto-refresh interval"
            className="rounded-full border border-white/10 bg-[#0B0D11] px-3 py-1.5 text-xs text-zinc-100 focus:border-[#8CEB34] focus:outline-none"
          >
            <option value={0}>Off</option>
            <option value={15}>15s</option>
            <option value={30}>30s</option>
            <option value={60}>60s</option>
          </select>

          <button
            type="button"
            onClick={() => void loadData(true)}
            className="inline-flex items-center gap-1.5 rounded-full border border-white/10 bg-[#0B0D11] px-3.5 py-1.5 text-xs font-semibold text-zinc-200 hover:border-white/25 hover:bg-white/[0.06]"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${refreshing ? 'animate-spin text-[#8CEB34]' : ''}`} />
            Refresh
          </button>
        </div>
      </div>

      {/* KPI Cards Grid (including Unknown Devices) */}
      <section
        aria-label="Key Performance Indicators"
        className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3"
      >
        {kpis.map((kpi) => {
          const Icon = kpi.icon
          return (
            <Link
              key={kpi.label}
              to={kpi.to}
              className="group rounded-2xl border border-white/[0.08] bg-[#12151B] p-4 transition-colors hover:border-[#8CEB34]/40 hover:bg-[#161A22]"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-zinc-400 group-hover:text-zinc-200">
                  {kpi.label}
                </span>
                <Icon className={`h-4 w-4 ${kpi.accent}`} />
              </div>
              <p className="tabular-mono mt-2 text-2xl font-bold text-white">{kpi.value}</p>
              <p className="mt-1 text-[11px] text-zinc-500">{kpi.subtitle}</p>
            </Link>
          )
        })}
      </section>

      {/* 4 Charts Grid */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="min-w-0 rounded-2xl border border-white/[0.08] bg-[#12151B] p-5">
          <h2 className="mb-3 text-sm font-semibold text-zinc-100">Device Status Distribution</h2>
          <Suspense fallback={<div className="h-64 animate-pulse rounded-xl bg-white/[0.03]" />}>
            <DeviceStatusChart
              online={summary?.online_devices ?? 0}
              degraded={summary?.degraded_devices ?? 0}
              offline={summary?.offline_devices ?? 0}
              unknown={summary?.unknown_devices ?? 0}
            />
          </Suspense>
        </div>

        <div className="min-w-0 rounded-2xl border border-white/[0.08] bg-[#12151B] p-5">
          <h2 className="mb-3 text-sm font-semibold text-zinc-100">Latency Trend (ms)</h2>
          {series.length > 0 ? (
            <Suspense fallback={<div className="h-64 animate-pulse rounded-xl bg-white/[0.03]" />}>
              <LatencyLineChart series={series} thresholdMs={latencyThresholdMs} />
            </Suspense>
          ) : (
            <EmptyState
              title="No latency samples yet"
              description="Run a monitoring check to populate latency trend points."
            />
          )}
        </div>

        <div className="min-w-0 rounded-2xl border border-white/[0.08] bg-[#12151B] p-5">
          <h2 className="mb-3 text-sm font-semibold text-zinc-100">Packet Loss (%)</h2>
          {series.length > 0 ? (
            <Suspense fallback={<div className="h-64 animate-pulse rounded-xl bg-white/[0.03]" />}>
              <PacketLossChart series={series} thresholdPct={packetLossThresholdPct} />
            </Suspense>
          ) : (
            <EmptyState
              title="No packet loss samples yet"
              description="Packet loss telemetry will appear after monitoring cycles run."
            />
          )}
        </div>

        <div className="min-w-0 rounded-2xl border border-white/[0.08] bg-[#12151B] p-5">
          <h2 className="mb-3 text-sm font-semibold text-zinc-100">Availability Trend (%)</h2>
          {series.length > 0 ? (
            <Suspense fallback={<div className="h-64 animate-pulse rounded-xl bg-white/[0.03]" />}>
              <AvailabilityAreaChart series={series} />
            </Suspense>
          ) : (
            <EmptyState
              title="No availability history yet"
              description="Observable samples (excluding monitoring_failed) determine availability."
            />
          )}
        </div>
      </section>

      {/* Recent Alerts & Quick Inventory */}
      <section className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <div className="min-w-0 rounded-2xl border border-white/[0.08] bg-[#12151B] p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-zinc-100">Recent Alerts</h2>
            <Link to="/alerts" className="text-xs font-medium text-[#8CEB34] hover:underline">
              View all
            </Link>
          </div>

          {alerts.length === 0 ? (
            <EmptyState
              title="No alerts recorded"
              description="Threshold violations or offline transitions will generate deduplicated alerts here."
            />
          ) : (
            <div className="space-y-3">
              {alerts.map((alert) => (
                <div
                  key={alert.id}
                  className="flex flex-col gap-3 rounded-xl border border-white/[0.08] bg-[#0B0D11] p-3.5 sm:flex-row sm:items-center sm:justify-between"
                >
                  <div className="min-w-0 space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <StatusBadge value={alert.severity} kind="severity" />
                      <StatusBadge value={alert.status} kind="alert" />
                      {alert.occurrence_count > 1 && (
                        <span className="tabular-mono rounded-full border border-[#8CEB34]/30 bg-[#8CEB34]/10 px-2 py-0.5 text-[10px] font-semibold text-[#8CEB34]">
                          x{alert.occurrence_count}
                        </span>
                      )}
                    </div>
                    <p className="truncate text-sm font-medium text-zinc-100">{alert.title}</p>
                    <p className="text-xs text-zinc-400 line-clamp-2">{alert.message}</p>
                  </div>
                  <div className="flex shrink-0 items-center gap-2">
                    {alert.status === 'new' && (
                      <button
                        type="button"
                        disabled={actingAlertId === alert.id}
                        onClick={() => void handleAlertAction(alert.id, 'acknowledge')}
                        className="rounded-full border border-sky-500/40 bg-sky-500/15 px-3 py-1 text-xs font-semibold text-sky-200 hover:bg-sky-500/25 disabled:opacity-50"
                      >
                        Acknowledge
                      </button>
                    )}
                    {alert.status !== 'resolved' && (
                      <button
                        type="button"
                        disabled={actingAlertId === alert.id}
                        onClick={() => void handleAlertAction(alert.id, 'resolve')}
                        className="rounded-full border border-[#8CEB34]/40 bg-[#8CEB34]/15 px-3 py-1 text-xs font-semibold text-[#9EF24B] hover:bg-[#8CEB34]/25 disabled:opacity-50"
                      >
                        Resolve
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="min-w-0 rounded-2xl border border-white/[0.08] bg-[#12151B] p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-zinc-100">Device Inventory Snapshot</h2>
            <Link to="/devices" className="text-xs font-medium text-[#8CEB34] hover:underline">
              Manage devices
            </Link>
          </div>

          {devices.length === 0 ? (
            <EmptyState
              title="No devices in inventory"
              description="Add devices manually or discover hosts within an authorized scope."
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-white/[0.08] text-zinc-400">
                    <th className="pb-2 font-medium">Name</th>
                    <th className="pb-2 font-medium">IP Address</th>
                    <th className="pb-2 font-medium">Status</th>
                    <th className="pb-2 text-right font-medium">Latency</th>
                    <th className="pb-2 text-right font-medium">Loss</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/[0.06]">
                  {devices.map((device) => (
                    <tr
                      key={device.id}
                      onClick={() => setDrawerDevice(device)}
                      className="cursor-pointer transition-colors hover:bg-white/[0.04]"
                    >
                      <td className="py-2.5 pr-3 font-medium text-zinc-100">{device.name}</td>
                      <td className="tabular-mono py-2.5 pr-3 text-zinc-300">
                        {device.ip_address}
                      </td>
                      <td className="py-2.5 pr-3">
                        <StatusBadge value={device.status} />
                      </td>
                      <td className="tabular-mono py-2.5 pr-3 text-right text-zinc-300">
                        {formatMetricNumber(device.last_latency_ms, ' ms')}
                      </td>
                      <td className="tabular-mono py-2.5 text-right text-zinc-300">
                        {formatMetricNumber(device.last_packet_loss_pct, '%')}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </section>

      <DeviceDetailDrawer device={drawerDevice} onClose={() => setDrawerDevice(null)} />
    </div>
  )
}
