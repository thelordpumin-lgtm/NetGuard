"""Zero-packet deterministic RFC 5737 demo discovery and port scan simulator."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.assessment.models import (
    DiscoveredHost,
    PortObservation,
    resolve_profile_ports,
    validate_host_ips,
)

DEMO_LIMITATIONS_NOTE: str = (
    "Demo simulation mode (RFC 5737): zero network packets were transmitted. "
    "Host availability, open ports, and service banners are deterministic lab fixtures "
    "for safe training and rule validation; open ports indicate simulated exposure only."
)


@dataclass(frozen=True)
class _DemoHostFixture:
    hostname: str
    mac_address: str
    latency_ms: float
    ports: tuple[tuple[int, str, str, str], ...]


_DEMO_HOST_FIXTURES: dict[str, _DemoHostFixture] = {
    "192.0.2.1": _DemoHostFixture(
        hostname="rtr-demo-01.lab.local",
        mac_address="02:00:5E:02:00:01",
        latency_ms=1.4,
        ports=(
            (22, "ssh", "OpenSSH 9.6 (Simulated)", "SSH-2.0-OpenSSH_9.6-Simulated"),
            (53, "dns", "BIND 9.18 (Simulated)", "DNS responder (Simulated)"),
            (443, "https", "RouterOS WebUI TLS (Simulated)", "TLSv1.3 HTTPS management"),
        ),
    ),
    "192.0.2.2": _DemoHostFixture(
        hostname="sw-demo-01.lab.local",
        mac_address="02:00:5E:02:00:02",
        latency_ms=2.1,
        ports=(
            (22, "ssh", "SwitchOS SSHd 2.4 (Simulated)", "SSH-2.0-SwitchOS-Simulated"),
        ),
    ),
    "192.0.2.3": _DemoHostFixture(
        hostname="ap-demo-01.lab.local",
        mac_address="02:00:5E:02:00:03",
        latency_ms=3.2,
        ports=(
            (443, "https", "Embedded HTTPS Portal (Simulated)", "HTTPS management portal"),
        ),
    ),
    "192.0.2.10": _DemoHostFixture(
        hostname="app-demo-01.lab.local",
        mac_address="02:00:5E:02:00:10",
        latency_ms=4.5,
        ports=(
            (22, "ssh", "OpenSSH 9.6p1 Ubuntu (Simulated)", "SSH-2.0-OpenSSH_9.6p1"),
            (80, "http", "nginx 1.24.0 (Simulated)", "HTTP/1.1 200 OK (Simulated)"),
            (443, "https", "nginx 1.24.0 TLS (Simulated)", "TLSv1.3 HTTPS endpoint"),
            (8080, "http-proxy", "Jetty / Admin Proxy (Simulated)", "HTTP/1.1 Proxy Listener"),
        ),
    ),
    "192.0.2.20": _DemoHostFixture(
        hostname="db-demo-01.lab.local",
        mac_address="02:00:5E:02:00:20",
        latency_ms=5.8,
        ports=(
            (22, "ssh", "OpenSSH 9.2p1 Debian (Simulated)", "SSH-2.0-OpenSSH_9.2p1"),
            (
                23,
                "telnet",
                "Legacy telnetd (Simulated Risk Demo)",
                "Simulated Telnet login prompt (unencrypted demo fixture)",
            ),
            (5432, "postgresql", "PostgreSQL 16.2 (Simulated)", "PostgreSQL wire protocol v3"),
        ),
    ),
    "192.0.2.30": _DemoHostFixture(
        hostname="ws-demo-01.lab.local",
        mac_address="02:00:5E:02:00:30",
        latency_ms=6.4,
        ports=(
            (445, "microsoft-ds", "SMB 3.1.1 (Simulated)", "Windows Workstation SMB share"),
        ),
    ),
}


def _build_ad_hoc_demo_fixture(ip_address: str) -> _DemoHostFixture:
    """Return a deterministic baseline fixture when targeting a single unseeded demo IP."""
    last_octet = int(ip_address.rsplit(".", 1)[-1])
    return _DemoHostFixture(
        hostname=f"demo-host-{last_octet:03d}.lab.local",
        mac_address=f"02:00:5E:02:01:{last_octet:02X}",
        latency_ms=round(2.5 + (last_octet % 15) * 0.4, 2),
        ports=(
            (22, "ssh", "OpenSSH 9.6 (Simulated)", "SSH-2.0-OpenSSH_9.6-Simulated"),
            (443, "https", "nginx 1.24.0 TLS (Simulated)", "TLSv1.3 HTTPS endpoint"),
        ),
    )


async def run_demo_discovery(hosts: Sequence[str]) -> list[DiscoveredHost]:
    """Simulate zero-packet host discovery across authorized RFC 5737 demo hosts."""
    validated_hosts = validate_host_ips(hosts)
    single_target = len(validated_hosts) == 1
    discovered: list[DiscoveredHost] = []

    for ip in validated_hosts:
        fixture = _DEMO_HOST_FIXTURES.get(ip)
        if fixture is None and single_target:
            fixture = _build_ad_hoc_demo_fixture(ip)
        if fixture is None:
            continue
        discovered.append(
            DiscoveredHost(
                ip_address=ip,
                hostname=fixture.hostname,
                mac_address=fixture.mac_address,
                status="online",
                latency_ms=fixture.latency_ms,
            )
        )
    return discovered


async def run_demo_port_scan(
    hosts: Sequence[str],
    profile: str = "top_ports",
    ports: Sequence[int] | None = None,
) -> tuple[list[DiscoveredHost], list[PortObservation], str]:
    """Simulate zero-packet RFC 5737 discovery and port observations for the chosen profile."""
    validated_hosts = validate_host_ips(hosts)
    selected_ports = set(resolve_profile_ports(profile, ports))
    single_target = len(validated_hosts) == 1

    discovered: list[DiscoveredHost] = []
    observations: list[PortObservation] = []

    for ip in validated_hosts:
        fixture = _DEMO_HOST_FIXTURES.get(ip)
        if fixture is None and single_target:
            fixture = _build_ad_hoc_demo_fixture(ip)
        if fixture is None:
            continue

        discovered.append(
            DiscoveredHost(
                ip_address=ip,
                hostname=fixture.hostname,
                mac_address=fixture.mac_address,
                status="online",
                latency_ms=fixture.latency_ms,
            )
        )

        for port, service_name, version, banner in fixture.ports:
            if port in selected_ports:
                observations.append(
                    PortObservation(
                        host_ip=ip,
                        port=port,
                        protocol="tcp",
                        state="open",
                        service_name=service_name,
                        service_version=version,
                        banner=banner,
                        is_expected=False,
                    )
                )

    return discovered, observations, DEMO_LIMITATIONS_NOTE
