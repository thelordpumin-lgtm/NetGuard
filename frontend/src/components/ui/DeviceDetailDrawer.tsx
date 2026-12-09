import { Suspense, lazy, useEffect, useState } from 'react'
import { Activity, ArrowUpRight, ShieldAlert, X } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useAppMode } from '../../context/ModeContext'
import { apiClient } from '../../services/api'
import type { Device, DeviceMetrics, OverviewSeriesPoint, SecurityFinding } from '../../types/api'
import { extractErrorMessage, formatDeviceTypeLabel, formatMetricNumber, formatTimestamp } from '../../utils/format'
import { EmptyState, ErrorState, LoadingState } from './StateViews'
import { StatusBadge } from './StatusBadge'

const LatencyLineChart = lazy(() =>
  import('./Charts').then((m) => ({ default: m.LatencyLineChart })),
)

interface DeviceDetailDrawerProps {
  device: Device | null
  onClose: () => void
}

export function DeviceDetailDrawer({ device, onClose }: DeviceDetailDrawerProps) {
  const { latencyThresholdMs } = useAppMode()
  const [metrics, setMetrics] = useState<DeviceMetrics | null>(null)
  const [findings, setFindings] = useState<SecurityFinding[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!device) return
    const handleKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', handleKey)
    return () => window.removeEventListener('keydown', handleKey)
  }, [device, onClose])

  useEffect(() => {
    if (!device) return
    let cancelled = false

    const loadDetails = async () => {
      setLoading(true)
      setError(null)
      try {
        const [metricsRes, findingsRes] = await Promise.all([
          apiClient.getDeviceMetrics(device.id, { limit: 30 }),
          apiClient.listFindings({ device_id: device.id, page: 1, per_page: 5 }),
        ])
        if (!cancelled) {
          setMetrics(metricsRes)
          setFindings(findingsRes.data)
        }
      } catch (err) {
        if (!cancelled) {
          setError(extractErrorMessage(err))
        }
      } finally {
        if (!cancelled) {
          setLoading(false)
        }
      }
    }

    void loadDetails()
    return () => {
      cancelled = true
    }
  }, [device])

  if (!device) return null

  const chartSeries: OverviewSeriesPoint[] = (metrics?.series ?? []).map((pt) => ({
    checked_at: pt.checked_at,
    avg_latency_ms: pt.latency_ms,
    packet_loss_pct: pt.packet_loss_pct,
    availability_pct:
      pt.status === 'online' || pt.status === 'degraded'
        ? 100
        : pt.status === 'offline'
          ? 0
          : null,
    online_count: pt.status === 'online' || pt.status === 'degraded' ? 1 : 0,
    offline_count: pt.status === 'offline' ? 1 : 0,
  }))

  return (
    <div
      className="no-print fixed inset-0 z-50 flex justify-end bg-black/75 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-label={`Device details for ${device.name}`}
    >
      <div className="fixed inset-0" onClick={onClose} />
      <aside className="relative z-10 flex h-full w-full max-w-xl flex-col border-l border-white/15 bg-[#0C0E12] shadow-2xl">
        {/* Header */}
        <div className="flex items-start justify-between gap-4 border-b border-white/[0.08] px-6 py-5">
          <div className="min-w-0 space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="truncate text-lg font-bold text-white">{device.name}</h2>
              <StatusBadge value={device.status} />
            </div>
            <p className="tabular-mono text-xs text-zinc-400">
              {device.ip_address}
              {device.hostname ? ` · ${device.hostname}` : ''}
              {device.mac_address ? ` · ${device.mac_address}` : ''}
            </p>
            <p className="text-[11px] text-zinc-500">
              Type: {formatDeviceTypeLabel(device.device_type)} · Last seen:{' '}
              <span className="tabular-mono text-zinc-400">
                {formatTimestamp(device.last_seen_at)}
              </span>
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close device drawer"
            className="rounded-full border border-white/10 bg-[#12151B] p-2 text-zinc-400 hover:bg-white/10 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 space-y-5 overflow-y-auto p-6">
          {loading ? (
            <LoadingState message="Loading device metrics and findings..." />
          ) : error ? (
            <ErrorState title="Unable to load device telemetry" message={error} />
          ) : (
            <>
              {/* Metrics KPI Row */}
              <div className="grid grid-cols-3 gap-3">
                <div className="rounded-2xl border border-white/[0.08] bg-[#12151B] p-3.5">
                  <p className="text-[11px] text-zinc-400">Availability</p>
                  <p className="tabular-mono mt-1 text-lg font-bold text-[#8CEB34]">
                    {formatMetricNumber(metrics?.availability_pct, '%', 2)}
                  </p>
                </div>
                <div className="rounded-2xl border border-white/[0.08] bg-[#12151B] p-3.5">
                  <p className="text-[11px] text-zinc-400">Avg Latency</p>
                  <p className="tabular-mono mt-1 text-lg font-bold text-zinc-100">
                    {formatMetricNumber(metrics?.avg_latency_ms, ' ms')}
                  </p>
                  <p className="tabular-mono text-[10px] text-zinc-500">
                    {formatMetricNumber(metrics?.min_latency_ms, '')} /{' '}
                    {formatMetricNumber(metrics?.max_latency_ms, ' ms')}
                  </p>
                </div>
                <div className="rounded-2xl border border-white/[0.08] bg-[#12151B] p-3.5">
                  <p className="text-[11px] text-zinc-400">Packet Loss</p>
                  <p className="tabular-mono mt-1 text-lg font-bold text-amber-300">
                    {formatMetricNumber(metrics?.avg_packet_loss_pct, '%', 2)}
                  </p>
                </div>
              </div>

              {/* Compact Latency Chart */}
              <div className="rounded-2xl border border-white/[0.08] bg-[#12151B] p-4">
                <div className="mb-2 flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Activity className="h-4 w-4 text-[#8CEB34]" />
                    <h3 className="text-xs font-semibold uppercase tracking-wide text-zinc-200">
                      Recent Latency History
                    </h3>
                  </div>
                  <span className="tabular-mono text-[11px] text-zinc-400">
                    {metrics?.observable_samples ?? 0} observable samples
                  </span>
                </div>
                {chartSeries.length > 0 ? (
                  <Suspense fallback={<LoadingState message="Loading latency chart..." />}>
                    <LatencyLineChart series={chartSeries} thresholdMs={latencyThresholdMs} />
                  </Suspense>
                ) : (
                  <EmptyState
                    title="No probe samples yet"
                    description="Run a monitoring check to record latency series for this device."
                  />
                )}
              </div>

              {/* Recent Findings */}
              <div className="rounded-2xl border border-white/[0.08] bg-[#12151B] p-4 space-y-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <ShieldAlert className="h-4 w-4 text-amber-400" />
                    <h3 className="text-xs font-semibold uppercase tracking-wide text-zinc-200">
                      Security Findings ({findings.length})
                    </h3>
                  </div>
                  <Link
                    to="/assessments"
                    onClick={onClose}
                    className="inline-flex items-center gap-1 text-xs font-medium text-[#8CEB34] hover:underline"
                  >
                    Assessments
                    <ArrowUpRight className="h-3.5 w-3.5" />
                  </Link>
                </div>

                {findings.length === 0 ? (
                  <p className="text-xs text-zinc-400">
                    No security findings recorded for this asset.
                  </p>
                ) : (
                  <div className="space-y-2">
                    {findings.map((finding) => (
                      <div
                        key={finding.id}
                        className="rounded-xl border border-white/[0.08] bg-[#0B0D11] p-3"
                      >
                        <div className="flex flex-wrap items-center gap-2">
                          <StatusBadge value={finding.severity} kind="severity" />
                          <StatusBadge value={finding.status} />
                          {finding.port && (
                            <span className="tabular-mono text-[11px] text-zinc-400">
                              port {finding.port}/{finding.protocol ?? 'tcp'}
                            </span>
                          )}
                        </div>
                        <p className="mt-1.5 text-xs font-semibold text-zinc-100">
                          {finding.title}
                        </p>
                        {finding.remediation && (
                          <p className="mt-1 text-[11px] text-zinc-400">{finding.remediation}</p>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </>
          )}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between gap-3 border-t border-white/[0.08] bg-[#0A0C10] px-6 py-4">
          <Link
            to="/monitoring"
            onClick={onClose}
            className="inline-flex items-center gap-1.5 rounded-full border border-white/15 bg-[#12151B] px-4 py-2 text-xs font-semibold text-zinc-200 hover:bg-white/10"
          >
            Open Monitoring
            <ArrowUpRight className="h-3.5 w-3.5" />
          </Link>
          <button
            type="button"
            onClick={onClose}
            className="rounded-full bg-[#8CEB34] px-4 py-2 text-xs font-semibold text-[#060709] hover:bg-[#9EF24B]"
          >
            Done
          </button>
        </div>
      </aside>
    </div>
  )
}
