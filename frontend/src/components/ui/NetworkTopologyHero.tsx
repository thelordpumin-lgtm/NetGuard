import { ArrowRight, HardDrive, Laptop, Play, Router, Server, ShieldCheck, Wifi } from 'lucide-react'
import { Link } from 'react-router-dom'
import type { Device, HealthStatus } from '../../types/api'
import { formatMetricNumber, formatTimestamp } from '../../utils/format'

interface NetworkTopologyHeroProps {
  devices: Device[]
  totalDevices: number
  demoMode: boolean
  health: HealthStatus | null
  lastUpdatedAt: string | null
  runningCheck: boolean
  onRunMonitoring: () => void
  onSelectDevice: (device: Device) => void
}

function getDeviceIcon(deviceType: Device['device_type']) {
  switch (deviceType) {
    case 'router':
      return Router
    case 'switch':
      return HardDrive
    case 'access_point':
      return Wifi
    case 'server':
      return Server
    default:
      return Laptop
  }
}

function getStatusRingStyle(status: Device['status']): {
  ring: string
  dot: string
  trace: string
} {
  switch (status) {
    case 'online':
      return {
        ring: 'border-[#8CEB34]/70 shadow-[0_0_16px_rgba(140,235,52,0.2)]',
        dot: 'bg-[#8CEB34]',
        trace: '#8CEB34',
      }
    case 'degraded':
      return {
        ring: 'border-amber-400/70 shadow-[0_0_14px_rgba(245,158,11,0.18)]',
        dot: 'bg-amber-400',
        trace: '#F59E0B',
      }
    case 'offline':
      return {
        ring: 'border-rose-500/70 shadow-[0_0_14px_rgba(244,63,94,0.18)]',
        dot: 'bg-rose-500',
        trace: '#F43F5E',
      }
    default:
      return {
        ring: 'border-white/20',
        dot: 'bg-zinc-500',
        trace: '#52525B',
      }
  }
}

export function NetworkTopologyHero({
  devices,
  totalDevices,
  demoMode,
  health,
  lastUpdatedAt,
  runningCheck,
  onRunMonitoring,
  onSelectDevice,
}: NetworkTopologyHeroProps) {
  const visibleDevices = devices.slice(0, 6)
  const leftNodes = visibleDevices.filter((_, idx) => idx % 2 === 0).slice(0, 3)
  const rightNodes = visibleDevices.filter((_, idx) => idx % 2 === 1).slice(0, 3)

  const apiOk = !health || health.status === 'ok'
  const dbOk = !health || health.database === 'connected' || health.database === 'ok'
  const schedulerActive = Boolean(health?.scheduler_running)
  const leds = [
    {
      label: 'API',
      color: apiOk ? '#8CEB34' : '#F43F5E',
      textClass: apiOk ? 'text-[#8CEB34]' : 'text-rose-400',
    },
    {
      label: 'DB',
      color: dbOk ? '#8CEB34' : '#F43F5E',
      textClass: dbOk ? 'text-[#8CEB34]' : 'text-rose-400',
    },
    {
      label: 'SCHED',
      color: schedulerActive ? '#8CEB34' : '#F59E0B',
      textClass: schedulerActive ? 'text-[#8CEB34]' : 'text-amber-400',
    },
    {
      label: 'SCOPE',
      color: '#8CEB34',
      textClass: 'text-[#8CEB34]',
    },
  ]

  const renderDeviceNode = (device: Device, align: 'left' | 'right') => {
    const Icon = getDeviceIcon(device.device_type)
    const styles = getStatusRingStyle(device.status)
    return (
      <button
        key={device.id}
        type="button"
        onClick={() => onSelectDevice(device)}
        aria-label={`Inspect ${device.name} (${device.ip_address})`}
        className={`group flex w-full items-center gap-3 rounded-2xl border border-white/[0.08] bg-[#12151B]/95 px-3 py-2.5 text-left transition-all hover:border-[#8CEB34]/50 hover:bg-[#171B23] focus:outline-none focus:ring-2 focus:ring-[#8CEB34] ${
          align === 'right' ? 'md:flex-row-reverse md:text-right' : ''
        }`}
      >
        <div
          className={`relative flex h-10 w-10 shrink-0 items-center justify-center rounded-full border bg-[#0A0C10] text-zinc-200 transition-transform group-hover:scale-105 ${styles.ring}`}
        >
          <Icon className="h-4 w-4" />
          <span
            className={`absolute -right-0.5 -top-0.5 h-2.5 w-2.5 rounded-full ring-2 ring-[#0A0C10] ${styles.dot}`}
          />
        </div>
        <div className="min-w-0 flex-1">
          <p className="truncate text-xs font-semibold text-zinc-100">{device.name}</p>
          <p className="tabular-mono truncate text-[11px] text-zinc-400">{device.ip_address}</p>
        </div>
        <div className="shrink-0">
          <span className="tabular-mono rounded-full border border-white/10 bg-[#080A0D] px-2 py-0.5 text-[10px] font-medium text-zinc-300">
            {formatMetricNumber(device.last_latency_ms, ' ms')}
          </span>
        </div>
      </button>
    )
  }

  return (
    <section
      aria-label="Network Security Core Topology"
      className="bg-cyber-grid relative overflow-hidden rounded-3xl border border-white/10 px-4 py-6 shadow-[0_20px_60px_rgba(0,0,0,0.65)] sm:px-8 sm:py-8"
    >
      {/* Ambient top glow */}
      <div className="pointer-events-none absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-[#8CEB34]/40 to-transparent" />

      {/* Centered Hero Heading & Dual-Pill CTA Capsule */}
      <div className="relative z-10 mx-auto flex max-w-2xl flex-col items-center text-center">
        <span className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-[#12151B]/90 px-3 py-1 text-[11px] font-medium text-zinc-300">
          <span className="h-1.5 w-1.5 rounded-full bg-[#8CEB34]" />
          {demoMode ? 'RFC 5737 Demo Simulation' : 'Authorized Lab Telemetry'} ·{' '}
          <span className="tabular-mono text-zinc-200">{totalDevices}</span> Assets
        </span>

        <h2 className="mt-3 text-xl font-bold tracking-tight text-white sm:text-3xl">
          Ensuring Your Network&apos;s <span className="text-[#8CEB34]">Safety</span>
        </h2>

        <p className="mt-1.5 text-xs text-zinc-400 sm:text-sm">
          ScopeGuard-enforced monitoring &amp; non-offensive security audit · Last updated{' '}
          <span className="tabular-mono text-zinc-300">{formatTimestamp(lastUpdatedAt)}</span>
        </p>

        {/* Dual-Pill Capsule */}
        <div className="mt-5 flex w-full flex-col items-stretch justify-center gap-1.5 rounded-2xl border border-white/10 bg-[#12151B] p-1.5 shadow-xl sm:inline-flex sm:w-auto sm:flex-row sm:items-center sm:rounded-full">
          <button
            type="button"
            onClick={onRunMonitoring}
            disabled={runningCheck}
            className="inline-flex items-center justify-center gap-2 rounded-full bg-[#8CEB34] px-4 py-2 text-xs font-semibold text-[#060709] transition-colors hover:bg-[#9EF24B] disabled:opacity-50"
          >
            <Play className="h-3.5 w-3.5 fill-current" />
            {runningCheck ? 'Running Check...' : 'Run Monitoring Check'}
          </button>

          <Link
            to="/assessments"
            className="inline-flex items-center justify-center gap-1.5 rounded-full border border-white/10 bg-[#0A0C10] px-4 py-2 text-xs font-semibold text-zinc-200 transition-colors hover:border-white/25 hover:bg-white/[0.06] hover:text-white"
          >
            Security Assessment
            <ArrowRight className="h-3.5 w-3.5 text-[#8CEB34]" />
          </Link>
        </div>
      </div>

      {/* Circuit-Trace Padlock Core Hub + Clickable Device Nodes */}
      <div className="relative z-10 mt-7 grid grid-cols-1 items-center gap-4 md:grid-cols-12">
        {/* Left 3 Device Nodes */}
        <div className="min-w-0 space-y-2.5 md:col-span-4">
          {leftNodes.length > 0 ? (
            leftNodes.map((device) => renderDeviceNode(device, 'left'))
          ) : (
            <div className="rounded-2xl border border-dashed border-white/10 bg-[#12151B]/50 p-4 text-center text-xs text-zinc-500">
              No devices registered yet
            </div>
          )}
        </div>

        {/* Center Circuit Traces & Brushed Metallic Padlock Hub */}
        <div className="relative flex min-w-0 flex-col items-center justify-center py-2 md:col-span-4">
          {/* 45-degree SVG Circuit Traces (Desktop) */}
          <svg
            aria-hidden="true"
            viewBox="0 0 320 180"
            className="pointer-events-none hidden h-44 w-full md:block"
          >
            <defs>
              <linearGradient id="netguardCoreMetal" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0%" stopColor="#262B34" />
                <stop offset="50%" stopColor="#151921" />
                <stop offset="100%" stopColor="#0C0F14" />
              </linearGradient>
              <linearGradient id="netguardShackle" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#525866" />
                <stop offset="100%" stopColor="#1F242D" />
              </linearGradient>
            </defs>

            {/* Left 45-degree circuit traces */}
            <path
              d="M 8 34 L 58 34 L 94 70 L 122 70"
              fill="none"
              stroke={leftNodes[0] ? getStatusRingStyle(leftNodes[0].status).trace : '#3F3F46'}
              strokeOpacity="0.55"
              strokeWidth="1.5"
            />
            <path
              d="M 8 90 L 118 90"
              fill="none"
              stroke={leftNodes[1] ? getStatusRingStyle(leftNodes[1].status).trace : '#3F3F46'}
              strokeOpacity="0.55"
              strokeWidth="1.5"
            />
            <path
              d="M 8 146 L 58 146 L 94 110 L 122 110"
              fill="none"
              stroke={leftNodes[2] ? getStatusRingStyle(leftNodes[2].status).trace : '#3F3F46'}
              strokeOpacity="0.55"
              strokeWidth="1.5"
            />

            {/* Right 45-degree circuit traces */}
            <path
              d="M 312 34 L 262 34 L 226 70 L 198 70"
              fill="none"
              stroke={rightNodes[0] ? getStatusRingStyle(rightNodes[0].status).trace : '#3F3F46'}
              strokeOpacity="0.55"
              strokeWidth="1.5"
            />
            <path
              d="M 312 90 L 202 90"
              fill="none"
              stroke={rightNodes[1] ? getStatusRingStyle(rightNodes[1].status).trace : '#3F3F46'}
              strokeOpacity="0.55"
              strokeWidth="1.5"
            />
            <path
              d="M 312 146 L 262 146 L 226 110 L 198 110"
              fill="none"
              stroke={rightNodes[2] ? getStatusRingStyle(rightNodes[2].status).trace : '#3F3F46'}
              strokeOpacity="0.55"
              strokeWidth="1.5"
            />

            {/* Padlock Shackle */}
            <path
              d="M 138 66 L 138 44 A 22 22 0 0 1 182 44 L 182 66"
              fill="none"
              stroke="url(#netguardShackle)"
              strokeWidth="9"
              strokeLinecap="round"
            />

            {/* Central Metallic Padlock Body */}
            <rect
              x="116"
              y="64"
              width="88"
              height="76"
              rx="18"
              fill="url(#netguardCoreMetal)"
              stroke="rgba(140, 235, 52, 0.35)"
              strokeWidth="1.5"
            />
            <rect
              x="124"
              y="72"
              width="72"
              height="60"
              rx="12"
              fill="#0A0D12"
              stroke="rgba(255,255,255,0.08)"
              strokeWidth="1"
            />

            {/* 4 Live Status LED Pips */}
            {leds.map((led, idx) => {
              const cx = 136 + idx * 16
              return (
                <g key={led.label}>
                  <circle cx={cx} cy="92" r="4" fill={led.color} />
                  <circle cx={cx} cy="92" r="7" fill={led.color} fillOpacity="0.18" />
                </g>
              )
            })}

            <text
              x="160"
              y="116"
              textAnchor="middle"
              fill="#E4E4E7"
              fontSize="9"
              fontWeight="700"
              letterSpacing="1.5"
            >
              NETGUARD
            </text>
          </svg>

          {/* Compact Core Badge for Mobile + LED Status Legend */}
          <div className="flex flex-col items-center gap-2 md:mt-1">
            <div className="flex items-center gap-2 rounded-2xl border border-[#8CEB34]/30 bg-[#12151B] px-3.5 py-2 md:hidden">
              <ShieldCheck className="h-4 w-4 text-[#8CEB34]" />
              <span className="text-xs font-bold tracking-wider text-zinc-100">NETGUARD CORE</span>
            </div>
            <div className="flex flex-wrap items-center justify-center gap-3 text-[10px] font-semibold tracking-wider text-zinc-400">
              {leds.map((led) => (
                <span key={led.label} className="inline-flex items-center gap-1">
                  <span
                    className="h-1.5 w-1.5 rounded-full"
                    style={{ backgroundColor: led.color }}
                  />
                  <span className={led.textClass}>{led.label}</span>
                </span>
              ))}
            </div>
          </div>
        </div>

        {/* Right 3 Device Nodes */}
        <div className="min-w-0 space-y-2.5 md:col-span-4">
          {rightNodes.length > 0 ? (
            rightNodes.map((device) => renderDeviceNode(device, 'right'))
          ) : (
            <div className="rounded-2xl border border-dashed border-white/10 bg-[#12151B]/50 p-4 text-center text-xs text-zinc-500">
              Click any node to inspect telemetry
            </div>
          )}
        </div>
      </div>
    </section>
  )
}
