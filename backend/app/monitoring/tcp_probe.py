"""Asynchronous TCP handshake RTT probe for host/service reachability."""

from __future__ import annotations

import asyncio
import errno
import ipaddress
import time

from app.monitoring.models import (
    ProbeResult,
    calculate_latency_stats,
    calculate_packet_loss_pct,
    classify_probe_status,
)

# Network/target-level errors that indicate the target is unreachable or refusing
# connections rather than a local probe configuration/OS failure.
_TARGET_UNREACHABLE_ERRNOS: frozenset[int] = frozenset(
    {
        errno.ECONNREFUSED,
        errno.ETIMEDOUT,
        errno.EHOSTUNREACH,
        errno.ENETUNREACH,
        errno.ECONNRESET,
        getattr(errno, "EHOSTDOWN", errno.EHOSTUNREACH),
        getattr(errno, "ENETDOWN", errno.ENETUNREACH),
        10050,  # WSAENETDOWN
        10051,  # WSAENETUNREACH
        10060,  # WSAETIMEDOUT
        10061,  # WSAECONNREFUSED
        10064,  # WSAEHOSTDOWN
        10065,  # WSAEHOSTUNREACH
    }
)


def _is_target_unreachable_error(exc: BaseException) -> bool:
    """Return True when an exception reflects target unreachability/refusal/timeout."""
    if isinstance(
        exc,
        (
            asyncio.TimeoutError,
            TimeoutError,
            ConnectionRefusedError,
            ConnectionResetError,
            ConnectionAbortedError,
        ),
    ):
        return True
    if isinstance(exc, OSError) and exc.errno in _TARGET_UNREACHABLE_ERRNOS:
        return True
    return False


async def _close_writer_cleanly(writer: asyncio.StreamWriter) -> None:
    """Close an asyncio StreamWriter without letting cleanup errors leak."""
    try:
        writer.close()
        await asyncio.wait_for(writer.wait_closed(), timeout=1.0)
    except Exception:
        pass


async def run_tcp_probe(
    ip_address: str,
    port: int = 80,
    count: int = 3,
    timeout_seconds: int = 3,
    latency_threshold_ms: float = 100.0,
    packet_loss_threshold_pct: float = 5.0,
) -> ProbeResult:
    """Measure TCP connection handshake RTT against a validated IP and port."""
    if not isinstance(ip_address, str) or not ip_address.strip():
        raise ValueError("ip_address must be a non-empty IP address string.")
    validated_ip = str(ipaddress.ip_address(ip_address.strip()))

    if not isinstance(port, int) or isinstance(port, bool) or not (1 <= port <= 65535):
        raise ValueError("port must be an integer between 1 and 65535.")
    if count < 1:
        raise ValueError("count must be >= 1.")
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be > 0.")

    samples_ms: list[float] = []
    packets_received = 0
    last_target_error: str | None = None

    for _ in range(count):
        start = time.perf_counter()
        try:
            _reader, writer = await asyncio.wait_for(
                asyncio.open_connection(validated_ip, port),
                timeout=timeout_seconds,
            )
            rtt_ms = (time.perf_counter() - start) * 1000.0
            await _close_writer_cleanly(writer)
            samples_ms.append(round(rtt_ms, 2))
            packets_received += 1
        except Exception as exc:
            if _is_target_unreachable_error(exc):
                last_target_error = str(exc) or exc.__class__.__name__
                continue
            return ProbeResult(
                status="monitoring_failed",
                probe_method="tcp",
                packets_sent=count,
                packets_received=0,
                packet_loss_pct=100.0,
                latency_ms=None,
                min_latency_ms=None,
                max_latency_ms=None,
                jitter_ms=None,
                error_message=f"TCP probe error on {validated_ip}:{port}: {exc}",
                is_demo=False,
            )

    packet_loss_pct = calculate_packet_loss_pct(count, packets_received)
    avg_ms, min_ms, max_ms, jitter_ms = calculate_latency_stats(samples_ms)
    status = classify_probe_status(
        packets_sent=count,
        packets_received=packets_received,
        latency_avg_ms=avg_ms,
        packet_loss_pct=packet_loss_pct,
        latency_threshold_ms=latency_threshold_ms,
        packet_loss_threshold_pct=packet_loss_threshold_pct,
    )
    error_message = (
        last_target_error or f"TCP connection to {validated_ip}:{port} failed."
        if status == "offline"
        else None
    )

    return ProbeResult(
        status=status,
        probe_method="tcp",
        packets_sent=count,
        packets_received=packets_received,
        packet_loss_pct=packet_loss_pct,
        latency_ms=avg_ms,
        min_latency_ms=min_ms,
        max_latency_ms=max_ms,
        jitter_ms=jitter_ms,
        error_message=error_message,
        is_demo=False,
    )
