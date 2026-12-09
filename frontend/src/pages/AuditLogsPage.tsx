import { useCallback, useEffect, useState } from 'react'
import { History, RefreshCw } from 'lucide-react'
import { Pagination } from '../components/ui/Pagination'
import { EmptyState, ErrorState, LoadingState } from '../components/ui/StateViews'
import { StatusBadge } from '../components/ui/StatusBadge'
import { apiClient } from '../services/api'
import type { AuditLog, PaginationMeta } from '../types/api'
import { extractErrorMessage, formatTimestamp } from '../utils/format'

const FIELD_CLASS =
  'rounded-xl border border-white/10 bg-[#0B0D11] px-3 py-2 text-xs text-zinc-100 placeholder:text-zinc-500 focus:border-[#8CEB34]/60 focus:outline-none transition-colors'

export function AuditLogsPage() {
  const [logs, setLogs] = useState<AuditLog[]>([])
  const [meta, setMeta] = useState<PaginationMeta>({
    total: 0,
    page: 1,
    per_page: 25,
    total_pages: 1,
  })
  const [actionFilter, setActionFilter] = useState('')
  const [resourceFilter, setResourceFilter] = useState('')
  const [outcomeFilter, setOutcomeFilter] = useState('')
  const [page, setPage] = useState(1)

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const loadLogs = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await apiClient.listAuditLogs({
        action: actionFilter.trim() || undefined,
        resource_type: resourceFilter || undefined,
        outcome: outcomeFilter || undefined,
        page,
        per_page: 25,
      })
      setLogs(res.data)
      setMeta(res.meta)
    } catch (err) {
      setError(extractErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [actionFilter, resourceFilter, outcomeFilter, page])

  useEffect(() => {
    void loadLogs()
  }, [loadLogs])

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-white/[0.08] bg-[#12151B] p-4">
        <div className="flex flex-wrap items-center gap-2.5">
          <input
            type="text"
            value={actionFilter}
            onChange={(e) => {
              setActionFilter(e.target.value)
              setPage(1)
            }}
            placeholder="Filter action (e.g. scope.create)"
            aria-label="Filter by action"
            className={FIELD_CLASS}
          />

          <select
            value={resourceFilter}
            onChange={(e) => {
              setResourceFilter(e.target.value)
              setPage(1)
            }}
            aria-label="Filter by resource type"
            className={FIELD_CLASS}
          >
            <option value="">All Resource Types</option>
            <option value="device">Device</option>
            <option value="monitoring_job">Monitoring Job</option>
            <option value="monitoring">Monitoring</option>
            <option value="assessment">Assessment</option>
            <option value="finding">Finding</option>
            <option value="alert">Alert</option>
            <option value="scope">Scope</option>
            <option value="setting">Setting</option>
          </select>

          <select
            value={outcomeFilter}
            onChange={(e) => {
              setOutcomeFilter(e.target.value)
              setPage(1)
            }}
            aria-label="Filter by outcome"
            className={FIELD_CLASS}
          >
            <option value="">All Outcomes</option>
            <option value="success">Success</option>
            <option value="rejected">Rejected / Blocked</option>
            <option value="failed">Failed</option>
          </select>
        </div>

        <button
          type="button"
          onClick={() => void loadLogs()}
          className="inline-flex items-center gap-1.5 rounded-full border border-white/10 bg-[#161A21] px-3.5 py-2 text-xs font-semibold text-zinc-200 transition-colors hover:border-white/20 hover:bg-white/10"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh
        </button>
      </div>

      {loading ? (
        <LoadingState message="Loading audit logs..." />
      ) : error ? (
        <ErrorState title="Failed to load audit logs" message={error} onRetry={loadLogs} />
      ) : logs.length === 0 ? (
        <EmptyState
          title="No audit log entries found"
          description="State changes and ScopeGuard rejections are automatically recorded here."
          icon={<History className="h-5 w-5" />}
        />
      ) : (
        <div className="rounded-2xl border border-white/[0.08] bg-[#12151B] p-5">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-white/[0.08] text-zinc-400">
                  <th className="pb-3 font-medium">Timestamp</th>
                  <th className="pb-3 font-medium">Actor</th>
                  <th className="pb-3 font-medium">Action</th>
                  <th className="pb-3 font-medium">Resource</th>
                  <th className="pb-3 font-medium">Outcome</th>
                  <th className="pb-3 font-medium">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/[0.06]">
                {logs.map((log) => {
                  const sourceIp =
                    log.source_ip ??
                    (typeof log.details?.source_ip === 'string' ? log.details.source_ip : null)
                  return (
                    <tr key={log.id} className="transition-colors hover:bg-white/[0.02]">
                      <td className="tabular-mono whitespace-nowrap py-2.5 pr-3 text-zinc-300">
                        {formatTimestamp(log.created_at)}
                      </td>
                      <td className="py-2.5 pr-3 text-zinc-200">
                        <span>{log.actor}</span>
                        {sourceIp && (
                          <span className="tabular-mono ml-1.5 text-[11px] text-zinc-400">
                            ({sourceIp})
                          </span>
                        )}
                      </td>
                      <td className="tabular-mono py-2.5 pr-3 font-medium text-[#8CEB34]">
                        {log.action}
                      </td>
                      <td className="tabular-mono py-2.5 pr-3 text-zinc-300">
                        {log.resource_type}
                        {log.resource_id ? ` #${log.resource_id}` : ''}
                      </td>
                      <td className="py-2.5 pr-3">
                        <StatusBadge value={log.outcome || log.status} kind="outcome" />
                      </td>
                      <td className="tabular-mono max-w-md truncate py-2.5 text-[11px] text-zinc-400">
                        {Object.keys(log.details || {}).length > 0
                          ? JSON.stringify(log.details)
                          : '—'}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
          <Pagination meta={meta} onPageChange={setPage} />
        </div>
      )}
    </div>
  )
}
