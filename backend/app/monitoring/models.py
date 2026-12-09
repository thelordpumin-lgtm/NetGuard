"""Pure monitoring data structures and metric calculation helpers."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

ProbeStatus = Literal["online", "degraded", "offline", "monitoring_failed", "unknown"]
ProbeMethod = Literal["icmp", "tcp", "demo"]

OBSERVABLE_STATUSES: frozenset[str] = frozenset({"online", "degraded", "offline"})
UP_STATUSES: frozenset[str] = frozenset({"online", "degraded"})


@dataclass(frozen=True)
class ProbeResult:
    """Normalized outcome of an availability and latency probe."""

    status: ProbeStatus
    probe_method: ProbeMethod
    packets_sent: int
    packets_received: int
    packet_loss_pct: float
    latency_ms: float | None
    min_latency_ms: float | None
    max_latency_ms: float | None
    jitter_ms: float | None
    error_message: str | None = None
    is_demo: bool = False


def calculate_packet_loss_pct(packets_sent: int, packets_received: int) -> float:
    """Compute packet loss percentage clamped to [0.0, 100.0] and rounded to 2 decimals."""
    if packets_sent <= 0:
        return 100.0
    raw_loss = ((packets_sent - packets_received) / packets_sent) * 100.0
    return round(max(0.0, min(100.0, raw_loss)), 2)


def calculate_latency_stats(
    samples_ms: Sequence[float],
) -> tuple[float | None, float | None, float | None, float | None]:
    """Compute (avg, min, max, jitter) latency statistics in ms rounded to 2 decimals."""
    if not samples_ms:
        return (None, None, None, None)

    values = [float(sample) for sample in samples_ms]
    avg_ms = round(sum(values) / len(values), 2)
    min_ms = round(min(values), 2)
    max_ms = round(max(values), 2)

    if len(values) == 1:
        jitter_ms = 0.0
    else:
        consecutive_diffs = [
            abs(values[idx] - values[idx - 1]) for idx in range(1, len(values))
        ]
        jitter_ms = round(sum(consecutive_diffs) / len(consecutive_diffs), 2)

    return (avg_ms, min_ms, max_ms, jitter_ms)


def calculate_availability_pct(statuses: Sequence[str]) -> float | None:
    """Compute availability percentage across observable statuses only.

    Excludes ``monitoring_failed`` and ``unknown`` so probe execution errors do not
    distort target uptime percentages. Returns ``None`` when no observable samples exist.
    """
    observable = [status for status in statuses if status in OBSERVABLE_STATUSES]
    if not observable:
        return None
    up_count = sum(1 for status in observable if status in UP_STATUSES)
    return round((up_count / len(observable)) * 100.0, 2)


def classify_probe_status(
    packets_sent: int,
    packets_received: int,
    latency_avg_ms: float | None,
    packet_loss_pct: float,
    latency_threshold_ms: float,
    packet_loss_threshold_pct: float,
) -> ProbeStatus:
    """Classify a completed probe into online, degraded, or offline."""
    if packets_received <= 0 or packets_sent <= 0:
        return "offline"
    if packet_loss_pct > packet_loss_threshold_pct or (
        latency_avg_ms is not None and latency_avg_ms > latency_threshold_ms
    ):
        return "degraded"
    return "online"
