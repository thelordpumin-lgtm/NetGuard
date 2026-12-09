"""Deterministic Rule-Based Security Risk Classification for NetGuard assessments."""

from __future__ import annotations

from collections.abc import Sequence

from app.assessment.models import (
    DEFAULT_ASSESSMENT_RISK_NOTE,
    PORT_SERVICE_MAP,
    ClassifiedFinding,
    PortObservation,
)

_SERVICE_ALIASES: dict[str, str] = {
    "domain": "dns",
    "dns": "dns",
    "ms-wbt-server": "rdp",
    "rdp": "rdp",
    "microsoft-ds": "smb",
    "netbios-ssn": "smb",
    "smb": "smb",
    "postgres": "postgresql",
    "postgresql": "postgresql",
    "http-alt": "http-proxy",
    "http-proxy": "http-proxy",
    "https-alt": "https",
    "www": "http",
    "www-http": "http",
}

_LEGACY_ADMIN_PORTS: frozenset[int] = frozenset({21, 23, 513})
_LEGACY_ADMIN_SERVICES: frozenset[str] = frozenset({"ftp", "telnet", "rlogin"})

_HIGH_RISK_DB_OR_MGMT_PORTS: frozenset[int] = frozenset({6379})
_HIGH_RISK_DB_OR_MGMT_SERVICES: frozenset[str] = frozenset({"redis"})

_MEDIUM_RISK_DB_OR_MGMT_PORTS: frozenset[int] = frozenset({445, 3306, 3389, 5432, 5900})
_MEDIUM_RISK_DB_OR_MGMT_SERVICES: frozenset[str] = frozenset(
    {"smb", "microsoft-ds", "rdp", "ms-wbt-server", "vnc", "mysql", "postgresql", "postgres"}
)

_MEDIUM_HTTP_PROXY_PORTS: frozenset[int] = frozenset({8000, 8080})
_MEDIUM_HTTP_PROXY_SERVICES: frozenset[str] = frozenset({"http-proxy", "http-alt"})


def _canonical_service_name(service_name: str | None, port: int) -> str:
    """Normalize observed service name using canonical aliases and port fallback."""
    raw = (service_name or "").strip().lower()
    if not raw:
        raw = PORT_SERVICE_MAP.get(port, "unknown")
    return _SERVICE_ALIASES.get(raw, raw)


def _normalize_expected_tokens(expected_services: Sequence[str]) -> set[str]:
    """Normalize expected baseline service names and port tokens (case-insensitive)."""
    tokens: set[str] = set()
    for item in expected_services:
        if not isinstance(item, str):
            continue
        cleaned = item.strip().lower()
        if not cleaned:
            continue
        tokens.add(cleaned)
        if "/" in cleaned:
            head = cleaned.split("/", 1)[0].strip()
            if head:
                tokens.add(head)
                tokens.add(_SERVICE_ALIASES.get(head, head))
        else:
            tokens.add(_SERVICE_ALIASES.get(cleaned, cleaned))
    return tokens


def is_observation_expected(
    observation: PortObservation,
    expected_services: Sequence[str],
) -> bool:
    """Return True when an open port observation matches the authorized scope baseline."""
    expected_tokens = _normalize_expected_tokens(expected_services)
    if not expected_tokens:
        return False

    raw_service = (observation.service_name or "").strip().lower()
    canonical = _canonical_service_name(observation.service_name, observation.port)
    port_str = str(observation.port)
    port_proto = f"{observation.port}/{observation.protocol.lower()}"

    candidates = {canonical, port_str, port_proto}
    if raw_service:
        candidates.add(raw_service)
    mapped = PORT_SERVICE_MAP.get(observation.port)
    if mapped:
        candidates.add(mapped)
        candidates.add(_SERVICE_ALIASES.get(mapped, mapped))

    return bool(candidates & expected_tokens)


def mark_expected_observations(
    observations: Sequence[PortObservation],
    expected_services: Sequence[str],
) -> list[PortObservation]:
    """Return copies of observations with `is_expected` populated against expected services."""
    return [
        PortObservation(
            host_ip=obs.host_ip,
            port=obs.port,
            protocol=obs.protocol,
            state=obs.state,
            service_name=obs.service_name,
            service_version=obs.service_version,
            banner=obs.banner,
            is_expected=is_observation_expected(obs, expected_services),
        )
        for obs in observations
    ]


def _format_evidence(obs: PortObservation, service_label: str) -> str:
    """Build deterministic evidence summary from a PortObservation."""
    parts = [f"{obs.host_ip}:{obs.port}/{obs.protocol} state={obs.state} service={service_label}"]
    if obs.service_version:
        parts.append(f"version='{obs.service_version}'")
    if obs.banner:
        parts.append(f"banner='{obs.banner}'")
    return " ".join(parts)


def classify_observations(
    observations: Sequence[PortObservation],
    expected_services: Sequence[str],
) -> list[ClassifiedFinding]:
    """Classify open port observations deterministically into security exposure findings."""
    findings: list[ClassifiedFinding] = []
    expected_display = ", ".join(sorted({s.strip() for s in expected_services if s and s.strip()})) or "none"

    for obs in observations:
        if obs.state.strip().lower() != "open":
            continue

        raw_service = (obs.service_name or "").strip().lower()
        canonical_service = _canonical_service_name(obs.service_name, obs.port)
        display_service = raw_service or canonical_service
        evidence = _format_evidence(obs, display_service)

        if is_observation_expected(obs, expected_services):
            findings.append(
                ClassifiedFinding(
                    host_ip=obs.host_ip,
                    port=obs.port,
                    protocol=obs.protocol,
                    service_name=display_service,
                    rule_id="AUTHORIZED_BASELINE_SERVICE",
                    title=f"Authorized baseline service {display_service} on port {obs.port}/{obs.protocol}",
                    category="authorized_baseline",
                    severity="informational",
                    evidence=evidence,
                    classification_reason=(
                        f"Port {obs.port}/{obs.protocol} ({display_service}) matches the authorized "
                        f"scope baseline ({expected_display}) and is recorded for inventory visibility only."
                    ),
                    remediation=(
                        "No immediate exposure action required. Continue applying security patches, "
                        "least-privilege firewall rules, and strong authentication."
                    ),
                    risk_note=(
                        "Informational baseline observation: open port matches expected services and "
                        "does not indicate a vulnerability or active exploitation."
                    ),
                )
            )
            continue

        if obs.port in _LEGACY_ADMIN_PORTS or canonical_service in _LEGACY_ADMIN_SERVICES:
            findings.append(
                ClassifiedFinding(
                    host_ip=obs.host_ip,
                    port=obs.port,
                    protocol=obs.protocol,
                    service_name=display_service,
                    rule_id="UNENCRYPTED_LEGACY_ADMIN",
                    title=f"Unexpected unencrypted legacy service {display_service} on port {obs.port}/{obs.protocol}",
                    category="unencrypted_protocol",
                    severity="high",
                    evidence=evidence,
                    classification_reason=(
                        f"Port {obs.port}/{obs.protocol} ({display_service}) is not in the authorized "
                        f"baseline ({expected_display}) and uses an unencrypted legacy protocol that "
                        "can expose credentials and administrative sessions in cleartext."
                    ),
                    remediation=(
                        f"Disable {display_service} on {obs.host_ip}, migrate administration or file "
                        "transfer to encrypted protocols (SSH/SFTP/HTTPS), and block port "
                        f"{obs.port}/{obs.protocol} at host and network firewalls."
                    ),
                    risk_note=DEFAULT_ASSESSMENT_RISK_NOTE,
                )
            )
            continue

        if obs.port in _HIGH_RISK_DB_OR_MGMT_PORTS or canonical_service in _HIGH_RISK_DB_OR_MGMT_SERVICES:
            findings.append(
                ClassifiedFinding(
                    host_ip=obs.host_ip,
                    port=obs.port,
                    protocol=obs.protocol,
                    service_name=display_service,
                    rule_id="UNEXPECTED_DATABASE_OR_REMOTE_MGMT",
                    title=f"Unexpected exposed datastore {display_service} on port {obs.port}/{obs.protocol}",
                    category="database_or_remote_management",
                    severity="high",
                    evidence=evidence,
                    classification_reason=(
                        f"Port {obs.port}/{obs.protocol} ({display_service}) is outside the expected "
                        f"baseline ({expected_display}); Redis/in-memory stores frequently lack "
                        "transport encryption or authentication when exposed on the network."
                    ),
                    remediation=(
                        f"Bind {display_service} to localhost or an isolated backend subnet, enforce "
                        "authentication/TLS, and restrict port access via firewall allowlists."
                    ),
                    risk_note=DEFAULT_ASSESSMENT_RISK_NOTE,
                )
            )
            continue

        if (
            obs.port in _MEDIUM_RISK_DB_OR_MGMT_PORTS
            or canonical_service in _MEDIUM_RISK_DB_OR_MGMT_SERVICES
            or raw_service in _MEDIUM_RISK_DB_OR_MGMT_SERVICES
        ):
            findings.append(
                ClassifiedFinding(
                    host_ip=obs.host_ip,
                    port=obs.port,
                    protocol=obs.protocol,
                    service_name=display_service,
                    rule_id="UNEXPECTED_DATABASE_OR_REMOTE_MGMT",
                    title=(
                        f"Unexpected database or remote management service {display_service} "
                        f"on port {obs.port}/{obs.protocol}"
                    ),
                    category="database_or_remote_management",
                    severity="medium",
                    evidence=evidence,
                    classification_reason=(
                        f"Port {obs.port}/{obs.protocol} ({display_service}) is outside the authorized "
                        f"baseline ({expected_display}) and exposes a database or remote management "
                        "interface that expands lateral movement and brute-force attack surface."
                    ),
                    remediation=(
                        f"Confirm whether {display_service} is required on {obs.host_ip}; if needed, "
                        "restrict source IPs via firewall/VPN/bastion ACLs and update scope baseline."
                    ),
                    risk_note=DEFAULT_ASSESSMENT_RISK_NOTE,
                )
            )
            continue

        if (
            obs.port in _MEDIUM_HTTP_PROXY_PORTS
            or canonical_service in _MEDIUM_HTTP_PROXY_SERVICES
            or raw_service in _MEDIUM_HTTP_PROXY_SERVICES
        ):
            findings.append(
                ClassifiedFinding(
                    host_ip=obs.host_ip,
                    port=obs.port,
                    protocol=obs.protocol,
                    service_name=display_service,
                    rule_id="UNEXPECTED_HTTP_OR_SERVICE",
                    title=f"Unexpected HTTP proxy/admin service {display_service} on port {obs.port}/{obs.protocol}",
                    category="unexpected_service",
                    severity="medium",
                    evidence=evidence,
                    classification_reason=(
                        f"Port {obs.port}/{obs.protocol} ({display_service}) is not in the authorized "
                        f"baseline ({expected_display}) and commonly hosts unencrypted web proxies, "
                        "staging apps, or internal administrative consoles."
                    ),
                    remediation=(
                        f"Verify the service listening on {obs.host_ip}:{obs.port}; disable unused "
                        "proxies/consoles or enforce TLS reverse proxying and access controls."
                    ),
                    risk_note=DEFAULT_ASSESSMENT_RISK_NOTE,
                )
            )
            continue

        findings.append(
            ClassifiedFinding(
                host_ip=obs.host_ip,
                port=obs.port,
                protocol=obs.protocol,
                service_name=display_service,
                rule_id="UNEXPECTED_HTTP_OR_SERVICE",
                title=f"Unexpected open service {display_service} on port {obs.port}/{obs.protocol}",
                category="unexpected_service",
                severity="low",
                evidence=evidence,
                classification_reason=(
                    f"Port {obs.port}/{obs.protocol} ({display_service}) was observed open on "
                    f"{obs.host_ip} but is not listed in the authorized baseline ({expected_display})."
                ),
                remediation=(
                    f"Confirm if {display_service} on port {obs.port}/{obs.protocol} is intentional; "
                    "close unneeded listeners or document it in the authorized scope baseline."
                ),
                risk_note=DEFAULT_ASSESSMENT_RISK_NOTE,
            )
        )

    return findings
