import { useCallback, useEffect, useState } from 'react'
import { Bell, Check, CheckCheck, RefreshCw } from 'lucide-react'
import { Pagination } from '../components/ui/Pagination'
import { EmptyState, ErrorState, LoadingState } from '../components/ui/StateViews'
import { StatusBadge } from '../components/ui/StatusBadge'
import { useToast } from '../components/ui/ToastProvider'
import { apiClient } from '../services/api'
import type { AlertItem, PaginationMeta } from '../types/api'
import { extractErrorMessage, formatMetricNumber, formatTimestamp } from '../utils/format'

export function AlertsPage() {
  const { pushToast } = useToast()

  const [alerts, setAlerts] = useState<AlertItem[]>([])
  const [meta, setMeta] = useState<PaginationMeta>({
    total: 0,
    page: 1,
    per_page: 20,
    total_pages: 1,
  })
  const [statusFilter, setStatusFilter] = useState('')
  const [typeFilter, setTypeFilter] = useState('')
  const [severityFilter, setSeverityFilter] = useState('')
  const [page, setPage] = useState(1)

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [actingId, setActingId] = useState<number | null>(null)

  const loadAlerts = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await apiClient.listAlerts({
        status: statusFilter || undefined,
        alert_type: typeFilter || undefined,
        severity: severityFilter || undefined,
        page,
        per_page: 20,
      })
      setAlerts(res.data)
      setMeta(res.meta)
    } catch (err) {
      setError(extractErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [statusFilter, typeFilter, severityFilter, page])

  useEffect(() => {
    void loadAlerts()
  }, [loadAlerts])

  const handleAction = async (id: number, action: 'acknowledge' | 'resolve') => {
    setActingId(id)
    try {
      const updated =
        action === 'acknowledge'
          ? await apiClient.acknowledgeAlert(id)
          : await apiClient.resolveAlert(id)
      setAlerts((prev) => prev.map((a) => (a.id === id ? updated : a)))
      pushToast({
        variant: 'success',
        title: action === 'acknowledge' ? 'Alert acknowledged' : 'Alert resolved',
        description: updated.title,
      })
    } catch (err) {
      pushToast({
        variant: 'error',
        title: `Failed to ${action} alert`,
        description: extractErrorMessage(err),
      })
    } finally {
      setActingId(null)
    }
  }

  return (
    <div className="space-y-6">
      {/* Filters */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#334155] bg-[#1E293B] p-4">
        <div className="flex flex-wrap items-center gap-3">
          <select
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value)
              setPage(1)
            }}
            aria-label="Filter by alert status"
            className="rounded-lg border border-[#334155] bg-[#0B1120] px-3 py-2 text-xs text-slate-100"
          >
            <option value="">All Statuses</option>
            <option value="new">New</option>
            <option value="acknowledged">Acknowledged</option>
            <option value="resolved">Resolved</option>
          </select>

          <select
            value={typeFilter}
            onChange={(e) => {
              setTypeFilter(e.target.value)
              setPage(1)
            }}
            aria-label="Filter by alert type"
            className="rounded-lg border border-[#334155] bg-[#0B1120] px-3 py-2 text-xs text-slate-100"
          >
            <option value="">All Alert Types</option>
            <option value="device_unavailable">Device Unavailable</option>
            <option value="monitoring_failure">Monitoring Failure</option>
            <option value="high_latency">High Latency</option>
            <option value="packet_loss">Packet Loss</option>
          </select>

          <select
            value={severityFilter}
            onChange={(e) => {
              setSeverityFilter(e.target.value)
              setPage(1)
            }}
            aria-label="Filter by alert severity"
            className="rounded-lg border border-[#334155] bg-[#0B1120] px-3 py-2 text-xs text-slate-100"
          >
            <option value="">All Severities</option>
            <option value="critical">Critical</option>
            <option value="warning">Warning</option>
            <option value="info">Info</option>
          </select>
        </div>

        <button
          type="button"
          onClick={() => void loadAlerts()}
          className="inline-flex items-center gap-1.5 rounded-lg border border-[#334155] bg-[#111827] px-3 py-2 text-xs font-semibold text-slate-200 hover:bg-slate-700"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh
        </button>
      </div>

      {loading ? (
        <LoadingState message="Loading alerts..." />
      ) : error ? (
        <ErrorState title="Failed to load alerts" message={error} onRetry={loadAlerts} />
      ) : alerts.length === 0 ? (
        <EmptyState
          title="No alerts match the current filters"
          description="Deduplicated alerts are triggered when monitored devices exceed thresholds or become unreachable."
          icon={<Bell className="h-5 w-5" />}
        />
      ) : (
        <div className="space-y-3">
          {alerts.map((alert) => (
            <div
              key={alert.id}
              className="rounded-xl border border-[#334155] bg-[#1E293B] p-4 transition-colors hover:border-slate-600"
            >
              <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <StatusBadge value={alert.severity} kind="severity" />
                    <StatusBadge value={alert.status} kind="alert" />
                    <span className="rounded border border-[#334155] bg-[#0B1120] px-2 py-0.5 text-[11px] font-medium text-slate-300">
                      {alert.alert_type.replace(/_/g, ' ')}
                    </span>
                    <span
                      data-testid={`occurrence-badge-${alert.id}`}
                      className="tabular-mono rounded-md border border-cyan-500/40 bg-cyan-500/10 px-2 py-0.5 text-[11px] font-semibold text-cyan-300"
                    >
                      Occurrences: {alert.occurrence_count}
                    </span>
                  </div>

                  <h3 className="text-sm font-semibold text-slate-100">{alert.title}</h3>
                  <p className="text-xs text-slate-300">{alert.message}</p>

                  <div className="flex flex-wrap items-center gap-4 pt-1 text-[11px] text-slate-400">
                    {alert.device_name && (
                      <span>
                        Device: <strong className="text-slate-200">{alert.device_name}</strong>
                        {(alert.device_ip ?? alert.ip_address)
                          ? ` (${alert.device_ip ?? alert.ip_address})`
                          : ''}
                      </span>
                    )}
                    {alert.metric_value !== null && (
                      <span className="tabular-mono">
                        Observed: {formatMetricNumber(alert.metric_value)} / Threshold:{' '}
                        {formatMetricNumber(alert.threshold_value)}
                      </span>
                    )}
                    <span className="tabular-mono">
                      Last Triggered: {formatTimestamp(alert.last_triggered_at)}
                    </span>
                  </div>
                </div>

                <div className="flex shrink-0 items-center gap-2">
                  {alert.status === 'new' && (
                    <button
                      type="button"
                      disabled={actingId === alert.id}
                      onClick={() => void handleAction(alert.id, 'acknowledge')}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/40 bg-cyan-500/15 px-3 py-1.5 text-xs font-semibold text-cyan-200 hover:bg-cyan-500/25 disabled:opacity-50"
                    >
                      <Check className="h-3.5 w-3.5" />
                      Acknowledge
                    </button>
                  )}
                  {alert.status !== 'resolved' && (
                    <button
                      type="button"
                      disabled={actingId === alert.id}
                      onClick={() => void handleAction(alert.id, 'resolve')}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-500/40 bg-emerald-500/15 px-3 py-1.5 text-xs font-semibold text-emerald-200 hover:bg-emerald-500/25 disabled:opacity-50"
                    >
                      <CheckCheck className="h-3.5 w-3.5" />
                      Resolve
                    </button>
                  )}
                </div>
              </div>
            </div>
          ))}
          <Pagination meta={meta} onPageChange={setPage} />
        </div>
      )}
    </div>
  )
}
