import { useCallback, useEffect, useState } from 'react'
import { Download, Play, Plus, RefreshCw, Trash2 } from 'lucide-react'
import {
  AvailabilityAreaChart,
  LatencyLineChart,
  PacketLossChart,
} from '../components/ui/Charts'
import { ConfirmDialog } from '../components/ui/ConfirmDialog'
import { Modal } from '../components/ui/Modal'
import { Pagination } from '../components/ui/Pagination'
import { EmptyState, ErrorState, LoadingState } from '../components/ui/StateViews'
import { StatusBadge } from '../components/ui/StatusBadge'
import { useToast } from '../components/ui/ToastProvider'
import { useAppMode } from '../context/ModeContext'
import { apiClient } from '../services/api'
import type {
  Device,
  DeviceMetrics,
  MonitoringJob,
  MonitoringResult,
  OverviewMetrics,
  OverviewSeriesPoint,
  PaginationMeta,
  ProbeMethod,
} from '../types/api'
import {
  extractErrorMessage,
  formatMetricNumber,
  formatTimestamp,
  getTimeRangeBounds,
} from '../utils/format'

type TimeRangeKey = '1h' | '6h' | '24h' | '7d' | 'all'
type AutoRefreshSeconds = 0 | 15 | 30 | 60

const SELECT_CLASS =
  'rounded-xl border border-white/10 bg-[#0B0D11] px-3 py-2 text-xs text-zinc-100 focus:border-[#8CEB34]/60 focus:outline-none transition-colors'

const INPUT_CLASS =
  'w-full rounded-xl border border-white/10 bg-[#0B0D11] px-3 py-2 text-xs text-zinc-100 placeholder:text-zinc-500 focus:border-[#8CEB34]/60 focus:outline-none transition-colors'

function deviceMetricsToSeries(deviceMetrics: DeviceMetrics): OverviewSeriesPoint[] {
  return deviceMetrics.series.map((pt) => ({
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
}

export function MonitoringPage() {
  const { latencyThresholdMs = 100, packetLossThresholdPct = 5 } = useAppMode()
  const { pushToast } = useToast()

  const [devices, setDevices] = useState<Device[]>([])
  const [selectedDeviceId, setSelectedDeviceId] = useState<string>('')
  const [timeRange, setTimeRange] = useState<TimeRangeKey>('24h')
  const [statusFilter, setStatusFilter] = useState<string>('')
  const [probeMethod, setProbeMethod] = useState<ProbeMethod | ''>('')
  const [autoRefreshSec, setAutoRefreshSec] = useState<AutoRefreshSeconds>(0)

  const [overviewMetrics, setOverviewMetrics] = useState<OverviewMetrics | null>(null)
  const [deviceMetrics, setDeviceMetrics] = useState<DeviceMetrics | null>(null)
  const [jobs, setJobs] = useState<MonitoringJob[]>([])
  const [results, setResults] = useState<MonitoringResult[]>([])
  const [resultsMeta, setResultsMeta] = useState<PaginationMeta>({
    total: 0,
    page: 1,
    per_page: 20,
    total_pages: 1,
  })
  const [page, setPage] = useState(1)

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [running, setRunning] = useState(false)

  // Job Modal
  const [jobModalOpen, setJobModalOpen] = useState(false)
  const [jobName, setJobName] = useState('')
  const [jobTarget, setJobTarget] = useState('192.0.2.0/24')
  const [jobMethod, setJobMethod] = useState<ProbeMethod>('demo')
  const [jobInterval, setJobInterval] = useState(60)
  const [savingJob, setSavingJob] = useState(false)
  const [deleteJob, setDeleteJob] = useState<MonitoringJob | null>(null)

  const loadAll = useCallback(
    async (silent = false) => {
      if (!silent) {
        setLoading(true)
      }
      setError(null)
      const bounds = getTimeRangeBounds(timeRange)

      try {
        const [devicesRes, jobsRes, resultsRes] = await Promise.all([
          apiClient.listDevices({ page: 1, per_page: 100 }),
          apiClient.listMonitoringJobs({ page: 1, per_page: 25 }),
          apiClient.listMonitoringResults({
            device_id: selectedDeviceId || undefined,
            status: statusFilter || undefined,
            start_time: bounds.start_time,
            end_time: bounds.end_time,
            page,
            per_page: 20,
          }),
        ])

        setDevices(devicesRes.data)
        setJobs(jobsRes.data)
        setResults(resultsRes.data)
        setResultsMeta(resultsRes.meta)

        if (selectedDeviceId) {
          const dMetrics = await apiClient.getDeviceMetrics(Number(selectedDeviceId), {
            ...bounds,
            limit: 60,
          })
          setDeviceMetrics(dMetrics)
          setOverviewMetrics(null)
        } else {
          const oMetrics = await apiClient.getOverviewMetrics({
            ...bounds,
            limit: 60,
          })
          setOverviewMetrics(oMetrics)
          setDeviceMetrics(null)
        }
      } catch (err) {
        setError(extractErrorMessage(err))
      } finally {
        if (!silent) {
          setLoading(false)
        }
      }
    },
    [selectedDeviceId, timeRange, statusFilter, page],
  )

  useEffect(() => {
    void loadAll()
  }, [loadAll])

  useEffect(() => {
    if (autoRefreshSec === 0) return
    const timer = window.setInterval(() => {
      void loadAll(true)
    }, autoRefreshSec * 1000)
    return () => window.clearInterval(timer)
  }, [autoRefreshSec, loadAll])

  const handleManualRun = async (jobId?: number) => {
    setRunning(true)
    try {
      const res = await apiClient.runMonitoring({
        device_ids: selectedDeviceId ? [Number(selectedDeviceId)] : undefined,
        probe_method: probeMethod || undefined,
        job_id: jobId,
      })
      pushToast({
        variant: 'success',
        title: 'Monitoring cycle completed',
        description: `Checked ${res.checked_count} target(s); triggered ${res.alerts_triggered} alert(s).`,
      })
      await loadAll(true)
    } catch (err) {
      pushToast({
        variant: 'error',
        title: 'Monitoring run failed',
        description: extractErrorMessage(err),
      })
    } finally {
      setRunning(false)
    }
  }

  const handleCreateJob = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!jobName.trim() || !jobTarget.trim()) return
    setSavingJob(true)
    try {
      await apiClient.createMonitoringJob({
        name: jobName.trim(),
        target: jobTarget.trim(),
        probe_method: jobMethod,
        interval_seconds: jobInterval,
        is_active: true,
      })
      pushToast({ variant: 'success', title: 'Monitoring job created' })
      setJobModalOpen(false)
      setJobName('')
      await loadAll(true)
    } catch (err) {
      pushToast({
        variant: 'error',
        title: 'Failed to create job',
        description: extractErrorMessage(err),
      })
    } finally {
      setSavingJob(false)
    }
  }

  const handleToggleJob = async (job: MonitoringJob) => {
    try {
      await apiClient.updateMonitoringJob(job.id, { is_active: !job.is_active })
      pushToast({
        variant: 'info',
        title: job.is_active ? 'Job paused' : 'Job activated',
        description: job.name,
      })
      await loadAll(true)
    } catch (err) {
      pushToast({
        variant: 'error',
        title: 'Failed to update job',
        description: extractErrorMessage(err),
      })
    }
  }

  const handleDeleteJob = async () => {
    if (!deleteJob) return
    try {
      await apiClient.deleteMonitoringJob(deleteJob.id)
      pushToast({ variant: 'success', title: 'Monitoring job deleted' })
      setDeleteJob(null)
      await loadAll(true)
    } catch (err) {
      pushToast({
        variant: 'error',
        title: 'Failed to delete job',
        description: extractErrorMessage(err),
      })
    }
  }

  const bounds = getTimeRangeBounds(timeRange)
  const exportUrl = apiClient.getMonitoringExportCsvUrl({
    device_id: selectedDeviceId || undefined,
    status: statusFilter || undefined,
    start_time: bounds.start_time,
    end_time: bounds.end_time,
  })

  const activeSeries: OverviewSeriesPoint[] = deviceMetrics
    ? deviceMetricsToSeries(deviceMetrics)
    : (overviewMetrics?.series ?? [])

  const activeStats = deviceMetrics ?? overviewMetrics

  return (
    <div className="space-y-6">
      {/* Filter & Action Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-white/[0.08] bg-[#12151B] p-4">
        <div className="flex flex-wrap items-center gap-2.5">
          <select
            value={selectedDeviceId}
            onChange={(e) => {
              setSelectedDeviceId(e.target.value)
              setPage(1)
            }}
            aria-label="Filter by device"
            className={SELECT_CLASS}
          >
            <option value="">All Devices (Overview)</option>
            {devices.map((d) => (
              <option key={d.id} value={String(d.id)}>
                {d.name} ({d.ip_address})
              </option>
            ))}
          </select>

          <select
            value={timeRange}
            onChange={(e) => {
              setTimeRange(e.target.value as TimeRangeKey)
              setPage(1)
            }}
            aria-label="Time range"
            className={SELECT_CLASS}
          >
            <option value="1h">Last 1 Hour</option>
            <option value="6h">Last 6 Hours</option>
            <option value="24h">Last 24 Hours</option>
            <option value="7d">Last 7 Days</option>
            <option value="all">All Time</option>
          </select>

          <select
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value)
              setPage(1)
            }}
            aria-label="Filter results by status"
            className={SELECT_CLASS}
          >
            <option value="">All Result Statuses</option>
            <option value="online">Online</option>
            <option value="degraded">Degraded</option>
            <option value="offline">Offline</option>
            <option value="monitoring_failed">Monitoring Failed</option>
            <option value="unknown">Unknown</option>
          </select>

          <select
            value={probeMethod}
            onChange={(e) => setProbeMethod(e.target.value as ProbeMethod | '')}
            aria-label="Probe method override"
            className={SELECT_CLASS}
          >
            <option value="">Auto Probe Method</option>
            <option value="demo">Demo Simulator</option>
            <option value="icmp">ICMP Ping</option>
            <option value="tcp">TCP Connect</option>
          </select>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-[#0B0D11] px-3 py-1.5">
            <span
              className={`h-2 w-2 rounded-full ${
                autoRefreshSec > 0 ? 'animate-pulse bg-[#8CEB34]' : 'bg-zinc-600'
              }`}
              aria-hidden="true"
            />
            <select
              value={autoRefreshSec}
              onChange={(e) => setAutoRefreshSec(Number(e.target.value) as AutoRefreshSeconds)}
              aria-label="Auto-refresh interval"
              className="bg-transparent text-xs font-medium text-zinc-200 focus:outline-none"
            >
              <option value={0} className="bg-[#0B0D11]">
                Auto: Off
              </option>
              <option value={15} className="bg-[#0B0D11]">
                Auto: 15s
              </option>
              <option value={30} className="bg-[#0B0D11]">
                Auto: 30s
              </option>
              <option value={60} className="bg-[#0B0D11]">
                Auto: 60s
              </option>
            </select>
          </div>

          <button
            type="button"
            onClick={() => void loadAll()}
            className="inline-flex items-center gap-1.5 rounded-full border border-white/10 bg-[#161A21] px-3.5 py-2 text-xs font-semibold text-zinc-200 transition-colors hover:border-white/20 hover:bg-white/10"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </button>

          <a
            href={exportUrl}
            download="netguard-monitoring-results.csv"
            className="inline-flex items-center gap-1.5 rounded-full border border-white/10 bg-[#161A21] px-3.5 py-2 text-xs font-semibold text-zinc-200 transition-colors hover:border-white/20 hover:bg-white/10"
          >
            <Download className="h-3.5 w-3.5" />
            Export CSV
          </a>

          <button
            type="button"
            onClick={() => void handleManualRun()}
            disabled={running}
            className="inline-flex items-center gap-1.5 rounded-full bg-[#8CEB34] px-4 py-2 text-xs font-semibold text-[#060709] transition-colors hover:bg-[#9EF24B] disabled:opacity-50"
          >
            <Play className="h-3.5 w-3.5" />
            {running ? 'Running...' : 'Run Check'}
          </button>
        </div>
      </div>

      {loading ? (
        <LoadingState message="Loading monitoring metrics and probe results..." />
      ) : error ? (
        <ErrorState
          title="Failed to load monitoring data"
          message={error}
          onRetry={() => void loadAll()}
        />
      ) : (
        <>
          {/* Summary Strip */}
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-5">
            <div className="rounded-2xl border border-white/[0.08] bg-[#12151B] p-4 transition-colors hover:border-white/20">
              <p className="text-xs text-zinc-400">Availability</p>
              <p className="tabular-mono mt-1.5 text-xl font-bold text-[#8CEB34]">
                {formatMetricNumber(activeStats?.availability_pct, '%', 2)}
              </p>
            </div>
            <div className="rounded-2xl border border-white/[0.08] bg-[#12151B] p-4 transition-colors hover:border-white/20">
              <p className="text-xs text-zinc-400">Avg Latency</p>
              <p className="tabular-mono mt-1.5 text-xl font-bold text-white">
                {formatMetricNumber(activeStats?.avg_latency_ms, ' ms')}
              </p>
              <p className="tabular-mono mt-0.5 text-[11px] text-zinc-500">
                Threshold: {latencyThresholdMs} ms
              </p>
            </div>
            <div className="rounded-2xl border border-white/[0.08] bg-[#12151B] p-4 transition-colors hover:border-white/20">
              <p className="text-xs text-zinc-400">Min / Max Latency</p>
              <p className="tabular-mono mt-1.5 text-sm font-semibold text-zinc-200">
                {formatMetricNumber(activeStats?.min_latency_ms, ' ms')} /{' '}
                {formatMetricNumber(activeStats?.max_latency_ms, ' ms')}
              </p>
            </div>
            <div className="rounded-2xl border border-white/[0.08] bg-[#12151B] p-4 transition-colors hover:border-white/20">
              <p className="text-xs text-zinc-400">Avg Packet Loss</p>
              <p className="tabular-mono mt-1.5 text-xl font-bold text-amber-300">
                {formatMetricNumber(activeStats?.avg_packet_loss_pct, '%', 2)}
              </p>
              <p className="tabular-mono mt-0.5 text-[11px] text-zinc-500">
                Threshold: {packetLossThresholdPct}%
              </p>
            </div>
            <div className="rounded-2xl border border-white/[0.08] bg-[#12151B] p-4 transition-colors hover:border-white/20">
              <p className="text-xs text-zinc-400">Observable / Failed Samples</p>
              <p className="tabular-mono mt-1.5 text-sm font-semibold text-zinc-200">
                {activeStats
                  ? `${activeStats.observable_samples} / ${activeStats.monitoring_failed_samples}`
                  : 'N/A'}
              </p>
            </div>
          </div>

          {/* Charts */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            <div className="rounded-2xl border border-white/[0.08] bg-[#12151B] p-5">
              <h2 className="mb-3 text-sm font-semibold text-white">Latency (ms)</h2>
              {activeSeries.length > 0 ? (
                <LatencyLineChart series={activeSeries} thresholdMs={latencyThresholdMs} />
              ) : (
                <EmptyState title="No latency points" description="Run a monitoring check first." />
              )}
            </div>
            <div className="rounded-2xl border border-white/[0.08] bg-[#12151B] p-5">
              <h2 className="mb-3 text-sm font-semibold text-white">Packet Loss (%)</h2>
              {activeSeries.length > 0 ? (
                <PacketLossChart series={activeSeries} thresholdPct={packetLossThresholdPct} />
              ) : (
                <EmptyState title="No loss points" description="Run a monitoring check first." />
              )}
            </div>
            <div className="rounded-2xl border border-white/[0.08] bg-[#12151B] p-5">
              <h2 className="mb-3 text-sm font-semibold text-white">Availability (%)</h2>
              {activeSeries.length > 0 ? (
                <AvailabilityAreaChart series={activeSeries} />
              ) : (
                <EmptyState
                  title="No availability points"
                  description="Run a monitoring check first."
                />
              )}
            </div>
          </div>

          {/* Monitoring Jobs */}
          <section className="rounded-2xl border border-white/[0.08] bg-[#12151B] p-5">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-sm font-semibold text-white">Monitoring Jobs</h2>
                <p className="text-xs text-zinc-400">
                  Scheduled and manual probe jobs configured in the backend scheduler.
                </p>
              </div>
              <button
                type="button"
                onClick={() => setJobModalOpen(true)}
                className="inline-flex items-center gap-1.5 rounded-full bg-white px-3.5 py-1.5 text-xs font-semibold text-[#090B0E] transition-colors hover:bg-zinc-200"
              >
                <Plus className="h-3.5 w-3.5" />
                New Job
              </button>
            </div>

            {jobs.length === 0 ? (
              <EmptyState
                title="No monitoring jobs configured"
                description="Create a monitoring job to automate periodic availability checks."
              />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-white/[0.08] text-zinc-400">
                      <th className="pb-2.5 font-medium">Job Name</th>
                      <th className="pb-2.5 font-medium">Target</th>
                      <th className="pb-2.5 font-medium">Method</th>
                      <th className="pb-2.5 font-medium">Interval</th>
                      <th className="pb-2.5 font-medium">Last Status</th>
                      <th className="pb-2.5 font-medium">Last Run</th>
                      <th className="pb-2.5 text-right font-medium">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/[0.06]">
                    {jobs.map((job) => (
                      <tr key={job.id} className="transition-colors hover:bg-white/[0.02]">
                        <td className="py-2.5 pr-3 font-medium text-white">{job.name}</td>
                        <td className="tabular-mono py-2.5 pr-3 text-zinc-300">{job.target}</td>
                        <td className="py-2.5 pr-3 font-medium uppercase text-[#8CEB34]">
                          {job.probe_method}
                        </td>
                        <td className="tabular-mono py-2.5 pr-3 text-zinc-300">
                          {job.interval_seconds}s
                        </td>
                        <td className="py-2.5 pr-3">
                          <StatusBadge value={job.last_status} />
                        </td>
                        <td className="tabular-mono py-2.5 pr-3 text-zinc-400">
                          {formatTimestamp(job.last_run_at)}
                        </td>
                        <td className="py-2.5 text-right">
                          <div className="inline-flex items-center gap-2">
                            <button
                              type="button"
                              onClick={() => void handleToggleJob(job)}
                              className="rounded-full border border-white/10 bg-[#161A21] px-3 py-1 text-[11px] font-medium text-zinc-200 transition-colors hover:bg-white/10"
                            >
                              {job.is_active ? 'Pause' : 'Enable'}
                            </button>
                            <button
                              type="button"
                              onClick={() => void handleManualRun(job.id)}
                              className="rounded-full border border-[#8CEB34]/35 bg-[#8CEB34]/10 px-3 py-1 text-[11px] font-semibold text-[#9EF24B] transition-colors hover:bg-[#8CEB34]/20"
                            >
                              Run
                            </button>
                            <button
                              type="button"
                              onClick={() => setDeleteJob(job)}
                              aria-label={`Delete job ${job.name}`}
                              className="rounded-full border border-rose-500/30 bg-rose-500/10 p-1.5 text-rose-300 transition-colors hover:bg-rose-500/20"
                            >
                              <Trash2 className="h-3.5 w-3.5" />
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          {/* Historical Results */}
          <section className="rounded-2xl border border-white/[0.08] bg-[#12151B] p-5">
            <h2 className="mb-4 text-sm font-semibold text-white">Historical Probe Results</h2>
            {results.length === 0 ? (
              <EmptyState
                title="No monitoring results found"
                description="Run a monitoring check or adjust the selected device/time-range filters."
              />
            ) : (
              <>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-white/[0.08] text-zinc-400">
                        <th className="pb-2.5 pr-4 font-medium">Checked At</th>
                        <th className="pb-2.5 pr-4 font-medium">Device</th>
                        <th className="pb-2.5 pr-4 font-medium">Method</th>
                        <th className="pb-2.5 pr-4 font-medium">Status</th>
                        <th className="pb-2.5 pr-4 text-right font-medium">Latency</th>
                        <th className="pb-2.5 pr-4 text-right font-medium">Packet Loss</th>
                        <th className="pb-2.5 font-medium">Notes / Error</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-white/[0.06]">
                      {results.map((r) => (
                        <tr key={r.id} className="transition-colors hover:bg-white/[0.02]">
                          <td className="tabular-mono whitespace-nowrap py-2.5 pr-4 text-zinc-300">
                            {formatTimestamp(r.checked_at)}
                          </td>
                          <td className="py-2.5 pr-4">
                            <span className="font-medium text-white">
                              {r.device_name ?? `Device #${r.device_id}`}
                            </span>
                            {(r.device_ip ?? r.ip_address) && (
                              <span className="tabular-mono ml-2 text-[11px] text-zinc-400">
                                {r.device_ip ?? r.ip_address}
                              </span>
                            )}
                          </td>
                          <td className="py-2.5 pr-4 uppercase text-zinc-300">{r.probe_method}</td>
                          <td className="py-2.5 pr-4">
                            <StatusBadge value={r.status} />
                          </td>
                          <td className="tabular-mono py-2.5 pr-4 text-right text-zinc-300">
                            {formatMetricNumber(r.latency_ms, ' ms')}
                          </td>
                          <td className="tabular-mono py-2.5 pr-4 text-right text-zinc-300">
                            {formatMetricNumber(r.packet_loss_pct, '%')}
                          </td>
                          <td className="max-w-xs truncate py-2.5 text-zinc-400">
                            {r.error_message ?? '—'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <Pagination meta={resultsMeta} onPageChange={setPage} />
              </>
            )}
          </section>
        </>
      )}

      <Modal
        open={jobModalOpen}
        title="Create Monitoring Job"
        onClose={() => setJobModalOpen(false)}
      >
        <form onSubmit={(e) => void handleCreateJob(e)} className="space-y-4">
          <div>
            <label htmlFor="job-name" className="mb-1.5 block text-xs font-medium text-zinc-300">
              Job Name *
            </label>
            <input
              id="job-name"
              type="text"
              required
              value={jobName}
              onChange={(e) => setJobName(e.target.value)}
              placeholder="Lab Subnet Check"
              className={INPUT_CLASS}
            />
          </div>
          <div>
            <label htmlFor="job-target" className="mb-1.5 block text-xs font-medium text-zinc-300">
              Target IP or CIDR *
            </label>
            <input
              id="job-target"
              type="text"
              required
              value={jobTarget}
              onChange={(e) => setJobTarget(e.target.value)}
              placeholder="192.0.2.0/24"
              className={`tabular-mono ${INPUT_CLASS}`}
            />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label htmlFor="job-method" className="mb-1.5 block text-xs font-medium text-zinc-300">
                Probe Method
              </label>
              <select
                id="job-method"
                value={jobMethod}
                onChange={(e) => setJobMethod(e.target.value as ProbeMethod)}
                className={`w-full ${SELECT_CLASS}`}
              >
                <option value="demo">Demo</option>
                <option value="icmp">ICMP</option>
                <option value="tcp">TCP</option>
              </select>
            </div>
            <div>
              <label
                htmlFor="job-interval"
                className="mb-1.5 block text-xs font-medium text-zinc-300"
              >
                Interval (seconds)
              </label>
              <input
                id="job-interval"
                type="number"
                min={10}
                max={3600}
                value={jobInterval}
                onChange={(e) => setJobInterval(Number(e.target.value))}
                className={`tabular-mono ${INPUT_CLASS}`}
              />
            </div>
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <button
              type="button"
              onClick={() => setJobModalOpen(false)}
              className="rounded-full border border-white/10 bg-[#161A21] px-4 py-2 text-xs font-semibold text-zinc-200 transition-colors hover:bg-white/10"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={savingJob}
              className="rounded-full bg-[#8CEB34] px-4 py-2 text-xs font-semibold text-[#060709] transition-colors hover:bg-[#9EF24B] disabled:opacity-50"
            >
              {savingJob ? 'Creating...' : 'Create Job'}
            </button>
          </div>
        </form>
      </Modal>

      <ConfirmDialog
        open={Boolean(deleteJob)}
        title="Delete Monitoring Job"
        description={deleteJob ? `Delete monitoring job "${deleteJob.name}"?` : ''}
        confirmLabel="Delete"
        onConfirm={() => void handleDeleteJob()}
        onCancel={() => setDeleteJob(null)}
      />
    </div>
  )
}
