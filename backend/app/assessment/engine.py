"""Scope-enforced AssessmentEngine orchestrating discovery, scanning, and risk rules."""

from __future__ import annotations

import asyncio
import inspect
import json
from collections.abc import Awaitable, Callable, Mapping, Sequence
from typing import Any

from app.assessment.demo_scanner import run_demo_port_scan
from app.assessment.models import (
    VALID_ASSESSMENT_ENGINES,
    AssessmentRunOutput,
    DiscoveredHost,
    PortObservation,
    resolve_profile_ports,
)
from app.assessment.nmap_scanner import run_nmap_port_scan
from app.assessment.rate_limiter import AssessmentRateLimiter
from app.assessment.risk_rules import classify_observations, mark_expected_observations
from app.assessment.tcp_scanner import run_tcp_port_scan
from app.core.config import detect_nmap_path
from app.core.exceptions import AssessmentTimeoutError, ValidationDomainError
from app.core.scope_guard import ScopeGuard

ScanResultTuple = tuple[list[DiscoveredHost], list[PortObservation], str]
PortScanCallable = Callable[..., Awaitable[ScanResultTuple] | ScanResultTuple]


def _extract_expected_services(
    matched_scope: Any,
    override: Sequence[str] | None = None,
) -> list[str]:
    """Extract expected service names from override or matched scope ORM/mapping object."""
    if override is not None:
        return [str(item).strip() for item in override if str(item).strip()]

    raw_list = (
        matched_scope.get("expected_services")
        if isinstance(matched_scope, Mapping)
        else getattr(matched_scope, "expected_services", None)
    )
    if isinstance(raw_list, Sequence) and not isinstance(raw_list, (str, bytes)):
        return [str(item).strip() for item in raw_list if str(item).strip()]

    raw_json = (
        matched_scope.get("expected_services_json")
        if isinstance(matched_scope, Mapping)
        else getattr(matched_scope, "expected_services_json", None)
    )
    if isinstance(raw_json, str) and raw_json.strip():
        try:
            parsed = json.loads(raw_json)
            if isinstance(parsed, list):
                return [str(item).strip() for item in parsed if str(item).strip()]
        except json.JSONDecodeError:
            return []
    return []


async def _invoke_scanner(scanner: PortScanCallable, **kwargs: Any) -> ScanResultTuple:
    result = scanner(**kwargs)
    if inspect.isawaitable(result):
        return await result
    return result


def _build_summary(
    hosts_total: int,
    discovered_hosts: Sequence[DiscoveredHost],
    observations: Sequence[PortObservation],
    findings: Sequence[Any],
    expected_services: Sequence[str],
) -> dict[str, Any]:
    severity_counts: dict[str, int] = {
        "critical": 0,
        "high": 0,
        "medium": 0,
        "low": 0,
        "informational": 0,
    }
    for finding in findings:
        sev = finding.severity.lower()
        severity_counts[sev] = severity_counts.get(sev, 0) + 1

    expected_count = sum(1 for obs in observations if obs.is_expected)
    return {
        "hosts_total": hosts_total,
        "hosts_online": len(discovered_hosts),
        "open_ports_count": len(observations),
        "expected_ports_count": expected_count,
        "unexpected_ports_count": len(observations) - expected_count,
        "findings_count": len(findings),
        "severity_counts": severity_counts,
        "expected_services": list(expected_services),
    }


class AssessmentEngine:
    """Executes non-offensive authorized security assessments with strict ScopeGuard & timeout."""

    def __init__(
        self,
        demo_runner: PortScanCallable | None = None,
        nmap_runner: PortScanCallable | None = None,
        tcp_runner: PortScanCallable | None = None,
        rate_limiter: AssessmentRateLimiter | None = None,
    ) -> None:
        self._demo_runner: PortScanCallable = demo_runner or run_demo_port_scan
        self._nmap_runner: PortScanCallable = nmap_runner or run_nmap_port_scan
        self._tcp_runner: PortScanCallable = tcp_runner or run_tcp_port_scan
        self._has_custom_nmap_runner = nmap_runner is not None
        self._rate_limiter = rate_limiter

    def _select_engine(self, requested_engine: str, demo_mode: bool) -> tuple[str, str | None]:
        """Resolve effective engine ('demo' | 'nmap' | 'tcp_socket') and optional fallback note."""
        normalized = requested_engine.strip().lower() if isinstance(requested_engine, str) else ""
        if normalized not in VALID_ASSESSMENT_ENGINES:
            raise ValidationDomainError(
                f"Unsupported assessment engine: '{requested_engine}'.",
                code="INVALID_ASSESSMENT_ENGINE",
            )

        if demo_mode:
            if normalized in ("demo", "auto"):
                return "demo", None
            return (
                "demo",
                f"DEMO_MODE=true enforced zero-packet RFC 5737 demo simulator instead of '{normalized}'.",
            )

        if normalized == "demo":
            return "demo", None

        if normalized in ("nmap", "auto"):
            if self._has_custom_nmap_runner or detect_nmap_path() is not None:
                return "nmap", None
            return (
                "tcp_socket",
                "Nmap binary was not detected on this host; automatically fell back to tcp_socket scanner.",
            )

        return "tcp_socket", None

    async def run_assessment(
        self,
        target_spec: str,
        active_scopes: Sequence[Any],
        demo_mode: bool = True,
        engine: str = "demo",
        profile: str = "top_ports",
        ports: Sequence[int] | None = None,
        max_hosts: int = 64,
        timeout_seconds: int = 30,
        expected_services: Sequence[str] | None = None,
        rate_limit_key: str = "global",
    ) -> AssessmentRunOutput:
        """Authorize target via ScopeGuard, execute bounded scan, and classify findings."""
        if timeout_seconds < 1:
            raise ValidationDomainError(
                "timeout_seconds must be at least 1 second.",
                code="INVALID_TIMEOUT",
            )

        normalized_profile = profile.strip().lower() if isinstance(profile, str) else ""
        validated_ports = resolve_profile_ports(normalized_profile, ports)
        effective_engine, engine_note = self._select_engine(engine, demo_mode=demo_mode)

        # Mandatory Safety Scope enforcement BEFORE any discovery, scan, or lock consumption.
        normalized_target, matched_scope, expanded_hosts = ScopeGuard.authorize_target(
            target_spec,
            active_scopes=active_scopes,
            demo_mode=demo_mode,
            max_hosts_per_run=max_hosts,
        )
        baseline_services = _extract_expected_services(matched_scope, override=expected_services)

        async def _execute_scan() -> ScanResultTuple:
            if effective_engine == "demo":
                return await _invoke_scanner(
                    self._demo_runner,
                    hosts=expanded_hosts,
                    profile=normalized_profile,
                    ports=validated_ports if normalized_profile == "custom" or ports else None,
                )
            if effective_engine == "nmap":
                return await _invoke_scanner(
                    self._nmap_runner,
                    hosts=expanded_hosts,
                    profile=normalized_profile,
                    ports=validated_ports if normalized_profile == "custom" or ports else None,
                    timeout_seconds=timeout_seconds,
                )
            return await _invoke_scanner(
                self._tcp_runner,
                hosts=expanded_hosts,
                profile=normalized_profile,
                ports=validated_ports if normalized_profile == "custom" or ports else None,
            )

        async def _run_with_timeout() -> ScanResultTuple:
            try:
                return await asyncio.wait_for(_execute_scan(), timeout=float(timeout_seconds))
            except asyncio.TimeoutError as exc:
                raise AssessmentTimeoutError(
                    f"Assessment of '{normalized_target}' exceeded timeout of {timeout_seconds} seconds.",
                    details=[{"target_spec": normalized_target, "timeout_seconds": timeout_seconds}],
                ) from exc

        if self._rate_limiter is not None:
            self._rate_limiter.check_rate_limit(rate_limit_key)
            with self._rate_limiter.target_lock(normalized_target):
                discovered_hosts, raw_observations, runner_note = await _run_with_timeout()
        else:
            discovered_hosts, raw_observations, runner_note = await _run_with_timeout()

        marked_observations = mark_expected_observations(raw_observations, baseline_services)
        findings = classify_observations(marked_observations, baseline_services)

        notes = [note for note in (engine_note, runner_note) if note]
        combined_limitations = " ".join(notes) if notes else None

        summary = _build_summary(
            hosts_total=len(expanded_hosts),
            discovered_hosts=discovered_hosts,
            observations=marked_observations,
            findings=findings,
            expected_services=baseline_services,
        )

        return AssessmentRunOutput(
            target_spec=normalized_target,
            engine=effective_engine,
            profile=normalized_profile,
            hosts_total=len(expanded_hosts),
            hosts_scanned=len(expanded_hosts),
            discovered_hosts=discovered_hosts,
            observations=marked_observations,
            findings=findings,
            summary=summary,
            limitations_note=combined_limitations,
            is_demo=(effective_engine == "demo"),
        )
