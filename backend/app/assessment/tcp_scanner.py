"""Safe bounded asyncio TCP connect fallback scanner for NetGuard assessments."""

from __future__ import annotations

import asyncio
import contextlib
import errno
import time
from collections.abc import Sequence

from app.assessment.models import (
    PORT_SERVICE_MAP,
    DiscoveredHost,
    PortObservation,
    resolve_profile_ports,
    validate_host_ips,
)

TCP_SCANNER_CONCURRENCY: int = 20

TCP_FALLBACK_LIMITATIONS_NOTE: str = (
    "TCP connect fallback mode (asyncio socket): verifies TCP reachability on curated ports "
    "only. It cannot fingerprint application service versions, inspect TLS certificates, or scan UDP ports."
)

_REFUSED_ERRNOS: frozenset[int] = frozenset(
    code
    for code in (
        getattr(errno, "ECONNREFUSED", None),
        getattr(errno, "WSAECONNREFUSED", None),
    )
    if code is not None
)


async def _probe_single_tcp_port(
    semaphore: asyncio.Semaphore,
    host_ip: str,
    port: int,
    per_port_timeout: float,
) -> tuple[str, int, str, float | None]:
    """Attempt a bounded TCP connect to `(host_ip, port)` and classify state."""
    async with semaphore:
        started = time.perf_counter()
        writer: asyncio.StreamWriter | None = None
        try:
            _, writer = await asyncio.wait_for(
                asyncio.open_connection(host_ip, port),
                timeout=per_port_timeout,
            )
            latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
            return host_ip, port, "open", latency_ms
        except ConnectionRefusedError:
            latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
            return host_ip, port, "closed", latency_ms
        except asyncio.TimeoutError:
            return host_ip, port, "filtered", None
        except OSError as exc:
            if exc.errno in _REFUSED_ERRNOS:
                latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
                return host_ip, port, "closed", latency_ms
            return host_ip, port, "unreachable", None
        finally:
            if writer is not None:
                with contextlib.suppress(OSError):
                    writer.close()
                with contextlib.suppress(OSError, asyncio.TimeoutError):
                    await asyncio.wait_for(writer.wait_closed(), timeout=0.2)


async def run_tcp_port_scan(
    hosts: Sequence[str],
    profile: str = "top_ports",
    ports: Sequence[int] | None = None,
    per_port_timeout: float = 1.5,
    max_concurrency: int = TCP_SCANNER_CONCURRENCY,
) -> tuple[list[DiscoveredHost], list[PortObservation], str]:
    """Scan curated or validated custom TCP ports concurrently with bounded semaphore."""
    validated_hosts = validate_host_ips(hosts)
    selected_ports = resolve_profile_ports(profile, ports)
    semaphore = asyncio.Semaphore(max(1, min(max_concurrency, TCP_SCANNER_CONCURRENCY)))

    tasks = [
        asyncio.create_task(_probe_single_tcp_port(semaphore, host_ip, port, per_port_timeout))
        for host_ip in validated_hosts
        for port in selected_ports
    ]
    try:
        results = await asyncio.gather(*tasks)
    except BaseException:
        for task in tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        raise

    host_latencies: dict[str, list[float]] = {}
    observations: list[PortObservation] = []

    for host_ip, port, state, latency_ms in results:
        if state in ("open", "closed") and latency_ms is not None:
            host_latencies.setdefault(host_ip, []).append(latency_ms)
        if state == "open":
            observations.append(
                PortObservation(
                    host_ip=host_ip,
                    port=port,
                    protocol="tcp",
                    state="open",
                    service_name=PORT_SERVICE_MAP.get(port, "unknown"),
                    service_version=None,
                    banner=None,
                    is_expected=False,
                )
            )

    discovered_hosts = [
        DiscoveredHost(
            ip_address=host_ip,
            hostname=None,
            mac_address=None,
            status="online",
            latency_ms=round(min(host_latencies[host_ip]), 2),
        )
        for host_ip in validated_hosts
        if host_ip in host_latencies
    ]

    return discovered_hosts, observations, TCP_FALLBACK_LIMITATIONS_NOTE
