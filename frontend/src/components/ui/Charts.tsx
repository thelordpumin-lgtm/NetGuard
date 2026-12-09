import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { OverviewSeriesPoint } from '../../types/api'
import { formatChartTime } from '../../utils/format'

const TOOLTIP_STYLE = {
  backgroundColor: '#0E1116',
  border: '1px solid rgba(255,255,255,0.12)',
  borderRadius: '12px',
  color: '#F4F4F5',
  fontSize: '12px',
}

export function DeviceStatusChart({
  online,
  degraded,
  offline,
  unknown,
}: {
  online: number
  degraded: number
  offline: number
  unknown: number
}) {
  const data = [
    { name: 'Online', count: online, color: '#8CEB34' },
    { name: 'Degraded', count: degraded, color: '#F59E0B' },
    { name: 'Offline', count: offline, color: '#F43F5E' },
    { name: 'Unknown', count: unknown, color: '#71717A' },
  ]

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 10, right: 16, left: -12, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1E232B" vertical={false} />
          <XAxis dataKey="name" stroke="#A1A1AA" fontSize={12} tickLine={false} />
          <YAxis stroke="#A1A1AA" fontSize={12} allowDecimals={false} tickLine={false} />
          <Tooltip contentStyle={TOOLTIP_STYLE} />
          <Bar dataKey="count" name="Devices" radius={[6, 6, 0, 0]}>
            {data.map((entry) => (
              <Cell key={entry.name} fill={entry.color} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

export function LatencyLineChart({
  series,
  thresholdMs,
}: {
  series: OverviewSeriesPoint[]
  thresholdMs?: number
}) {
  const data = series.map((pt) => ({
    time: formatChartTime(pt.checked_at),
    latency: pt.avg_latency_ms,
  }))

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 10, right: 16, left: -8, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1E232B" />
          <XAxis dataKey="time" stroke="#A1A1AA" fontSize={11} tickLine={false} />
          <YAxis stroke="#A1A1AA" fontSize={11} tickLine={false} unit=" ms" />
          <Tooltip contentStyle={TOOLTIP_STYLE} />
          {thresholdMs !== undefined && thresholdMs > 0 && (
            <ReferenceLine
              y={thresholdMs}
              stroke="#F59E0B"
              strokeDasharray="4 4"
              label={{
                value: `Threshold: ${thresholdMs} ms`,
                position: 'insideTopRight',
                fill: '#FBBF24',
                fontSize: 10,
              }}
            />
          )}
          <Line
            type="monotone"
            dataKey="latency"
            name="Avg Latency (ms)"
            stroke="#8CEB34"
            strokeWidth={2}
            dot={{ r: 3, fill: '#8CEB34' }}
            activeDot={{ r: 5 }}
            connectNulls
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}

export function PacketLossChart({
  series,
  thresholdPct,
}: {
  series: OverviewSeriesPoint[]
  thresholdPct?: number
}) {
  const data = series.map((pt) => ({
    time: formatChartTime(pt.checked_at),
    loss: pt.packet_loss_pct,
  }))

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 10, right: 16, left: -8, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1E232B" />
          <XAxis dataKey="time" stroke="#A1A1AA" fontSize={11} tickLine={false} />
          <YAxis stroke="#A1A1AA" fontSize={11} domain={[0, 100]} tickLine={false} unit="%" />
          <Tooltip contentStyle={TOOLTIP_STYLE} />
          {thresholdPct !== undefined && thresholdPct > 0 && (
            <ReferenceLine
              y={thresholdPct}
              stroke="#F43F5E"
              strokeDasharray="4 4"
              label={{
                value: `Threshold: ${thresholdPct}%`,
                position: 'top',
                dy: -4,
                fill: '#FB7185',
                fontSize: 10,
              }}
            />
          )}
          <Line
            type="monotone"
            dataKey="loss"
            name="Packet Loss (%)"
            stroke="#F59E0B"
            strokeWidth={2}
            dot={{ r: 3, fill: '#F59E0B' }}
            connectNulls
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}

export function AvailabilityAreaChart({ series }: { series: OverviewSeriesPoint[] }) {
  const data = series.map((pt) => ({
    time: formatChartTime(pt.checked_at),
    availability: pt.availability_pct,
  }))

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 10, right: 16, left: -8, bottom: 0 }}>
          <defs>
            <linearGradient id="netguardAvailabilityGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#8CEB34" stopOpacity={0.35} />
              <stop offset="95%" stopColor="#8CEB34" stopOpacity={0.02} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#1E232B" />
          <XAxis dataKey="time" stroke="#A1A1AA" fontSize={11} tickLine={false} />
          <YAxis stroke="#A1A1AA" fontSize={11} domain={[0, 100]} tickLine={false} unit="%" />
          <Tooltip contentStyle={TOOLTIP_STYLE} />
          <Area
            type="monotone"
            dataKey="availability"
            name="Availability (%)"
            stroke="#8CEB34"
            strokeWidth={2}
            fill="url(#netguardAvailabilityGrad)"
            connectNulls
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  )
}
