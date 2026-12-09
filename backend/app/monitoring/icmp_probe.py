"""Safe asynchronous ICMP ping probe using subprocess exec (never shell=True)."""

from __future__ import annotations

import asyncio
import ipaddress
import re
import sys

from app.monitoring.models import (
    ProbeResult,
    calculate_latency_stats,
    calculate_packet_loss_pct,
    classify_probe_status,
)

_LATENCY_RE = re.compile(r"\btime\s*([<=])\s*([0-9]+(?:\.[0-9]+)?)\s*ms\b", re.IGNORECASE)
_WINDOWS_SUMMARY_RE = re.compile(
    r"Sent\s*=\s*(\d+)\s*,\s*Received\s*=\s*(\d+)", re.IGNORECASE
)
_POSIX_SUMMARY_RE = re.compile(
    r"(\d+)\s+packets\s+transmitted\s*,\s*(\d+)\s+(?:packets\s+)?received",
    re.IGNORECASE,
)


def _extract_latency_samples(stdout: str) -> list[float]:
    """Extract per-reply latency samples in milliseconds from ping output."""
    samples: list[float] = []
    for operator, raw_value in _LATENCY_RE.findall(stdout):
        value = float(raw_value)
        if operator == "<":
            samples.append(0.5 if value <= 1.0 else round(value / 2.0, 2))
        else:
            samples.append(value)
    return samples


def parse_windows_ping_output(
    stdout: str, requested_count: int
) -> tuple[int, int, list[float]]:
    """Parse Windows ``ping`` output into ``(sent, received, latency_samples_ms)``."""
    samples = _extract_latency_samples(stdout)
    match = _WINDOWS_SUMMARY_RE.search(stdout)
    if match:
        sent = max(0, int(match.group(1)))
        received = max(0, min(int(match.group(2)), sent)) if sent > 0 else 0
        return (sent, received, samples)

    sent = max(0, int(requested_count))
    received = min(len(samples), sent) if sent > 0 else 0
    return (sent, received, samples)


def parse_posix_ping_output(
    stdout: str, requested_count: int
) -> tuple[int, int, list[float]]:
    """Parse POSIX/Linux/macOS ``ping`` output into ``(sent, received, latency_samples_ms)``."""
    samples = _extract_latency_samples(stdout)
    match = _POSIX_SUMMARY_RE.search(stdout)
    if match:
        sent = max(0, int(match.group(1)))
        received = max(0, min(int(match.group(2)), sent)) if sent > 0 else 0
        return (sent, received, samples)

    sent = max(0, int(requested_count))
    received = min(len(samples), sent) if sent > 0 else 0
    return (sent, received, samples)


def _failed_icmp_result(count: int, error_message: str) -> ProbeResult:
    """Build a monitoring_failed ProbeResult for ICMP execution/parse errors."""
    return ProbeResult(
        status="monitoring_failed",
        probe_method="icmp",
        packets_sent=count,
        packets_received=0,
        packet_loss_pct=100.0,
        latency_ms=None,
        min_latency_ms=None,
        max_latency_ms=None,
        jitter_ms=None,
        error_message=error_message,
        is_demo=False,
    )


async def run_icmp_probe(
    ip_address: str,
    count: int = 4,
    timeout_seconds: int = 5,
    latency_threshold_ms: float = 100.0,
    packet_loss_threshold_pct: float = 5.0,
) -> ProbeResult:
    """Execute an ICMP echo probe against a validated IP address via subprocess exec."""
    if not isinstance(ip_address, str) or not ip_address.strip():
        raise ValueError("ip_address must be a non-empty IP address string.")
    validated_ip = str(ipaddress.ip_address(ip_address.strip()))

    if count < 1:
        raise ValueError("count must be >= 1.")
    if timeout_seconds < 1:
        raise ValueError("timeout_seconds must be >= 1.")

    is_windows = sys.platform == "win32"
    if is_windows:
        timeout_ms = max(1000, int(timeout_seconds) * 1000)
        cmd = ["ping", "-n", str(count), "-w", str(timeout_ms), validated_ip]
    else:
        cmd = ["ping", "-c", str(count), "-W", str(int(timeout_seconds)), validated_ip]

    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
    except (FileNotFoundError, PermissionError, OSError) as exc:
        return _failed_icmp_result(count, f"Failed to execute ping: {exc}")

    # Allow enough wall-clock time for every echo attempt to time out cleanly.
    overall_wait_seconds = (int(timeout_seconds) * int(count)) + 5.0
    try:
        stdout_bytes, stderr_bytes = await asyncio.wait_for(
            proc.communicate(),
            timeout=overall_wait_seconds,
        )
    except (asyncio.TimeoutError, TimeoutError):
        try:
            proc.kill()
            await proc.wait()
        except OSError:
            pass
        return _failed_icmp_result(
            count,
            f"ICMP ping subprocess timed out after {overall_wait_seconds:.1f}s.",
        )
    except OSError as exc:
        return _failed_icmp_result(count, f"ICMP ping subprocess error: {exc}")

    stdout_text = stdout_bytes.decode("utf-8", errors="replace")
    stderr_text = stderr_bytes.decode("utf-8", errors="replace").strip()

    if is_windows:
        has_summary = bool(_WINDOWS_SUMMARY_RE.search(stdout_text))
        sent, received, samples = parse_windows_ping_output(stdout_text, count)
    else:
        has_summary = bool(_POSIX_SUMMARY_RE.search(stdout_text))
        sent, received, samples = parse_posix_ping_output(stdout_text, count)

    if not has_summary and not samples:
        detail = stderr_text or stdout_text.strip() or f"exit code {proc.returncode}"
        return _failed_icmp_result(count, f"Unparseable ping output: {detail}")

    packet_loss_pct = calculate_packet_loss_pct(sent, received)
    avg_ms, min_ms, max_ms, jitter_ms = calculate_latency_stats(samples)
    status = classify_probe_status(
        packets_sent=sent,
        packets_received=received,
        latency_avg_ms=avg_ms,
        packet_loss_pct=packet_loss_pct,
        latency_threshold_ms=latency_threshold_ms,
        packet_loss_threshold_pct=packet_loss_threshold_pct,
    )
    error_message = (
        stderr_text or "No ICMP echo replies received." if status == "offline" else None
    )

    return ProbeResult(
        status=status,
        probe_method="icmp",
        packets_sent=sent,
        packets_received=received,
        packet_loss_pct=packet_loss_pct,
        latency_ms=avg_ms,
        min_latency_ms=min_ms,
        max_latency_ms=max_ms,
        jitter_ms=jitter_ms,
        error_message=error_message,
        is_demo=False,
    )
