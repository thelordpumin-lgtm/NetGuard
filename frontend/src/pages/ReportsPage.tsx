import { useCallback, useEffect, useState } from 'react'
import { Download, FileText, Printer, RefreshCw } from 'lucide-react'
import { EmptyState, ErrorState, LoadingState } from '../components/ui/StateViews'
import { StatusBadge } from '../components/ui/StatusBadge'
import { apiClient } from '../services/api'
import type { ReportSummary } from '../types/api'
import { extractErrorMessage, formatTimestamp, getTimeRangeBounds } from '../utils/format'

type TimeRangeKey = '1h' | '6h' | '24h' | '7d' | 'all'

type SummaryEntry = {
  label: string
  value: string | null
  breakdown: Array<[string, string]> | null
}

function formatKeyLabel(key: string): string {
  return key.replace(/_/g, ' ').replace(/\b\w/g, (char) => char.toUpperCase())
}

function renderSummaryEntries(obj: Record<string, unknown>): SummaryEntry[] {
  return Object.entries(obj).map(([key, val]) => {
    const label = formatKeyLabel(key)
    if (val === null || val === undefined) {
      return { label, value: 'N/A', breakdown: null }
    }
    if (typeof val === 'object' && !Array.isArray(val)) {
      const pairs = Object.entries(val as Record<string, unknown>).map(([subKey, subVal]) => [
        formatKeyLabel(subKey),
        subVal === null || subVal === undefined ? 'N/A' : String(subVal),
      ]) as Array<[string, string]>
      if (pairs.length === 0) {
        return { label, value: 'None', breakdown: null }
      }
      return { label, value: null, breakdown: pairs }
    }
    return { label, value: String(val), breakdown: null }
  })
}

function SummaryDefinitionList({ entries }: { entries: SummaryEntry[] }) {
  return (
    <dl className="mt-3 space-y-2.5 text-xs">
      {entries.map((entry) =>
        entry.breakdown ? (
          <div key={entry.label} className="space-y-1.5 pt-1">
            <dt className="print-text-muted text-zinc-400">{entry.label}</dt>
            <dd className="flex flex-wrap gap-1.5">
              {entry.breakdown.map(([subLabel, subVal]) => (
                <span
                  key={subLabel}
                  className="print-surface print-text-dark inline-flex items-center gap-1 rounded-full border border-white/10 bg-[#0B0D11] px-2.5 py-0.5 text-[11px] font-medium text-zinc-200"
                >
                  <span className="print-text-muted text-zinc-400">{subLabel}:</span>
                  <span className="tabular-mono font-semibold text-white">{subVal}</span>
                </span>
              ))}
            </dd>
          </div>
        ) : (
          <div key={entry.label} className="flex items-center justify-between gap-2">
            <dt className="print-text-muted text-zinc-400">{entry.label}</dt>
            <dd className="print-text-dark tabular-mono font-semibold text-white">{entry.value}</dd>
          </div>
        ),
      )}
    </dl>
  )
}

function SummaryMetricCards({ entries }: { entries: SummaryEntry[] }) {
  return (
    <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">
      {entries.map((entry) => (
        <div
          key={entry.label}
          className={`print-surface min-w-0 rounded-xl border border-white/[0.08] bg-[#0B0D11] p-3.5 ${
            entry.breakdown ? 'col-span-2 sm:col-span-2' : ''
          }`}
        >
          <p className="print-text-muted text-[11px] text-zinc-400">{entry.label}</p>
          {entry.breakdown ? (
            <div className="mt-2 flex flex-wrap gap-1.5">
              {entry.breakdown.map(([subLabel, subVal]) => (
                <span
                  key={subLabel}
                  className="print-surface print-text-dark inline-flex items-center gap-1 rounded-full border border-white/10 bg-[#12151B] px-2.5 py-0.5 text-[11px] font-medium text-zinc-200"
                >
                  <span className="print-text-muted text-zinc-400">{subLabel}:</span>
                  <span className="tabular-mono font-semibold text-white">{subVal}</span>
                </span>
              ))}
            </div>
          ) : (
            <p className="print-text-dark tabular-mono mt-1 text-base font-bold text-white">
              {entry.value}
            </p>
          )}
        </div>
      ))}
    </div>
  )
}

export function ReportsPage() {
  const [timeRange, setTimeRange] = useState<TimeRangeKey>('24h')
  const [report, setReport] = useState<ReportSummary | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const loadReport = useCallback(async () => {
    setLoading(true)
    setError(null)
    const bounds = getTimeRangeBounds(timeRange)
    try {
      const data = await apiClient.getReportSummary(bounds)
      setReport(data)
    } catch (err) {
      setError(extractErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [timeRange])

  useEffect(() => {
    void loadReport()
  }, [loadReport])

  const bounds = getTimeRangeBounds(timeRange)

  const exportButtons: Array<{
    type: 'summary' | 'monitoring' | 'devices' | 'findings'
    label: string
  }> = [
    { type: 'summary', label: 'Export Summary CSV' },
    { type: 'monitoring', label: 'Export Monitoring CSV' },
    { type: 'devices', label: 'Export Devices CSV' },
    { type: 'findings', label: 'Export Findings CSV' },
  ]

  return (
    <div className="space-y-6">
      {/* Controls (Hidden in Print) */}
      <div className="no-print flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-white/[0.08] bg-[#12151B] p-4">
        <div className="flex flex-wrap items-center gap-2.5">
          <select
            value={timeRange}
            onChange={(e) => setTimeRange(e.target.value as TimeRangeKey)}
            aria-label="Report monitoring period"
            className="rounded-xl border border-white/10 bg-[#0B0D11] px-3 py-2 text-xs text-zinc-100 focus:border-[#8CEB34]/60 focus:outline-none"
          >
            <option value="1h">Last 1 Hour</option>
            <option value="6h">Last 6 Hours</option>
            <option value="24h">Last 24 Hours</option>
            <option value="7d">Last 7 Days</option>
            <option value="all">All Time</option>
          </select>

          <button
            type="button"
            onClick={() => void loadReport()}
            className="inline-flex items-center gap-1.5 rounded-full border border-white/10 bg-[#161A21] px-3.5 py-2 text-xs font-semibold text-zinc-200 transition-colors hover:border-white/20 hover:bg-white/10"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh Report
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {exportButtons.map((btn) => (
            <a
              key={btn.type}
              href={apiClient.getReportExportCsvUrl({
                report_type: btn.type,
                start_time: bounds.start_time,
                end_time: bounds.end_time,
              })}
              download={`netguard-${btn.type}.csv`}
              className="inline-flex items-center gap-1.5 rounded-full border border-white/10 bg-[#161A21] px-3.5 py-2 text-xs font-semibold text-zinc-200 transition-colors hover:border-white/20 hover:bg-white/10"
            >
              <Download className="h-3.5 w-3.5" />
              {btn.label}
            </a>
          ))}

          <button
            type="button"
            onClick={() => window.print()}
            className="inline-flex items-center gap-1.5 rounded-full bg-[#8CEB34] px-4 py-2 text-xs font-semibold text-[#060709] transition-colors hover:bg-[#9EF24B]"
          >
            <Printer className="h-3.5 w-3.5" />
            Print / Save PDF
          </button>
        </div>
      </div>

      {loading ? (
        <LoadingState message="Generating structured audit report..." />
      ) : error ? (
        <ErrorState title="Failed to generate report" message={error} onRetry={loadReport} />
      ) : !report ? (
        <EmptyState
          title="Report unavailable"
          description="No summary report payload was returned."
          icon={<FileText className="h-5 w-5" />}
        />
      ) : (
        <article className="space-y-6">
          {/* 1. Report Header & Monitoring Period */}
          <section className="print-surface print-break-avoid rounded-2xl border border-white/[0.08] bg-[#12151B] p-6">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <p className="print-text-dark text-xs font-semibold uppercase tracking-wider text-[#8CEB34]">
                  1. Executive Report Header &amp; Monitoring Period
                </p>
                <h2 className="print-text-dark mt-1 text-xl font-bold text-white">
                  {report.title}
                </h2>
                <p className="print-text-muted tabular-mono mt-1 text-xs text-zinc-400">
                  Generated: {formatTimestamp(report.generated_at)}
                </p>
              </div>
              <span className="print-text-dark rounded-full border border-[#8CEB34]/35 bg-[#8CEB34]/10 px-3 py-1 text-xs font-bold text-[#9EF24B]">
                {report.demo_mode ? 'DEMO DATA MODE (RFC 5737)' : 'AUTHORIZED LAB MODE'}
              </span>
            </div>

            <div className="mt-4 grid grid-cols-1 gap-3 text-xs sm:grid-cols-3">
              <div className="print-surface rounded-xl border border-white/[0.08] bg-[#0B0D11] p-3.5">
                <p className="print-text-muted text-zinc-400">Period Start</p>
                <p className="print-text-dark tabular-mono mt-1 font-medium text-white">
                  {formatTimestamp(report.monitoring_period?.start_time)}
                </p>
              </div>
              <div className="print-surface rounded-xl border border-white/[0.08] bg-[#0B0D11] p-3.5">
                <p className="print-text-muted text-zinc-400">Period End</p>
                <p className="print-text-dark tabular-mono mt-1 font-medium text-white">
                  {formatTimestamp(report.monitoring_period?.end_time)}
                </p>
              </div>
              <div className="print-surface rounded-xl border border-white/[0.08] bg-[#0B0D11] p-3.5">
                <p className="print-text-muted text-zinc-400">Scope Mode</p>
                <p className="print-text-dark mt-1 font-medium text-white">
                  {report.demo_mode ? 'Simulated RFC 5737 Lab' : 'Authorized Private Lab'}
                </p>
              </div>
            </div>
          </section>

          {/* 2. Authorized Scopes */}
          <section className="print-surface print-break-avoid rounded-2xl border border-white/[0.08] bg-[#12151B] p-6">
            <h3 className="print-text-dark text-sm font-semibold text-[#8CEB34]">
              2. Authorized Scopes
            </h3>
            {report.authorized_scopes.length === 0 ? (
              <p className="print-text-muted mt-2 text-xs text-zinc-400">
                No authorized scopes registered.
              </p>
            ) : (
              <div className="mt-3 overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="print-text-muted border-b border-white/[0.08] text-zinc-400">
                      <th className="pb-2.5 font-medium">Name</th>
                      <th className="pb-2.5 font-medium">CIDR</th>
                      <th className="pb-2.5 font-medium">Max Hosts</th>
                      <th className="pb-2.5 font-medium">Mode</th>
                      <th className="pb-2.5 font-medium">Active</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/[0.06]">
                    {report.authorized_scopes.map((scope, idx) => (
                      <tr key={scope.id ?? idx}>
                        <td className="print-text-dark py-2 pr-3 font-medium text-white">
                          {scope.name ?? 'Scope'}
                        </td>
                        <td className="print-text-dark tabular-mono py-2 pr-3 text-[#8CEB34]">
                          {scope.cidr ?? 'N/A'}
                        </td>
                        <td className="print-text-dark tabular-mono py-2 pr-3 text-zinc-300">
                          {scope.max_hosts ?? 'N/A'}
                        </td>
                        <td className="print-text-dark py-2 pr-3 text-zinc-300">
                          {scope.is_demo_scope ? 'RFC 5737 Demo' : 'Authorized Lab'}
                        </td>
                        <td className="print-text-dark py-2 text-zinc-300">
                          {scope.is_active ? 'Yes' : 'No'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          {/* 3, 4, 5 Summary Grids */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            <section className="print-surface print-break-avoid min-w-0 rounded-2xl border border-white/[0.08] bg-[#12151B] p-5">
              <h3 className="print-text-dark text-sm font-semibold text-[#8CEB34]">
                3. Device Inventory Summary
              </h3>
              <SummaryDefinitionList
                entries={renderSummaryEntries(report.device_inventory_summary)}
              />
            </section>

            <section className="print-surface print-break-avoid min-w-0 rounded-2xl border border-white/[0.08] bg-[#12151B] p-5">
              <h3 className="print-text-dark text-sm font-semibold text-[#8CEB34]">
                4. Availability Summary
              </h3>
              <SummaryDefinitionList entries={renderSummaryEntries(report.availability_summary)} />
            </section>

            <section className="print-surface print-break-avoid min-w-0 rounded-2xl border border-white/[0.08] bg-[#12151B] p-5">
              <h3 className="print-text-dark text-sm font-semibold text-[#8CEB34]">
                5. Performance Metrics
              </h3>
              <SummaryDefinitionList entries={renderSummaryEntries(report.performance_metrics)} />
            </section>
          </div>

          {/* 6. Security Findings Summary & Table */}
          <section className="print-surface print-break-avoid space-y-4 rounded-2xl border border-white/[0.08] bg-[#12151B] p-6">
            <h3 className="print-text-dark text-sm font-semibold text-[#8CEB34]">
              6. Security Findings Summary
            </h3>
            <SummaryMetricCards entries={renderSummaryEntries(report.security_findings_summary)} />

            {report.findings.length > 0 && (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="print-text-muted border-b border-white/[0.08] text-zinc-400">
                      <th className="pb-2.5 font-medium">Severity</th>
                      <th className="pb-2.5 font-medium">Title</th>
                      <th className="pb-2.5 font-medium">Target</th>
                      <th className="pb-2.5 font-medium">Status</th>
                      <th className="pb-2.5 font-medium">Remediation</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/[0.06]">
                    {report.findings.map((f) => (
                      <tr key={f.id}>
                        <td className="py-2 pr-3">
                          <StatusBadge value={f.severity} kind="severity" />
                        </td>
                        <td className="print-text-dark py-2 pr-3 font-medium text-white">
                          {f.title}
                        </td>
                        <td className="print-text-dark tabular-mono py-2 pr-3 text-zinc-300">
                          {f.host_ip ?? f.ip_address ?? 'N/A'}
                          {f.port ? `:${f.port}` : ''}
                        </td>
                        <td className="py-2 pr-3">
                          <StatusBadge value={f.status} />
                        </td>
                        <td className="print-text-muted py-2 text-zinc-300">
                          {f.remediation ?? '—'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          {/* 7. Active Alerts Summary */}
          <section className="print-surface print-break-avoid rounded-2xl border border-white/[0.08] bg-[#12151B] p-6">
            <h3 className="print-text-dark text-sm font-semibold text-[#8CEB34]">
              7. Active Alerts Summary
            </h3>
            <SummaryMetricCards entries={renderSummaryEntries(report.active_alerts_summary)} />
          </section>

          {/* 8. Recommended Improvements & Technical Limitations */}
          <section className="print-surface print-break-avoid rounded-2xl border border-white/[0.08] bg-[#12151B] p-6">
            <h3 className="print-text-dark text-sm font-semibold text-[#8CEB34]">
              8. Recommended Improvements &amp; Technical Limitations
            </h3>
            <div className="mt-4 grid grid-cols-1 gap-6 md:grid-cols-2">
              <div>
                <h4 className="print-text-dark text-xs font-semibold uppercase tracking-wide text-zinc-300">
                  Recommended Improvements
                </h4>
                {report.recommended_improvements.length === 0 ? (
                  <p className="print-text-muted mt-2 text-xs text-zinc-400">
                    No recommendations recorded.
                  </p>
                ) : (
                  <ul className="print-text-dark mt-2 list-disc space-y-1.5 pl-4 text-xs text-zinc-300">
                    {report.recommended_improvements.map((item, idx) => (
                      <li key={idx}>{item}</li>
                    ))}
                  </ul>
                )}
              </div>

              <div>
                <h4 className="print-text-dark text-xs font-semibold uppercase tracking-wide text-zinc-300">
                  Technical &amp; Scope Limitations
                </h4>
                {report.limitations.length === 0 ? (
                  <p className="print-text-muted mt-2 text-xs text-zinc-400">
                    Limitations section disabled or empty.
                  </p>
                ) : (
                  <ul className="print-text-dark mt-2 list-disc space-y-1.5 pl-4 text-xs text-zinc-300">
                    {report.limitations.map((item, idx) => (
                      <li key={idx}>{item}</li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          </section>
        </article>
      )}
    </div>
  )
}
