"""Deterministic zero-packet demo probe for RFC 5737 safe lab simulations."""

from __future__ import annotations

import hashlib
import ipaddress

from app.monitoring.models import (
    ProbeResult,
    calculate_latency_stats,
    calculate_packet_loss_pct,
    classify_probe_status,
)

# Deterministic baseline RTT profiles (ms) for seeded RFC 5737 demo hosts.
_DEMO_HOST_BASELINES_MS: dict[str, tuple[float, ...]] = {
    "192.0.2.1": (4.1, 4.4, 4.0, 4.3),
    "192.0.2.2": (5.9, 6.2, 6.0, 6.3),
    "192.0.2.3": (17.8, 19.1, 18.4, 18.7),
    "192.0.2.10": (12.1, 12.6, 12.3, 12.5),
    "192.0.2.20": (24.2, 25.0, 24.5, 25.1),
    "192.0.2.30": (31.4, 32.1, 31.8, 32.5),
}

_SUPPORTED_SCENARIOS: frozenset[str] = frozenset(
    {"online", "offline", "high_latency", "packet_loss", "monitoring_failed"}
)


def _deterministic_samples_for_ip(ip_address: str, count: int) -> list[float]:
    """Generate deterministic per-packet RTT samples (ms) for an IP without network I/O."""
    if ip_address in _DEMO_HOST_BASELINES_MS:
        base_pattern = _DEMO_HOST_BASELINES_MS[ip_address]
        return [base_pattern[idx % len(base_pattern)] for idx in range(count)]

    digest = hashlib.sha256(ip_address.encode("utf-8")).digest()
    base_ms = 6.0 + (digest[0] % 38)  # 6.0ms .. 43.0ms
    samples: list[float] = []
    for idx in range(count):
        jitter_offset = ((digest[(idx + 1) % len(digest)] % 15) - 7) * 0.25
        samples.append(round(max(1.0, base_ms + jitter_offset), 2))
    return samples


async def run_demo_probe(
    ip_address: str,
    count: int = 4,
    latency_threshold_ms: float = 100.0,
    packet_loss_threshold_pct: float = 5.0,
    scenario: str | None = None,
) -> ProbeResult:
    """Return a deterministic simulated ProbeResult without sending any real packets."""
    if not isinstance(ip_address, str) or not ip_address.strip():
        raise ValueError("ip_address must be a non-empty IP address string.")
    validated_ip = str(ipaddress.ip_address(ip_address.strip()))

    if count < 1:
        raise ValueError("count must be >= 1.")

    normalized_scenario = scenario.strip().lower() if scenario else None
    if normalized_scenario is not None and normalized_scenario not in _SUPPORTED_SCENARIOS:
        raise ValueError(f"Unsupported demo scenario: '{scenario}'.")

    if normalized_scenario == "monitoring_failed":
        return ProbeResult(
            status="monitoring_failed",
            probe_method="demo",
            packets_sent=count,
            packets_received=0,
            packet_loss_pct=100.0,
            latency_ms=None,
            min_latency_ms=None,
            max_latency_ms=None,
            jitter_ms=None,
            error_message="Simulated monitoring probe failure (demo scenario).",
            is_demo=True,
        )

    if normalized_scenario == "offline":
        return ProbeResult(
            status="offline",
            probe_method="demo",
            packets_sent=count,
            packets_received=0,
            packet_loss_pct=100.0,
            latency_ms=None,
            min_latency_ms=None,
            max_latency_ms=None,
            jitter_ms=None,
            error_message="Simulated target unreachable (demo scenario: offline).",
            is_demo=True,
        )

    base_samples = _deterministic_samples_for_ip(validated_ip, count)

    if normalized_scenario == "high_latency":
        floor_ms = max(float(latency_threshold_ms) + 40.0, 145.0)
        samples = [round(floor_ms + (idx * 3.5), 2) for idx in range(count)]
        packets_received = count
    elif normalized_scenario == "packet_loss":
        if count == 1:
            # Ensure a packet_loss demo scenario demonstrates loss rather than 0% or 100%.
            effective_sent = 4
            packets_received = 2
            samples = _deterministic_samples_for_ip(validated_ip, packets_received)
            loss_pct = calculate_packet_loss_pct(effective_sent, packets_received)
            avg_ms, min_ms, max_ms, jitter_ms = calculate_latency_stats(samples)
            status = classify_probe_status(
                packets_sent=effective_sent,
                packets_received=packets_received,
                latency_avg_ms=avg_ms,
                packet_loss_pct=loss_pct,
                latency_threshold_ms=latency_threshold_ms,
                packet_loss_threshold_pct=packet_loss_threshold_pct,
            )
            return ProbeResult(
                status=status,
                probe_method="demo",
                packets_sent=effective_sent,
                packets_received=packets_received,
                packet_loss_pct=loss_pct,
                latency_ms=avg_ms,
                min_latency_ms=min_ms,
                max_latency_ms=max_ms,
                jitter_ms=jitter_ms,
                error_message=None,
                is_demo=True,
            )
        packets_received = max(1, count // 2)
        samples = base_samples[:packets_received]
    elif normalized_scenario == "online":
        cap_ms = max(2.0, min(float(latency_threshold_ms) * 0.25, 25.0))
        samples = [round(min(sample, cap_ms), 2) for sample in base_samples]
        packets_received = count
    else:
        samples = base_samples
        packets_received = count

    loss_pct = calculate_packet_loss_pct(count, packets_received)
    avg_ms, min_ms, max_ms, jitter_ms = calculate_latency_stats(samples)
    status = classify_probe_status(
        packets_sent=count,
        packets_received=packets_received,
        latency_avg_ms=avg_ms,
        packet_loss_pct=loss_pct,
        latency_threshold_ms=latency_threshold_ms,
        packet_loss_threshold_pct=packet_loss_threshold_pct,
    )

    return ProbeResult(
        status=status,
        probe_method="demo",
        packets_sent=count,
        packets_received=packets_received,
        packet_loss_pct=loss_pct,
        latency_ms=avg_ms,
        min_latency_ms=min_ms,
        max_latency_ms=max_ms,
        jitter_ms=jitter_ms,
        error_message=None,
        is_demo=True,
    )
