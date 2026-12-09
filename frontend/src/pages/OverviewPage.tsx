import { useCallback, useEffect, useState } from 'react'
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Clock,
  Play,
  RefreshCw,
  Server,
  ShieldAlert,
  WifiOff,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import {
  AvailabilityAreaChart,
  DeviceStatusChart,
  LatencyLineChart,
  PacketLossChart,
} from '../components/ui/Charts'
import { EmptyState, ErrorState, LoadingState } from '../components/ui/StateViews'
import { StatusBadge } from '../components/ui/StatusBadge'
import { useToast } from '../components/ui/ToastProvider'
import { useAppMode } from '../context/ModeContext'
import { apiClient } from '../services/api'
import type { AlertItem, Device, MonitoringSummary, OverviewMetrics } from '../types/api'
import { extractErrorMessage, formatMetricNumber, formatTimestamp } from '../utils/format'

export function OverviewPage() {
  const { setDemoModeOverride } = useAppMode()
  const { pushToast } = useToast()

  const [summary, setSummary] = useState<MonitoringSummary | null>(null)
  const [metrics, setMetrics] = useState<OverviewMetrics | null>(null)
  const [alerts, setAlerts] = useState<AlertItem[]>([])
  const [devices, setDevices] = useState<Device[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [runningCheck, setRunningCheck] = useState(false)
  const [actingAlertId, setActingAlertId] = useState<number | null>(null)

  const loadData = useCallback(async () => {
    setLoading(true)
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
    } catch (err) {
      setError(extractErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [setDemoModeOverride])

  useEffect(() => {
    void loadData()
  }, [loadData])

  const handleRunMonitoring = async () => {
    setRunningCheck(true)
    try {
      const res = await apiClient.runMonitoring({})
      pushToast({
        variant: 'success',
        title: 'Monitoring check completed',
        description: `Checked ${res.checked_count} device(s); ${res.alerts_triggered} alert(s) triggered.`,
      })
      await loadData()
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
      void apiClient.getMonitoringSummary().then(setSummary).catch(() => {})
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
    return <ErrorState title="Failed to load overview" message={error} onRetry={loadData} />
  }

  const kpis = [
    {
      label: 'Total Devices',
      value: summary ? String(summary.total_devices) : 'N/A',
      icon: Server,
      accent: 'text-blue-400',
    },
    {
      label: 'Online Devices',
      value: summary ? String(summary.online_devices) : 'N/A',
      icon: CheckCircle2,
      accent: 'text-emerald-400',
    },
    {
      label: 'Degraded Devices',
      value: summary ? String(summary.degraded_devices) : 'N/A',
      icon: AlertTriangle,
      accent: 'text-amber-400',
    },
    {
      label: 'Offline Devices',
      value: summary ? String(summary.offline_devices) : 'N/A',
      icon: WifiOff,
      accent: 'text-rose-400',
    },
    {
      label: 'Network Availability',
      value: formatMetricNumber(summary?.network_availability_pct, '%', 2),
      icon: Activity,
      accent: 'text-cyan-400',
    },
    {
      label: 'Average Latency',
      value: formatMetricNumber(summary?.average_latency_ms, ' ms', 1),
      icon: Clock,
      accent: 'text-blue-400',
    },
    {
      label: 'Packet Loss',
      value: formatMetricNumber(summary?.average_packet_loss_pct, '%', 2),
      icon: Activity,
      accent: 'text-amber-400',
    },
    {
      label: 'Active Alerts / Open Findings',
      value: summary
        ? `${summary.active_alerts_count} / ${summary.open_findings_count}`
        : 'N/A',
      icon: ShieldAlert,
      accent: 'text-rose-400',
    },
  ]

  const series = metrics?.series ?? []

  return (
    <div className="space-y-6">
      {/* Header Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-xs text-slate-400">
            Last updated:{' '}
            <span className="tabular-mono text-slate-300">
              {formatTimestamp(summary?.last_updated_at)}
            </span>
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => void loadData()}
            className="inline-flex items-center gap-2 rounded-lg border border-[#334155] bg-[#1E293B] px-3 py-2 text-xs font-semibold text-slate-200 hover:bg-slate-700"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </button>
          <button
            type="button"
            onClick={() => void handleRunMonitoring()}
            disabled={runningCheck}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-500 disabled:opacity-50"
          >
            <Play className="h-3.5 w-3.5" />
            {runningCheck ? 'Running Check...' : 'Run Monitoring Check'}
          </button>
        </div>
      </div>

      {/* 8 KPI Cards */}
      <section aria-label="Key Performance Indicators" className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {kpis.map((kpi) => {
          const Icon = kpi.icon
          return (
            <div
              key={kpi.label}
              className="rounded-xl border border-[#334155] bg-[#1E293B] p-4"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-400">{kpi.label}</span>
                <Icon className={`h-4 w-4 ${kpi.accent}`} />
              </div>
              <p className="tabular-mono mt-2 text-2xl font-bold text-slate-100">{kpi.value}</p>
            </div>
          )
        })}
      </section>

      {/* 4 Charts Grid */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-[#334155] bg-[#1E293B] p-5">
          <h2 className="mb-3 text-sm font-semibold text-slate-100">Device Status Distribution</h2>
          <DeviceStatusChart
            online={summary?.online_devices ?? 0}
            degraded={summary?.degraded_devices ?? 0}
            offline={summary?.offline_devices ?? 0}
            unknown={summary?.unknown_devices ?? 0}
          />
        </div>

        <div className="rounded-xl border border-[#334155] bg-[#1E293B] p-5">
          <h2 className="mb-3 text-sm font-semibold text-slate-100">Latency Trend (ms)</h2>
          {series.length > 0 ? (
            <LatencyLineChart series={series} />
          ) : (
            <EmptyState
              title="No latency samples yet"
              description="Run a monitoring check to populate latency trend points."
            />
          )}
        </div>

        <div className="rounded-xl border border-[#334155] bg-[#1E293B] p-5">
          <h2 className="mb-3 text-sm font-semibold text-slate-100">Packet Loss (%)</h2>
          {series.length > 0 ? (
            <PacketLossChart series={series} />
          ) : (
            <EmptyState
              title="No packet loss samples yet"
              description="Packet loss telemetry will appear after monitoring cycles run."
            />
          )}
        </div>

        <div className="rounded-xl border border-[#334155] bg-[#1E293B] p-5">
          <h2 className="mb-3 text-sm font-semibold text-slate-100">Availability Trend (%)</h2>
          {series.length > 0 ? (
            <AvailabilityAreaChart series={series} />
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
        <div className="rounded-xl border border-[#334155] bg-[#1E293B] p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-100">Recent Alerts</h2>
            <Link to="/alerts" className="text-xs font-medium text-cyan-400 hover:text-cyan-300">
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
                  className="flex flex-col gap-3 rounded-lg border border-[#334155] bg-[#111827] p-3.5 sm:flex-row sm:items-center sm:justify-between"
                >
                  <div className="min-w-0 space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <StatusBadge value={alert.severity} kind="severity" />
                      <StatusBadge value={alert.status} kind="alert" />
                      {alert.occurrence_count > 1 && (
                        <span className="tabular-mono rounded bg-slate-800 px-1.5 py-0.5 text-[11px] text-cyan-300">
                          x{alert.occurrence_count}
                        </span>
                      )}
                    </div>
                    <p className="truncate text-sm font-medium text-slate-100">{alert.title}</p>
                    <p className="text-xs text-slate-400 line-clamp-2">{alert.message}</p>
                  </div>
                  <div className="flex shrink-0 items-center gap-2">
                    {alert.status === 'new' && (
                      <button
                        type="button"
                        disabled={actingAlertId === alert.id}
                        onClick={() => void handleAlertAction(alert.id, 'acknowledge')}
                        className="rounded-md border border-cyan-500/40 bg-cyan-500/15 px-2.5 py-1 text-xs font-semibold text-cyan-200 hover:bg-cyan-500/25 disabled:opacity-50"
                      >
                        Acknowledge
                      </button>
                    )}
                    {alert.status !== 'resolved' && (
                      <button
                        type="button"
                        disabled={actingAlertId === alert.id}
                        onClick={() => void handleAlertAction(alert.id, 'resolve')}
                        className="rounded-md border border-emerald-500/40 bg-emerald-500/15 px-2.5 py-1 text-xs font-semibold text-emerald-200 hover:bg-emerald-500/25 disabled:opacity-50"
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

        <div className="rounded-xl border border-[#334155] bg-[#1E293B] p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-100">Device Inventory Snapshot</h2>
            <Link to="/devices" className="text-xs font-medium text-cyan-400 hover:text-cyan-300">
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
                  <tr className="border-b border-[#334155] text-slate-400">
                    <th className="pb-2 font-medium">Name</th>
                    <th className="pb-2 font-medium">IP Address</th>
                    <th className="pb-2 font-medium">Status</th>
                    <th className="pb-2 text-right font-medium">Latency</th>
                    <th className="pb-2 text-right font-medium">Loss</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#334155]/70">
                  {devices.map((device) => (
                    <tr key={device.id} className="hover:bg-slate-800/40">
                      <td className="py-2.5 pr-3 font-medium text-slate-100">{device.name}</td>
                      <td className="tabular-mono py-2.5 pr-3 text-slate-300">
                        {device.ip_address}
                      </td>
                      <td className="py-2.5 pr-3">
                        <StatusBadge value={device.status} />
                      </td>
                      <td className="tabular-mono py-2.5 pr-3 text-right text-slate-300">
                        {formatMetricNumber(device.last_latency_ms, ' ms')}
                      </td>
                      <td className="tabular-mono py-2.5 text-right text-slate-300">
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
    </div>
  )
}
