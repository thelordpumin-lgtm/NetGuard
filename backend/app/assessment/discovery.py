"""Authorized CIDR host discovery orchestrating demo, Nmap -sn, and bounded fallback sweeps."""

from __future__ import annotations

import asyncio
import contextlib
import errno
import inspect
import sys
import time
from collections.abc import Awaitable, Callable, Sequence
from typing import Any

from app.assessment.demo_scanner import run_demo_discovery
from app.assessment.models import DiscoveredHost, validate_host_ips
from app.assessment.nmap_scanner import run_nmap_discovery
from app.core.config import detect_nmap_path
from app.core.scope_guard import ScopeGuard

DiscoveryCallable = Callable[..., Awaitable[list[DiscoveredHost]] | list[DiscoveredHost]]

_DISCOVERY_TCP_PORTS: tuple[int, ...] = (22, 80, 443, 445)
_DISCOVERY_CONCURRENCY: int = 20

_REFUSED_ERRNOS: frozenset[int] = frozenset(
    code
    for code in (
        getattr(errno, "ECONNREFUSED", None),
        getattr(errno, "WSAECONNREFUSED", None),
    )
    if code is not None
)


async def _call_discovery_runner(runner: DiscoveryCallable, *args: Any, **kwargs: Any) -> list[DiscoveredHost]:
    result = runner(*args, **kwargs)
    if inspect.isawaitable(result):
        return await result
    return result


async def _probe_host_tcp_alive(host_ip: str, timeout: float = 0.75) -> float | None:
    """Check if a host responds via TCP SYN-ACK or RST on common ports."""
    for port in _DISCOVERY_TCP_PORTS:
        started = time.perf_counter()
        writer: asyncio.StreamWriter | None = None
        try:
            _, writer = await asyncio.wait_for(
                asyncio.open_connection(host_ip, port),
                timeout=timeout,
            )
            return round((time.perf_counter() - started) * 1000.0, 2)
        except ConnectionRefusedError:
            return round((time.perf_counter() - started) * 1000.0, 2)
        except OSError as exc:
            if exc.errno in _REFUSED_ERRNOS:
                return round((time.perf_counter() - started) * 1000.0, 2)
        except asyncio.TimeoutError:
            continue
        finally:
            if writer is not None:
                with contextlib.suppress(OSError):
                    writer.close()
                with contextlib.suppress(OSError, asyncio.TimeoutError):
                    await asyncio.wait_for(writer.wait_closed(), timeout=0.1)
    return None


async def _probe_host_icmp_alive(host_ip: str, timeout_seconds: int = 1) -> bool:
    """Fallback single-packet ping check using create_subprocess_exec (shell=False)."""
    if sys.platform == "win32":
        cmd = ["ping", "-n", "1", "-w", str(max(100, timeout_seconds * 1000)), host_ip]
    else:
        cmd = ["ping", "-c", "1", "-W", str(max(1, timeout_seconds)), host_ip]

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.DEVNULL,
    )
    try:
        rc = await asyncio.wait_for(proc.wait(), timeout=float(timeout_seconds + 1))
        return rc == 0
    except (asyncio.TimeoutError, asyncio.CancelledError):
        if proc.returncode is None:
            with contextlib.suppress(ProcessLookupError):
                proc.kill()
            with contextlib.suppress(ProcessLookupError):
                await proc.wait()
        if isinstance(sys.exc_info()[1], asyncio.CancelledError):
            raise
        return False


async def run_fallback_discovery(
    hosts: Sequence[str],
    per_host_timeout: float = 0.75,
    include_icmp_fallback: bool = True,
) -> list[DiscoveredHost]:
    """Bounded async TCP/ICMP host discovery sweep when Nmap is unavailable."""
    validated_hosts = validate_host_ips(hosts)
    semaphore = asyncio.Semaphore(_DISCOVERY_CONCURRENCY)

    async def _check_one(ip: str) -> DiscoveredHost | None:
        async with semaphore:
            started = time.perf_counter()
            tcp_latency = await _probe_host_tcp_alive(ip, timeout=per_host_timeout)
            if tcp_latency is not None:
                return DiscoveredHost(ip_address=ip, status="online", latency_ms=tcp_latency)
            if include_icmp_fallback and await _probe_host_icmp_alive(ip, timeout_seconds=1):
                elapsed = round((time.perf_counter() - started) * 1000.0, 2)
                return DiscoveredHost(ip_address=ip, status="online", latency_ms=elapsed)
            return None

    tasks = [asyncio.create_task(_check_one(ip)) for ip in validated_hosts]
    try:
        results = await asyncio.gather(*tasks)
    except BaseException:
        for task in tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        raise

    return [host for host in results if host is not None]


async def discover_authorized_hosts(
    target_spec: str,
    active_scopes: Sequence[Any],
    demo_mode: bool,
    max_hosts: int = 64,
    timeout_seconds: int = 30,
    demo_discovery_runner: DiscoveryCallable | None = None,
    nmap_discovery_runner: DiscoveryCallable | None = None,
    fallback_discovery_runner: DiscoveryCallable | None = None,
) -> tuple[str, Any, list[str], list[DiscoveredHost], str]:
    """Authorize target via ScopeGuard first, then execute demo, Nmap -sn, or fallback sweep."""
    normalized_target, matched_scope, expanded_hosts = ScopeGuard.authorize_target(
        target_spec,
        active_scopes=active_scopes,
        demo_mode=demo_mode,
        max_hosts_per_run=max_hosts,
    )

    if demo_mode:
        runner = demo_discovery_runner or run_demo_discovery
        discovered = await _call_discovery_runner(runner, expanded_hosts)
        return normalized_target, matched_scope, expanded_hosts, discovered, "demo"

    if nmap_discovery_runner is not None or detect_nmap_path() is not None:
        runner = nmap_discovery_runner or run_nmap_discovery
        discovered = await _call_discovery_runner(
            runner,
            expanded_hosts,
            timeout_seconds=timeout_seconds,
        )
        return normalized_target, matched_scope, expanded_hosts, discovered, "nmap"

    runner = fallback_discovery_runner or run_fallback_discovery
    discovered = await _call_discovery_runner(runner, expanded_hosts)
    return normalized_target, matched_scope, expanded_hosts, discovered, "tcp_socket"
