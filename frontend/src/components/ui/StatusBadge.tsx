interface StatusBadgeProps {
  value: string
  kind?: 'status' | 'severity' | 'alert' | 'outcome'
}

const STATUS_MAP: Record<string, string> = {
  online: 'border-[#8CEB34]/40 bg-[#8CEB34]/15 text-[#9EF24B]',
  connected: 'border-[#8CEB34]/40 bg-[#8CEB34]/15 text-[#9EF24B]',
  ok: 'border-[#8CEB34]/40 bg-[#8CEB34]/15 text-[#9EF24B]',
  completed: 'border-[#8CEB34]/40 bg-[#8CEB34]/15 text-[#9EF24B]',
  resolved: 'border-[#8CEB34]/40 bg-[#8CEB34]/15 text-[#9EF24B]',
  mitigated: 'border-[#8CEB34]/40 bg-[#8CEB34]/15 text-[#9EF24B]',
  success: 'border-[#8CEB34]/40 bg-[#8CEB34]/15 text-[#9EF24B]',

  degraded: 'border-amber-500/40 bg-amber-500/15 text-amber-300',
  partial: 'border-amber-500/40 bg-amber-500/15 text-amber-300',
  acknowledged: 'border-sky-500/40 bg-sky-500/15 text-sky-300',
  running: 'border-[#8CEB34]/40 bg-[#8CEB34]/10 text-[#8CEB34]',
  idle: 'border-white/15 bg-white/[0.06] text-zinc-300',

  offline: 'border-rose-500/40 bg-rose-500/15 text-rose-300',
  failed: 'border-rose-500/40 bg-rose-500/15 text-rose-300',
  new: 'border-rose-500/40 bg-rose-500/15 text-rose-300',
  open: 'border-rose-500/40 bg-rose-500/15 text-rose-300',

  // Distinct visual style for monitoring_failed vs offline
  monitoring_failed: 'border-purple-500/50 bg-purple-500/20 text-purple-200',
  rejected: 'border-rose-500/50 bg-rose-500/20 text-rose-200',
  blocked: 'border-rose-500/50 bg-rose-500/20 text-rose-200',

  unknown: 'border-white/10 bg-zinc-800/80 text-zinc-300',
  accepted_risk: 'border-amber-500/40 bg-amber-500/15 text-amber-200',
  false_positive: 'border-white/10 bg-zinc-800/70 text-zinc-400',
}

const SEVERITY_MAP: Record<string, string> = {
  critical: 'border-rose-500/60 bg-rose-500/20 text-rose-200',
  high: 'border-rose-500/40 bg-rose-500/15 text-rose-300',
  medium: 'border-amber-500/40 bg-amber-500/15 text-amber-300',
  warning: 'border-amber-500/40 bg-amber-500/15 text-amber-300',
  low: 'border-sky-500/40 bg-sky-500/15 text-sky-300',
  informational: 'border-[#8CEB34]/35 bg-[#8CEB34]/10 text-[#A8F45E]',
  info: 'border-[#8CEB34]/35 bg-[#8CEB34]/10 text-[#A8F45E]',
}

export function StatusBadge({ value, kind = 'status' }: StatusBadgeProps) {
  const key = value.toLowerCase()
  const classes =
    kind === 'severity'
      ? (SEVERITY_MAP[key] ?? 'border-white/15 bg-zinc-800 text-zinc-300')
      : (STATUS_MAP[key] ?? 'border-white/15 bg-zinc-800 text-zinc-300')

  const label = value.replace(/_/g, ' ')

  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider ${classes}`}
    >
      {label}
    </span>
  )
}
