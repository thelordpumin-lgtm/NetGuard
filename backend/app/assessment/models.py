"""Domain dataclasses and curated port/service definitions for NetGuard assessments."""

from __future__ import annotations

import ipaddress
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from app.core.exceptions import ValidationDomainError

VALID_ASSESSMENT_ENGINES: frozenset[str] = frozenset({"demo", "nmap", "tcp_socket", "auto"})
VALID_ASSESSMENT_PROFILES: frozenset[str] = frozenset({"top_ports", "common_web", "custom"})

TOP_PORTS: tuple[int, ...] = (
    21,
    22,
    23,
    25,
    53,
    80,
    110,
    143,
    443,
    445,
    3306,
    3389,
    5432,
    5900,
    6379,
    8080,
    8443,
)

COMMON_WEB_PORTS: tuple[int, ...] = (80, 443, 8000, 8080, 8443)
MAX_CUSTOM_PORTS: int = 100

PORT_SERVICE_MAP: dict[int, str] = {
    21: "ftp",
    22: "ssh",
    23: "telnet",
    25: "smtp",
    53: "dns",
    80: "http",
    110: "pop3",
    143: "imap",
    443: "https",
    445: "microsoft-ds",
    513: "rlogin",
    3306: "mysql",
    3389: "ms-wbt-server",
    5432: "postgresql",
    5900: "vnc",
    6379: "redis",
    8000: "http-alt",
    8080: "http-proxy",
    8443: "https-alt",
}

DEFAULT_ASSESSMENT_RISK_NOTE: str = (
    "Observation only: an open port or exposed service banner indicates network reachability, "
    "not proof of an exploitable vulnerability or active compromise."
)


@dataclass(frozen=True)
class DiscoveredHost:
    """Host discovered during authorized network discovery or port scanning."""

    ip_address: str
    hostname: str | None = None
    mac_address: str | None = None
    status: str = "online"
    latency_ms: float | None = None


@dataclass(frozen=True)
class PortObservation:
    """Single observed port and service state on a scanned host."""

    host_ip: str
    port: int
    protocol: str = "tcp"
    state: str = "open"
    service_name: str | None = None
    service_version: str | None = None
    banner: str | None = None
    is_expected: bool = False


@dataclass(frozen=True)
class ClassifiedFinding:
    """Rule-based security exposure classification derived from a port observation."""

    host_ip: str
    port: int | None
    protocol: str | None
    service_name: str | None
    rule_id: str
    title: str
    category: str
    severity: str
    evidence: str | None
    classification_reason: str
    remediation: str
    risk_note: str


@dataclass(frozen=True)
class AssessmentRunOutput:
    """Complete immutable output of a single authorized assessment engine run."""

    target_spec: str
    engine: str
    profile: str
    hosts_total: int
    hosts_scanned: int
    discovered_hosts: list[DiscoveredHost]
    observations: list[PortObservation]
    findings: list[ClassifiedFinding]
    summary: dict[str, Any]
    limitations_note: str | None
    is_demo: bool


def validate_host_ips(hosts: Sequence[str]) -> list[str]:
    """Validate and normalize a non-empty sequence of single IPv4 host addresses."""
    if not hosts:
        raise ValidationDomainError(
            "At least one target host IP is required for assessment.",
            code="EMPTY_TARGET_HOSTS",
        )

    normalized: list[str] = []
    seen: set[str] = set()
    for raw in hosts:
        if not isinstance(raw, str) or not raw.strip() or "/" in raw or raw.strip().startswith("-"):
            raise ValidationDomainError(
                f"Invalid host IP address: '{raw}'.",
                code="INVALID_TARGET_SYNTAX",
            )
        try:
            ip_obj = ipaddress.ip_address(raw.strip())
        except ValueError as exc:
            raise ValidationDomainError(
                f"Malformed host IP address: '{raw}'.",
                code="INVALID_TARGET_SYNTAX",
                details=[{"input": raw, "reason": str(exc)}],
            ) from exc
        if ip_obj.version != 4:
            raise ValidationDomainError(
                f"Only IPv4 host addresses are supported: '{raw}'.",
                code="SCOPE_IPV6_BLOCKED",
            )
        ip_str = str(ip_obj)
        if ip_str not in seen:
            seen.add(ip_str)
            normalized.append(ip_str)
    return normalized


def validate_custom_ports(ports: Sequence[int] | None) -> list[int]:
    """Validate and deduplicate custom port numbers within [1..65535] and max 100 ports."""
    if not ports:
        raise ValidationDomainError(
            "Custom port profile requires a non-empty list of ports.",
            code="INVALID_CUSTOM_PORTS",
        )

    validated: list[int] = []
    seen: set[int] = set()
    for port in ports:
        if isinstance(port, bool) or not isinstance(port, int) or not (1 <= port <= 65535):
            raise ValidationDomainError(
                f"Invalid TCP port '{port}'. Ports must be integers between 1 and 65535.",
                code="INVALID_PORT",
            )
        if port not in seen:
            seen.add(port)
            validated.append(port)

    if len(validated) > MAX_CUSTOM_PORTS:
        raise ValidationDomainError(
            f"Custom port list exceeds maximum allowed count of {MAX_CUSTOM_PORTS} ports.",
            code="TOO_MANY_CUSTOM_PORTS",
        )
    return validated


def resolve_profile_ports(
    profile: str,
    ports: Sequence[int] | None = None,
) -> list[int]:
    """Resolve an assessment profile name and optional custom ports into a port list."""
    normalized_profile = profile.strip().lower() if isinstance(profile, str) else ""
    if normalized_profile not in VALID_ASSESSMENT_PROFILES:
        raise ValidationDomainError(
            f"Unsupported assessment profile: '{profile}'. Expected one of: top_ports, common_web, custom.",
            code="INVALID_ASSESSMENT_PROFILE",
        )

    if normalized_profile == "top_ports":
        if ports:
            return validate_custom_ports(ports)
        return list(TOP_PORTS)
    if normalized_profile == "common_web":
        if ports:
            return validate_custom_ports(ports)
        return list(COMMON_WEB_PORTS)
    return validate_custom_ports(ports)
