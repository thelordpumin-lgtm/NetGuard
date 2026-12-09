"""Scope-enforced monitoring probe engine dispatching demo, ICMP, and TCP probes."""

from __future__ import annotations

import inspect
import ipaddress
from collections.abc import Awaitable, Callable, Sequence
from typing import Any

from app.core.exceptions import ValidationDomainError
from app.core.scope_guard import ScopeGuard
from app.monitoring.demo_probe import run_demo_probe
from app.monitoring.icmp_probe import run_icmp_probe
from app.monitoring.models import ProbeResult
from app.monitoring.tcp_probe import run_tcp_probe

ProbeCallable = Callable[..., Awaitable[ProbeResult] | ProbeResult]

_VALID_PROBE_METHODS: frozenset[str] = frozenset({"icmp", "tcp", "demo"})


async def _call_runner(runner: ProbeCallable, **kwargs: Any) -> ProbeResult:
    """Invoke a sync or async probe callable and return its ProbeResult."""
    result = runner(**kwargs)
    if inspect.isawaitable(result):
        return await result
    return result


def _validate_single_host_ip(ip_address: str) -> str:
    """Validate that the target string is a single IPv4/IPv6 host address (no CIDR)."""
    if not isinstance(ip_address, str) or not ip_address.strip() or "/" in ip_address:
        raise ValidationDomainError(
            "Monitoring target must be a single valid IP address.",
            code="INVALID_TARGET_SYNTAX",
        )
    try:
        return str(ipaddress.ip_address(ip_address.strip()))
    except ValueError as exc:
        raise ValidationDomainError(
            f"Malformed IP address: '{ip_address}'.",
            code="INVALID_TARGET_SYNTAX",
            details=[{"input": ip_address, "reason": str(exc)}],
        ) from exc


class MonitoringEngine:
    """Coordinates ScopeGuard checks and dispatches monitoring probes safely."""

    def __init__(
        self,
        icmp_runner: ProbeCallable | None = None,
        tcp_runner: ProbeCallable | None = None,
        demo_runner: ProbeCallable | None = None,
    ) -> None:
        self._icmp_runner: ProbeCallable = icmp_runner or run_icmp_probe
        self._tcp_runner: ProbeCallable = tcp_runner or run_tcp_probe
        self._demo_runner: ProbeCallable = demo_runner or run_demo_probe

    async def probe_target(
        self,
        ip_address: str,
        probe_method: str,
        active_scopes: Sequence[Any],
        demo_mode: bool,
        latency_threshold_ms: float = 100.0,
        packet_loss_threshold_pct: float = 5.0,
        probe_port: int | None = None,
        count: int = 4,
        timeout_seconds: int = 5,
        scenario: str | None = None,
    ) -> ProbeResult:
        """Authorize target against active scopes and execute the appropriate probe."""
        method = probe_method.strip().lower() if isinstance(probe_method, str) else ""
        if method not in _VALID_PROBE_METHODS:
            raise ValidationDomainError(
                f"Unsupported probe method: '{probe_method}'.",
                code="INVALID_PROBE_METHOD",
            )

        normalized_ip = _validate_single_host_ip(ip_address)

        if demo_mode or method == "demo":
            if active_scopes:
                ScopeGuard.authorize_target(
                    normalized_ip,
                    active_scopes=active_scopes,
                    demo_mode=True,
                )
            else:
                ScopeGuard.validate_scope_definition(
                    normalized_ip,
                    max_hosts=1,
                    is_demo_scope=True,
                )

            return await _call_runner(
                self._demo_runner,
                ip_address=normalized_ip,
                count=count,
                latency_threshold_ms=latency_threshold_ms,
                packet_loss_threshold_pct=packet_loss_threshold_pct,
                scenario=scenario,
            )

        # Real probe (icmp or tcp with demo_mode=False): ScopeGuard authorization is mandatory.
        _norm, _scope, expanded_hosts = ScopeGuard.authorize_target(
            normalized_ip,
            active_scopes=active_scopes,
            demo_mode=False,
        )
        target_ip = expanded_hosts[0]

        if method == "icmp":
            return await _call_runner(
                self._icmp_runner,
                ip_address=target_ip,
                count=count,
                timeout_seconds=timeout_seconds,
                latency_threshold_ms=latency_threshold_ms,
                packet_loss_threshold_pct=packet_loss_threshold_pct,
            )

        port = 80 if probe_port is None else probe_port
        if not isinstance(port, int) or isinstance(port, bool) or not (1 <= port <= 65535):
            raise ValidationDomainError(
                "probe_port must be an integer between 1 and 65535 for TCP probes.",
                code="INVALID_PROBE_PORT",
            )

        return await _call_runner(
            self._tcp_runner,
            ip_address=target_ip,
            port=port,
            count=count,
            timeout_seconds=timeout_seconds,
            latency_threshold_ms=latency_threshold_ms,
            packet_loss_threshold_pct=packet_loss_threshold_pct,
        )
