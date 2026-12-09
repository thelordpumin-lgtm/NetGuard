"""Server-side Mandatory Safety Scope enforcement for NetGuard."""

from __future__ import annotations

import ipaddress
from collections.abc import Mapping, Sequence
from typing import Any

from app.core.exceptions import ScopeNotAuthorizedError, ValidationDomainError

IPv4Net = ipaddress.IPv4Network

RFC1918_NETWORKS: tuple[IPv4Net, ...] = (
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
)
LOOPBACK_NETWORK: IPv4Net = ipaddress.ip_network("127.0.0.0/8")
RFC5737_NETWORKS: tuple[IPv4Net, ...] = (
    ipaddress.ip_network("192.0.2.0/24"),
    ipaddress.ip_network("198.51.100.0/24"),
    ipaddress.ip_network("203.0.113.0/24"),
)
PRIVATE_AND_LOOPBACK_NETWORKS: tuple[IPv4Net, ...] = RFC1918_NETWORKS + (LOOPBACK_NETWORK,)
UNSPECIFIED_V4_NETWORK: IPv4Net = ipaddress.ip_network("0.0.0.0/8")


def _parse_network(cidr_or_ip: str) -> ipaddress.IPv4Network | ipaddress.IPv6Network:
    """Parse an IP or CIDR specification strictly as a string into an ip_network."""
    if not isinstance(cidr_or_ip, str) or not cidr_or_ip.strip():
        raise ValidationDomainError(
            "Target or CIDR must be a non-empty IPv4 address or CIDR string.",
            code="INVALID_TARGET_SYNTAX",
        )
    try:
        return ipaddress.ip_network(cidr_or_ip.strip(), strict=False)
    except ValueError as exc:
        raise ValidationDomainError(
            f"Malformed IP or CIDR specification: '{cidr_or_ip}'.",
            code="INVALID_TARGET_SYNTAX",
            details=[{"input": cidr_or_ip, "reason": str(exc)}],
        ) from exc


def _assert_safe_ipv4_range(
    network: ipaddress.IPv4Network | ipaddress.IPv6Network,
    *,
    is_demo: bool,
) -> IPv4Net:
    """Hard-block non-IPv4, public/global, multicast, link-local, unspecified, and reserved ranges."""
    if network.version != 4 or not isinstance(network, ipaddress.IPv4Network):
        raise ScopeNotAuthorizedError(
            "Only authorized IPv4 networks are permitted by NetGuard ScopeGuard.",
            code="SCOPE_IPV6_BLOCKED",
        )

    if (
        network.is_global
        or network.is_multicast
        or network.is_link_local
        or network.is_unspecified
        or network.is_reserved
        or network.subnet_of(UNSPECIFIED_V4_NETWORK)
    ):
        raise ScopeNotAuthorizedError(
            f"Network '{network}' is blocked (public, multicast, link-local, unspecified, or reserved).",
            code="SCOPE_BLOCKED_RANGE",
        )

    if is_demo:
        if not any(network.subnet_of(allowed) for allowed in RFC5737_NETWORKS):
            raise ScopeNotAuthorizedError(
                f"Demo scope '{network}' must be within RFC 5737 documentation ranges "
                "(192.0.2.0/24, 198.51.100.0/24, 203.0.113.0/24).",
                code="SCOPE_DEMO_RANGE_REQUIRED",
            )
    else:
        if not any(network.subnet_of(allowed) for allowed in PRIVATE_AND_LOOPBACK_NETWORKS):
            raise ScopeNotAuthorizedError(
                f"Scope '{network}' must be within RFC 1918 private ranges or loopback (127.0.0.0/8).",
                code="SCOPE_PRIVATE_RANGE_REQUIRED",
            )

    return network


def _expand_usable_hosts(network: IPv4Net) -> list[str]:
    """Expand an IPv4 network into usable host IP strings."""
    if network.num_addresses == 1:
        return [str(network.network_address)]
    return [str(host) for host in network.hosts()]


def _get_scope_attr(scope: Any, attr: str) -> Any:
    """Read an attribute from an ORM scope object or mapping."""
    if isinstance(scope, Mapping):
        return scope.get(attr)
    return getattr(scope, attr)


class ScopeGuard:
    """Enforces Mandatory Safety Scope on scope definitions and assessment targets."""

    @staticmethod
    def validate_scope_definition(
        cidr_or_ip: str,
        max_hosts: int,
        is_demo_scope: bool,
        max_cidr_prefix: int = 24,
        hard_max_hosts: int = 254,
    ) -> str:
        """Validate a proposed authorized scope definition and return normalized CIDR."""
        parsed = _parse_network(cidr_or_ip)
        network = _assert_safe_ipv4_range(parsed, is_demo=is_demo_scope)

        if network.prefixlen < max_cidr_prefix or network.num_addresses > 256:
            raise ValidationDomainError(
                f"Scope '{network}' exceeds maximum allowed subnet size "
                f"(minimum prefix /{max_cidr_prefix}, max 256 addresses).",
                code="SCOPE_CIDR_TOO_LARGE",
            )

        if max_hosts < 1 or max_hosts > hard_max_hosts:
            raise ValidationDomainError(
                f"max_hosts must be between 1 and {hard_max_hosts}.",
                code="INVALID_MAX_HOSTS",
            )

        return str(network)

    @staticmethod
    def authorize_target(
        target_spec: str,
        active_scopes: Sequence[Any],
        demo_mode: bool,
        max_hosts_per_run: int = 64,
    ) -> tuple[str, Any, list[str]]:
        """Authorize a scan/assessment target against active allowlisted scopes.

        Returns `(normalized_target, matched_scope, expanded_hosts)`.
        """
        parsed = _parse_network(target_spec)
        network = _assert_safe_ipv4_range(parsed, is_demo=demo_mode)

        expanded_hosts = _expand_usable_hosts(network)
        if network.num_addresses > 256 or len(expanded_hosts) > max_hosts_per_run:
            raise ValidationDomainError(
                f"Target '{network}' expands to {len(expanded_hosts)} hosts, "
                f"exceeding the per-run limit of {max_hosts_per_run} (max 256 addresses).",
                code="TARGET_TOO_LARGE",
            )

        matched_scope = None
        for scope in active_scopes:
            is_active = bool(_get_scope_attr(scope, "is_active"))
            scope_is_demo = bool(_get_scope_attr(scope, "is_demo_scope"))
            scope_cidr = _get_scope_attr(scope, "cidr")
            if not is_active or scope_is_demo != demo_mode or not scope_cidr:
                continue

            try:
                scope_network = ipaddress.ip_network(str(scope_cidr), strict=False)
            except ValueError:
                continue

            if isinstance(scope_network, ipaddress.IPv4Network) and network.subnet_of(scope_network):
                matched_scope = scope
                break

        if matched_scope is None:
            raise ScopeNotAuthorizedError(
                f"Target '{network}' is not covered by an active authorized scope for the current mode.",
                code="TARGET_NOT_IN_ALLOWLIST",
            )

        scope_max_hosts = _get_scope_attr(matched_scope, "max_hosts")
        if scope_max_hosts is not None and len(expanded_hosts) > int(scope_max_hosts):
            raise ValidationDomainError(
                f"Target '{network}' expands to {len(expanded_hosts)} hosts, "
                f"exceeding matched scope limit of {scope_max_hosts}.",
                code="TARGET_EXCEEDS_SCOPE_MAX_HOSTS",
            )

        return str(network), matched_scope, expanded_hosts
