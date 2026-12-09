interface StatusBadgeProps {
  value: string
  kind?: 'status' | 'severity' | 'alert' | 'outcome'
}

const STATUS_MAP: Record<string, string> = {
  online: 'border-emerald-500/40 bg-emerald-500/15 text-emerald-300',
  connected: 'border-emerald-500/40 bg-emerald-500/15 text-emerald-300',
  ok: 'border-emerald-500/40 bg-emerald-500/15 text-emerald-300',
  completed: 'border-emerald-500/40 bg-emerald-500/15 text-emerald-300',
  resolved: 'border-emerald-500/40 bg-emerald-500/15 text-emerald-300',
  mitigated: 'border-emerald-500/40 bg-emerald-500/15 text-emerald-300',
  success: 'border-emerald-500/40 bg-emerald-500/15 text-emerald-300',

  degraded: 'border-amber-500/40 bg-amber-500/15 text-amber-300',
  partial: 'border-amber-500/40 bg-amber-500/15 text-amber-300',
  acknowledged: 'border-cyan-500/40 bg-cyan-500/15 text-cyan-300',
  running: 'border-blue-500/40 bg-blue-500/15 text-blue-300',
  idle: 'border-slate-600 bg-slate-700/40 text-slate-300',

  offline: 'border-rose-500/40 bg-rose-500/15 text-rose-300',
  failed: 'border-rose-500/40 bg-rose-500/15 text-rose-300',
  new: 'border-rose-500/40 bg-rose-500/15 text-rose-300',
  open: 'border-rose-500/40 bg-rose-500/15 text-rose-300',

  // Distinct visual style for monitoring_failed vs offline!
  monitoring_failed: 'border-purple-500/50 bg-purple-500/20 text-purple-200',
  rejected: 'border-rose-500/50 bg-rose-500/20 text-rose-200',
  blocked: 'border-rose-500/50 bg-rose-500/20 text-rose-200',

  unknown: 'border-slate-600 bg-slate-800 text-slate-300',
  accepted_risk: 'border-amber-500/40 bg-amber-500/15 text-amber-200',
  false_positive: 'border-slate-600 bg-slate-800 text-slate-400',
}

const SEVERITY_MAP: Record<string, string> = {
  critical: 'border-rose-500/60 bg-rose-500/20 text-rose-200',
  high: 'border-rose-500/40 bg-rose-500/15 text-rose-300',
  medium: 'border-amber-500/40 bg-amber-500/15 text-amber-300',
  warning: 'border-amber-500/40 bg-amber-500/15 text-amber-300',
  low: 'border-cyan-500/40 bg-cyan-500/15 text-cyan-300',
  informational: 'border-blue-500/40 bg-blue-500/15 text-blue-300',
  info: 'border-blue-500/40 bg-blue-500/15 text-blue-300',
}

export function StatusBadge({ value, kind = 'status' }: StatusBadgeProps) {
  const key = value.toLowerCase()
  const classes =
    kind === 'severity'
      ? (SEVERITY_MAP[key] ?? 'border-slate-600 bg-slate-800 text-slate-300')
      : (STATUS_MAP[key] ?? 'border-slate-600 bg-slate-800 text-slate-300')

  const label = value.replace(/_/g, ' ')

  return (
    <span
      className={`inline-flex items-center rounded-md border px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide ${classes}`}
    >
      {label}
    </span>
  )
}
